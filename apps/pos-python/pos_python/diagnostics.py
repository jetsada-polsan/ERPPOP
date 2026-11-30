"""On-demand POS health diagnostics. No credentials, file paths, or usernames are collected."""
from __future__ import annotations

import ctypes
import json
import os
import platform
import shutil
import sqlite3
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .database import connect


MODES = {
    "quick": {"label": "เร็ว", "pings": 1, "cpu_sample_seconds": 0.0, "integrity": None},
    "standard": {"label": "มาตรฐาน", "pings": 3, "cpu_sample_seconds": 0.5, "integrity": "quick_check"},
    "detailed": {"label": "ละเอียด", "pings": 5, "cpu_sample_seconds": 1.0, "integrity": "integrity_check"},
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _memory_mb() -> tuple[int | None, int | None]:
    if os.name == "nt":
        class MemoryStatus(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        status = MemoryStatus()
        status.dwLength = ctypes.sizeof(status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return int(status.ullTotalPhys // (1024 * 1024)), int(status.ullAvailPhys // (1024 * 1024))
    try:
        values = {}
        for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines():
            key, raw = line.split(":", 1)
            values[key] = int(raw.strip().split()[0]) // 1024
        return values.get("MemTotal"), values.get("MemAvailable")
    except (OSError, ValueError, IndexError):
        return None, None


def _cpu_busy_percent(seconds: float) -> float | None:
    if os.name != "nt" or seconds <= 0:
        return None

    class FileTime(ctypes.Structure):
        _fields_ = [("low", ctypes.c_ulong), ("high", ctypes.c_ulong)]

    def ticks(value: FileTime) -> int:
        return (value.high << 32) | value.low

    def sample() -> tuple[int, int] | None:
        idle, kernel, user = FileTime(), FileTime(), FileTime()
        if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
            return None
        return ticks(idle), ticks(kernel) + ticks(user)

    first = sample()
    if first is None:
        return None
    time.sleep(seconds)
    last = sample()
    if last is None:
        return None
    idle_delta = max(0, last[0] - first[0])
    total_delta = max(0, last[1] - first[1])
    return round(100 * (1 - idle_delta / total_delta), 1) if total_delta else 0.0


def _count(db: sqlite3.Connection, sql: str) -> int:
    try:
        return int(db.execute(sql).fetchone()[0])
    except sqlite3.Error:
        return 0


def _disk_sizes(db_path: Path) -> dict[str, int]:
    def size(path: Path) -> int:
        try:
            return path.stat().st_size
        except OSError:
            return 0

    return {
        "db_mb": round(size(db_path) / (1024 * 1024), 2),
        "wal_mb": round(size(db_path.with_name(db_path.name + "-wal")) / (1024 * 1024), 2),
        "shm_mb": round(size(db_path.with_name(db_path.name + "-shm")) / (1024 * 1024), 2),
    }


def _local_snapshot(db: sqlite3.Connection) -> dict[str, Any]:
    states = [
        {"set": str(row["entity"]), "status": str(row["status"]),
         "items": int(row["item_count"] or 0), "last_ok": row["last_success_at"]}
        for row in db.execute("SELECT entity, status, item_count, last_success_at FROM sync_state ORDER BY entity")
    ]
    try:
        row = db.execute("SELECT value FROM device_settings WHERE key = 'pos_sync_check_last'").fetchone()
        last_master_check = json.loads(row[0]) if row else None
    except (sqlite3.Error, TypeError, ValueError):
        last_master_check = None
    return {
        "products_active": _count(db, "SELECT count(*) FROM products WHERE active = 1"),
        "products_from_erp": _count(db, "SELECT count(*) FROM products WHERE active = 1 AND server_id IS NOT NULL"),
        "barcodes": _count(db, "SELECT count(*) FROM product_barcodes"),
        "price_records": _count(db, "SELECT count(*) FROM price_versions"),
        "cashiers_active": _count(db, "SELECT count(*) FROM local_cashiers WHERE active = 1"),
        "promotions": _count(db, "SELECT count(*) FROM qty_promotions"),
        "pending_sales": _count(db, "SELECT count(*) FROM sync_outbox WHERE aggregate_type = 'sale' AND status IN ('pending','failed')"),
        "review_sales": _count(db, "SELECT count(*) FROM sync_outbox WHERE aggregate_type = 'sale' AND status = 'needs_review'"),
        "pending_auth_events": _count(db, "SELECT count(*) FROM auth_events_outbox WHERE synced = 0"),
        "open_shifts": _count(db, "SELECT count(*) FROM shifts WHERE status = 'open'"),
        "last_master_check": last_master_check,
        "datasets": states,
    }


def _network(api: Any, attempts: int) -> dict[str, Any]:
    latency: list[float] = []
    failed = 0
    for _ in range(attempts):
        started = time.perf_counter()
        try:
            result = api.get("/api/pos/ping")
            if not isinstance(result, dict) or result.get("success") is False:
                failed += 1
            else:
                latency.append(round((time.perf_counter() - started) * 1000, 1))
        except Exception:
            failed += 1
            # Do not spend the full diagnostic timeout repeatedly while offline.
            break
    ordered = sorted(latency)
    p95_index = max(0, int((len(ordered) * 0.95 + 0.999999)) - 1) if ordered else 0
    return {
        "attempts": len(latency) + failed,
        "successes": len(latency),
        "failures": failed,
        "min_ms": ordered[0] if ordered else None,
        "median_ms": ordered[len(ordered) // 2] if ordered else None,
        "p95_ms": ordered[p95_index] if ordered else None,
        "max_ms": ordered[-1] if ordered else None,
    }


def _assessment(metrics: dict[str, Any]) -> dict[str, Any]:
    flags: list[dict[str, str]] = []
    machine = metrics["machine"]
    network, local, sqlite = metrics["network"], metrics["local"], metrics["sqlite"]
    if machine["cpu_busy_pct"] is not None and machine["cpu_busy_pct"] >= 90:
        flags.append({"level": "warning", "code": "CPU_BUSY", "text": "CPU ใช้งานสูงระหว่างตรวจ"})
    free_pct = machine["memory_free_pct"]
    if free_pct is not None and free_pct < 10:
        flags.append({"level": "critical", "code": "LOW_MEMORY", "text": "RAM ว่างต่ำกว่า 10%"})
    disk_pct = machine["disk_free_pct"]
    if disk_pct is not None and disk_pct < 10:
        flags.append({"level": "critical", "code": "LOW_DISK", "text": "พื้นที่ไดรฟ์ที่เก็บฐาน POS ว่างต่ำกว่า 10%"})
    if network["failures"]:
        flags.append({"level": "warning", "code": "ERP_UNREACHABLE", "text": "ติดต่อ ERP ไม่ครบระหว่างตรวจ"})
    if network["p95_ms"] is not None and network["p95_ms"] > 1000:
        flags.append({"level": "warning", "code": "SLOW_ERP", "text": "การตอบกลับ ERP ช้ากว่า 1 วินาที"})
    if sqlite["integrity"] == "failed":
        flags.append({"level": "critical", "code": "SQLITE_CHECK_FAILED", "text": "ตรวจความสมบูรณ์ SQLite ไม่ผ่าน"})
    if local["pending_sales"] > 50:
        flags.append({"level": "warning", "code": "SALES_BACKLOG", "text": "มีบิลรอส่งมากกว่า 50 ใบ"})
    if local["review_sales"]:
        flags.append({"level": "warning", "code": "SALES_REVIEW", "text": "มีบิลที่ ERP ปฏิเสธและต้องตรวจ"})
    last_sync_check = local.get("last_master_check") or {}
    last_sync_ms = last_sync_check.get("duration_ms")
    if last_sync_ms is not None and int(last_sync_ms) > 30000:
        flags.append({"level": "warning", "code": "SLOW_MASTER_SYNC", "text": "รอบ sync master ล่าสุดใช้เวลามากกว่า 30 วินาที"})

    levels = {flag["level"] for flag in flags}
    grade = "critical" if "critical" in levels else "warning" if flags else "healthy"
    suggestions = {
        "CPU_BUSY": "ตรวจโปรแกรมอื่นที่ใช้ CPU ระหว่างเวลาขาย แล้วตรวจซ้ำช่วงที่ร้านใช้งานปกติ",
        "LOW_MEMORY": "ปิดโปรแกรมที่ไม่จำเป็น หรือเพิ่ม RAM หากพบซ้ำหลายรอบ",
        "LOW_DISK": "สำรองข้อมูลก่อนเคลียร์ไฟล์ที่ไม่เกี่ยวกับ POS และคงไฟล์ฐานข้อมูลไว้",
        "ERP_UNREACHABLE": "ตรวจ LAN/VPN/DNS และลองตรวจอีกครั้งหลังเครือข่ายกลับมา",
        "SLOW_ERP": "เปรียบเทียบกับเครื่องอื่นในสาขาและตรวจ latency เครือข่ายไป ERP",
        "SQLITE_CHECK_FAILED": "หยุดงานดูแลฐานข้อมูลอัตโนมัติ เก็บไฟล์สำรองและให้ IT ตรวจเครื่อง",
        "SALES_BACKLOG": "เช็กสถานะเชื่อมต่อ ERP และบันทึก Sync ก่อนเปิดขายต่อเนื่อง",
        "SALES_REVIEW": "เปิดรายการบิลรอตรวจใน POS/ERP ก่อนกดส่งใหม่",
        "SLOW_MASTER_SYNC": "เทียบผลหลายรอบและช่วงร้านเปิดก่อนพิจารณาปรับรอบตรวจ; การเว้นนานขึ้นทำให้ราคา/โปรใหม่ลงเครื่องช้าลง",
    }
    recommendations = list(dict.fromkeys(suggestions[flag["code"]] for flag in flags))
    if last_sync_ms is None:
        cadence_advice = "ยังไม่มีผลจับเวลารอบ auto sync; ตรวจซ้ำหลังมีรอบ sync-check อย่างน้อยหนึ่งครั้ง"
    elif grade == "healthy" and int(last_sync_ms) <= 15000:
        cadence_advice = f"รอบ sync-check ล่าสุดใช้ {int(last_sync_ms) / 1000:.1f} วินาที; รอบ 5 นาทีดูเหมาะจากตัวอย่างนี้ ให้เก็บซ้ำช่วงขายจริงก่อนสรุป"
    else:
        cadence_advice = f"รอบ sync-check ล่าสุดใช้ {int(last_sync_ms) / 1000:.1f} วินาที; เก็บผลเพิ่มก่อนตัดสินใจเปลี่ยนรอบ 5 นาที เพราะจะทำให้ข้อมูลราคา/โปรอัปเดตช้าลง"
    return {"grade": grade, "flags": flags, "recommendations": recommendations,
            "current_sync_interval_minutes": 5, "sync_cadence_advice": cadence_advice,
            "decision": "เก็บผลซ้ำในช่วงเวลาขายปกติก่อนปรับเครื่อง" if grade == "healthy" else "ให้ IT ตรวจสาเหตุที่ระบุ แล้วรันตรวจซ้ำ"}


def run_diagnostic(db_path: Path, api: Any, mode: str = "standard") -> dict[str, Any]:
    """Run a user-selected diagnostic and save it locally before attempting upload."""
    if mode not in MODES:
        raise ValueError("โหมดตรวจเครื่องไม่ถูกต้อง")
    profile = MODES[mode]
    run_uuid = str(uuid.uuid4())
    started_at = _utc_now()
    started = time.perf_counter()
    db = connect(Path(db_path))
    try:
        total_ram, free_ram = _memory_mb()
        disk = shutil.disk_usage(Path(db_path).parent)
        machine = {
            "os": platform.system(), "os_release": platform.release(),
            "cpu_logical_cores": os.cpu_count(), "cpu_busy_pct": _cpu_busy_percent(profile["cpu_sample_seconds"]),
            "memory_total_mb": total_ram, "memory_free_mb": free_ram,
            "memory_free_pct": round(100 * free_ram / total_ram, 1) if total_ram and free_ram is not None else None,
            "disk_total_mb": disk.total // (1024 * 1024), "disk_free_mb": disk.free // (1024 * 1024),
            "disk_free_pct": round(100 * disk.free / disk.total, 1) if disk.total else None,
        }
        sqlite_result = "skipped"
        if profile["integrity"]:
            try:
                rows = db.execute(f"PRAGMA {profile['integrity']}").fetchall()
                sqlite_result = "ok" if len(rows) == 1 and str(rows[0][0]).lower() == "ok" else "failed"
            except sqlite3.Error:
                sqlite_result = "failed"
        metrics = {
            "mode_label": profile["label"], "machine": machine,
            "storage": _disk_sizes(Path(db_path)), "local": _local_snapshot(db),
            "sqlite": {"integrity": sqlite_result},
            "network": _network(api, profile["pings"]),
        }
        assessment = _assessment(metrics)
        finished_at = _utc_now()
        duration_ms = int((time.perf_counter() - started) * 1000)
        with db:
            db.execute(
                """INSERT INTO diagnostic_runs
                   (run_uuid, mode, started_at, finished_at, duration_ms, metrics_json, assessment_json, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (run_uuid, mode, started_at, finished_at, duration_ms,
                 json.dumps(metrics, ensure_ascii=False), json.dumps(assessment, ensure_ascii=False), finished_at),
            )
            db.execute("""DELETE FROM diagnostic_runs WHERE run_uuid NOT IN
                         (SELECT run_uuid FROM diagnostic_runs ORDER BY created_at DESC LIMIT 100)""")
        report = {"run_uuid": run_uuid, "mode": mode, "started_at": started_at, "duration_ms": duration_ms,
                  "metrics": metrics, "assessment": assessment}
        try:
            api.post("/api/pos/diagnostics", report)
        except Exception as error:
            with db:
                db.execute("UPDATE diagnostic_runs SET upload_error = ? WHERE run_uuid = ?",
                           (type(error).__name__[:80], run_uuid))
            report["upload_status"] = "pending"
        else:
            uploaded_at = _utc_now()
            with db:
                db.execute("UPDATE diagnostic_runs SET upload_status = 'uploaded', upload_error = NULL, uploaded_at = ? WHERE run_uuid = ?",
                           (uploaded_at, run_uuid))
            report["upload_status"] = "uploaded"
        return report
    finally:
        db.close()


def sync_pending_reports(db: sqlite3.Connection, api: Any, limit: int = 5) -> int:
    """Upload a small batch of saved local reports after connectivity returns."""
    rows = db.execute(
        "SELECT * FROM diagnostic_runs WHERE upload_status = 'pending' ORDER BY created_at LIMIT ?",
        (max(1, min(int(limit), 20)),),
    ).fetchall()
    uploaded = 0
    for row in rows:
        try:
            payload = {
                "run_uuid": row["run_uuid"], "mode": row["mode"], "started_at": row["started_at"],
                "duration_ms": row["duration_ms"], "metrics": json.loads(row["metrics_json"]),
                "assessment": json.loads(row["assessment_json"]),
            }
            api.post("/api/pos/diagnostics", payload)
        except Exception as error:
            with db:
                db.execute("UPDATE diagnostic_runs SET upload_error = ? WHERE run_uuid = ?",
                           (type(error).__name__[:80], row["run_uuid"]))
            if isinstance(error, (ValueError, TypeError, json.JSONDecodeError)):
                continue
            break
        with db:
            db.execute("""UPDATE diagnostic_runs SET upload_status = 'uploaded', upload_error = NULL,
                         uploaded_at = ? WHERE run_uuid = ?""", (_utc_now(), row["run_uuid"]))
        uploaded += 1
    return uploaded
