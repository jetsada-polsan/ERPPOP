"""หน้าจอขาย PopCentral — แผงสินค้าและบิลแบบสองคอลัมน์ พร้อม numpad แก้บรรทัดที่เลือก

ชั้นนี้ทำหน้าที่วาดและรับปุ่มเท่านั้น การคิดเงินทั้งหมดอยู่ใน order.py กับ
services.py ซึ่งมีเทสต์ครอบอยู่ เพราะตัวเลขที่ผิดในชั้นหน้าจอจะไม่มีอะไรจับได้
"""
from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from string import Template

from .barcode import decode_scale_label, load_scale_profiles, scale_cart_line
from .build_info import APP_VERSION
from .api_client import LaravelPosClient
from . import device_status
from .mock_printer import active_paper_width, company_details, receipt_for
from .order import ALL_CATEGORIES, DISCOUNT, PRICE, QTY, Order, OrderLine, categories, product_grid
from .config import DeviceConfig, load_device_config, normalize_server_url, save_device_config
from .printers import installed_printer_names, open_cash_drawer, print_text_to_windows_queue
from .promptpay import promptpay_payload, qr_matrix
from .promotions import active_promotions
from .services import PosService, money
from .sync_service import SyncService
from .settings_service import PrinterProfile, SettingsService

PALETTE = {
    # ชื่อและค่าตรงกับ token --erp-* ในระบบหลังบ้าน เพื่อให้ POS กับ ERP พูดภาษาสี
    # เดียวกัน เปลี่ยนธีมทีเดียวแล้วขยับตามกันทั้งสองฝั่ง
    "primary": "#1585c0",       # ฟ้า JET — เส้น accent, ตัวที่เลือกอยู่
    "primary_dark": "#0f4c75",  # ฟ้าเข้ม — แถบบน, หัวบิล
    "primary_ink": "#147db5",   # ใช้ตอนมีตัวหนังสือขาวทับ 4.54:1
    "primary_soft": "#eef4f9",
    "success": "#158662",       # เงินทอน — ความหมาย ไม่ใช่สีแบรนด์
    "success_light": "#bbf7d0",
    "warning": "#d98b00",
    "warning_soft": "#fdf4e3",
    "warning_ink": "#9c6400",   # บนพื้นเหลืองอ่อน 4.54:1
    "danger": "#c9212d",        # ยกเลิกบิล, เงินรับไม่พอ — ความหมาย ไม่ใช่สีแบรนด์
    "bg": "#f3f7fb",
    "surface": "#ffffff",
    "border": "#dbe7ef",
    "field": "#7199bb",         # ขอบช่องกรอกต้องเห็นได้ 3:1 ตาม WCAG 1.4.11
    "text": "#1d3b52",
    "muted": "#627481",
    "preview": "#c6d4e0",       # พื้นรองใบเสร็จ ให้กระดาษขาวเด้งออกมา
    "paper_ink": "#1a1a1a",     # หมึกบนกระดาษ ไม่ใช่สีจอ
}

# ค่าเหล่านี้ใช้ชื่อเดียวกับ PosLayout::defaultRuntime() ของ Laravel
# เพื่อให้ layout ที่ผู้ดูแล Build จากเว็บส่งผลกับเครื่อง Python ได้โดยไม่ต้อง build
# installer ใหม่ทุกครั้ง
POS_LAYOUT_DEFAULT_RUNTIME = {
    "product_width": 45,
    "cart_width": 55,
    "product_rows": 3,
    "product_columns": 4,
    "density": "compact",
    "button_size": "small",
    "show_branch": True,
    "show_terminal": True,
    "show_seller": True,
    "show_shift": True,
}

POS_LAYOUT_DENSITY = {
    "compact": {"gap": 6, "padding": 7, "card": 104, "font": 12},
    "comfortable": {"gap": 8, "padding": 10, "card": 124, "font": 13},
    "roomy": {"gap": 12, "padding": 14, "card": 148, "font": 15},
}

POS_LAYOUT_BUTTON = {
    "small": {"height": 36, "font": 13, "padding": 7},
    "medium": {"height": 42, "font": 16, "padding": 9},
    "large": {"height": 54, "font": 19, "padding": 12},
}


def _layout_int(value, fallback: int, minimum: int, maximum: int) -> int:
    if value is None:
        value = fallback
    try:
        value = int(value)
    except (TypeError, ValueError):
        # Keep the same behavior as PHP's (int) cast + clamp for a malformed
        # published cache. Valid layouts are already rejected by the server.
        value = 0
    return max(minimum, min(maximum, value))


def _layout_bool(value, fallback: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        if value.strip().lower() in {"false", "0", "no", "off"}:
            return False
        if value.strip().lower() in {"true", "1", "yes", "on"}:
            return True
    if value is None:
        return fallback
    return bool(value)


def normalize_pos_layout(value) -> dict:
    """Normalize the published layout before a malformed cache can reach Qt."""
    layout = value if isinstance(value, dict) else {}
    raw = layout.get("runtime") if isinstance(layout.get("runtime"), dict) else {}
    defaults = POS_LAYOUT_DEFAULT_RUNTIME
    # Layout version 1 was the first runtime rollout and used the old
    # 55/45, comfortable/medium screen. Treat that untouched baseline as a
    # migration marker so an existing terminal receives the customer-facing
    # layout on its first launch after this installer update. Published
    # versions or deliberately customized layouts remain untouched.
    layout_version = layout.get("layout_version", layout.get("version", 1))
    legacy_runtime = {
        "product_width": 55, "cart_width": 45, "product_rows": 3,
        "product_columns": 4, "density": "comfortable", "button_size": "medium",
        "show_branch": True, "show_terminal": True, "show_seller": True, "show_shift": True,
    }
    if str(layout_version).isdigit() and int(layout_version) <= 1 and raw == legacy_runtime:
        raw = {}
    product = _layout_int(raw.get("product_width"), defaults["product_width"], 30, 70)
    cart = _layout_int(raw.get("cart_width"), 100 - product, 30, 70)
    total = product + cart
    if total != 100:
        # PHP round() rounds positive .5 upward; Python round() uses bankers'
        # rounding, so use the explicit form to keep both runtimes identical.
        product = _layout_int(int(product / total * 100 + 0.5), defaults["product_width"], 30, 70)
    cart = 100 - product
    runtime = {
        "product_width": product,
        "cart_width": cart,
        "product_rows": _layout_int(raw.get("product_rows"), defaults["product_rows"], 1, 8),
        "product_columns": _layout_int(raw.get("product_columns"), defaults["product_columns"], 2, 8),
        "density": raw.get("density") if raw.get("density") in POS_LAYOUT_DENSITY else defaults["density"],
        "button_size": raw.get("button_size") if raw.get("button_size") in POS_LAYOUT_BUTTON else defaults["button_size"],
        "show_branch": _layout_bool(raw.get("show_branch"), defaults["show_branch"]),
        "show_terminal": _layout_bool(raw.get("show_terminal"), defaults["show_terminal"]),
        "show_seller": _layout_bool(raw.get("show_seller"), defaults["show_seller"]),
        "show_shift": _layout_bool(raw.get("show_shift"), defaults["show_shift"]),
    }
    normalized = dict(layout)
    normalized["runtime"] = runtime
    return normalized


def run_pairing_wizard(data_dir, app) -> bool:
    """Pair a new terminal before showing the seller selection screen."""
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QMessageBox
    except ImportError as error:
        raise RuntimeError("ยังไม่ได้ติดตั้ง PySide6") from error

    if app is None:
        raise RuntimeError("POS ต้องเริ่ม QApplication จาก main.py ก่อนเปิดหน้าต่าง")
    dialog = QDialog()
    dialog.setWindowTitle("เชื่อมต่อ JET POS")
    dialog.setWindowFlag(Qt.WindowCloseButtonHint, True)
    dialog.setMinimumWidth(420)
    dialog.resize(460, 260)
    form = QFormLayout(dialog)
    title = QLabel("ตั้งค่าเครื่องครั้งแรก")
    title.setStyleSheet("font-size:20px;font-weight:800")
    hint = QLabel(
        "1. ที่ ERP: POS / หน้าร้าน → จัดการเครื่อง POS → กด เพิ่มเครื่อง ที่สาขานี้\n"
        "2. คัดลอก Token ที่ขึ้นบนสุดของหน้า แล้ววางด้านล่าง\n"
        "3. กด ตรวจสอบและเริ่มใช้งาน"
    )
    hint.setWordWrap(True)
    form.addRow(title)
    form.addRow(hint)
    server = QLineEdit("https://erp.popstarcenter.com")
    server.setPlaceholderText("เช่น https://erp.example.com")
    token = QLineEdit()
    token.setPlaceholderText("วาง Token ที่คัดลอกจาก ERP")
    token.setEchoMode(QLineEdit.Password)
    form.addRow("ที่อยู่ ERP", server)
    form.addRow("Token", token)
    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    buttons.button(QDialogButtonBox.Ok).setText("ตรวจสอบและเริ่มใช้งาน")
    buttons.button(QDialogButtonBox.Cancel).setText("ปิด")
    form.addRow(buttons)

    def pair() -> None:
        url = normalize_server_url(server.text())
        device_token = token.text().strip()
        if not url or not device_token:
            QMessageBox.warning(dialog, "ข้อมูลไม่ครบ", "กรอกที่อยู่ ERP และวาง Token ให้ครบ")
            return
        try:
            profile = LaravelPosClient(url, device_token, allow_insecure=url.startswith("http://")).get("/api/pos/ping")
            if not profile.get("success", False):
                raise RuntimeError(profile.get("message", "ERP ไม่ยืนยันเครื่องนี้"))
            save_device_config(data_dir, DeviceConfig(url, device_token, url.startswith("http://")))
            QMessageBox.information(
                dialog,
                "เชื่อมต่อสำเร็จ",
                f"สาขา: {profile.get('branch_name', '-')}\n"
                f"เครื่อง: {(profile.get('device') or {}).get('terminal_code', '-')}\n\n"
                "กำลังเปิด POS และ sync ข้อมูลครั้งแรก",
            )
            dialog.accept()
        except Exception as error:
            QMessageBox.warning(dialog, "เชื่อมต่อไม่สำเร็จ", f"{error}\n\nตรวจว่าเครื่องต่อเน็ต Token คัดลอกครบ และ ERP ยังไม่ได้ออก Token ใหม่ทับ")

    buttons.accepted.connect(pair)
    buttons.rejected.connect(dialog.reject)
    result = dialog.exec() == QDialog.Accepted
    app.processEvents()
    return result

# QSS ใช้ปีกกาเป็นไวยากรณ์ เลยแทนค่าด้วย $name แทน .format()
_STYLE_TEMPLATE = Template("""
/* โทน POS หน้าร้านแบบเครื่องแคชเชียร์ — PopCentral ใช้ token เดียวกับ ERP */
QMainWindow, QDialog, QWidget { background: $bg; color: $text; font-size: 14px; }

/* ป้ายที่วางบนแถบสีต้องโปร่ง ไม่งั้นกินสีพื้นแอปมาเป็นแผ่นขาวทับแถบ */
#brandBar { background: $primary_dark; border-bottom: 2px solid $primary; }
#brandName, #brandMark, #brandRight,
#totalLabel, #vatLine, #grandTotal { background: transparent; }
#brandName { color: $surface; font-size: 16px; font-weight: 800; padding: 10px 0; }
#brandMark { color: $surface; border: 2px solid $surface; border-radius: 6px; padding: 5px 9px; font-weight: 800; }
#brandRight { color: $surface; font-size: 13px; }
#runtimeChip { color: $surface; background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.28); border-radius: 6px; padding: 4px 7px; font-size: 11px; font-weight: 700; }
#runtimeChip[shiftOpen="true"] { color: $success_light; border-color: $success_light; background: rgba(20,122,85,.35); }
#scanHint { background: transparent; color: $muted; font-size: 11px; padding: 0 2px; }
QToolButton#dialogClose { color: $surface; background: transparent; border: 0; padding: 3px 10px; font-size: 24px; font-weight: 800; }
QToolButton#dialogClose:hover { background: rgba(255,255,255,.16); border-radius: 6px; }

#primarySplitter { background: $bg; }
QSplitter::handle { background: $border; }
QSplitter::handle:hover { background: $primary; }

#card { background: $surface; border: 1px solid $border; border-radius: 7px; }
#cardTitle { font-size: 19px; font-weight: 800; color: $primary_dark; }
#cardHint, #muted { color: $muted; font-size: 13px; }
#note { border-left: 4px solid $warning; background: $warning_soft; color: $warning_ink; font-size: 13px; padding: 12px; }

/* เมนูซ้ายของหน้าตั้งค่า — ตัวที่เลือกอยู่มีขีดฟ้าหน้าเหมือนในภาพร่าง */
#navItem { background: transparent; border: 0; border-left: 4px solid transparent; border-radius: 0;
           text-align: left; padding: 12px 14px; color: $text; font-size: 14.5px; }
#navItem:hover { background: $primary_soft; }
#navItem:checked { background: $primary_soft; color: $primary_dark; border-left: 4px solid $primary; font-weight: 700; }

QPushButton { background: $surface; border: 1px solid $border; border-radius: 7px; padding: $button_padding 14px; font-size: $button_font; }
QPushButton:hover { background: $primary_soft; border-color: $primary; }
QPushButton:checked { background: $primary_ink; color: $surface; border-color: $primary_ink; }
QPushButton#primary, QPushButton#payBtn { background: $primary_ink; color: $surface; border-color: $primary_ink; font-weight: 700; }
QPushButton#primary:hover, QPushButton#payBtn:hover { background: $primary_dark; border-color: $primary_dark; }
QPushButton#payBtn { font-size: $pay_font; padding: $pay_padding; }
QPushButton#voidBtn { color: $danger; }
QToolButton#tile {
    text-align: left;
    padding: $tile_padding;
    background: $surface;
    border: 1px solid $border;
    border-radius: 8px;
    font-size: $tile_font;
    font-weight: 650;
}
QToolButton#tile:hover { background: $primary_soft; border-color: $primary; }
QToolButton#tile:pressed { background: $field; }
QScrollArea#productScroll { background: transparent; border: 0; }
#productPanel { background: $bg; }
#productHead { background: $primary_soft; border: 1px solid $border; border-radius: 7px; padding: 7px 10px; }
#productTitle { color: $primary_dark; font-size: 18px; font-weight: 800; }
#productHint { color: $muted; font-size: 12px; }

QLineEdit, QComboBox { background: $surface; border: 1px solid $field; border-radius: 7px; padding: 9px 11px; font-size: 14.5px; }
QLineEdit:focus, QComboBox:focus { border-color: $primary; }

/* จอ POS 14-15 นิ้วมักเป็น 1366x768 — ลดเฉพาะ chrome ของหน้าจอ
   เพื่อเก็บพื้นที่ไว้ให้รายการสินค้าและบิล ไม่เปลี่ยนขนาดตัวเลขทางธุรกิจ */
QMainWindow[compact="true"] #brandName { font-size: 15px; padding: 8px 0; }
QMainWindow[compact="true"] #brandRight { font-size: 11px; }
QMainWindow[compact="true"] QPushButton { padding: $compact_button_padding 8px; font-size: $compact_button_font; }
QMainWindow[compact="true"] QPushButton#payBtn { font-size: $pay_font; padding: $pay_padding 8px; }
QMainWindow[compact="true"] QLineEdit, QComboBox { padding: 6px 8px; font-size: 13px; }
QMainWindow[compact="true"] QToolButton#tile { padding: $tile_padding; font-size: $tile_font; }
QMainWindow[compact="true"] #grandTotal { font-size: 25px; }
QMainWindow[compact="true"] #orderHead { padding: 5px 8px; }
QMainWindow[compact="true"] #orderHead QLabel { font-size: 12px; }
QMainWindow[compact="true"] QPushButton#headerAction { padding: 2px 5px; font-size: 11px; }
QMainWindow[compact="true"] #totalBox { padding: 6px 10px; }
QMainWindow[compact="true"] #grandTotal { font-size: 22px; }
QMainWindow[compact="true"] #saleKeypad QPushButton { min-height: $keypad_height; padding: 2px 4px; font-size: 12px; }

#orderPanel { background: $surface; border-right: 1px solid $border; }
#orderHead { background: $primary_dark; color: $surface; padding: 6px 10px; font-weight: 700; }
#orderHead QLabel { background: transparent; color: $surface; font-size: 13px; font-weight: 700; }
QPushButton#headerAction { background: transparent; color: $surface; border-color: rgba(255,255,255,0.45); padding: 3px 7px; font-size: 12px; }
QPushButton#headerAction:hover { background: rgba(255,255,255,0.12); border-color: $surface; }
QPushButton#menuAction { background: rgba(255,255,255,0.16); color: $surface; border: 1px solid rgba(255,255,255,0.7); border-radius: 7px; padding: 6px 14px; font-size: 15px; font-weight: 800; }
QPushButton#menuAction:hover, QPushButton#menuAction:pressed { background: rgba(255,255,255,0.28); }
QMenu#bigMenu { font-size: 16px; padding: 6px; }
QMenu#bigMenu::item { padding: 12px 28px; min-width: 200px; }
#totalBox { background: $primary_dark; color: $surface; padding: 8px 12px; }
#totalBox QLabel { background: transparent; }
 #grandTotal { font-size: 26px; font-weight: 900; color: $surface; }
#totalLabel, #vatLine { color: $preview; font-size: 11px; }

QTableWidget::item:selected { background: $primary_soft; color: $text; }
QTableWidget::item { padding: 4px; }

QTableWidget { background: $surface; border: 0; }
QHeaderView::section { background: $primary_soft; border: 0; border-bottom: 1px solid $border; padding: 5px; font-weight: 700; }
 #saleKeypad QPushButton { min-height: $keypad_height; padding: 3px 6px; font-size: $compact_button_font; }

/* กระดาษใบเสร็จวางบนพื้นเทาเหมือนวางบนโต๊ะ */
#receiptBg { background: $preview; border-radius: 6px; }
#receiptPaper { background: $surface; padding: 20px; font-size: 12px; color: $paper_ink; }
#statusBar { color: $muted; font-size: 11px; padding: 3px 10px; }

#shiftAmount { font-size: 24px; font-weight: 800; padding: 8px 12px; }
#shiftSummary { background: $primary_soft; border: 1px solid $border; border-radius: 7px; padding: 12px 14px; font-size: 17px; font-weight: 700; }
#shiftKeypad QPushButton { min-height: 40px; font-size: 18px; font-weight: 700; }
""")

def _layout_px(css: dict, name: str, fallback: int) -> int:
    value = css.get(name) if isinstance(css, dict) else None
    match = re.fullmatch(r"\s*([0-9]+(?:\.[0-9]+)?)px\s*", str(value or ""))
    if not match:
        return fallback
    return max(0, int(float(match.group(1))))


def _layout_metrics(runtime: dict | None = None, css: dict | None = None) -> dict:
    normalized = normalize_pos_layout({"runtime": runtime or {}})["runtime"]
    density = POS_LAYOUT_DENSITY[normalized["density"]]
    button = POS_LAYOUT_BUTTON[normalized["button_size"]]
    css = css if isinstance(css, dict) else {}
    return {
        "gap": _layout_px(css, "--pos-grid-gap", density["gap"]),
        "padding": _layout_px(css, "--pos-grid-padding", density["padding"]),
        "card": _layout_px(css, "--pos-card-min-height", density["card"]),
        "font": _layout_px(css, "--pos-card-font-size", density["font"]),
        "button_height": _layout_px(css, "--pos-button-min-height", button["height"]),
        "button_font": _layout_px(css, "--pos-button-font-size", button["font"]),
        "button_padding": _layout_px(css, "--pos-button-padding", button["padding"]),
    }


def _style_for_layout(runtime: dict | None = None, css: dict | None = None) -> str:
    metrics = _layout_metrics(runtime, css)
    values = {
        **PALETTE,
        "button_height": f'{metrics["button_height"]}px',
        "button_padding": f'{metrics["button_padding"]}px',
        "button_font": f'{metrics["button_font"]}px',
        "compact_button_padding": f'{max(4, metrics["button_padding"] - 2)}px',
        "compact_button_font": f'{max(12, metrics["button_font"] - 2)}px',
        "keypad_height": f'{max(26, metrics["button_height"] - 8)}px',
        "pay_padding": f'{metrics["button_padding"] + 4}px',
        "pay_font": f'{max(15, metrics["button_font"] + 2)}px',
        "tile_padding": f'{metrics["padding"]}px',
        "tile_font": f'{metrics["font"]}px',
    }
    return _STYLE_TEMPLATE.substitute(values)


STYLE = _style_for_layout(POS_LAYOUT_DEFAULT_RUNTIME)

SECTION_HINTS = {
    "สถานะเครื่อง": "เครื่องนี้ผูกกับสาขาไหน เชื่อม ERP อยู่ไหม และมีอะไรค้างส่ง",
    "ผูกเครื่องกับ ERP": "ใส่ที่อยู่ ERP และ Token จาก ERP > POS / หน้าร้าน > จัดการเครื่อง POS > เพิ่มเครื่อง",
    "เครื่องพิมพ์และใบเสร็จ": "ตั้งค่าเครื่องพิมพ์และดูตัวอย่างใบเสร็จก่อนบันทึก",
    "เครื่องชั่ง / Barcode": "รูปแบบป้ายมาจาก ERP เครื่องนี้ไม่เดารูปแบบเอง",
    "สำรองฐานข้อมูล": "สำรองฐานข้อมูลในเครื่องเป็นไฟล์เดียว ไม่แตะยอดขายหรือคิวที่ค้าง",
    "งานพิมพ์ล่าสุด": "งานพิมพ์ล่าสุดและจำนวนครั้งที่พยายามส่ง",
}

STATUS_COLORS = {"ok": ("#e7f6ec", "#166534"), "warn": ("#fff7e0", "#92400e"), "bad": ("#fde8e8", "#991b1b")}
DATASET_ICONS = {"ok": "●", "failed": "●", "running": "◌", "never": "○"}
DATASET_COLORS = {"ok": "#16a34a", "failed": "#dc2626", "running": "#d97706", "never": "#9ca3af"}

NUMPAD_KEYS = [
    ["7", "8", "9"],
    ["4", "5", "6"],
    ["1", "2", "3"],
    [".", "0", "backspace"],
]

PRODUCT_TILE_COLUMNS = 4


def parse_weight(text: str) -> float:
    """รับน้ำหนักเป็นกิโลกรัม แปลงเลขไทยที่พิมพ์มาเป็นเลขอารบิก"""
    cleaned = text.strip().translate(str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789"))
    try:
        weight = round(float(cleaned), 3)
    except ValueError:
        raise ValueError("กรอกน้ำหนักเป็นตัวเลข เช่น 1.250") from None
    if not 0.001 <= weight <= 999999.999:
        raise ValueError("น้ำหนักต้องมากกว่า 0")
    return weight


def run_ui(service: PosService, online=None, data_dir=None, db_path=None, app=None):
    # Windows ภาษาไทยทำให้ช่องตัวเลขแสดงเลขไทย POS ใช้เลขอารบิกเสมอ
    from PySide6.QtCore import QLocale
    QLocale.setDefault(QLocale.c())
    # เครื่องที่ผูก ERP แล้วใช้ branch/terminal จริงจาก ping; เครื่อง demo ใช้ค่าเดิม
    branch_id = int(online.branch_id) if (online is not None and online.branch_id) else 1
    terminal_id = (online.terminal_id if (online is not None and online.terminal_id) else "PY-TEST-01")
    layout_config = _cached_layout(service.db)
    layout_config = normalize_pos_layout(layout_config)
    layout_runtime = layout_config["runtime"]
    layout_metrics = _layout_metrics(layout_runtime, layout_config.get("css"))
    try:
        from PySide6.QtCore import QRegularExpression, QTimer, QSize, Qt, QThread, Signal
        from PySide6.QtGui import QColor, QFont, QFontDatabase, QImage, QKeySequence, QPainter, QPixmap, QRegularExpressionValidator, QShortcut
        from PySide6.QtWidgets import (
            QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QGridLayout, QInputDialog,
            QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QMenu,
            QFrame, QScrollArea, QSplitter, QTableWidget, QTableWidgetItem, QToolButton, QVBoxLayout, QWidget,
            QProgressDialog,
        )
    except ImportError as error:
        raise RuntimeError("ยังไม่ได้ติดตั้ง PySide6: python3 -m pip install -r requirements.txt") from error

    # Prefer a modern Thai-capable Windows font, but never assume it is installed.
    # Qt will otherwise fall back inconsistently between the POS screen and dialogs.
    available_fonts = set(QFontDatabase.families())
    ui_font_family = next(
        (family for family in ("Noto Sans Thai", "Leelawadee UI", "Sarabun", "Tahoma", "Arial")
         if family in available_fonts),
        "Tahoma",
    )
    app.setFont(QFont(ui_font_family, 14))
    runtime_style = _style_for_layout(layout_runtime, layout_config.get("css"))
    diagnostic_db_path = db_path or ((data_dir / "pos-python-demo.db") if data_dir else None)

    class DiagnosticTask(QThread):
        completed = Signal(object)
        failed = Signal(str)

        def __init__(self, mode: str, parent=None):
            super().__init__(parent)
            self.mode = mode

        def run(self) -> None:
            try:
                if data_dir is None or diagnostic_db_path is None:
                    raise RuntimeError("ไม่พบตำแหน่งฐานข้อมูล POS ของเครื่องนี้")
                config = load_device_config(data_dir)
                if config is None:
                    raise RuntimeError("เครื่องนี้ยังไม่ได้ผูกกับ ERP จึงส่งผลตรวจขึ้นหลังบ้านไม่ได้")
                from .diagnostics import run_diagnostic
                api = LaravelPosClient(config.server_url, config.device_token,
                                       timeout_seconds=4, allow_insecure=config.allow_insecure)
                self.completed.emit(run_diagnostic(diagnostic_db_path, api, self.mode))
            except Exception as error:
                self.failed.emit(str(error))

    def _qr_pixmap(payload: str, size: int) -> QPixmap:
        matrix = qr_matrix(payload, border=3)
        modules = len(matrix)
        scale = max(1, size // modules)
        actual = modules * scale
        image = QImage(actual, actual, QImage.Format_RGB32)
        image.fill(QColor("white"))
        painter = QPainter(image)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("black"))
        for row, values in enumerate(matrix):
            for column, filled in enumerate(values):
                if filled:
                    painter.drawRect(column * scale, row * scale, scale, scale)
        painter.end()
        return QPixmap.fromImage(image)

    class CashierPinDialog(QDialog):
        """รับ PIN คนขาย 4 หลักและยืนยันอัตโนมัติเมื่อกรอกครบ"""

        def __init__(self, parent=None):
            super().__init__(parent)
            self.setWindowTitle(f"JET POS v{APP_VERSION} — เข้าสู่ระบบคนขาย")
            self.setWindowFlag(Qt.WindowCloseButtonHint, True)
            self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
            self.setWindowModality(Qt.WindowModal)
            self.setMinimumWidth(380)
            layout = QVBoxLayout(self)
            prompt = QLabel("ใส่ PIN คนขาย 4 หลัก")
            prompt.setObjectName("sectionTitle")
            self.pin_input = QLineEdit()
            self.pin_input.setObjectName("cashierPin")
            self.pin_input.setEchoMode(QLineEdit.Password)
            self.pin_input.setInputMethodHints(Qt.ImhDigitsOnly)
            # A validator rejects overlong paste/input as a whole; QLineEdit.maxLength
            # would silently truncate a pasted 5–6 digit PIN to its first four digits.
            self.pin_input.setValidator(QRegularExpressionValidator(QRegularExpression("[0-9]{0,4}"), self))
            self.pin_input.setPlaceholderText("••••")
            self.pin_input.setAlignment(Qt.AlignCenter)
            self.pin_input.setMinimumHeight(52)
            self.pin_input.textChanged.connect(self.accept_when_complete)
            actions = QDialogButtonBox(QDialogButtonBox.Cancel)
            actions.rejected.connect(self.reject)
            layout.addWidget(prompt)
            layout.addWidget(self.pin_input)
            layout.addWidget(actions)
            QTimer.singleShot(0, self.pin_input.setFocus)

        def accept_when_complete(self, value: str) -> None:
            if len(value) == 4 and value.isascii() and value.isdigit():
                # Defer until the input event finishes so the fourth key is retained.
                QTimer.singleShot(0, self.accept)

    class OpeningShiftDialog(QDialog):
        """หน้าต่างเปิดกะที่ไม่ถูก On-Screen Keyboard บัง และกดยอดเงินทอนได้ง่าย"""

        def __init__(self, parent, *, carried_float: Decimal | None = None, require_note: bool = False):
            super().__init__(parent)
            self.opening_cash = Decimal("0.00")
            self.opening_note: str | None = None
            self.carried_float = money(carried_float) if carried_float is not None else None
            self.require_note = require_note
            self.setWindowTitle("เปิดกะขาย")
            self.setWindowFlag(Qt.WindowCloseButtonHint, True)
            self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
            self.setWindowModality(Qt.WindowModal)
            self.setMinimumWidth(400)
            self.resize(440, 560)

            layout = QVBoxLayout(self)
            title = QLabel("ใส่เงินทอนก่อนเปิดกะ")
            title.setStyleSheet("font-size:24px;font-weight:800")
            hint_text = "ใส่เงินสดที่เตรียมไว้ในลิ้นชักก่อนเริ่มขาย"
            if self.carried_float is not None:
                hint_text += f"\nยอดยกมาจากกะก่อน {self.carried_float:,.2f} บาท"
            if self.require_note:
                hint_text += "\nเปิดแบบออฟไลน์ กรุณาระบุเหตุผลเพื่อให้ซิงก์กะได้ครบ"
            hint = QLabel(hint_text)
            hint.setObjectName("cardHint")
            hint.setWordWrap(True)
            layout.addWidget(title)
            layout.addWidget(hint)

            self.amount = QLineEdit()
            self.amount.setObjectName("shiftAmount")
            self.amount.setAlignment(Qt.AlignRight)
            self.amount.setPlaceholderText("0.00")
            self.amount.setInputMethodHints(Qt.ImhFormattedNumbersOnly)
            self.amount.textChanged.connect(self.refresh_summary)
            self.amount.returnPressed.connect(self.accept_value)
            layout.addWidget(self.amount)

            self.reason = QLineEdit()
            self.reason.setObjectName("shiftOpeningNote")
            self.reason.setMaxLength(500)
            self.reason.setPlaceholderText("เหตุผลเมื่อเปิดออฟไลน์หรือยอดไม่ตรง")
            layout.addWidget(self.reason)

            self.summary = QLabel("เงินทอนตั้งต้น 0.00 บาท")
            self.summary.setObjectName("shiftSummary")
            self.summary.setAlignment(Qt.AlignCenter)
            layout.addWidget(self.summary)

            keypad = QWidget()
            keypad.setObjectName("shiftKeypad")
            grid = QGridLayout(keypad)
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setSpacing(7)
            keys = [["7", "8", "9"], ["4", "5", "6"], ["1", "2", "3"], ["ล้าง", "0", "⌫"]]
            for row, values in enumerate(keys):
                for column, key in enumerate(values):
                    button = QPushButton(key)
                    button.clicked.connect(lambda _, value=key: self.press(value))
                    grid.addWidget(button, row, column)
            decimal = QPushButton("จุดทศนิยม")
            decimal.clicked.connect(lambda: self.press("."))
            grid.addWidget(decimal, 4, 0, 1, 3)
            layout.addWidget(keypad)

            buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            buttons.button(QDialogButtonBox.Ok).setText("เปิดกะขาย")
            buttons.button(QDialogButtonBox.Cancel).setText("ยกเลิก")
            buttons.button(QDialogButtonBox.Ok).setObjectName("primary")
            buttons.accepted.connect(self.accept_value)
            buttons.rejected.connect(self.reject)
            layout.addWidget(buttons)

            # Put focus on the amount immediately so a touch keyboard or keypad
            # can be used without an extra click before opening the shift.
            self.amount.setFocus()

        def showEvent(self, event) -> None:
            super().showEvent(event)
            self.amount.setFocus()
            self.amount.selectAll()

        def press(self, key: str) -> None:
            current = self.amount.text()
            if key == "ล้าง":
                self.amount.clear()
            elif key == "⌫":
                self.amount.backspace()
            elif key == ".":
                if "." not in current:
                    self.amount.insert("." if current else "0.")
            elif current in ("0", "0.00"):
                self.amount.setText(key)
            else:
                self.amount.insert(key)
            self.amount.setFocus()

        def value(self) -> Decimal:
            return money(self.amount.text().strip() or "0")

        def refresh_summary(self) -> None:
            try:
                value = self.value()
                self.summary.setText(f"เงินทอนตั้งต้น {value:,.2f} บาท")
            except (InvalidOperation, ValueError):
                self.summary.setText("กรอกจำนวนเงินเป็นตัวเลข เช่น 500 หรือ 500.00")

        def accept_value(self) -> None:
            try:
                value = self.value()
            except (InvalidOperation, ValueError):
                QMessageBox.warning(self, "จำนวนเงินไม่ถูกต้อง", "กรอกจำนวนเงินเป็นตัวเลขเท่านั้น")
                self.amount.setFocus()
                return
            if value < 0:
                QMessageBox.warning(self, "จำนวนเงินไม่ถูกต้อง", "เงินทอนตั้งต้นต้องไม่ติดลบ")
                return
            note = self.reason.text().strip()
            variance = self.carried_float is not None and value != self.carried_float
            if (self.require_note or variance) and not note:
                QMessageBox.warning(
                    self,
                    "กรุณาระบุเหตุผล",
                    "เมื่อเปิดกะออฟไลน์หรือยอดเงินทอนไม่ตรงกับยอดยกมา ต้องระบุเหตุผลก่อนเปิดกะ",
                )
                self.reason.setFocus()
                return
            self.opening_cash = value
            self.opening_note = note or None
            self.accept()

    class ExistingShiftDialog(QDialog):
        """Make an open shift explicit instead of silently skipping opening cash."""

        def __init__(self, parent, shift):
            super().__init__(parent)
            self.close_existing = False
            self.setWindowTitle("พบกะที่ยังเปิดอยู่")
            self.setWindowFlag(Qt.WindowCloseButtonHint, True)
            self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
            self.setWindowModality(Qt.WindowModal)
            self.setMinimumWidth(420)

            layout = QVBoxLayout(self)
            title = QLabel("เครื่องนี้มีกะเดิมที่ยังไม่ได้ปิด")
            title.setStyleSheet("font-size:19px;font-weight:800")
            detail = QLabel(
                f"เปิดเมื่อ {str(shift['opened_at'])[:16].replace('T', ' ')}\n"
                f"เงินทอนต้นกะ {money(shift['opening_cash']):,.2f} บาท"
            )
            detail.setObjectName("shiftSummary")
            detail.setAlignment(Qt.AlignCenter)
            note = QLabel("ทำกะเดิมต่อได้ทันที หรือปิดกะเดิมก่อนเพื่อใส่เงินทอนตั้งต้นยอดใหม่")
            note.setObjectName("cardHint")
            note.setWordWrap(True)
            layout.addWidget(title)
            layout.addWidget(detail)
            layout.addWidget(note)

            actions = QHBoxLayout()
            cancel = QPushButton("ยกเลิก")
            close_old = QPushButton("ปิดกะเดิม")
            resume = QPushButton("ทำกะเดิมต่อ")
            resume.setObjectName("primary")
            cancel.clicked.connect(self.reject)
            close_old.clicked.connect(self.request_close)
            resume.clicked.connect(self.accept)
            actions.addWidget(cancel)
            actions.addWidget(close_old)
            actions.addWidget(resume)
            layout.addLayout(actions)

        def request_close(self) -> None:
            self.close_existing = True
            self.accept()

    class PaymentDialog(QDialog):
        """หน้าชำระเงิน — เงินทอนคำนวณสด ๆ ระหว่างพิมพ์ ไม่ต้องคิดในหัว"""

        def __init__(self, parent, order: Order):
            super().__init__(parent)
            self.order = order
            self.payment_method = "cash"
            self.qr_payload: str | None = None
            self.qr_config = _cached_json_setting(service.db, "qr_payment") or {}
            self.setWindowTitle("รับชำระเงิน")
            self.setWindowFlag(Qt.WindowCloseButtonHint, True)
            self.setMinimumWidth(440)
            self.resize(480, 560)
            layout = QVBoxLayout(self)

            self.due = QLabel(f"ยอดชำระ {order.grand_total():,.2f} บาท")
            self.due.setStyleSheet("font-size:22px;font-weight:800;color:%s;" % PALETTE["text"])
            layout.addWidget(self.due)

            methods = QHBoxLayout()
            self.cash_method = QPushButton("เงินสด")
            self.cash_method.setCheckable(True)
            self.cash_method.setChecked(True)
            self.cash_method.clicked.connect(lambda: self.set_payment_method("cash"))
            self.transfer_method = QPushButton("โอน / QR")
            self.transfer_method.setCheckable(True)
            self.transfer_method.clicked.connect(lambda: self.set_payment_method("transfer"))
            method_group = QButtonGroup(self)
            method_group.setExclusive(True)
            method_group.addButton(self.cash_method)
            method_group.addButton(self.transfer_method)
            methods.addWidget(self.cash_method)
            methods.addWidget(self.transfer_method)
            layout.addLayout(methods)

            self.cash_label = QLabel("เงินที่รับมา")
            self.amount = QLineEdit(str(order.grand_total()))
            self.amount.textChanged.connect(self.refresh_change)
            layout.addWidget(self.cash_label)
            layout.addWidget(self.amount)

            self.transfer_account_label = QLabel("เลขท้ายบัญชีผู้โอน (4 หลัก)")
            self.transfer_account_last4 = QLineEdit()
            self.transfer_account_last4.setMaxLength(4)
            self.transfer_account_last4.setPlaceholderText("เช่น 4821")
            self.transfer_account_last4.setInputMethodHints(Qt.ImhDigitsOnly)
            self.transfer_account_label.hide()
            self.transfer_account_last4.hide()
            layout.addWidget(self.transfer_account_label)
            layout.addWidget(self.transfer_account_last4)

            self.quick_host = QWidget()
            quick = QHBoxLayout(self.quick_host)
            quick.setContentsMargins(0, 0, 0, 0)
            for note in (100, 500, 1000):
                button = QPushButton(f"{note:,}")
                button.clicked.connect(lambda _, value=note: self.amount.setText(str(value)))
                quick.addWidget(button)
            exact = QPushButton("พอดี")
            exact.clicked.connect(lambda: self.amount.setText(str(order.grand_total())))
            quick.addWidget(exact)
            layout.addWidget(self.quick_host)

            self.change = QLabel()
            self.change.setStyleSheet("font-size:18px;font-weight:700;color:%s;" % PALETTE["success"])
            layout.addWidget(self.change)

            self.qr_box = QWidget()
            qr_layout = QVBoxLayout(self.qr_box)
            self.qr_account = QLabel()
            self.qr_account.setAlignment(Qt.AlignCenter)
            self.qr_account.setWordWrap(True)
            self.qr_image = QLabel()
            self.qr_image.setAlignment(Qt.AlignCenter)
            self.transfer_confirmed = QCheckBox("ตรวจสอบแล้วว่าเงินเข้าบัญชีครบตามยอด")
            self.transfer_confirmed.setStyleSheet("font-size:16px;font-weight:700")
            self.transfer_confirmed.toggled.connect(self._confirm_transfer_checkbox)
            qr_layout.addWidget(self.qr_account)
            qr_layout.addWidget(self.qr_image)
            qr_layout.addWidget(self.transfer_confirmed)
            self.qr_box.hide()
            layout.addWidget(self.qr_box)

            buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            buttons.accepted.connect(self.confirm)
            buttons.rejected.connect(self.reject)
            layout.addWidget(buttons)
            self.refresh_change()

        def _confirm_transfer_checkbox(self, checked: bool) -> None:
            """Checkbox เป็นหลักฐานการตรวจเงิน ส่วนปุ่ม OK เป็น action ออกบิล"""
            if checked and self.payment_method == "transfer":
                self.transfer_account_last4.setFocus()

        def set_payment_method(self, method: str) -> None:
            if method == "transfer" and not self.qr_config.get("merchant_ref"):
                QMessageBox.warning(self, "ยังไม่ได้ตั้ง QR", "ให้ IT ตั้งบัญชี PromptPay ใน ERP แล้ว Sync เครื่อง POS ก่อน")
                self.cash_method.setChecked(True)
                return
            self.payment_method = method
            transfer = method == "transfer"
            self.cash_label.setVisible(not transfer)
            self.amount.setVisible(not transfer)
            self.quick_host.setVisible(not transfer)
            self.transfer_account_label.setVisible(transfer)
            self.transfer_account_last4.setVisible(transfer)
            self.qr_box.setVisible(transfer)
            if transfer:
                try:
                    self.qr_payload = promptpay_payload(
                        str(self.qr_config["merchant_ref"]), self.order.grand_total()
                    )
                    self.qr_image.setPixmap(_qr_pixmap(self.qr_payload, 250))
                except (ValueError, RuntimeError) as error:
                    QMessageBox.warning(self, "สร้าง QR ไม่สำเร็จ", str(error))
                    self.payment_method = "cash"
                    self.cash_method.setChecked(True)
                    self.set_payment_method("cash")
                    return
                account = " · ".join(filter(None, [
                    self.qr_config.get("bank_name"), self.qr_config.get("account_name"),
                ]))
                self.qr_account.setText(
                    f"สแกนชำระ {self.order.grand_total():,.2f} บาท\n{account or self.qr_config.get('name', 'PromptPay')}"
                )
                self.change.setText("รอตรวจสอบเงินเข้า")
                self.change.setStyleSheet("font-size:18px;font-weight:700;color:%s;" % PALETTE["warning_ink"])
            else:
                self.qr_payload = None
                self.transfer_confirmed.setChecked(False)
                self.refresh_change()

        def tendered(self) -> Decimal:
            if self.payment_method == "transfer":
                return self.order.grand_total()
            try:
                return money(self.amount.text() or "0")
            except (InvalidOperation, ValueError):
                return Decimal("0")

        def refresh_change(self):
            paid = self.tendered()
            if paid < self.order.grand_total():
                self.change.setText(f"ยังขาดอีก {self.order.grand_total() - paid:,.2f} บาท")
                self.change.setStyleSheet("font-size:18px;font-weight:700;color:%s;" % PALETTE["danger"])
            else:
                self.change.setText(f"เงินทอน {self.order.change_for(paid):,.2f} บาท")
                self.change.setStyleSheet("font-size:18px;font-weight:700;color:%s;" % PALETTE["success"])

        def confirm(self):
            if self.payment_method == "transfer":
                if not self.transfer_confirmed.isChecked():
                    QMessageBox.warning(self, "ยังไม่ยืนยันเงินเข้า", "ตรวจรายการเงินเข้าก่อน แล้วทำเครื่องหมายยืนยัน")
                    return
                if not re.fullmatch(r"\d{4}", self.transfer_account_last4.text().strip()):
                    QMessageBox.warning(self, "ข้อมูลโอนไม่ครบ", "กรอกเลขท้ายบัญชีผู้โอนให้ครบ 4 หลัก")
                    self.transfer_account_last4.setFocus()
                    return
            if self.tendered() < self.order.grand_total():
                QMessageBox.warning(self, "ยอดชำระไม่พอ", "รับเงินมาน้อยกว่ายอดที่ต้องชำระ")
                return
            self.accept()

    class SettingsDialog(QDialog):
        """ตั้งค่าเฉพาะเครื่องนี้ — ไม่ถูกทับตอน sync แคตตาล็อกจาก ERP"""

        def __init__(self, parent, sample_sale_id: int | None):
            super().__init__(parent)
            self.sample_sale_id = sample_sale_id
            self.setWindowTitle("ตั้งค่า POS")
            self.setWindowFlag(Qt.WindowCloseButtonHint, True)
            self.setMinimumSize(860, 560)
            self.resize(960, 620)

            outer = QVBoxLayout(self)
            outer.setContentsMargins(0, 0, 0, 0)
            outer.setSpacing(0)
            outer.addWidget(self.brand_bar())

            shell = QHBoxLayout()
            shell.setContentsMargins(0, 0, 0, 0)
            shell.setSpacing(0)
            outer.addLayout(shell, 1)

            self.pages = QVBoxLayout()
            self.pages.setContentsMargins(0, 12, 0, 12)
            self.pages.setSpacing(2)
            menu = QWidget()
            menu.setObjectName("card")
            menu.setLayout(self.pages)
            menu.setFixedWidth(255)
            shell.addWidget(menu)

            self.body = QVBoxLayout()
            self.body.setContentsMargins(20, 18, 20, 18)
            body_host = QWidget()
            body_host.setLayout(self.body)
            shell.addWidget(body_host, 1)
            footer = QHBoxLayout()
            footer.addStretch(1)
            close_button = QPushButton("× ปิดหน้าต่าง")
            close_button.setToolTip("ปิดหน้าต่างตั้งค่า")
            close_button.clicked.connect(self.reject)
            footer.addWidget(close_button)
            outer.addLayout(footer)

            self.sections = {
                "สถานะเครื่อง": self.status_section,
                "ผูกเครื่องกับ ERP": self.pairing_section,
                "เครื่องพิมพ์และใบเสร็จ": self.printer_section,
                "เครื่องชั่ง / Barcode": self.scale_section,
                "สำรองฐานข้อมูล": self.backup_section,
                "งานพิมพ์ล่าสุด": self.queue_section,
            }
            heading = QLabel("ตั้งค่า POS")
            heading.setObjectName("cardHint")
            heading.setContentsMargins(16, 4, 12, 8)
            self.pages.addWidget(heading)

            group = QButtonGroup(self)
            for index, name in enumerate(self.sections):
                button = QPushButton(name)
                button.setObjectName("navItem")
                button.setCheckable(True)
                button.setChecked(index == 0)
                button.clicked.connect(lambda _, value=name: self.show_section(value))
                group.addButton(button)
                self.pages.addWidget(button)
            self.pages.addStretch(1)
            note = QLabel("การตั้งค่าอุปกรณ์เป็น local เฉพาะเครื่องนี้\nไม่ถูกทับด้วย sync ERP")
            note.setObjectName("muted")
            note.setContentsMargins(16, 0, 12, 8)
            note.setWordWrap(True)
            self.pages.addWidget(note)

            paired = data_dir is not None and load_device_config(data_dir) is not None
            self.show_section("สถานะเครื่อง" if paired else "ผูกเครื่องกับ ERP")

        def brand_bar(self) -> QWidget:
            bar = QWidget()
            bar.setObjectName("brandBar")
            layout = QHBoxLayout(bar)
            layout.setContentsMargins(18, 0, 18, 0)
            mark = QLabel("★")
            mark.setObjectName("brandMark")
            name = QLabel("JET POS")
            name.setObjectName("brandName")
            current = self.current_status()
            right = QLabel(f"{current.branch} · {current.terminal} · ตั้งค่าเครื่องนี้")
            right.setObjectName("brandRight")
            close_button = QToolButton()
            close_button.setObjectName("dialogClose")
            close_button.setText("×")
            close_button.setToolTip("ปิดหน้าต่างตั้งค่า")
            close_button.setAutoRaise(True)
            close_button.clicked.connect(self.reject)
            layout.addWidget(mark)
            layout.addWidget(name)
            layout.addStretch(1)
            layout.addWidget(right)
            layout.addWidget(close_button)
            return bar

        def show_section(self, name: str) -> None:
            while self.body.count():
                item = self.body.takeAt(0)
                widget = item.widget()
                if widget:
                    # ซ่อนและถอดออกทันที ไม่งั้นหัวข้อเก่าค้างซ้อนอยู่จนกว่า deleteLater จะทำงาน
                    widget.hide()
                    widget.setParent(None)
                    widget.deleteLater()

            title = QLabel(name)
            title.setObjectName("cardTitle")
            self.body.addWidget(title)

            hint = QLabel(SECTION_HINTS.get(name, ""))
            hint.setObjectName("cardHint")
            self.body.addWidget(hint)

            card = QWidget()
            card.setObjectName("card")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(20, 20, 20, 20)
            card_layout.addWidget(self.sections[name]())
            # จอเล็กเลื่อนดูได้ ไม่ให้ปุ่มทับเนื้อหา
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            scroll.setWidget(card)
            self.body.addWidget(scroll, 1)

        def current_status(self) -> "device_status.DeviceStatus":
            config = load_device_config(data_dir) if data_dir is not None else None
            if online is not None:
                connected = bool(getattr(online.worker, "online", online.online))
                error = getattr(online.worker, "last_error", "") or online.error or ""
            else:
                connected, error = False, ""
            return device_status.collect(service.db, server_url=config.server_url if config else "",
                                         online=connected, error=error, paired=config is not None)

        def status_section(self) -> QWidget:
            box = QWidget()
            outer = QVBoxLayout(box)
            outer.setSpacing(12)
            status = self.current_status()

            # แถบสรุปบรรทัดเดียว อ่านจบรู้เลยว่าต้องทำอะไร
            bg, fg = STATUS_COLORS[status.level]
            banner = QLabel(status.headline)
            banner.setWordWrap(True)
            banner.setStyleSheet(f"background:{bg};color:{fg};font-size:16px;font-weight:800;padding:12px 14px;border-radius:7px")
            outer.addWidget(banner)

            # สองคอลัมน์ ให้ทั้งหน้าพอดีจอเครื่องแคชเชียร์โดยไม่ต้องเลื่อน
            identity = QGridLayout()
            identity.setHorizontalSpacing(14)
            identity.setVerticalSpacing(6)
            pairs = [
                ("สาขา", status.branch), ("รหัสเครื่อง", status.terminal),
                ("ERP", status.server_url), ("VAT", f"{service.vat_rate():g}%"),
                ("บิลรอส่ง", f"{status.pending_sales} ใบ"), ("ERP ไม่รับบิล", f"{status.review_sales} ใบ"),
            ]
            for index, (label, value) in enumerate(pairs):
                caption = QLabel(label)
                caption.setObjectName("muted")
                identity.addWidget(caption, index // 2, (index % 2) * 2)
                identity.addWidget(QLabel(value), index // 2, (index % 2) * 2 + 1)
            identity.setColumnStretch(1, 1)
            identity.setColumnStretch(3, 1)
            outer.addLayout(identity)
            if status.error and status.level != "ok":
                detail = QLabel(f"รายละเอียด: {status.error}")
                detail.setWordWrap(True)
                detail.setObjectName("muted")
                outer.addWidget(detail)

            table = QTableWidget(len(status.datasets), 2)
            table.setHorizontalHeaderLabels(["ข้อมูล", "sync ล่าสุด"])
            table.verticalHeader().setVisible(False)
            for row, dataset in enumerate(status.datasets):
                name = QTableWidgetItem(f"{DATASET_ICONS[dataset.state]}  {dataset.label}")
                name.setForeground(QColor(DATASET_COLORS[dataset.state]))
                table.setItem(row, 0, name)
                table.setItem(row, 1, QTableWidgetItem(dataset.detail))
            table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
            table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
            table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            table.resizeRowsToContents()
            # สูงพอให้เห็นครบทุกชุดโดยไม่ต้องเลื่อน
            table.setFixedHeight(table.horizontalHeader().sizeHint().height()
                                 + sum(table.rowHeight(r) for r in range(table.rowCount())) + 4)
            outer.addWidget(table)

            review_rows = SyncService(service.db, None).review_sales()
            if review_rows:
                review = QLabel("บิลที่ ERP ไม่รับ:\n" + "\n".join(
                    f"{row['document_no']}: {row['last_error'] or '-'}" for row in review_rows[:5]))
                review.setWordWrap(True)
                review.setStyleSheet("color:#9a5b00;font-weight:600")
                outer.addWidget(review)

            actions = QHBoxLayout()
            sync_now = QPushButton("Sync ตอนนี้")
            sync_now.setObjectName("primary")
            sync_now.clicked.connect(self.test_connection_and_sync)
            actions.addWidget(sync_now)
            if review_rows:
                resend = QPushButton(f"ส่งบิลค้างใหม่ ({len(review_rows)})")
                resend.setToolTip("กดหลังแก้ต้นเหตุบน ERP แล้ว เช่น เปิดกะหรือแก้ราคา")
                resend.clicked.connect(self.resend_review_sales)
                actions.addWidget(resend)
            logs = QPushButton("ดูบันทึก")
            logs.clicked.connect(self.show_sync_logs)
            actions.addWidget(logs)
            actions.addStretch(1)
            outer.addLayout(actions)

            diagnostics = QGridLayout()
            diagnostics.addWidget(QLabel("ตรวจสุขภาพเครื่อง (บันทึกในเครื่องและรายงาน ERP)"), 0, 0, 1, 3)
            for column, (mode, label, tooltip) in enumerate([
                ("quick", "ตรวจเร็ว", "สเปกเครื่อง, พื้นที่, คิวงาน และทดสอบ ERP 1 ครั้ง"),
                ("standard", "มาตรฐาน", "เพิ่มตรวจ SQLite และวัด CPU/ERP 3 ครั้ง เวลาขึ้นกับเครือข่าย"),
                ("detailed", "ละเอียด", "ตรวจ SQLite เต็มและวัด ERP 5 ครั้ง อาจอ่านดิสก์นานตามขนาดฐานข้อมูล"),
            ]):
                run_button = QPushButton(label)
                run_button.setToolTip(tooltip)
                run_button.setEnabled(data_dir is not None and load_device_config(data_dir) is not None)
                run_button.clicked.connect(lambda _, selected=mode: self.run_diagnostic(selected))
                diagnostics.addWidget(run_button, 1, column)
            outer.addLayout(diagnostics)
            outer.addStretch(1)
            return box

        def run_diagnostic(self, mode: str) -> None:
            thread = getattr(self, "_diagnostic_thread", None)
            if thread is not None and thread.isRunning():
                return
            self._diagnostic_progress = QProgressDialog("กำลังตรวจเครื่องและเก็บผลไว้...", "", 0, 0, self)
            self._diagnostic_progress.setWindowTitle("ตรวจสุขภาพ POS")
            self._diagnostic_progress.setCancelButton(None)
            self._diagnostic_progress.setWindowModality(Qt.WindowModal)
            self._diagnostic_progress.setMinimumDuration(0)
            self._diagnostic_progress.show()
            thread = DiagnosticTask(mode, self)
            self._diagnostic_thread = thread
            thread.completed.connect(self.show_diagnostic_result)
            thread.failed.connect(self.show_diagnostic_error)
            thread.finished.connect(self._diagnostic_thread_finished)
            thread.finished.connect(thread.deleteLater)
            thread.start()

        def _close_diagnostic_progress(self) -> None:
            progress = getattr(self, "_diagnostic_progress", None)
            if progress is not None:
                progress.close()
                self._diagnostic_progress = None

        def _diagnostic_thread_finished(self) -> None:
            self._diagnostic_thread = None

        def show_diagnostic_result(self, report: dict) -> None:
            self._close_diagnostic_progress()
            assessment = report["assessment"]
            metrics = report["metrics"]
            machine, network, local = metrics["machine"], metrics["network"], metrics["local"]
            flags = assessment["flags"] or [{"text": "ไม่พบสัญญาณโหลดสูงจากรอบตรวจนี้"}]
            message = QMessageBox(self)
            message.setWindowTitle("ผลตรวจสุขภาพ POS")
            message.setIcon(QMessageBox.Warning if assessment["grade"] != "healthy" else QMessageBox.Information)
            message.setText(f"ผล: {assessment['grade'].upper()} · โหมด{metrics['mode_label']} · ใช้เวลา {report['duration_ms'] / 1000:.1f} วินาที")
            message.setInformativeText(
                f"CPU {machine['cpu_busy_pct'] if machine['cpu_busy_pct'] is not None else 'ไม่รองรับ'}% · "
                f"RAM ว่าง {machine['memory_free_pct'] if machine['memory_free_pct'] is not None else 'ไม่ทราบ'}% · "
                f"พื้นที่ว่าง {machine['disk_free_pct']:.1f}% · ERP p95 {network['p95_ms'] if network['p95_ms'] is not None else 'ติดต่อไม่ได้'} ms\n"
                f"คิวบิล {local['pending_sales']} · บิลรอตรวจ {local['review_sales']} · "
                f"รายงาน {('บันทึกเข้า ERP แล้ว' if report.get('upload_status') == 'uploaded' else 'เก็บไว้ในเครื่อง รอส่ง ERP')}\n"
                + "\n".join(f"• {flag['text']}" for flag in flags)
                + ("\n" + "\n".join(assessment['recommendations']) if assessment['recommendations'] else "")
                + "\n" + assessment["sync_cadence_advice"]
            )
            message.setDetailedText(json.dumps(report, ensure_ascii=False, indent=2))
            message.exec()

        def show_diagnostic_error(self, error: str) -> None:
            self._close_diagnostic_progress()
            QMessageBox.warning(self, "ตรวจเครื่องไม่สำเร็จ", error)

        def pairing_section(self) -> QWidget:
            box = QWidget()
            outer = QVBoxLayout(box)
            if data_dir is None:
                outer.addWidget(QLabel("ไม่พบโฟลเดอร์ข้อมูล POS"))
                return box
            steps = QLabel(
                "1. ที่ ERP: POS / หน้าร้าน → จัดการเครื่อง POS → กด เพิ่มเครื่อง ที่สาขานี้\n"
                "2. คัดลอก Token ที่ขึ้นบนสุดของหน้า\n"
                "3. วางด้านล่าง แล้วกด ทดสอบและบันทึก"
            )
            steps.setWordWrap(True)
            outer.addWidget(steps)
            form = QFormLayout()
            current = load_device_config(data_dir)
            self.server_url = QLineEdit(current.server_url if current else "https://erp.popstarcenter.com")
            self.server_url.setPlaceholderText("https://erp.popstarcenter.com")
            self.device_token = QLineEdit(current.device_token if current else "")
            self.device_token.setPlaceholderText("วาง Token ที่คัดลอกจาก ERP")
            self.device_token.setEchoMode(QLineEdit.Password)
            show = QCheckBox("แสดง Token")
            show.toggled.connect(lambda on: self.device_token.setEchoMode(QLineEdit.Normal if on else QLineEdit.Password))
            form.addRow("ที่อยู่ ERP", self.server_url)
            form.addRow("Token", self.device_token)
            form.addRow("", show)
            outer.addLayout(form)
            save = QPushButton("ทดสอบและบันทึก")
            save.setObjectName("primary")
            save.clicked.connect(self.save_pairing)
            outer.addWidget(save)
            note = QLabel("เปลี่ยน Token เมื่อ ERP ออก Token ใหม่ให้เครื่องนี้ · ไม่ต้องรีเซ็ต PIN พนักงาน")
            note.setObjectName("muted")
            note.setWordWrap(True)
            outer.addWidget(note)
            outer.addStretch(1)
            return box

        def printer_section(self) -> QWidget:
            box = QWidget()
            outer = QHBoxLayout(box)

            left = QWidget()
            form = QFormLayout(left)
            self.profile_name = QLineEdit(f"เคาน์เตอร์ {self.current_status().terminal}")
            self.driver = QComboBox()
            self.driver.addItems(["EPSON ESC/POS", "STAR TSP100", "Generic ESC/POS", "Mock printer"])
            self.connection = QComboBox()
            self.connection.addItems(["USB", "Serial (COM)", "Network (IP)"])
            self.address = QLineEdit("USB001")
            self.windows_printer = QComboBox()
            self.windows_printer.addItem("ยังไม่เลือกเครื่องพิมพ์ Windows", "")
            self._load_windows_printers()
            self.windows_printer.currentIndexChanged.connect(self._select_windows_printer)
            self.paper = QComboBox()
            self.paper.addItems(["80 mm", "58 mm"])
            self.paper.currentIndexChanged.connect(self.refresh_preview)
            self.drawer = QComboBox()
            self.drawer.addItems(["เปิดเมื่อรับเงินสด", "ไม่เปิด"])
            for field in (self.profile_name, self.driver, self.windows_printer, self.connection, self.address, self.paper, self.drawer):
                field.setMinimumWidth(160)
            self.windows_printer.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            self.windows_printer.setMinimumContentsLength(14)
            form.addRow("ชื่อโปรไฟล์", self.profile_name)
            form.addRow("รุ่น/Driver", self.driver)
            form.addRow("เครื่องพิมพ์ที่ติดตั้งใน Windows", self.windows_printer)
            form.addRow("การเชื่อมต่อ", self.connection)
            form.addRow("Port / Address", self.address)
            form.addRow("หน้ากระดาษ", self.paper)
            form.addRow("ลิ้นชักเงินสด", self.drawer)

            actions = QHBoxLayout()
            test = QPushButton("ทดสอบพิมพ์")
            test.clicked.connect(self.test_print)
            save = QPushButton("บันทึกโปรไฟล์เครื่องพิมพ์")
            save.setObjectName("primary")
            save.clicked.connect(self.save_printer)
            actions.addWidget(test)
            actions.addWidget(save)
            form.addRow(actions)
            outer.addWidget(left, 1)

            right = QWidget()
            right.setMinimumWidth(0)
            preview_layout = QVBoxLayout(right)
            caption = QLabel("ตัวอย่างก่อนพิมพ์ · 80mm")
            caption.setObjectName("cardHint")
            preview_layout.addWidget(caption)

            background = QWidget()
            background.setObjectName("receiptBg")
            background_layout = QVBoxLayout(background)
            background_layout.setContentsMargins(22, 22, 22, 22)
            self.preview = QLabel()
            self.preview.setObjectName("receiptPaper")
            self.preview.setAlignment(Qt.AlignTop)
            # ห่อบรรทัดได้ ไม่งั้นข้อความยาวดันหน้าต่างกว้างจนตัวอย่างล้นขอบ
            self.preview.setWordWrap(True)
            background_layout.addWidget(self.preview)
            background_layout.addStretch(1)
            preview_layout.addWidget(background, 1)
            outer.addWidget(right, 1)

            self.refresh_preview()
            return box

        def refresh_preview(self) -> None:
            if self.sample_sale_id is None:
                self.preview.setText("ยังไม่มีบิลให้ดูตัวอย่าง — ขายหนึ่งบิลก่อน")
                return
            self.preview.setText(receipt_for(service.db, self.sample_sale_id))

        def _load_windows_printers(self) -> None:
            selected = SettingsService(service.db).get_device_setting("windows_printer_queue", "")
            for printer_name in installed_printer_names():
                self.windows_printer.addItem(printer_name, printer_name)
            index = self.windows_printer.findData(selected)
            if index >= 0:
                self.windows_printer.setCurrentIndex(index)

        def _select_windows_printer(self) -> None:
            printer_name = str(self.windows_printer.currentData() or "")
            if printer_name:
                self.address.setText(printer_name)

        def test_print(self) -> None:
            printer_name = str(self.windows_printer.currentData() or "")
            if not printer_name:
                QMessageBox.warning(self, "ยังไม่ได้เลือกเครื่องพิมพ์", "เลือก printer ที่ Windows ติดตั้งก่อนทดสอบพิมพ์")
                return
            text = receipt_for(service.db, self.sample_sale_id) if self.sample_sale_id else "JET POS\nทดสอบเครื่องพิมพ์\n"
            try:
                print_text_to_windows_queue(
                    text, printer_name, paper_width_mm=active_paper_width(service.db)
                )
            except Exception as error:
                QMessageBox.critical(self, "ส่งงานพิมพ์ไม่สำเร็จ", str(error))
                return
            QMessageBox.information(self, "ทดสอบพิมพ์", f"ส่งใบเสร็จตัวอย่างไปที่ {printer_name} แล้ว")

        def save_printer(self) -> None:
            drivers = ["EPSON_ESC_POS", "STAR", "GENERIC_ESC_POS", "MOCK"]
            profile_name = self.profile_name.text().strip()
            if not profile_name:
                QMessageBox.warning(self, "บันทึกไม่ได้", "กรุณาระบุชื่อโปรไฟล์เครื่องพิมพ์")
                return
            try:
                SettingsService(service.db).save_printer_profile(PrinterProfile(
                    name=profile_name,
                    driver_type=drivers[self.driver.currentIndex()],
                    connection_type=["USB", "SERIAL", "NETWORK"][self.connection.currentIndex()],
                    address=self.address.text().strip() or None,
                    paper_width_mm=80 if self.paper.currentIndex() == 0 else 58,
                    open_drawer=self.drawer.currentIndex() == 0,
                ))
                SettingsService(service.db).set_device_setting(
                    "windows_printer_queue", str(self.windows_printer.currentData() or "")
                )
                SettingsService(service.db).set_device_setting(
                    "cash_drawer_enabled", "1" if self.drawer.currentIndex() == 0 else "0"
                )
            except Exception as error:
                QMessageBox.critical(self, "บันทึกไม่ได้", str(error))
                return
            QMessageBox.information(self, "บันทึกแล้ว", f"บันทึกโปรไฟล์ {profile_name} แล้ว")

        def scale_section(self) -> QWidget:
            box = QWidget()
            layout = QVBoxLayout(box)
            profiles = load_scale_profiles(service.db)
            if not profiles:
                layout.addWidget(QLabel("ยังไม่ได้รับรูปแบบป้ายเครื่องชั่งจาก ERP — sync ก่อนขายสินค้าชั่ง"))
                return box
            table = QTableWidget(len(profiles), 5)
            table.setHorizontalHeaderLabels(["รหัส", "ขึ้นต้น", "PLU", "มูลค่า", "check digit"])
            for row, profile in enumerate(profiles):
                for column, value in enumerate([
                    profile["code"], profile["prefix"], profile["plu_length"],
                    f"{profile['value_length']} ({profile['value_type']})", profile["check_digit"],
                ]):
                    table.setItem(row, column, QTableWidgetItem(str(value)))
            table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            layout.addWidget(QLabel("รูปแบบป้ายมาจาก ERP เครื่องนี้ไม่เดารูปแบบเอง"))
            layout.addWidget(table)
            return box

        def resend_review_sales(self) -> None:
            count = SyncService(service.db, None).requeue_review_sales()
            if online is not None and hasattr(online.worker, "wake"):
                online.worker.wake()
            QMessageBox.information(self, "ส่งบิลใหม่", f"นำบิล {count} ใบกลับเข้าคิว ระบบจะส่งขึ้น ERP ในรอบถัดไป")

        def test_connection_and_sync(self) -> None:
            if online is None:
                QMessageBox.warning(self, "ยังไม่ผูก ERP", "ไปที่ ผูกเครื่องกับ ERP แล้ววาง Token ก่อน")
                return
            try:
                profile = online.provisioning.ping()
                branch_id = int(profile.get("branch_id") or online.branch_id or 0)
                result = online.provisioning.pull_cashiers(branch_id)
                online.online = True
                online.worker.online = True
                online.worker.last_error = ""
                # ให้ worker ดึงสินค้า/ราคาใหม่ทั้งชุดแล้วส่งคิวที่ค้างในรอบถัดไปทันที
                online.worker.needs_down_sync = True
                online.worker.wake()
                QMessageBox.information(
                    self,
                    "เชื่อม ERP ได้",
                    f"สาขา: {profile.get('branch_name', '-')}\n"
                    f"อัปเดตคนขาย {result['upserted']} คน\n"
                    "กำลังดึงสินค้า/ราคา และส่งบิลค้างในเบื้องหลัง",
                )
                self.show_section("สถานะเครื่อง")
            except Exception as error:
                online.online = False
                online.worker.online = False
                online.worker.last_error = str(error)
                QMessageBox.warning(self, "เชื่อม ERP ไม่ได้", f"{error}\n\nตรวจเน็ต หรือไปที่ ผูกเครื่องกับ ERP เพื่อวาง Token ใหม่")
                self.show_section("สถานะเครื่อง")

        def show_sync_logs(self) -> None:
            rows = service.db.execute(
                "SELECT direction, status, message, created_at FROM sync_logs ORDER BY id DESC LIMIT 20"
            ).fetchall()
            auth_pending = service.db.execute("SELECT count(*) FROM auth_events_outbox WHERE synced = 0").fetchone()[0]
            text = "\n".join(f"{row['created_at']} · {row['direction']} · {row['status']} · {row['message'] or '-'}" for row in rows)
            QMessageBox.information(self, "บันทึกการเชื่อมต่อ", f"Audit รอส่ง: {auth_pending}\n\n{text or 'ยังไม่มีบันทึก'}")

        def save_pairing(self) -> None:
            url = normalize_server_url(self.server_url.text())
            token = self.device_token.text().strip()
            if not url or not token:
                QMessageBox.warning(self, "ข้อมูลไม่ครบ", "กรอกที่อยู่ ERP และ device token ให้ครบ")
                return
            insecure = url.startswith("http://")  # ยอม http เฉพาะ IP/แลบที่ผู้ใช้ตั้งใจ
            # ทดสอบกับ ERP ก่อนบันทึก — Token ผิดจะไม่ทับค่าที่ใช้งานได้อยู่
            try:
                profile = LaravelPosClient(url, token, allow_insecure=insecure).get("/api/pos/ping")
                if not profile.get("success", False):
                    raise RuntimeError(profile.get("message", "ERP ไม่ยืนยันเครื่องนี้"))
            except Exception as error:
                QMessageBox.warning(self, "เชื่อม ERP ไม่ได้", f"{error}\n\nตรวจว่า Token คัดลอกครบ และที่อยู่ ERP ถูกต้อง")
                return
            try:
                save_device_config(data_dir, DeviceConfig(server_url=url, device_token=token, allow_insecure=insecure))
            except Exception as error:
                QMessageBox.critical(self, "บันทึกไม่สำเร็จ", str(error))
                return
            QMessageBox.information(
                self, "ผูกเครื่องแล้ว",
                f"สาขา: {profile.get('branch_name', '-')}\nเครื่อง: {(profile.get('device') or {}).get('terminal_code', '-')}\n\n"
                "ปิดและเปิด POS ใหม่เพื่อ sync ข้อมูลของสาขานี้",
            )
            self.accept()

        def backup_section(self) -> QWidget:
            box = QWidget()
            layout = QVBoxLayout(box)
            layout.addWidget(QLabel("สำรอง SQLite เป็นไฟล์เดียวที่กู้คืนได้จริง โดยไม่แตะยอดขายหรือคิวที่ค้าง"))
            backup = QPushButton("สำรองฐานข้อมูลเครื่องนี้")
            backup.setObjectName("primary")
            backup.clicked.connect(self.backup_database)
            layout.addWidget(backup)
            return box

        def backup_database(self) -> None:
            if data_dir is None:
                QMessageBox.warning(self, "สำรองไม่ได้", "ไม่พบโฟลเดอร์ข้อมูล POS")
                return
            backup_dir = data_dir / "backups"
            backup_dir.mkdir(parents=True, exist_ok=True)
            path = backup_dir / f"pos-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.sqlite"
            try:
                target = sqlite3.connect(path)
                service.db.backup(target)
                target.close()
            except Exception as error:
                QMessageBox.warning(self, "สำรองไม่สำเร็จ", str(error))
                return
            QMessageBox.information(self, "สำรองแล้ว", f"บันทึกฐานข้อมูลไว้ที่\n{path}")

        def queue_section(self) -> QWidget:
            box = QWidget()
            layout = QVBoxLayout(box)
            jobs = service.db.execute(
                """SELECT s.document_no, p.status, p.attempts FROM print_jobs p
                JOIN sales s ON s.id = p.sale_id ORDER BY p.id DESC LIMIT 30"""
            ).fetchall()
            if not jobs:
                layout.addWidget(QLabel("ยังไม่มีงานพิมพ์"))
                return box
            table = QTableWidget(len(jobs), 3)
            table.setHorizontalHeaderLabels(["เลขที่บิล", "สถานะ", "ครั้งที่พยายาม"])
            for row, job in enumerate(jobs):
                for column, value in enumerate([job["document_no"], job["status"], job["attempts"]]):
                    table.setItem(row, column, QTableWidgetItem(str(value)))
            table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            layout.addWidget(table)
            return box

    class AdminAuthDialog(QDialog):
        def __init__(self, parent):
            super().__init__(parent)
            self.setWindowTitle("ยืนยันผู้ดูแลก่อนตั้งค่า POS")
            self.setMinimumWidth(390)
            layout = QVBoxLayout(self)
            hint = QLabel("เมนูตั้งค่าใช้ได้เฉพาะผู้ดูแลที่มีสิทธิ์ตั้งค่า POS")
            hint.setWordWrap(True)
            layout.addWidget(hint)
            form = QFormLayout()
            self.username = QLineEdit()
            self.username.setPlaceholderText("username / email / เบอร์โทร")
            self.password = QLineEdit()
            self.password.setEchoMode(QLineEdit.Password)
            self.password.setPlaceholderText("รหัสผ่าน ERP")
            form.addRow("ผู้ดูแล", self.username)
            form.addRow("รหัสผ่าน", self.password)
            layout.addLayout(form)
            buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            buttons.button(QDialogButtonBox.Ok).setText("ยืนยัน")
            buttons.accepted.connect(self.authorize)
            buttons.rejected.connect(self.reject)
            self.password.returnPressed.connect(self.authorize)
            layout.addWidget(buttons)

        def authorize(self):
            try:
                online.provisioning.authorize_admin(
                    self.username.text().strip(), self.password.text()
                )
            except Exception as error:
                QMessageBox.warning(self, "ยืนยันไม่สำเร็จ", str(error))
                return
            self.accept()

    class PosWindow(QMainWindow):
        def __init__(self, cashier=None):
            super().__init__()
            self.cashier = cashier
            self.order = Order()
            self.category = ALL_CATEGORIES
            self.shift_id: int | None = None
            self.opening_cash: Decimal | None = None
            self.last_sale_id: int | None = None
            self._product_columns: int | None = None
            self.layout_runtime = layout_runtime
            layout_version = layout_config.get("layout_version", layout_config.get("version", 1))
            self.setWindowTitle(f"JET POS v{APP_VERSION} — พร้อมใช้งาน · Layout {layout_version}")
            self.setStyleSheet(runtime_style)
            self.settings_shortcut = QShortcut(QKeySequence("Ctrl+Alt+S"), self)
            self.settings_shortcut.activated.connect(self.open_settings)

            root = QWidget()
            shell = QVBoxLayout(root)
            shell.setContentsMargins(0, 0, 0, 0)
            shell.setSpacing(0)
            shell.addWidget(self.build_runtime_topbar())
            columns = QHBoxLayout()
            columns.setContentsMargins(0, 0, 0, 0)
            columns.setSpacing(0)
            order_panel = self.build_order_panel()
            product_panel = self.build_product_panel()
            # The web designer controls pane order, while the splitter keeps both
            # panes usable on 14-15 inch POS screens instead of squeezing buttons.
            order_x = self._layout_x("cart", 8)
            product_x = self._layout_x("product_grid", 1)
            splitter = QSplitter(Qt.Horizontal)
            splitter.setObjectName("primarySplitter")
            splitter.setChildrenCollapsible(False)
            splitter.setHandleWidth(6)
            if order_x < product_x:
                first, second = order_panel, product_panel
                first.setMinimumWidth(360)
                second.setMinimumWidth(360)
            else:
                first, second = product_panel, order_panel
                first.setMinimumWidth(360)
                second.setMinimumWidth(360)
            splitter.addWidget(first)
            splitter.addWidget(second)
            # Keep the same product/cart ratio as the Web POS. The designer owns
            # the ratio; the minimum widths above only protect touch controls.
            first_is_product = first is product_panel
            first_ratio = layout_runtime["product_width"] if first_is_product else layout_runtime["cart_width"]
            second_ratio = layout_runtime["cart_width"] if first_is_product else layout_runtime["product_width"]
            splitter.setStretchFactor(0, first_ratio)
            splitter.setStretchFactor(1, second_ratio)
            splitter.setSizes([first_ratio * 10, second_ratio * 10])
            self.primary_splitter = splitter
            columns.addWidget(splitter)
            shell.addLayout(columns, 1)
            self.setCentralWidget(root)

            self.refresh_products()
            self.refresh_order()
            # ราคาที่มีผลตามเวลาอาจเปลี่ยนระหว่างเปิดโปรแกรม จึงวาดปุ่มสินค้า
            # ใหม่เป็นระยะโดยใช้ clock ที่ sync จาก ERP ไม่ต้อง build รุ่นใหม่
            self.price_timer = QTimer(self)
            self.price_timer.timeout.connect(self.refresh_products)
            self.price_timer.start(30000)

        def resizeEvent(self, event) -> None:
            """Keep the working area usable on common 14-15 inch POS screens."""
            super().resizeEvent(event)
            compact = self.width() <= 1450 or self.height() <= 900
            mode_changed = self.property("compact") != compact
            if mode_changed:
                self.setProperty("compact", compact)
                self.style().unpolish(self)
                self.style().polish(self)

            columns = self._product_columns_for_width()
            viewport = getattr(self, "product_scroll", None)
            view_size = (
                viewport.viewport().width(), viewport.viewport().height()
            ) if viewport is not None else None
            size_changed = getattr(self, "_product_view_size", None) != view_size
            if mode_changed or columns != self._product_columns or size_changed:
                self._product_view_size = view_size
                self.refresh_products()

        def build_runtime_topbar(self) -> QWidget:
            """Compact context bar matching the Web POS and honoring designer toggles."""
            bar = QWidget()
            bar.setObjectName("brandBar")
            layout = QHBoxLayout(bar)
            layout.setContentsMargins(10, 4, 10, 4)
            layout.setSpacing(6)

            name = QLabel("PopCentral Web POS")
            name.setObjectName("brandName")
            layout.addWidget(name)

            branch_name = (online.profile.get("branch_name") if online is not None else None) or service._setting("branch_name") or f"สาขา {branch_id}"
            context = [
                ("show_branch", "สาขา", branch_name),
                ("show_terminal", "เครื่อง", terminal_id),
                ("show_seller", "คนขาย", "ยังไม่เลือก"),
                ("show_shift", "กะ", "ยังไม่เปิดกะ"),
            ]
            self.runtime_context = {}
            for key, label, value in context:
                chip = QLabel(f"{label} {value}")
                chip.setObjectName("runtimeChip")
                chip.setProperty("contextKey", key)
                chip.setVisible(bool(layout_runtime.get(key, True)))
                layout.addWidget(chip)
                self.runtime_context[key] = chip

            layout.addStretch(1)

            self.auth_button = QPushButton("เลือกคนขายแล้ว")
            self.auth_button.setObjectName("headerAction")
            self.auth_button.setToolTip("เลือกคนขายและเปิดกะขาย")
            self.auth_button.clicked.connect(self.ensure_sale_session)
            layout.addWidget(self.auth_button)

            # ปุ่มใหญ่มีคำกำกับ — เดิมเป็น ⚙ กว้าง 36px กดด้วยนิ้วบนจอสัมผัสยาก
            self.settings_button = QPushButton("ตั้งค่า / กะ ▾")
            self.settings_button.setObjectName("menuAction")
            self.settings_button.setMinimumSize(132, 40)
            self.settings_button.setToolTip("ตั้งค่า POS · ยอดวันนี้ · เงินสด · ปิดกะ (Ctrl+Alt+S เปิดตั้งค่า)")
            settings_menu = QMenu(self.settings_button)
            settings_menu.setObjectName("bigMenu")
            settings_menu.addAction("ตั้งค่า POS", self.open_settings)
            settings_menu.addSeparator()
            settings_menu.addAction("ยอดวันนี้", self.show_daily_sales)
            settings_menu.addAction("เงินสด", self.record_cash_movement)
            settings_menu.addAction("ปิดกะ", self.close_current_shift)
            self.settings_button.setMenu(settings_menu)
            layout.addWidget(self.settings_button)
            return bar

        def refresh_runtime_context(self) -> None:
            """Refresh small context chips after selecting a cashier or closing a shift."""
            if not getattr(self, "runtime_context", None):
                return
            cashier_name = self.cashier["name"] if self.cashier is not None else "ยังไม่เลือก"
            shift_text = f"เปิดอยู่ #{self.shift_id}" if self.shift_id is not None else "ยังไม่เปิดกะ"
            self.runtime_context["show_seller"].setText(f"คนขาย {cashier_name}")
            self.runtime_context["show_shift"].setText(f"กะ {shift_text}")
            self.runtime_context["show_shift"].setProperty("shiftOpen", "true" if self.shift_id is not None else "false")
            self.runtime_context["show_shift"].style().unpolish(self.runtime_context["show_shift"])
            self.runtime_context["show_shift"].style().polish(self.runtime_context["show_shift"])
            if getattr(self, "auth_button", None) is not None:
                self.auth_button.setText(
                    f"คนขาย: {cashier_name}" if self.cashier is not None else "เลือกคนขายแล้ว"
                )

        # ---------- พื้นที่บิล ----------

        def build_order_panel(self) -> QWidget:
            panel = QWidget()
            panel.setObjectName("orderPanel")
            layout = QVBoxLayout(panel)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)

            head = QWidget()
            head.setObjectName("orderHead")
            head_layout = QVBoxLayout(head)
            head_layout.setContentsMargins(10, 6, 10, 6)
            head_layout.setSpacing(4)
            title_row = QHBoxLayout()
            title = QLabel("รายการขาย")
            title_row.addWidget(title)
            title_row.addStretch(1)
            clear_header = QPushButton("ล้างรายการ")
            clear_header.setObjectName("headerAction")
            clear_header.clicked.connect(self.clear_order)
            title_row.addWidget(clear_header)
            head_layout.addLayout(title_row)

            self.cashier_label = QLabel(f"รายการขาย · ยังไม่ได้เริ่มขาย · v{APP_VERSION}")
            self.cashier_label.setWordWrap(True)
            self.cashier_label.setVisible(False)
            head_layout.addWidget(self.cashier_label)
            layout.addWidget(head)

            self.table = QTableWidget(0, 4)
            self.table.setHorizontalHeaderLabels(["สินค้า", "จำนวน", "ราคา", "รวม"])
            self.table.verticalHeader().setVisible(False)
            self.table.setSelectionBehavior(QTableWidget.SelectRows)
            self.table.setEditTriggers(QTableWidget.NoEditTriggers)
            self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
            for column in (1, 2, 3):
                self.table.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeToContents)
            self.table.itemSelectionChanged.connect(self.on_line_selected)
            layout.addWidget(self.table, 1)

            totals = QWidget()
            totals.setObjectName("totalBox")
            totals_layout = QVBoxLayout(totals)
            self.subtotal_label = QLabel()
            self.subtotal_label.setObjectName("totalLabel")
            self.vat_label = QLabel()
            self.vat_label.setObjectName("vatLine")
            self.grand_label = QLabel()
            self.grand_label.setObjectName("grandTotal")
            self.grand_label.setAlignment(Qt.AlignRight)
            totals_layout.addWidget(self.subtotal_label)
            totals_layout.addWidget(self.vat_label)
            totals_layout.addWidget(self.grand_label)
            layout.addWidget(totals)

            layout.addWidget(self.build_numpad())

            self.status = QLabel()
            self.status.setObjectName("statusBar")
            layout.addWidget(self.status)
            return panel

        def _layout_x(self, component_type: str, fallback: int) -> int:
            return next((int(item.get("x", fallback)) for item in layout_config.get("components", [])
                         if item.get("type") == component_type), fallback)

        def build_numpad(self) -> QWidget:
            box = QWidget()
            box.setObjectName("saleKeypad")
            grid = QGridLayout(box)
            grid.setSpacing(3)

            self.mode_group = QButtonGroup(box)
            for column, (mode, label) in enumerate([(QTY, "จำนวน"), (PRICE, "ราคา"), (DISCOUNT, "ส่วนลด")]):
                button = QPushButton(label)
                button.setMinimumHeight(28)
                button.setCheckable(True)
                button.setChecked(mode == QTY)
                button.clicked.connect(lambda _, value=mode: self.set_mode(value))
                self.mode_group.addButton(button)
                grid.addWidget(button, 0, column)

            for row, keys in enumerate(NUMPAD_KEYS, start=1):
                for column, key in enumerate(keys):
                    button = QPushButton("⌫" if key == "backspace" else key)
                    button.setMinimumHeight(28)
                    button.clicked.connect(lambda _, value=key: self.press(value))
                    grid.addWidget(button, row, column)

            # ไม่มีปุ่ม +/− แล้ว บิลขายติดลบ ERP ไม่รับ คืนของต้องทำเป็นใบรับคืน
            remove = QPushButton("ลบรายการ")
            remove.setMinimumHeight(28)
            remove.setObjectName("voidBtn")
            remove.clicked.connect(self.remove_line)
            grid.addWidget(remove, 5, 0, 1, 2)

            receipt = QPushButton("ดูใบเสร็จล่าสุด")
            receipt.setMinimumHeight(28)
            receipt.clicked.connect(self.show_last_receipt)
            grid.addWidget(receipt, 5, 2)

            clear = QPushButton("ล้างบิล")
            clear.setMinimumHeight(32)
            clear.clicked.connect(self.clear_order)
            grid.addWidget(clear, 6, 0)

            pay = QPushButton("รับชำระเงิน")
            pay.setMinimumHeight(34)
            pay.setObjectName("payBtn")
            pay.clicked.connect(self.pay)
            grid.addWidget(pay, 6, 1, 1, 2)
            return box

        # ---------- พื้นที่สินค้า ----------

        def build_product_panel(self) -> QWidget:
            panel = QWidget()
            panel.setObjectName("productPanel")
            layout = QVBoxLayout(panel)
            layout.setContentsMargins(14, 12, 14, 12)
            layout.setSpacing(10)

            product_head = QWidget()
            product_head.setObjectName("productHead")
            product_head_layout = QHBoxLayout(product_head)
            product_head_layout.setContentsMargins(10, 7, 10, 7)
            product_title = QLabel("สินค้า")
            product_title.setObjectName("productTitle")
            product_hint = QLabel("โหลดทีละ 100 รายการ · ค้นหาเพิ่มได้")
            product_hint.setObjectName("productHint")
            product_head_layout.addWidget(product_title)
            product_head_layout.addStretch(1)
            product_head_layout.addWidget(product_hint)
            refresh = QPushButton("รีเฟรช")
            refresh.setMaximumWidth(78)
            refresh.clicked.connect(self.refresh_products)
            product_head_layout.addWidget(refresh)
            layout.addWidget(product_head)

            self.scan = QLineEdit()
            self.scan.setPlaceholderText("สแกนบาร์โค้ด หรือค้นหาชื่อสินค้า / SKU")
            self.scan.returnPressed.connect(self.on_scan)
            self.scan.textChanged.connect(self.refresh_products)
            layout.addWidget(self.scan)

            self.scan_hint = QLabel("สแกนแล้วกด Enter เพื่อเพิ่มอัตโนมัติ · สินค้าปกติเข้า 1 ชิ้น · สินค้าชั่งเท่านั้นที่กรอกน้ำหนักเองได้")
            self.scan_hint.setObjectName("scanHint")
            layout.addWidget(self.scan_hint)

            self.category_host = QWidget()
            self.category_bar = QHBoxLayout(self.category_host)
            self.category_bar.setSpacing(8)
            self.category_host.setVisible(False)
            layout.addWidget(self.category_host)

            self.grid_host = QWidget()
            self.grid = QGridLayout(self.grid_host)
            self.grid.setContentsMargins(0, 0, 0, 0)
            self.product_scroll = QScrollArea()
            self.product_scroll.setObjectName("productScroll")
            self.product_scroll.setWidgetResizable(True)
            self.product_scroll.setWidget(self.grid_host)
            layout.addWidget(self.product_scroll, 1)

            self.build_category_bar()
            return panel

        def _product_columns_for_width(self) -> int:
            """Use the published count, reducing only when a narrow display cannot fit it."""
            configured = int(self.layout_runtime.get("product_columns", 4))
            available = self.grid_host.width()
            if available <= 0:
                return max(2, min(8, configured))
            gap = layout_metrics["gap"]
            minimum_tile = 100 if self.property("compact") else 110
            max_fit = max(2, (available + gap) // (minimum_tile + gap))
            return max(2, min(8, configured, max_fit))

        def build_category_bar(self) -> None:
            group = QButtonGroup(self)
            for name in categories(service.db):
                button = QPushButton(name)
                button.setCheckable(True)
                button.setChecked(name == ALL_CATEGORIES)
                button.clicked.connect(lambda _, value=name: self.set_category(value))
                group.addButton(button)
                self.category_bar.addWidget(button)
            self.category_bar.addStretch(1)

        def set_category(self, name: str) -> None:
            self.category = name
            self.refresh_products()

        def refresh_products(self) -> None:
            while self.grid.count():
                self.grid.takeAt(0).widget().deleteLater()

            columns = self._product_columns_for_width()
            self._product_columns = columns
            self.grid.setHorizontalSpacing(layout_metrics["gap"])
            self.grid.setVerticalSpacing(layout_metrics["gap"])
            available = max(self.grid_host.width(), columns * 80 + (columns - 1) * layout_metrics["gap"])
            tile_width = max(80, (available - (columns - 1) * layout_metrics["gap"]) // columns)
            # Keep product cards at the published compact height. Stretching
            # them to fill the viewport made the product buttons dominate the
            # screen and left too little room for the customer-facing bill.
            # Extra products remain available by scrolling inside this panel.
            row_height = layout_metrics["card"]
            term = self.scan.text().strip()
            # ค้นได้ทั้งชื่อ รหัส และบาร์โค้ด ตัวเลขสั้นยังไม่กรอง กันตารางกระพริบระหว่างเริ่มยิงสแกน
            search = "" if term.isdigit() and len(term) < 4 else term
            for index, product in enumerate(product_grid(service.db, category=self.category, search=search)):
                price, _ = service.effective_price(int(product["id"]), product["price"] or 0)
                sku = str(product["sku"] or "").strip()
                unit = str(product["unit_name"] or "หน่วย")
                tile = QToolButton()
                tile.setObjectName("tile")
                tile.setToolButtonStyle(Qt.ToolButtonTextOnly)
                tile.setText(f"{product['name']}\n{price:,.2f} ฿ / {unit}" + (f"\n{sku}" if sku else ""))
                tile.setToolTip(str(product["name"] or ""))
                tile.setMinimumSize(QSize(tile_width, row_height))
                tile.setMaximumHeight(row_height)
                tile.clicked.connect(lambda _, row=product: self.add_product_row(row))
                self.grid.addWidget(tile, index // columns, index % columns)
            for column in range(max(PRODUCT_TILE_COLUMNS, columns)):
                self.grid.setColumnStretch(column, 1 if column < columns else 0)

        # ---------- การกระทำ ----------

        def is_scale_product(self, product) -> bool:
            name = str(product["name"] or "")
            sku = str(product["sku"] or "")
            if re.search(r"ชั่ง|น้ำหนัก", name) or re.fullmatch(r"80[01]\d{3}", sku):
                return True
            return service.db.execute(
                """SELECT 1 FROM product_barcodes
                   WHERE product_id = ? AND barcode_type IN ('SCALE_PLU', 'SCALE_WEIGHT') LIMIT 1""",
                (int(product["id"]),),
            ).fetchone() is not None

        def ask_weight(self, name: str, price: Decimal) -> tuple[float, bool]:
            # ใช้ช่องข้อความแทน spin box เพราะ Windows ภาษาไทยแสดง spin box เป็นเลขไทย
            dialog = QDialog(self)
            dialog.setWindowTitle("กรอกน้ำหนัก")
            form = QFormLayout(dialog)
            form.addRow(QLabel(f"{name}\nราคาต่อกิโลกรัม {price:,.2f} บาท"))
            entry = QLineEdit()
            entry.setPlaceholderText("0.000")
            entry.setInputMethodHints(Qt.ImhFormattedNumbersOnly)
            form.addRow("น้ำหนัก (กิโลกรัม)", entry)
            buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            buttons.accepted.connect(dialog.accept)
            buttons.rejected.connect(dialog.reject)
            form.addRow(buttons)
            entry.returnPressed.connect(dialog.accept)
            entry.setFocus()
            while dialog.exec() == QDialog.Accepted:
                try:
                    weight = parse_weight(entry.text())
                except ValueError as error:
                    QMessageBox.warning(self, "น้ำหนักไม่ถูกต้อง", str(error))
                    continue
                return weight, True
            return 0.0, False

        def add_product_row(self, product) -> None:
            price, price_version = service.effective_price(int(product["id"]), product["price"] or 0)
            if price <= 0:
                QMessageBox.warning(self, "ยังไม่ได้ตั้งราคา", f"{product['name']} ยังไม่มีราคาขาย")
                return

            if self.is_scale_product(product):
                quantity, ok = self.ask_weight(product["name"], price)
            else:
                # การเลือกการ์ดสินค้าปกติเท่ากับยิงสินค้า 1 หน่วย
                # ถ้าต้องการหลายชิ้นให้กด + ในรายการขายหลังเพิ่มแล้ว
                quantity, ok = Decimal("1"), True
            if not ok:
                return

            self.order.add_product(OrderLine(
                product_id=int(product["id"]), name=product["name"], unit_name=product["unit_name"],
                qty=Decimal(str(quantity)), unit_price=price, is_vat=bool(product["is_vat"]), price_version=price_version,
            ))
            self.refresh_order()

        def on_scan(self) -> None:
            scanned = self.scan.text().strip()
            if not scanned:
                return

            # หาบาร์โค้ดที่ลงทะเบียนไว้ก่อนเสมอ แล้วค่อยตีความเป็นป้ายชั่ง
            # กันสินค้านำเข้าที่ขึ้นต้น 800 ถูกอ่านเป็นป้ายชั่งแล้วคิดเงินผิด
            product = service.lookup_barcode(scanned)
            if product:
                try:
                    cart_line = service.barcode_cart_line(scanned)
                except ValueError as error:
                    QMessageBox.warning(self, "หน่วยขาย", str(error))
                    return
                # รหัส PLU ไม่มีน้ำหนักในตัว ต่างจากป้ายชั่งที่อ่านน้ำหนักได้เลย
                quantity = cart_line.qty
                if product["barcode_type"] == "SCALE_PLU":
                    weight, ok = self.ask_weight(product["name"], cart_line.unit_price)
                    if not ok:
                        return
                    quantity = Decimal(str(weight))
                self.order.add_product(OrderLine(
                    product_id=int(product["id"]), name=product["name"],
                    unit_name=product["barcode_unit_name"] or product["unit_name"],
                    qty=quantity, unit_price=cart_line.unit_price, price_version=cart_line.price_version,
                    is_vat=bool(product["is_vat"]), barcode=product["barcode"], source_barcode=scanned,
                    barcode_type=product["barcode_type"],
                ))
                self.finish_scan()
                return

            if decode_scale_label(service.db, scanned) is not None:
                try:
                    cart_line = scale_cart_line(service.db, scanned)
                except ValueError as error:
                    QMessageBox.warning(self, "ป้ายเครื่องชั่ง", str(error))
                    return
                detail = service.db.execute(
                    "SELECT name, unit_name, is_vat FROM products WHERE id = ?", (cart_line.product_id,)
                ).fetchone()
                self.order.add_product(OrderLine(
                    product_id=cart_line.product_id, name=detail["name"], unit_name=detail["unit_name"],
                    qty=cart_line.qty, unit_price=cart_line.unit_price, is_vat=bool(detail["is_vat"]),
                    barcode=cart_line.barcode, source_barcode=cart_line.source_barcode,
                    barcode_type="SCALE_WEIGHT", price_version=cart_line.price_version, locked_qty=True,
                ))
                self.finish_scan()
                return

            # ไม่ใช่บาร์โค้ดเต็ม: เจอคนเดียวเพิ่มเลย เจอหลายรายการให้เลือกจากการ์ดที่กรองแล้ว
            matches = product_grid(service.db, search=scanned, limit=2)
            if len(matches) == 1:
                self.add_product_row(matches[0])
                self.finish_scan()
            elif not matches:
                QMessageBox.warning(self, "ไม่พบสินค้า", f"ไม่พบสินค้า {scanned}")

        def finish_scan(self) -> None:
            self.scan.clear()
            self.scan.setFocus()
            self.refresh_order()

        def set_mode(self, mode: str) -> None:
            if mode in (PRICE, DISCOUNT) and not self.approve_adjustment():
                # ไม่อนุมัติ = กลับไปโหมดจำนวน ปุ่มที่กดค้างไว้ต้องเด้งกลับด้วย
                self.order.set_mode(QTY)
                for button in self.mode_group.buttons():
                    button.setChecked(button.text() == "จำนวน")
                return
            self.order.set_mode(mode)

        def reset_mode_buttons(self) -> None:
            # บิลใหม่เริ่มที่โหมดจำนวนเสมอ และต้องขออนุมัติส่วนลดใหม่
            for button in self.mode_group.buttons():
                button.setChecked(button.text() == "จำนวน")

        def approve_adjustment(self) -> bool:
            """เจ้าของให้คนขายลดราคาได้เอง ชื่อคนขายถูกส่งขึ้น ERP พร้อมยอดส่วนลด"""
            if not self.order.adjustment_approved_by:
                self.order.adjustment_approved_by = f"คนขาย {self.cashier['name'] if self.cashier is not None else '-'}"
            return True

        def press(self, key: str) -> None:
            current = self.amount.text()
            if key == "ล้าง":
                self.amount.clear()
            elif key == "⌫":
                self.amount.backspace()
            elif key == ".":
                if "." not in current:
                    self.amount.insert("." if current else "0.")
            elif current in ("0", "0.00"):
                self.amount.setText(key)
            else:
                self.amount.insert(key)
            self.amount.setFocus()

        def value(self) -> Decimal:
            return money(self.amount.text().strip() or "0")

        def refresh_summary(self) -> None:
            try:
                value = self.value()
                self.summary.setText(f"เงินทอนตั้งต้น {value:,.2f} บาท")
            except (InvalidOperation, ValueError):
                self.summary.setText("กรอกจำนวนเงินเป็นตัวเลข เช่น 500 หรือ 500.00")

        def accept_value(self) -> None:
            try:
                value = self.value()
            except (InvalidOperation, ValueError):
                QMessageBox.warning(self, "จำนวนเงินไม่ถูกต้อง", "กรอกจำนวนเงินเป็นตัวเลขเท่านั้น")
                self.amount.setFocus()
                return
            if value < 0:
                QMessageBox.warning(self, "จำนวนเงินไม่ถูกต้อง", "เงินทอนตั้งต้นต้องไม่ติดลบ")
                return
            self.opening_cash = value
            self.accept()

    class ExistingShiftDialog(QDialog):
        """Make an open shift explicit instead of silently skipping opening cash."""

        def __init__(self, parent, shift):
            super().__init__(parent)
            self.close_existing = False
            self.setWindowTitle("พบกะที่ยังเปิดอยู่")
            self.setWindowFlag(Qt.WindowCloseButtonHint, True)
            self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
            self.setWindowModality(Qt.WindowModal)
            self.setMinimumWidth(420)

            layout = QVBoxLayout(self)
            title = QLabel("เครื่องนี้มีกะเดิมที่ยังไม่ได้ปิด")
            title.setStyleSheet("font-size:19px;font-weight:800")
            detail = QLabel(
                f"เปิดเมื่อ {str(shift['opened_at'])[:16].replace('T', ' ')}\n"
                f"เงินทอนต้นกะ {money(shift['opening_cash']):,.2f} บาท"
            )
            detail.setObjectName("shiftSummary")
            detail.setAlignment(Qt.AlignCenter)
            note = QLabel("ทำกะเดิมต่อได้ทันที หรือปิดกะเดิมก่อนเพื่อใส่เงินทอนตั้งต้นยอดใหม่")
            note.setObjectName("cardHint")
            note.setWordWrap(True)
            layout.addWidget(title)
            layout.addWidget(detail)
            layout.addWidget(note)

            actions = QHBoxLayout()
            cancel = QPushButton("ยกเลิก")
            close_old = QPushButton("ปิดกะเดิม")
            resume = QPushButton("ทำกะเดิมต่อ")
            resume.setObjectName("primary")
            cancel.clicked.connect(self.reject)
            close_old.clicked.connect(self.request_close)
            resume.clicked.connect(self.accept)
            actions.addWidget(cancel)
            actions.addWidget(close_old)
            actions.addWidget(resume)
            layout.addLayout(actions)

        def request_close(self) -> None:
            self.close_existing = True
            self.accept()

    class PaymentDialog(QDialog):
        """หน้าชำระเงิน — เงินทอนคำนวณสด ๆ ระหว่างพิมพ์ ไม่ต้องคิดในหัว"""

        def __init__(self, parent, order: Order):
            super().__init__(parent)
            self.order = order
            self.payment_method = "cash"
            self.qr_payload: str | None = None
            self.qr_config = _cached_json_setting(service.db, "qr_payment") or {}
            self.setWindowTitle("รับชำระเงิน")
            self.setWindowFlag(Qt.WindowCloseButtonHint, True)
            self.setMinimumWidth(440)
            self.resize(480, 560)
            layout = QVBoxLayout(self)

            self.due = QLabel(f"ยอดชำระ {order.grand_total():,.2f} บาท")
            self.due.setStyleSheet("font-size:22px;font-weight:800;color:%s;" % PALETTE["text"])
            layout.addWidget(self.due)

            methods = QHBoxLayout()
            self.cash_method = QPushButton("เงินสด")
            self.cash_method.setCheckable(True)
            self.cash_method.setChecked(True)
            self.cash_method.clicked.connect(lambda: self.set_payment_method("cash"))
            self.transfer_method = QPushButton("โอน / QR")
            self.transfer_method.setCheckable(True)
            self.transfer_method.clicked.connect(lambda: self.set_payment_method("transfer"))
            method_group = QButtonGroup(self)
            method_group.setExclusive(True)
            method_group.addButton(self.cash_method)
            method_group.addButton(self.transfer_method)
            methods.addWidget(self.cash_method)
            methods.addWidget(self.transfer_method)
            layout.addLayout(methods)

            self.cash_label = QLabel("เงินที่รับมา")
            self.amount = QLineEdit(str(order.grand_total()))
            self.amount.textChanged.connect(self.refresh_change)
            layout.addWidget(self.cash_label)
            layout.addWidget(self.amount)

            self.transfer_account_label = QLabel("เลขท้ายบัญชีผู้โอน (4 หลัก)")
            self.transfer_account_last4 = QLineEdit()
            self.transfer_account_last4.setMaxLength(4)
            self.transfer_account_last4.setPlaceholderText("เช่น 4821")
            self.transfer_account_last4.setInputMethodHints(Qt.ImhDigitsOnly)
            self.transfer_account_label.hide()
            self.transfer_account_last4.hide()
            layout.addWidget(self.transfer_account_label)
            layout.addWidget(self.transfer_account_last4)

            self.quick_host = QWidget()
            quick = QHBoxLayout(self.quick_host)
            quick.setContentsMargins(0, 0, 0, 0)
            for note in (100, 500, 1000):
                button = QPushButton(f"{note:,}")
                button.clicked.connect(lambda _, value=note: self.amount.setText(str(value)))
                quick.addWidget(button)
            exact = QPushButton("พอดี")
            exact.clicked.connect(lambda: self.amount.setText(str(order.grand_total())))
            quick.addWidget(exact)
            layout.addWidget(self.quick_host)

            self.change = QLabel()
            self.change.setStyleSheet("font-size:18px;font-weight:700;color:%s;" % PALETTE["success"])
            layout.addWidget(self.change)

            self.qr_box = QWidget()
            qr_layout = QVBoxLayout(self.qr_box)
            self.qr_account = QLabel()
            self.qr_account.setAlignment(Qt.AlignCenter)
            self.qr_account.setWordWrap(True)
            self.qr_image = QLabel()
            self.qr_image.setAlignment(Qt.AlignCenter)
            self.transfer_confirmed = QCheckBox("ตรวจสอบแล้วว่าเงินเข้าบัญชีครบตามยอด")
            self.transfer_confirmed.setStyleSheet("font-size:16px;font-weight:700")
            self.transfer_confirmed.toggled.connect(self._confirm_transfer_checkbox)
            qr_layout.addWidget(self.qr_account)
            qr_layout.addWidget(self.qr_image)
            qr_layout.addWidget(self.transfer_confirmed)
            self.qr_box.hide()
            layout.addWidget(self.qr_box)

            buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            buttons.accepted.connect(self.confirm)
            buttons.rejected.connect(self.reject)
            layout.addWidget(buttons)
            self.refresh_change()

        def _confirm_transfer_checkbox(self, checked: bool) -> None:
            """Checkbox เป็นหลักฐานการตรวจเงิน ส่วนปุ่ม OK เป็น action ออกบิล"""
            if checked and self.payment_method == "transfer":
                self.transfer_account_last4.setFocus()

        def set_payment_method(self, method: str) -> None:
            if method == "transfer" and not self.qr_config.get("merchant_ref"):
                QMessageBox.warning(self, "ยังไม่ได้ตั้ง QR", "ให้ IT ตั้งบัญชี PromptPay ใน ERP แล้ว Sync เครื่อง POS ก่อน")
                self.cash_method.setChecked(True)
                return
            self.payment_method = method
            transfer = method == "transfer"
            self.cash_label.setVisible(not transfer)
            self.amount.setVisible(not transfer)
            self.quick_host.setVisible(not transfer)
            self.transfer_account_label.setVisible(transfer)
            self.transfer_account_last4.setVisible(transfer)
            self.qr_box.setVisible(transfer)
            if transfer:
                try:
                    self.qr_payload = promptpay_payload(
                        str(self.qr_config["merchant_ref"]), self.order.grand_total()
                    )
                    self.qr_image.setPixmap(_qr_pixmap(self.qr_payload, 250))
                except (ValueError, RuntimeError) as error:
                    QMessageBox.warning(self, "สร้าง QR ไม่สำเร็จ", str(error))
                    self.payment_method = "cash"
                    self.cash_method.setChecked(True)
                    self.set_payment_method("cash")
                    return
                account = " · ".join(filter(None, [
                    self.qr_config.get("bank_name"), self.qr_config.get("account_name"),
                ]))
                self.qr_account.setText(
                    f"สแกนชำระ {self.order.grand_total():,.2f} บาท\n{account or self.qr_config.get('name', 'PromptPay')}"
                )
                self.change.setText("รอตรวจสอบเงินเข้า")
                self.change.setStyleSheet("font-size:18px;font-weight:700;color:%s;" % PALETTE["warning_ink"])
            else:
                self.qr_payload = None
                self.transfer_confirmed.setChecked(False)
                self.refresh_change()

        def tendered(self) -> Decimal:
            if self.payment_method == "transfer":
                return self.order.grand_total()
            try:
                return money(self.amount.text() or "0")
            except (InvalidOperation, ValueError):
                return Decimal("0")

        def refresh_change(self):
            paid = self.tendered()
            if paid < self.order.grand_total():
                self.change.setText(f"ยังขาดอีก {self.order.grand_total() - paid:,.2f} บาท")
                self.change.setStyleSheet("font-size:18px;font-weight:700;color:%s;" % PALETTE["danger"])
            else:
                self.change.setText(f"เงินทอน {self.order.change_for(paid):,.2f} บาท")
                self.change.setStyleSheet("font-size:18px;font-weight:700;color:%s;" % PALETTE["success"])

        def confirm(self):
            if self.payment_method == "transfer":
                if not self.transfer_confirmed.isChecked():
                    QMessageBox.warning(self, "ยังไม่ยืนยันเงินเข้า", "ตรวจรายการเงินเข้าก่อน แล้วทำเครื่องหมายยืนยัน")
                    return
                if not re.fullmatch(r"\d{4}", self.transfer_account_last4.text().strip()):
                    QMessageBox.warning(self, "ข้อมูลโอนไม่ครบ", "กรอกเลขท้ายบัญชีผู้โอนให้ครบ 4 หลัก")
                    self.transfer_account_last4.setFocus()
                    return
            if self.tendered() < self.order.grand_total():
                QMessageBox.warning(self, "ยอดชำระไม่พอ", "รับเงินมาน้อยกว่ายอดที่ต้องชำระ")
                return
            self.accept()

    class SettingsDialog(QDialog):
        """ตั้งค่าเฉพาะเครื่องนี้ — ไม่ถูกทับตอน sync แคตตาล็อกจาก ERP"""

        def __init__(self, parent, sample_sale_id: int | None):
            super().__init__(parent)
            self.sample_sale_id = sample_sale_id
            self.setWindowTitle("ตั้งค่า POS")
            self.setWindowFlag(Qt.WindowCloseButtonHint, True)
            self.setMinimumSize(860, 560)
            self.resize(960, 620)

            outer = QVBoxLayout(self)
            outer.setContentsMargins(0, 0, 0, 0)
            outer.setSpacing(0)
            outer.addWidget(self.brand_bar())

            shell = QHBoxLayout()
            shell.setContentsMargins(0, 0, 0, 0)
            shell.setSpacing(0)
            outer.addLayout(shell, 1)

            self.pages = QVBoxLayout()
            self.pages.setContentsMargins(0, 12, 0, 12)
            self.pages.setSpacing(2)
            menu = QWidget()
            menu.setObjectName("card")
            menu.setLayout(self.pages)
            menu.setFixedWidth(255)
            shell.addWidget(menu)

            self.body = QVBoxLayout()
            self.body.setContentsMargins(20, 18, 20, 18)
            body_host = QWidget()
            body_host.setLayout(self.body)
            shell.addWidget(body_host, 1)
            footer = QHBoxLayout()
            footer.addStretch(1)
            close_button = QPushButton("× ปิดหน้าต่าง")
            close_button.setToolTip("ปิดหน้าต่างตั้งค่า")
            close_button.clicked.connect(self.reject)
            footer.addWidget(close_button)
            outer.addLayout(footer)

            self.sections = {
                "สถานะเครื่อง": self.status_section,
                "ผูกเครื่องกับ ERP": self.pairing_section,
                "เครื่องพิมพ์และใบเสร็จ": self.printer_section,
                "เครื่องชั่ง / Barcode": self.scale_section,
                "สำรองฐานข้อมูล": self.backup_section,
                "งานพิมพ์ล่าสุด": self.queue_section,
            }
            heading = QLabel("ตั้งค่า POS")
            heading.setObjectName("cardHint")
            heading.setContentsMargins(16, 4, 12, 8)
            self.pages.addWidget(heading)

            group = QButtonGroup(self)
            for index, name in enumerate(self.sections):
                button = QPushButton(name)
                button.setObjectName("navItem")
                button.setCheckable(True)
                button.setChecked(index == 0)
                button.clicked.connect(lambda _, value=name: self.show_section(value))
                group.addButton(button)
                self.pages.addWidget(button)
            self.pages.addStretch(1)
            note = QLabel("การตั้งค่าอุปกรณ์เป็น local เฉพาะเครื่องนี้\nไม่ถูกทับด้วย sync ERP")
            note.setObjectName("muted")
            note.setContentsMargins(16, 0, 12, 8)
            note.setWordWrap(True)
            self.pages.addWidget(note)

            paired = data_dir is not None and load_device_config(data_dir) is not None
            self.show_section("สถานะเครื่อง" if paired else "ผูกเครื่องกับ ERP")

        def brand_bar(self) -> QWidget:
            bar = QWidget()
            bar.setObjectName("brandBar")
            layout = QHBoxLayout(bar)
            layout.setContentsMargins(18, 0, 18, 0)
            mark = QLabel("★")
            mark.setObjectName("brandMark")
            name = QLabel("JET POS")
            name.setObjectName("brandName")
            current = self.current_status()
            right = QLabel(f"{current.branch} · {current.terminal} · ตั้งค่าเครื่องนี้")
            right.setObjectName("brandRight")
            close_button = QToolButton()
            close_button.setObjectName("dialogClose")
            close_button.setText("×")
            close_button.setToolTip("ปิดหน้าต่างตั้งค่า")
            close_button.setAutoRaise(True)
            close_button.clicked.connect(self.reject)
            layout.addWidget(mark)
            layout.addWidget(name)
            layout.addStretch(1)
            layout.addWidget(right)
            layout.addWidget(close_button)
            return bar

        def show_section(self, name: str) -> None:
            while self.body.count():
                item = self.body.takeAt(0)
                widget = item.widget()
                if widget:
                    # ซ่อนและถอดออกทันที ไม่งั้นหัวข้อเก่าค้างซ้อนอยู่จนกว่า deleteLater จะทำงาน
                    widget.hide()
                    widget.setParent(None)
                    widget.deleteLater()

            title = QLabel(name)
            title.setObjectName("cardTitle")
            self.body.addWidget(title)

            hint = QLabel(SECTION_HINTS.get(name, ""))
            hint.setObjectName("cardHint")
            self.body.addWidget(hint)

            card = QWidget()
            card.setObjectName("card")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(20, 20, 20, 20)
            card_layout.addWidget(self.sections[name]())
            # จอเล็กเลื่อนดูได้ ไม่ให้ปุ่มทับเนื้อหา
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            scroll.setWidget(card)
            self.body.addWidget(scroll, 1)

        def current_status(self) -> "device_status.DeviceStatus":
            config = load_device_config(data_dir) if data_dir is not None else None
            if online is not None:
                connected = bool(getattr(online.worker, "online", online.online))
                error = getattr(online.worker, "last_error", "") or online.error or ""
            else:
                connected, error = False, ""
            return device_status.collect(service.db, server_url=config.server_url if config else "",
                                         online=connected, error=error, paired=config is not None)

        def status_section(self) -> QWidget:
            box = QWidget()
            outer = QVBoxLayout(box)
            outer.setSpacing(12)
            status = self.current_status()

            # แถบสรุปบรรทัดเดียว อ่านจบรู้เลยว่าต้องทำอะไร
            bg, fg = STATUS_COLORS[status.level]
            banner = QLabel(status.headline)
            banner.setWordWrap(True)
            banner.setStyleSheet(f"background:{bg};color:{fg};font-size:16px;font-weight:800;padding:12px 14px;border-radius:7px")
            outer.addWidget(banner)

            # สองคอลัมน์ ให้ทั้งหน้าพอดีจอเครื่องแคชเชียร์โดยไม่ต้องเลื่อน
            identity = QGridLayout()
            identity.setHorizontalSpacing(14)
            identity.setVerticalSpacing(6)
            pairs = [
                ("สาขา", status.branch), ("รหัสเครื่อง", status.terminal),
                ("ERP", status.server_url), ("VAT", f"{service.vat_rate():g}%"),
                ("บิลรอส่ง", f"{status.pending_sales} ใบ"), ("ERP ไม่รับบิล", f"{status.review_sales} ใบ"),
            ]
            for index, (label, value) in enumerate(pairs):
                caption = QLabel(label)
                caption.setObjectName("muted")
                identity.addWidget(caption, index // 2, (index % 2) * 2)
                identity.addWidget(QLabel(value), index // 2, (index % 2) * 2 + 1)
            identity.setColumnStretch(1, 1)
            identity.setColumnStretch(3, 1)
            outer.addLayout(identity)
            if status.error and status.level != "ok":
                detail = QLabel(f"รายละเอียด: {status.error}")
                detail.setWordWrap(True)
                detail.setObjectName("muted")
                outer.addWidget(detail)

            table = QTableWidget(len(status.datasets), 2)
            table.setHorizontalHeaderLabels(["ข้อมูล", "sync ล่าสุด"])
            table.verticalHeader().setVisible(False)
            for row, dataset in enumerate(status.datasets):
                name = QTableWidgetItem(f"{DATASET_ICONS[dataset.state]}  {dataset.label}")
                name.setForeground(QColor(DATASET_COLORS[dataset.state]))
                table.setItem(row, 0, name)
                table.setItem(row, 1, QTableWidgetItem(dataset.detail))
            table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
            table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
            table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            table.resizeRowsToContents()
            # สูงพอให้เห็นครบทุกชุดโดยไม่ต้องเลื่อน
            table.setFixedHeight(table.horizontalHeader().sizeHint().height()
                                 + sum(table.rowHeight(r) for r in range(table.rowCount())) + 4)
            outer.addWidget(table)

            review_rows = SyncService(service.db, None).review_sales()
            if review_rows:
                review = QLabel("บิลที่ ERP ไม่รับ:\n" + "\n".join(
                    f"{row['document_no']}: {row['last_error'] or '-'}" for row in review_rows[:5]))
                review.setWordWrap(True)
                review.setStyleSheet("color:#9a5b00;font-weight:600")
                outer.addWidget(review)

            actions = QHBoxLayout()
            sync_now = QPushButton("Sync ตอนนี้")
            sync_now.setObjectName("primary")
            sync_now.clicked.connect(self.test_connection_and_sync)
            actions.addWidget(sync_now)
            if review_rows:
                resend = QPushButton(f"ส่งบิลค้างใหม่ ({len(review_rows)})")
                resend.setToolTip("กดหลังแก้ต้นเหตุบน ERP แล้ว เช่น เปิดกะหรือแก้ราคา")
                resend.clicked.connect(self.resend_review_sales)
                actions.addWidget(resend)
            logs = QPushButton("ดูบันทึก")
            logs.clicked.connect(self.show_sync_logs)
            actions.addWidget(logs)
            actions.addStretch(1)
            outer.addLayout(actions)
            outer.addStretch(1)
            return box

        def pairing_section(self) -> QWidget:
            box = QWidget()
            outer = QVBoxLayout(box)
            if data_dir is None:
                outer.addWidget(QLabel("ไม่พบโฟลเดอร์ข้อมูล POS"))
                return box
            steps = QLabel(
                "1. ที่ ERP: POS / หน้าร้าน → จัดการเครื่อง POS → กด เพิ่มเครื่อง ที่สาขานี้\n"
                "2. คัดลอก Token ที่ขึ้นบนสุดของหน้า\n"
                "3. วางด้านล่าง แล้วกด ทดสอบและบันทึก"
            )
            steps.setWordWrap(True)
            outer.addWidget(steps)
            form = QFormLayout()
            current = load_device_config(data_dir)
            self.server_url = QLineEdit(current.server_url if current else "https://erp.popstarcenter.com")
            self.server_url.setPlaceholderText("https://erp.popstarcenter.com")
            self.device_token = QLineEdit(current.device_token if current else "")
            self.device_token.setPlaceholderText("วาง Token ที่คัดลอกจาก ERP")
            self.device_token.setEchoMode(QLineEdit.Password)
            show = QCheckBox("แสดง Token")
            show.toggled.connect(lambda on: self.device_token.setEchoMode(QLineEdit.Normal if on else QLineEdit.Password))
            form.addRow("ที่อยู่ ERP", self.server_url)
            form.addRow("Token", self.device_token)
            form.addRow("", show)
            outer.addLayout(form)
            save = QPushButton("ทดสอบและบันทึก")
            save.setObjectName("primary")
            save.clicked.connect(self.save_pairing)
            outer.addWidget(save)
            note = QLabel("เปลี่ยน Token เมื่อ ERP ออก Token ใหม่ให้เครื่องนี้ · ไม่ต้องรีเซ็ต PIN พนักงาน")
            note.setObjectName("muted")
            note.setWordWrap(True)
            outer.addWidget(note)
            outer.addStretch(1)
            return box

        def printer_section(self) -> QWidget:
            box = QWidget()
            outer = QHBoxLayout(box)

            left = QWidget()
            form = QFormLayout(left)
            self.profile_name = QLineEdit(f"เคาน์เตอร์ {self.current_status().terminal}")
            self.driver = QComboBox()
            self.driver.addItems(["EPSON ESC/POS", "STAR TSP100", "Generic ESC/POS", "Mock printer"])
            self.connection = QComboBox()
            self.connection.addItems(["USB", "Serial (COM)", "Network (IP)"])
            self.address = QLineEdit("USB001")
            self.windows_printer = QComboBox()
            self.windows_printer.addItem("ยังไม่เลือกเครื่องพิมพ์ Windows", "")
            self._load_windows_printers()
            self.windows_printer.currentIndexChanged.connect(self._select_windows_printer)
            self.paper = QComboBox()
            self.paper.addItems(["80 mm", "58 mm"])
            self.paper.currentIndexChanged.connect(self.refresh_preview)
            self.drawer = QComboBox()
            self.drawer.addItems(["เปิดเมื่อรับเงินสด", "ไม่เปิด"])
            for field in (self.profile_name, self.driver, self.windows_printer, self.connection, self.address, self.paper, self.drawer):
                field.setMinimumWidth(160)
            self.windows_printer.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            self.windows_printer.setMinimumContentsLength(14)
            form.addRow("ชื่อโปรไฟล์", self.profile_name)
            form.addRow("รุ่น/Driver", self.driver)
            form.addRow("เครื่องพิมพ์ที่ติดตั้งใน Windows", self.windows_printer)
            form.addRow("การเชื่อมต่อ", self.connection)
            form.addRow("Port / Address", self.address)
            form.addRow("หน้ากระดาษ", self.paper)
            form.addRow("ลิ้นชักเงินสด", self.drawer)

            actions = QHBoxLayout()
            test = QPushButton("ทดสอบพิมพ์")
            test.clicked.connect(self.test_print)
            save = QPushButton("บันทึกโปรไฟล์เครื่องพิมพ์")
            save.setObjectName("primary")
            save.clicked.connect(self.save_printer)
            actions.addWidget(test)
            actions.addWidget(save)
            form.addRow(actions)
            outer.addWidget(left, 1)

            right = QWidget()
            right.setMinimumWidth(0)
            preview_layout = QVBoxLayout(right)
            caption = QLabel("ตัวอย่างก่อนพิมพ์ · 80mm")
            caption.setObjectName("cardHint")
            preview_layout.addWidget(caption)

            background = QWidget()
            background.setObjectName("receiptBg")
            background_layout = QVBoxLayout(background)
            background_layout.setContentsMargins(22, 22, 22, 22)
            self.preview = QLabel()
            self.preview.setObjectName("receiptPaper")
            self.preview.setAlignment(Qt.AlignTop)
            # ห่อบรรทัดได้ ไม่งั้นข้อความยาวดันหน้าต่างกว้างจนตัวอย่างล้นขอบ
            self.preview.setWordWrap(True)
            background_layout.addWidget(self.preview)
            background_layout.addStretch(1)
            preview_layout.addWidget(background, 1)
            outer.addWidget(right, 1)

            self.refresh_preview()
            return box

        def refresh_preview(self) -> None:
            if self.sample_sale_id is None:
                self.preview.setText("ยังไม่มีบิลให้ดูตัวอย่าง — ขายหนึ่งบิลก่อน")
                return
            self.preview.setText(receipt_for(service.db, self.sample_sale_id))

        def _load_windows_printers(self) -> None:
            selected = SettingsService(service.db).get_device_setting("windows_printer_queue", "")
            for printer_name in installed_printer_names():
                self.windows_printer.addItem(printer_name, printer_name)
            index = self.windows_printer.findData(selected)
            if index >= 0:
                self.windows_printer.setCurrentIndex(index)

        def _select_windows_printer(self) -> None:
            printer_name = str(self.windows_printer.currentData() or "")
            if printer_name:
                self.address.setText(printer_name)

        def test_print(self) -> None:
            printer_name = str(self.windows_printer.currentData() or "")
            if not printer_name:
                QMessageBox.warning(self, "ยังไม่ได้เลือกเครื่องพิมพ์", "เลือก printer ที่ Windows ติดตั้งก่อนทดสอบพิมพ์")
                return
            text = receipt_for(service.db, self.sample_sale_id) if self.sample_sale_id else "JET POS\nทดสอบเครื่องพิมพ์\n"
            try:
                print_text_to_windows_queue(
                    text, printer_name, paper_width_mm=active_paper_width(service.db)
                )
            except Exception as error:
                QMessageBox.critical(self, "ส่งงานพิมพ์ไม่สำเร็จ", str(error))
                return
            QMessageBox.information(self, "ทดสอบพิมพ์", f"ส่งใบเสร็จตัวอย่างไปที่ {printer_name} แล้ว")

        def save_printer(self) -> None:
            drivers = ["EPSON_ESC_POS", "STAR", "GENERIC_ESC_POS", "MOCK"]
            profile_name = self.profile_name.text().strip()
            if not profile_name:
                QMessageBox.warning(self, "บันทึกไม่ได้", "กรุณาระบุชื่อโปรไฟล์เครื่องพิมพ์")
                return
            try:
                SettingsService(service.db).save_printer_profile(PrinterProfile(
                    name=profile_name,
                    driver_type=drivers[self.driver.currentIndex()],
                    connection_type=["USB", "SERIAL", "NETWORK"][self.connection.currentIndex()],
                    address=self.address.text().strip() or None,
                    paper_width_mm=80 if self.paper.currentIndex() == 0 else 58,
                    open_drawer=self.drawer.currentIndex() == 0,
                ))
                SettingsService(service.db).set_device_setting(
                    "windows_printer_queue", str(self.windows_printer.currentData() or "")
                )
                SettingsService(service.db).set_device_setting(
                    "cash_drawer_enabled", "1" if self.drawer.currentIndex() == 0 else "0"
                )
            except Exception as error:
                QMessageBox.critical(self, "บันทึกไม่ได้", str(error))
                return
            QMessageBox.information(self, "บันทึกแล้ว", f"บันทึกโปรไฟล์ {profile_name} แล้ว")

        def scale_section(self) -> QWidget:
            box = QWidget()
            layout = QVBoxLayout(box)
            profiles = load_scale_profiles(service.db)
            if not profiles:
                layout.addWidget(QLabel("ยังไม่ได้รับรูปแบบป้ายเครื่องชั่งจาก ERP — sync ก่อนขายสินค้าชั่ง"))
                return box
            table = QTableWidget(len(profiles), 5)
            table.setHorizontalHeaderLabels(["รหัส", "ขึ้นต้น", "PLU", "มูลค่า", "check digit"])
            for row, profile in enumerate(profiles):
                for column, value in enumerate([
                    profile["code"], profile["prefix"], profile["plu_length"],
                    f"{profile['value_length']} ({profile['value_type']})", profile["check_digit"],
                ]):
                    table.setItem(row, column, QTableWidgetItem(str(value)))
            table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            layout.addWidget(QLabel("รูปแบบป้ายมาจาก ERP เครื่องนี้ไม่เดารูปแบบเอง"))
            layout.addWidget(table)
            return box

        def resend_review_sales(self) -> None:
            count = SyncService(service.db, None).requeue_review_sales()
            if online is not None and hasattr(online.worker, "wake"):
                online.worker.wake()
            QMessageBox.information(self, "ส่งบิลใหม่", f"นำบิล {count} ใบกลับเข้าคิว ระบบจะส่งขึ้น ERP ในรอบถัดไป")

        def test_connection_and_sync(self) -> None:
            if online is None:
                QMessageBox.warning(self, "ยังไม่ผูก ERP", "ไปที่ ผูกเครื่องกับ ERP แล้ววาง Token ก่อน")
                return
            try:
                profile = online.provisioning.ping()
                branch_id = int(profile.get("branch_id") or online.branch_id or 0)
                result = online.provisioning.pull_cashiers(branch_id)
                online.online = True
                online.worker.online = True
                online.worker.last_error = ""
                # ให้ worker ดึงสินค้า/ราคาใหม่ทั้งชุดแล้วส่งคิวที่ค้างในรอบถัดไปทันที
                online.worker.needs_down_sync = True
                online.worker.wake()
                QMessageBox.information(
                    self,
                    "เชื่อม ERP ได้",
                    f"สาขา: {profile.get('branch_name', '-')}\n"
                    f"อัปเดตคนขาย {result['upserted']} คน\n"
                    "กำลังดึงสินค้า/ราคา และส่งบิลค้างในเบื้องหลัง",
                )
                self.show_section("สถานะเครื่อง")
            except Exception as error:
                online.online = False
                online.worker.online = False
                online.worker.last_error = str(error)
                QMessageBox.warning(self, "เชื่อม ERP ไม่ได้", f"{error}\n\nตรวจเน็ต หรือไปที่ ผูกเครื่องกับ ERP เพื่อวาง Token ใหม่")
                self.show_section("สถานะเครื่อง")

        def show_sync_logs(self) -> None:
            rows = service.db.execute(
                "SELECT direction, status, message, created_at FROM sync_logs ORDER BY id DESC LIMIT 20"
            ).fetchall()
            auth_pending = service.db.execute("SELECT count(*) FROM auth_events_outbox WHERE synced = 0").fetchone()[0]
            text = "\n".join(f"{row['created_at']} · {row['direction']} · {row['status']} · {row['message'] or '-'}" for row in rows)
            QMessageBox.information(self, "บันทึกการเชื่อมต่อ", f"Audit รอส่ง: {auth_pending}\n\n{text or 'ยังไม่มีบันทึก'}")

        def save_pairing(self) -> None:
            url = normalize_server_url(self.server_url.text())
            token = self.device_token.text().strip()
            if not url or not token:
                QMessageBox.warning(self, "ข้อมูลไม่ครบ", "กรอกที่อยู่ ERP และ device token ให้ครบ")
                return
            insecure = url.startswith("http://")  # ยอม http เฉพาะ IP/แลบที่ผู้ใช้ตั้งใจ
            # ทดสอบกับ ERP ก่อนบันทึก — Token ผิดจะไม่ทับค่าที่ใช้งานได้อยู่
            try:
                profile = LaravelPosClient(url, token, allow_insecure=insecure).get("/api/pos/ping")
                if not profile.get("success", False):
                    raise RuntimeError(profile.get("message", "ERP ไม่ยืนยันเครื่องนี้"))
            except Exception as error:
                QMessageBox.warning(self, "เชื่อม ERP ไม่ได้", f"{error}\n\nตรวจว่า Token คัดลอกครบ และที่อยู่ ERP ถูกต้อง")
                return
            try:
                save_device_config(data_dir, DeviceConfig(server_url=url, device_token=token, allow_insecure=insecure))
            except Exception as error:
                QMessageBox.critical(self, "บันทึกไม่สำเร็จ", str(error))
                return
            QMessageBox.information(
                self, "ผูกเครื่องแล้ว",
                f"สาขา: {profile.get('branch_name', '-')}\nเครื่อง: {(profile.get('device') or {}).get('terminal_code', '-')}\n\n"
                "ปิดและเปิด POS ใหม่เพื่อ sync ข้อมูลของสาขานี้",
            )
            self.accept()

        def backup_section(self) -> QWidget:
            box = QWidget()
            layout = QVBoxLayout(box)
            layout.addWidget(QLabel("สำรอง SQLite เป็นไฟล์เดียวที่กู้คืนได้จริง โดยไม่แตะยอดขายหรือคิวที่ค้าง"))
            backup = QPushButton("สำรองฐานข้อมูลเครื่องนี้")
            backup.setObjectName("primary")
            backup.clicked.connect(self.backup_database)
            layout.addWidget(backup)
            return box

        def backup_database(self) -> None:
            if data_dir is None:
                QMessageBox.warning(self, "สำรองไม่ได้", "ไม่พบโฟลเดอร์ข้อมูล POS")
                return
            backup_dir = data_dir / "backups"
            backup_dir.mkdir(parents=True, exist_ok=True)
            path = backup_dir / f"pos-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.sqlite"
            try:
                target = sqlite3.connect(path)
                service.db.backup(target)
                target.close()
            except Exception as error:
                QMessageBox.warning(self, "สำรองไม่สำเร็จ", str(error))
                return
            QMessageBox.information(self, "สำรองแล้ว", f"บันทึกฐานข้อมูลไว้ที่\n{path}")

        def queue_section(self) -> QWidget:
            box = QWidget()
            layout = QVBoxLayout(box)
            jobs = service.db.execute(
                """SELECT s.document_no, p.status, p.attempts FROM print_jobs p
                JOIN sales s ON s.id = p.sale_id ORDER BY p.id DESC LIMIT 30"""
            ).fetchall()
            if not jobs:
                layout.addWidget(QLabel("ยังไม่มีงานพิมพ์"))
                return box
            table = QTableWidget(len(jobs), 3)
            table.setHorizontalHeaderLabels(["เลขที่บิล", "สถานะ", "ครั้งที่พยายาม"])
            for row, job in enumerate(jobs):
                for column, value in enumerate([job["document_no"], job["status"], job["attempts"]]):
                    table.setItem(row, column, QTableWidgetItem(str(value)))
            table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            layout.addWidget(table)
            return box

    class AdminAuthDialog(QDialog):
        def __init__(self, parent):
            super().__init__(parent)
            self.setWindowTitle("ยืนยันผู้ดูแลก่อนตั้งค่า POS")
            self.setMinimumWidth(390)
            layout = QVBoxLayout(self)
            hint = QLabel("เมนูตั้งค่าใช้ได้เฉพาะผู้ดูแลที่มีสิทธิ์ตั้งค่า POS")
            hint.setWordWrap(True)
            layout.addWidget(hint)
            form = QFormLayout()
            self.username = QLineEdit()
            self.username.setPlaceholderText("username / email / เบอร์โทร")
            self.password = QLineEdit()
            self.password.setEchoMode(QLineEdit.Password)
            self.password.setPlaceholderText("รหัสผ่าน ERP")
            form.addRow("ผู้ดูแล", self.username)
            form.addRow("รหัสผ่าน", self.password)
            layout.addLayout(form)
            buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            buttons.button(QDialogButtonBox.Ok).setText("ยืนยัน")
            buttons.accepted.connect(self.authorize)
            buttons.rejected.connect(self.reject)
            self.password.returnPressed.connect(self.authorize)
            layout.addWidget(buttons)

        def authorize(self):
            try:
                online.provisioning.authorize_admin(
                    self.username.text().strip(), self.password.text()
                )
            except Exception as error:
                QMessageBox.warning(self, "ยืนยันไม่สำเร็จ", str(error))
                return
            self.accept()

    class PosWindow(QMainWindow):
        def __init__(self, cashier=None):
            super().__init__()
            self.cashier = cashier
            self.order = Order()
            self.category = ALL_CATEGORIES
            self.shift_id: int | None = None
            self.opening_cash: Decimal | None = None
            self.last_sale_id: int | None = None
            self._product_columns: int | None = None
            self.layout_runtime = layout_runtime
            layout_version = layout_config.get("layout_version", layout_config.get("version", 1))
            self.setWindowTitle(f"JET POS v{APP_VERSION} — พร้อมใช้งาน · Layout {layout_version}")
            self.setStyleSheet(runtime_style)
            self.settings_shortcut = QShortcut(QKeySequence("Ctrl+Alt+S"), self)
            self.settings_shortcut.activated.connect(self.open_settings)

            root = QWidget()
            shell = QVBoxLayout(root)
            shell.setContentsMargins(0, 0, 0, 0)
            shell.setSpacing(0)
            shell.addWidget(self.build_runtime_topbar())
            columns = QHBoxLayout()
            columns.setContentsMargins(0, 0, 0, 0)
            columns.setSpacing(0)
            order_panel = self.build_order_panel()
            product_panel = self.build_product_panel()
            # The web designer controls pane order, while the splitter keeps both
            # panes usable on 14-15 inch POS screens instead of squeezing buttons.
            order_x = self._layout_x("cart", 8)
            product_x = self._layout_x("product_grid", 1)
            splitter = QSplitter(Qt.Horizontal)
            splitter.setObjectName("primarySplitter")
            splitter.setChildrenCollapsible(False)
            splitter.setHandleWidth(6)
            if order_x < product_x:
                first, second = order_panel, product_panel
                first.setMinimumWidth(360)
                second.setMinimumWidth(360)
            else:
                first, second = product_panel, order_panel
                first.setMinimumWidth(360)
                second.setMinimumWidth(360)
            splitter.addWidget(first)
            splitter.addWidget(second)
            # Keep the same product/cart ratio as the Web POS. The designer owns
            # the ratio; the minimum widths above only protect touch controls.
            first_is_product = first is product_panel
            first_ratio = layout_runtime["product_width"] if first_is_product else layout_runtime["cart_width"]
            second_ratio = layout_runtime["cart_width"] if first_is_product else layout_runtime["product_width"]
            splitter.setStretchFactor(0, first_ratio)
            splitter.setStretchFactor(1, second_ratio)
            splitter.setSizes([first_ratio * 10, second_ratio * 10])
            self.primary_splitter = splitter
            columns.addWidget(splitter)
            shell.addLayout(columns, 1)
            self.setCentralWidget(root)

            self.refresh_products()
            self.refresh_order()
            # ราคาที่มีผลตามเวลาอาจเปลี่ยนระหว่างเปิดโปรแกรม จึงวาดปุ่มสินค้า
            # ใหม่เป็นระยะโดยใช้ clock ที่ sync จาก ERP ไม่ต้อง build รุ่นใหม่
            self.price_timer = QTimer(self)
            self.price_timer.timeout.connect(self.refresh_products)
            self.price_timer.start(30000)

        def resizeEvent(self, event) -> None:
            """Keep the working area usable on common 14-15 inch POS screens."""
            super().resizeEvent(event)
            compact = self.width() <= 1450 or self.height() <= 900
            mode_changed = self.property("compact") != compact
            if mode_changed:
                self.setProperty("compact", compact)
                self.style().unpolish(self)
                self.style().polish(self)

            columns = self._product_columns_for_width()
            viewport = getattr(self, "product_scroll", None)
            view_size = (
                viewport.viewport().width(), viewport.viewport().height()
            ) if viewport is not None else None
            size_changed = getattr(self, "_product_view_size", None) != view_size
            if mode_changed or columns != self._product_columns or size_changed:
                self._product_view_size = view_size
                self.refresh_products()

        def build_runtime_topbar(self) -> QWidget:
            """Compact context bar matching the Web POS and honoring designer toggles."""
            bar = QWidget()
            bar.setObjectName("brandBar")
            layout = QHBoxLayout(bar)
            layout.setContentsMargins(10, 4, 10, 4)
            layout.setSpacing(6)

            name = QLabel("PopCentral Web POS")
            name.setObjectName("brandName")
            layout.addWidget(name)

            branch_name = (online.profile.get("branch_name") if online is not None else None) or service._setting("branch_name") or f"สาขา {branch_id}"
            context = [
                ("show_branch", "สาขา", branch_name),
                ("show_terminal", "เครื่อง", terminal_id),
                ("show_seller", "คนขาย", "ยังไม่เลือก"),
                ("show_shift", "กะ", "ยังไม่เปิดกะ"),
            ]
            self.runtime_context = {}
            for key, label, value in context:
                chip = QLabel(f"{label} {value}")
                chip.setObjectName("runtimeChip")
                chip.setProperty("contextKey", key)
                chip.setVisible(bool(layout_runtime.get(key, True)))
                layout.addWidget(chip)
                self.runtime_context[key] = chip

            layout.addStretch(1)

            self.auth_button = QPushButton("เลือกคนขายแล้ว")
            self.auth_button.setObjectName("headerAction")
            self.auth_button.setToolTip("เลือกคนขายและเปิดกะขาย")
            self.auth_button.clicked.connect(self.ensure_sale_session)
            layout.addWidget(self.auth_button)

            # ปุ่มใหญ่มีคำกำกับ — เดิมเป็น ⚙ กว้าง 36px กดด้วยนิ้วบนจอสัมผัสยาก
            self.settings_button = QPushButton("ตั้งค่า / กะ ▾")
            self.settings_button.setObjectName("menuAction")
            self.settings_button.setMinimumSize(132, 40)
            self.settings_button.setToolTip("ตั้งค่า POS · ยอดวันนี้ · เงินสด · ปิดกะ (Ctrl+Alt+S เปิดตั้งค่า)")
            settings_menu = QMenu(self.settings_button)
            settings_menu.setObjectName("bigMenu")
            settings_menu.addAction("ตั้งค่า POS", self.open_settings)
            settings_menu.addSeparator()
            settings_menu.addAction("ยอดวันนี้", self.show_daily_sales)
            settings_menu.addAction("เงินสด", self.record_cash_movement)
            settings_menu.addAction("ปิดกะ", self.close_current_shift)
            self.settings_button.setMenu(settings_menu)
            layout.addWidget(self.settings_button)
            return bar

        def refresh_runtime_context(self) -> None:
            """Refresh small context chips after selecting a cashier or closing a shift."""
            if not getattr(self, "runtime_context", None):
                return
            cashier_name = self.cashier["name"] if self.cashier is not None else "ยังไม่เลือก"
            shift_text = f"เปิดอยู่ #{self.shift_id}" if self.shift_id is not None else "ยังไม่เปิดกะ"
            self.runtime_context["show_seller"].setText(f"คนขาย {cashier_name}")
            self.runtime_context["show_shift"].setText(f"กะ {shift_text}")
            self.runtime_context["show_shift"].setProperty("shiftOpen", "true" if self.shift_id is not None else "false")
            self.runtime_context["show_shift"].style().unpolish(self.runtime_context["show_shift"])
            self.runtime_context["show_shift"].style().polish(self.runtime_context["show_shift"])
            if getattr(self, "auth_button", None) is not None:
                self.auth_button.setText(
                    f"คนขาย: {cashier_name}" if self.cashier is not None else "เลือกคนขายแล้ว"
                )

        # ---------- พื้นที่บิล ----------

        def build_order_panel(self) -> QWidget:
            panel = QWidget()
            panel.setObjectName("orderPanel")
            layout = QVBoxLayout(panel)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)

            head = QWidget()
            head.setObjectName("orderHead")
            head_layout = QVBoxLayout(head)
            head_layout.setContentsMargins(10, 6, 10, 6)
            head_layout.setSpacing(4)
            title_row = QHBoxLayout()
            title = QLabel("รายการขาย")
            title_row.addWidget(title)
            title_row.addStretch(1)
            clear_header = QPushButton("ล้างรายการ")
            clear_header.setObjectName("headerAction")
            clear_header.clicked.connect(self.clear_order)
            title_row.addWidget(clear_header)
            head_layout.addLayout(title_row)

            self.cashier_label = QLabel(f"รายการขาย · ยังไม่ได้เริ่มขาย · v{APP_VERSION}")
            self.cashier_label.setWordWrap(True)
            self.cashier_label.setVisible(False)
            head_layout.addWidget(self.cashier_label)
            layout.addWidget(head)

            self.table = QTableWidget(0, 4)
            self.table.setHorizontalHeaderLabels(["สินค้า", "จำนวน", "ราคา", "รวม"])
            self.table.verticalHeader().setVisible(False)
            self.table.setSelectionBehavior(QTableWidget.SelectRows)
            self.table.setEditTriggers(QTableWidget.NoEditTriggers)
            self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
            for column in (1, 2, 3):
                self.table.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeToContents)
            self.table.itemSelectionChanged.connect(self.on_line_selected)
            layout.addWidget(self.table, 1)

            totals = QWidget()
            totals.setObjectName("totalBox")
            totals_layout = QVBoxLayout(totals)
            self.subtotal_label = QLabel()
            self.subtotal_label.setObjectName("totalLabel")
            self.vat_label = QLabel()
            self.vat_label.setObjectName("vatLine")
            self.grand_label = QLabel()
            self.grand_label.setObjectName("grandTotal")
            self.grand_label.setAlignment(Qt.AlignRight)
            totals_layout.addWidget(self.subtotal_label)
            totals_layout.addWidget(self.vat_label)
            totals_layout.addWidget(self.grand_label)
            layout.addWidget(totals)

            layout.addWidget(self.build_numpad())

            self.status = QLabel()
            self.status.setObjectName("statusBar")
            layout.addWidget(self.status)
            return panel

        def _layout_x(self, component_type: str, fallback: int) -> int:
            return next((int(item.get("x", fallback)) for item in layout_config.get("components", [])
                         if item.get("type") == component_type), fallback)

        def build_numpad(self) -> QWidget:
            box = QWidget()
            box.setObjectName("saleKeypad")
            grid = QGridLayout(box)
            grid.setSpacing(3)

            self.mode_group = QButtonGroup(box)
            for column, (mode, label) in enumerate([(QTY, "จำนวน"), (PRICE, "ราคา"), (DISCOUNT, "ส่วนลด")]):
                button = QPushButton(label)
                button.setMinimumHeight(28)
                button.setCheckable(True)
                button.setChecked(mode == QTY)
                button.clicked.connect(lambda _, value=mode: self.set_mode(value))
                self.mode_group.addButton(button)
                grid.addWidget(button, 0, column)

            for row, keys in enumerate(NUMPAD_KEYS, start=1):
                for column, key in enumerate(keys):
                    button = QPushButton("⌫" if key == "backspace" else key)
                    button.setMinimumHeight(28)
                    button.clicked.connect(lambda _, value=key: self.press(value))
                    grid.addWidget(button, row, column)

            # ไม่มีปุ่ม +/− แล้ว บิลขายติดลบ ERP ไม่รับ คืนของต้องทำเป็นใบรับคืน
            remove = QPushButton("ลบรายการ")
            remove.setMinimumHeight(28)
            remove.setObjectName("voidBtn")
            remove.clicked.connect(self.remove_line)
            grid.addWidget(remove, 5, 0, 1, 2)

            receipt = QPushButton("ดูใบเสร็จล่าสุด")
            receipt.setMinimumHeight(28)
            receipt.clicked.connect(self.show_last_receipt)
            grid.addWidget(receipt, 5, 2)

            clear = QPushButton("ล้างบิล")
            clear.setMinimumHeight(32)
            clear.clicked.connect(self.clear_order)
            grid.addWidget(clear, 6, 0)

            pay = QPushButton("รับชำระเงิน")
            pay.setMinimumHeight(34)
            pay.setObjectName("payBtn")
            pay.clicked.connect(self.pay)
            grid.addWidget(pay, 6, 1, 1, 2)
            return box

        # ---------- พื้นที่สินค้า ----------

        def build_product_panel(self) -> QWidget:
            panel = QWidget()
            panel.setObjectName("productPanel")
            layout = QVBoxLayout(panel)
            layout.setContentsMargins(14, 12, 14, 12)
            layout.setSpacing(10)

            product_head = QWidget()
            product_head.setObjectName("productHead")
            product_head_layout = QHBoxLayout(product_head)
            product_head_layout.setContentsMargins(10, 7, 10, 7)
            product_title = QLabel("สินค้า")
            product_title.setObjectName("productTitle")
            product_hint = QLabel("โหลดทีละ 100 รายการ · ค้นหาเพิ่มได้")
            product_hint.setObjectName("productHint")
            product_head_layout.addWidget(product_title)
            product_head_layout.addStretch(1)
            product_head_layout.addWidget(product_hint)
            refresh = QPushButton("รีเฟรช")
            refresh.setMaximumWidth(78)
            refresh.clicked.connect(self.refresh_products)
            product_head_layout.addWidget(refresh)
            layout.addWidget(product_head)

            self.scan = QLineEdit()
            self.scan.setPlaceholderText("สแกนบาร์โค้ด หรือค้นหาชื่อสินค้า / SKU")
            self.scan.returnPressed.connect(self.on_scan)
            self.scan.textChanged.connect(self.refresh_products)
            layout.addWidget(self.scan)

            self.scan_hint = QLabel("สแกนแล้วกด Enter เพื่อเพิ่มอัตโนมัติ · สินค้าปกติเข้า 1 ชิ้น · สินค้าชั่งเท่านั้นที่กรอกน้ำหนักเองได้")
            self.scan_hint.setObjectName("scanHint")
            layout.addWidget(self.scan_hint)

            self.category_host = QWidget()
            self.category_bar = QHBoxLayout(self.category_host)
            self.category_bar.setSpacing(8)
            self.category_host.setVisible(False)
            layout.addWidget(self.category_host)

            self.grid_host = QWidget()
            self.grid = QGridLayout(self.grid_host)
            self.grid.setContentsMargins(0, 0, 0, 0)
            self.product_scroll = QScrollArea()
            self.product_scroll.setObjectName("productScroll")
            self.product_scroll.setWidgetResizable(True)
            self.product_scroll.setWidget(self.grid_host)
            layout.addWidget(self.product_scroll, 1)

            self.build_category_bar()
            return panel

        def _product_columns_for_width(self) -> int:
            """Use the published count, reducing only when a narrow display cannot fit it."""
            configured = int(self.layout_runtime.get("product_columns", 4))
            available = self.grid_host.width()
            if available <= 0:
                return max(2, min(8, configured))
            gap = layout_metrics["gap"]
            minimum_tile = 100 if self.property("compact") else 110
            max_fit = max(2, (available + gap) // (minimum_tile + gap))
            return max(2, min(8, configured, max_fit))

        def build_category_bar(self) -> None:
            group = QButtonGroup(self)
            for name in categories(service.db):
                button = QPushButton(name)
                button.setCheckable(True)
                button.setChecked(name == ALL_CATEGORIES)
                button.clicked.connect(lambda _, value=name: self.set_category(value))
                group.addButton(button)
                self.category_bar.addWidget(button)
            self.category_bar.addStretch(1)

        def set_category(self, name: str) -> None:
            self.category = name
            self.refresh_products()

        def refresh_products(self) -> None:
            while self.grid.count():
                self.grid.takeAt(0).widget().deleteLater()

            columns = self._product_columns_for_width()
            self._product_columns = columns
            self.grid.setHorizontalSpacing(layout_metrics["gap"])
            self.grid.setVerticalSpacing(layout_metrics["gap"])
            available = max(self.grid_host.width(), columns * 80 + (columns - 1) * layout_metrics["gap"])
            tile_width = max(80, (available - (columns - 1) * layout_metrics["gap"]) // columns)
            # Keep product cards at the published compact height. Stretching
            # them to fill the viewport made the product buttons dominate the
            # screen and left too little room for the customer-facing bill.
            # Extra products remain available by scrolling inside this panel.
            row_height = layout_metrics["card"]
            term = self.scan.text().strip()
            # ค้นได้ทั้งชื่อ รหัส และบาร์โค้ด ตัวเลขสั้นยังไม่กรอง กันตารางกระพริบระหว่างเริ่มยิงสแกน
            search = "" if term.isdigit() and len(term) < 4 else term
            for index, product in enumerate(product_grid(service.db, category=self.category, search=search)):
                price, _ = service.effective_price(int(product["id"]), product["price"] or 0)
                sku = str(product["sku"] or "").strip()
                unit = str(product["unit_name"] or "หน่วย")
                tile = QToolButton()
                tile.setObjectName("tile")
                tile.setToolButtonStyle(Qt.ToolButtonTextOnly)
                tile.setText(f"{product['name']}\n{price:,.2f} ฿ / {unit}" + (f"\n{sku}" if sku else ""))
                tile.setToolTip(str(product["name"] or ""))
                tile.setMinimumSize(QSize(tile_width, row_height))
                tile.setMaximumHeight(row_height)
                tile.clicked.connect(lambda _, row=product: self.add_product_row(row))
                self.grid.addWidget(tile, index // columns, index % columns)
            for column in range(max(PRODUCT_TILE_COLUMNS, columns)):
                self.grid.setColumnStretch(column, 1 if column < columns else 0)

        # ---------- การกระทำ ----------

        def is_scale_product(self, product) -> bool:
            name = str(product["name"] or "")
            sku = str(product["sku"] or "")
            if re.search(r"ชั่ง|น้ำหนัก", name) or re.fullmatch(r"80[01]\d{3}", sku):
                return True
            return service.db.execute(
                """SELECT 1 FROM product_barcodes
                   WHERE product_id = ? AND barcode_type IN ('SCALE_PLU', 'SCALE_WEIGHT') LIMIT 1""",
                (int(product["id"]),),
            ).fetchone() is not None

        def ask_weight(self, name: str, price: Decimal) -> tuple[float, bool]:
            return QInputDialog.getDouble(
                self, "กรอกน้ำหนัก", f"{name}\nราคาต่อกิโลกรัม {price:,.2f} บาท\nน้ำหนัก (กิโลกรัม)",
                0.001, 0.001, 999999.999, 3,
            )

        def add_product_row(self, product) -> None:
            price, price_version = service.effective_price(int(product["id"]), product["price"] or 0)
            if price <= 0:
                QMessageBox.warning(self, "ยังไม่ได้ตั้งราคา", f"{product['name']} ยังไม่มีราคาขาย")
                return

            if self.is_scale_product(product):
                quantity, ok = self.ask_weight(product["name"], price)
            else:
                # การเลือกการ์ดสินค้าปกติเท่ากับยิงสินค้า 1 หน่วย
                # ถ้าต้องการหลายชิ้นให้กด + ในรายการขายหลังเพิ่มแล้ว
                quantity, ok = Decimal("1"), True
            if not ok:
                return

            self.order.add_product(OrderLine(
                product_id=int(product["id"]), name=product["name"], unit_name=product["unit_name"],
                qty=Decimal(str(quantity)), unit_price=price, is_vat=bool(product["is_vat"]), price_version=price_version,
            ))
            self.refresh_order()

        def on_scan(self) -> None:
            scanned = self.scan.text().strip()
            if not scanned:
                return

            # หาบาร์โค้ดที่ลงทะเบียนไว้ก่อนเสมอ แล้วค่อยตีความเป็นป้ายชั่ง
            # กันสินค้านำเข้าที่ขึ้นต้น 800 ถูกอ่านเป็นป้ายชั่งแล้วคิดเงินผิด
            product = service.lookup_barcode(scanned)
            if product:
                try:
                    cart_line = service.barcode_cart_line(scanned)
                except ValueError as error:
                    QMessageBox.warning(self, "หน่วยขาย", str(error))
                    return
                # รหัส PLU ไม่มีน้ำหนักในตัว ต่างจากป้ายชั่งที่อ่านน้ำหนักได้เลย
                quantity = cart_line.qty
                if product["barcode_type"] == "SCALE_PLU":
                    weight, ok = self.ask_weight(product["name"], cart_line.unit_price)
                    if not ok:
                        return
                    quantity = Decimal(str(weight))
                self.order.add_product(OrderLine(
                    product_id=int(product["id"]), name=product["name"],
                    unit_name=product["barcode_unit_name"] or product["unit_name"],
                    qty=quantity, unit_price=cart_line.unit_price, price_version=cart_line.price_version,
                    is_vat=bool(product["is_vat"]), barcode=product["barcode"], source_barcode=scanned,
                    barcode_type=product["barcode_type"],
                ))
                self.finish_scan()
                return

            if decode_scale_label(service.db, scanned) is not None:
                try:
                    cart_line = scale_cart_line(service.db, scanned)
                except ValueError as error:
                    QMessageBox.warning(self, "ป้ายเครื่องชั่ง", str(error))
                    return
                detail = service.db.execute(
                    "SELECT name, unit_name, is_vat FROM products WHERE id = ?", (cart_line.product_id,)
                ).fetchone()
                self.order.add_product(OrderLine(
                    product_id=cart_line.product_id, name=detail["name"], unit_name=detail["unit_name"],
                    qty=cart_line.qty, unit_price=cart_line.unit_price, is_vat=bool(detail["is_vat"]),
                    barcode=cart_line.barcode, source_barcode=cart_line.source_barcode,
                    barcode_type="SCALE_WEIGHT", price_version=cart_line.price_version, locked_qty=True,
                ))
                self.finish_scan()
                return

            # ไม่ใช่บาร์โค้ดเต็ม: เจอคนเดียวเพิ่มเลย เจอหลายรายการให้เลือกจากการ์ดที่กรองแล้ว
            matches = product_grid(service.db, search=scanned, limit=2)
            if len(matches) == 1:
                self.add_product_row(matches[0])
                self.finish_scan()
            elif not matches:
                QMessageBox.warning(self, "ไม่พบสินค้า", f"ไม่พบสินค้า {scanned}")

        def finish_scan(self) -> None:
            self.scan.clear()
            self.scan.setFocus()
            self.refresh_order()

        def set_mode(self, mode: str) -> None:
            if mode in (PRICE, DISCOUNT) and not self.approve_adjustment():
                # ไม่อนุมัติ = กลับไปโหมดจำนวน ปุ่มที่กดค้างไว้ต้องเด้งกลับด้วย
                self.order.set_mode(QTY)
                for button in self.mode_group.buttons():
                    button.setChecked(button.text() == "จำนวน")
                return
            self.order.set_mode(mode)

        def reset_mode_buttons(self) -> None:
            # บิลใหม่เริ่มที่โหมดจำนวนเสมอ และต้องขออนุมัติส่วนลดใหม่
            for button in self.mode_group.buttons():
                button.setChecked(button.text() == "จำนวน")

        def approve_adjustment(self) -> bool:
            """แก้ราคาหรือให้ส่วนลด = เงินหายจากลิ้นชักได้ ต้องมีคนรับผิดชอบชื่อตัวเองทุกบิล

            หัวหน้าที่เป็นคนขายอยู่อนุมัติได้เลย คนอื่นต้องให้หัวหน้าเลือกชื่อแล้วใส่ PIN ของตัวเอง
            ชื่อผู้อนุมัติถูกส่งขึ้น ERP พร้อมยอดส่วนลด
            """
            if self.order.adjustment_approved_by:
                return True
            role = str(self.cashier["role"] or "").lower() if self.cashier is not None else ""
            if role in {"manager", "supervisor"}:
                self.order.adjustment_approved_by = f"ผู้จัดการ {self.cashier['name']}"
                return True
            managers = service.db.execute(
                """SELECT * FROM local_cashiers WHERE active = 1 AND revoked_at IS NULL
                   AND lower(role) IN ('manager', 'supervisor') ORDER BY name"""
            ).fetchall()
            if not managers:
                QMessageBox.warning(self, "ต้องให้หัวหน้าอนุมัติ", "เครื่องนี้ยังไม่มีรายชื่อหัวหน้า กดอัปเดตรายชื่อตอนออนไลน์ก่อน")
                return False
            dialog = QDialog(self)
            dialog.setWindowTitle("หัวหน้าอนุมัติ")
            dialog.setWindowFlag(Qt.WindowStaysOnTopHint, True)
            dialog.setMinimumWidth(420)
            form = QFormLayout(dialog)
            form.addRow(QLabel("แก้ราคาหรือให้ส่วนลดบิลนี้ ต้องให้หัวหน้าใส่ PIN ของตัวเอง"))
            who = QComboBox()
            for manager in managers:
                who.addItem(str(manager["name"] or manager["code"]), manager)
            secret = QLineEdit()
            secret.setEchoMode(QLineEdit.Password)
            form.addRow("หัวหน้า", who)
            form.addRow("PIN", secret)
            buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            buttons.accepted.connect(dialog.accept)
            buttons.rejected.connect(dialog.reject)
            form.addRow(buttons)
            if dialog.exec() != QDialog.Accepted:
                return False
            manager, pin = who.currentData(), secret.text().strip()
            try:
                if online is not None and online.online and manager["server_id"]:
                    online.provisioning.verify_approver(int(manager["server_id"]), pin, "แก้ราคา/ส่วนลด")
                else:
                    offline = service.login_offline(str(manager["code"]), pin)
                    if offline.cashier is None:
                        raise RuntimeError(offline.reason or "PIN ไม่ถูกต้อง")
            except Exception as error:
                QMessageBox.warning(self, "อนุมัติไม่สำเร็จ", str(error))
                return False
            self.order.adjustment_approved_by = f"หัวหน้า {manager['name']}"
            return True

        def press(self, key: str) -> None:
            current = self.amount.text()
            if key == "ล้าง":
                self.amount.clear()
            elif key == "⌫":
                self.amount.backspace()
            elif key == ".":
                if "." not in current:
                    self.amount.insert("." if current else "0.")
            elif current in ("0", "0.00"):
                self.amount.setText(key)
            else:
                self.amount.insert(key)
            self.amount.setFocus()

        def value(self) -> Decimal:
            return money(self.amount.text().strip() or "0")

        def refresh_summary(self) -> None:
            try:
                value = self.value()
                self.summary.setText(f"เงินทอนตั้งต้น {value:,.2f} บาท")
            except (InvalidOperation, ValueError):
                self.summary.setText("กรอกจำนวนเงินเป็นตัวเลข เช่น 500 หรือ 500.00")

        def accept_value(self) -> None:
            try:
                value = self.value()
            except (InvalidOperation, ValueError):
                QMessageBox.warning(self, "จำนวนเงินไม่ถูกต้อง", "กรอกจำนวนเงินเป็นตัวเลขเท่านั้น")
                self.amount.setFocus()
                return
            if value < 0:
                QMessageBox.warning(self, "จำนวนเงินไม่ถูกต้อง", "เงินทอนตั้งต้นต้องไม่ติดลบ")
                return
            self.opening_cash = value
            self.accept()

    class ExistingShiftDialog(QDialog):
        """Make an open shift explicit instead of silently skipping opening cash."""

        def __init__(self, parent, shift):
            super().__init__(parent)
            self.close_existing = False
            self.setWindowTitle("พบกะที่ยังเปิดอยู่")
            self.setWindowFlag(Qt.WindowCloseButtonHint, True)
            self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
            self.setWindowModality(Qt.WindowModal)
            self.setMinimumWidth(420)

            layout = QVBoxLayout(self)
            title = QLabel("เครื่องนี้มีกะเดิมที่ยังไม่ได้ปิด")
            title.setStyleSheet("font-size:19px;font-weight:800")
            detail = QLabel(
                f"เปิดเมื่อ {str(shift['opened_at'])[:16].replace('T', ' ')}\n"
                f"เงินทอนต้นกะ {money(shift['opening_cash']):,.2f} บาท"
            )
            detail.setObjectName("shiftSummary")
            detail.setAlignment(Qt.AlignCenter)
            note = QLabel("ทำกะเดิมต่อได้ทันที หรือปิดกะเดิมก่อนเพื่อใส่เงินทอนตั้งต้นยอดใหม่")
            note.setObjectName("cardHint")
            note.setWordWrap(True)
            layout.addWidget(title)
            layout.addWidget(detail)
            layout.addWidget(note)

            actions = QHBoxLayout()
            cancel = QPushButton("ยกเลิก")
            close_old = QPushButton("ปิดกะเดิม")
            resume = QPushButton("ทำกะเดิมต่อ")
            resume.setObjectName("primary")
            cancel.clicked.connect(self.reject)
            close_old.clicked.connect(self.request_close)
            resume.clicked.connect(self.accept)
            actions.addWidget(cancel)
            actions.addWidget(close_old)
            actions.addWidget(resume)
            layout.addLayout(actions)

        def request_close(self) -> None:
            self.close_existing = True
            self.accept()

    class PaymentDialog(QDialog):
        """หน้าชำระเงิน — เงินทอนคำนวณสด ๆ ระหว่างพิมพ์ ไม่ต้องคิดในหัว"""

        def __init__(self, parent, order: Order):
            super().__init__(parent)
            self.order = order
            self.payment_method = "cash"
            self.qr_payload: str | None = None
            self.qr_config = _cached_json_setting(service.db, "qr_payment") or {}
            self.setWindowTitle("รับชำระเงิน")
            self.setWindowFlag(Qt.WindowCloseButtonHint, True)
            self.setMinimumWidth(440)
            self.resize(480, 560)
            layout = QVBoxLayout(self)

            self.due = QLabel(f"ยอดชำระ {order.grand_total():,.2f} บาท")
            self.due.setStyleSheet("font-size:22px;font-weight:800;color:%s;" % PALETTE["text"])
            layout.addWidget(self.due)

            methods = QHBoxLayout()
            self.cash_method = QPushButton("เงินสด")
            self.cash_method.setCheckable(True)
            self.cash_method.setChecked(True)
            self.cash_method.clicked.connect(lambda: self.set_payment_method("cash"))
            self.transfer_method = QPushButton("โอน / QR")
            self.transfer_method.setCheckable(True)
            self.transfer_method.clicked.connect(lambda: self.set_payment_method("transfer"))
            method_group = QButtonGroup(self)
            method_group.setExclusive(True)
            method_group.addButton(self.cash_method)
            method_group.addButton(self.transfer_method)
            methods.addWidget(self.cash_method)
            methods.addWidget(self.transfer_method)
            layout.addLayout(methods)

            self.cash_label = QLabel("เงินที่รับมา")
            self.amount = QLineEdit(str(order.grand_total()))
            self.amount.textChanged.connect(self.refresh_change)
            layout.addWidget(self.cash_label)
            layout.addWidget(self.amount)

            self.transfer_account_label = QLabel("เลขท้ายบัญชีผู้โอน (4 หลัก)")
            self.transfer_account_last4 = QLineEdit()
            self.transfer_account_last4.setMaxLength(4)
            self.transfer_account_last4.setPlaceholderText("เช่น 4821")
            self.transfer_account_last4.setInputMethodHints(Qt.ImhDigitsOnly)
            self.transfer_account_label.hide()
            self.transfer_account_last4.hide()
            layout.addWidget(self.transfer_account_label)
            layout.addWidget(self.transfer_account_last4)

            self.quick_host = QWidget()
            quick = QHBoxLayout(self.quick_host)
            quick.setContentsMargins(0, 0, 0, 0)
            for note in (100, 500, 1000):
                button = QPushButton(f"{note:,}")
                button.clicked.connect(lambda _, value=note: self.amount.setText(str(value)))
                quick.addWidget(button)
            exact = QPushButton("พอดี")
            exact.clicked.connect(lambda: self.amount.setText(str(order.grand_total())))
            quick.addWidget(exact)
            layout.addWidget(self.quick_host)

            self.change = QLabel()
            self.change.setStyleSheet("font-size:18px;font-weight:700;color:%s;" % PALETTE["success"])
            layout.addWidget(self.change)

            self.qr_box = QWidget()
            qr_layout = QVBoxLayout(self.qr_box)
            self.qr_account = QLabel()
            self.qr_account.setAlignment(Qt.AlignCenter)
            self.qr_account.setWordWrap(True)
            self.qr_image = QLabel()
            self.qr_image.setAlignment(Qt.AlignCenter)
            self.transfer_confirmed = QCheckBox("ตรวจสอบแล้วว่าเงินเข้าบัญชีครบตามยอด")
            self.transfer_confirmed.setStyleSheet("font-size:16px;font-weight:700")
            self.transfer_confirmed.toggled.connect(self._confirm_transfer_checkbox)
            qr_layout.addWidget(self.qr_account)
            qr_layout.addWidget(self.qr_image)
            qr_layout.addWidget(self.transfer_confirmed)
            self.qr_box.hide()
            layout.addWidget(self.qr_box)

            buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            buttons.accepted.connect(self.confirm)
            buttons.rejected.connect(self.reject)
            layout.addWidget(buttons)
            self.refresh_change()

        def _confirm_transfer_checkbox(self, checked: bool) -> None:
            """Checkbox เป็นหลักฐานการตรวจเงิน ส่วนปุ่ม OK เป็น action ออกบิล"""
            if checked and self.payment_method == "transfer":
                self.transfer_account_last4.setFocus()

        def set_payment_method(self, method: str) -> None:
            if method == "transfer" and not self.qr_config.get("merchant_ref"):
                QMessageBox.warning(self, "ยังไม่ได้ตั้ง QR", "ให้ IT ตั้งบัญชี PromptPay ใน ERP แล้ว Sync เครื่อง POS ก่อน")
                self.cash_method.setChecked(True)
                return
            self.payment_method = method
            transfer = method == "transfer"
            self.cash_label.setVisible(not transfer)
            self.amount.setVisible(not transfer)
            self.quick_host.setVisible(not transfer)
            self.transfer_account_label.setVisible(transfer)
            self.transfer_account_last4.setVisible(transfer)
            self.qr_box.setVisible(transfer)
            if transfer:
                try:
                    self.qr_payload = promptpay_payload(
                        str(self.qr_config["merchant_ref"]), self.order.grand_total()
                    )
                    self.qr_image.setPixmap(_qr_pixmap(self.qr_payload, 250))
                except (ValueError, RuntimeError) as error:
                    QMessageBox.warning(self, "สร้าง QR ไม่สำเร็จ", str(error))
                    self.payment_method = "cash"
                    self.cash_method.setChecked(True)
                    self.set_payment_method("cash")
                    return
                account = " · ".join(filter(None, [
                    self.qr_config.get("bank_name"), self.qr_config.get("account_name"),
                ]))
                self.qr_account.setText(
                    f"สแกนชำระ {self.order.grand_total():,.2f} บาท\n{account or self.qr_config.get('name', 'PromptPay')}"
                )
                self.change.setText("รอตรวจสอบเงินเข้า")
                self.change.setStyleSheet("font-size:18px;font-weight:700;color:%s;" % PALETTE["warning_ink"])
            else:
                self.qr_payload = None
                self.transfer_confirmed.setChecked(False)
                self.refresh_change()

        def tendered(self) -> Decimal:
            if self.payment_method == "transfer":
                return self.order.grand_total()
            try:
                return money(self.amount.text() or "0")
            except (InvalidOperation, ValueError):
                return Decimal("0")

        def refresh_change(self):
            paid = self.tendered()
            if paid < self.order.grand_total():
                self.change.setText(f"ยังขาดอีก {self.order.grand_total() - paid:,.2f} บาท")
                self.change.setStyleSheet("font-size:18px;font-weight:700;color:%s;" % PALETTE["danger"])
            else:
                self.change.setText(f"เงินทอน {self.order.change_for(paid):,.2f} บาท")
                self.change.setStyleSheet("font-size:18px;font-weight:700;color:%s;" % PALETTE["success"])

        def confirm(self):
            if self.payment_method == "transfer":
                if not self.transfer_confirmed.isChecked():
                    QMessageBox.warning(self, "ยังไม่ยืนยันเงินเข้า", "ตรวจรายการเงินเข้าก่อน แล้วทำเครื่องหมายยืนยัน")
                    return
                if not re.fullmatch(r"\d{4}", self.transfer_account_last4.text().strip()):
                    QMessageBox.warning(self, "ข้อมูลโอนไม่ครบ", "กรอกเลขท้ายบัญชีผู้โอนให้ครบ 4 หลัก")
                    self.transfer_account_last4.setFocus()
                    return
            if self.tendered() < self.order.grand_total():
                QMessageBox.warning(self, "ยอดชำระไม่พอ", "รับเงินมาน้อยกว่ายอดที่ต้องชำระ")
                return
            self.accept()

    class SettingsDialog(QDialog):
        """ตั้งค่าเฉพาะเครื่องนี้ — ไม่ถูกทับตอน sync แคตตาล็อกจาก ERP"""

        def __init__(self, parent, sample_sale_id: int | None):
            super().__init__(parent)
            self.sample_sale_id = sample_sale_id
            self.setWindowTitle("ตั้งค่า POS")
            self.setWindowFlag(Qt.WindowCloseButtonHint, True)
            self.setMinimumSize(860, 560)
            self.resize(960, 620)

            outer = QVBoxLayout(self)
            outer.setContentsMargins(0, 0, 0, 0)
            outer.setSpacing(0)
            outer.addWidget(self.brand_bar())

            shell = QHBoxLayout()
            shell.setContentsMargins(0, 0, 0, 0)
            shell.setSpacing(0)
            outer.addLayout(shell, 1)

            self.pages = QVBoxLayout()
            self.pages.setContentsMargins(0, 12, 0, 12)
            self.pages.setSpacing(2)
            menu = QWidget()
            menu.setObjectName("card")
            menu.setLayout(self.pages)
            menu.setFixedWidth(255)
            shell.addWidget(menu)

            self.body = QVBoxLayout()
            self.body.setContentsMargins(20, 18, 20, 18)
            body_host = QWidget()
            body_host.setLayout(self.body)
            shell.addWidget(body_host, 1)
            footer = QHBoxLayout()
            footer.addStretch(1)
            close_button = QPushButton("× ปิดหน้าต่าง")
            close_button.setToolTip("ปิดหน้าต่างตั้งค่า")
            close_button.clicked.connect(self.reject)
            footer.addWidget(close_button)
            outer.addLayout(footer)

            self.sections = {
                "สถานะเครื่อง": self.status_section,
                "ผูกเครื่องกับ ERP": self.pairing_section,
                "เครื่องพิมพ์และใบเสร็จ": self.printer_section,
                "เครื่องชั่ง / Barcode": self.scale_section,
                "สำรองฐานข้อมูล": self.backup_section,
                "งานพิมพ์ล่าสุด": self.queue_section,
            }
            heading = QLabel("ตั้งค่า POS")
            heading.setObjectName("cardHint")
            heading.setContentsMargins(16, 4, 12, 8)
            self.pages.addWidget(heading)

            group = QButtonGroup(self)
            for index, name in enumerate(self.sections):
                button = QPushButton(name)
                button.setObjectName("navItem")
                button.setCheckable(True)
                button.setChecked(index == 0)
                button.clicked.connect(lambda _, value=name: self.show_section(value))
                group.addButton(button)
                self.pages.addWidget(button)
            self.pages.addStretch(1)
            note = QLabel("การตั้งค่าอุปกรณ์เป็น local เฉพาะเครื่องนี้\nไม่ถูกทับด้วย sync ERP")
            note.setObjectName("muted")
            note.setContentsMargins(16, 0, 12, 8)
            note.setWordWrap(True)
            self.pages.addWidget(note)

            paired = data_dir is not None and load_device_config(data_dir) is not None
            self.show_section("สถานะเครื่อง" if paired else "ผูกเครื่องกับ ERP")

        def brand_bar(self) -> QWidget:
            bar = QWidget()
            bar.setObjectName("brandBar")
            layout = QHBoxLayout(bar)
            layout.setContentsMargins(18, 0, 18, 0)
            mark = QLabel("★")
            mark.setObjectName("brandMark")
            name = QLabel("JET POS")
            name.setObjectName("brandName")
            current = self.current_status()
            right = QLabel(f"{current.branch} · {current.terminal} · ตั้งค่าเครื่องนี้")
            right.setObjectName("brandRight")
            close_button = QToolButton()
            close_button.setObjectName("dialogClose")
            close_button.setText("×")
            close_button.setToolTip("ปิดหน้าต่างตั้งค่า")
            close_button.setAutoRaise(True)
            close_button.clicked.connect(self.reject)
            layout.addWidget(mark)
            layout.addWidget(name)
            layout.addStretch(1)
            layout.addWidget(right)
            layout.addWidget(close_button)
            return bar

        def show_section(self, name: str) -> None:
            while self.body.count():
                item = self.body.takeAt(0)
                widget = item.widget()
                if widget:
                    # ซ่อนและถอดออกทันที ไม่งั้นหัวข้อเก่าค้างซ้อนอยู่จนกว่า deleteLater จะทำงาน
                    widget.hide()
                    widget.setParent(None)
                    widget.deleteLater()

            title = QLabel(name)
            title.setObjectName("cardTitle")
            self.body.addWidget(title)

            hint = QLabel(SECTION_HINTS.get(name, ""))
            hint.setObjectName("cardHint")
            self.body.addWidget(hint)

            card = QWidget()
            card.setObjectName("card")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(20, 20, 20, 20)
            card_layout.addWidget(self.sections[name]())
            # จอเล็กเลื่อนดูได้ ไม่ให้ปุ่มทับเนื้อหา
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            scroll.setWidget(card)
            self.body.addWidget(scroll, 1)

        def current_status(self) -> "device_status.DeviceStatus":
            config = load_device_config(data_dir) if data_dir is not None else None
            if online is not None:
                connected = bool(getattr(online.worker, "online", online.online))
                error = getattr(online.worker, "last_error", "") or online.error or ""
            else:
                connected, error = False, ""
            return device_status.collect(service.db, server_url=config.server_url if config else "",
                                         online=connected, error=error, paired=config is not None)

        def status_section(self) -> QWidget:
            box = QWidget()
            outer = QVBoxLayout(box)
            outer.setSpacing(12)
            status = self.current_status()

            # แถบสรุปบรรทัดเดียว อ่านจบรู้เลยว่าต้องทำอะไร
            bg, fg = STATUS_COLORS[status.level]
            banner = QLabel(status.headline)
            banner.setWordWrap(True)
            banner.setStyleSheet(f"background:{bg};color:{fg};font-size:16px;font-weight:800;padding:12px 14px;border-radius:7px")
            outer.addWidget(banner)

            # สองคอลัมน์ ให้ทั้งหน้าพอดีจอเครื่องแคชเชียร์โดยไม่ต้องเลื่อน
            identity = QGridLayout()
            identity.setHorizontalSpacing(14)
            identity.setVerticalSpacing(6)
            pairs = [
                ("สาขา", status.branch), ("รหัสเครื่อง", status.terminal),
                ("ERP", status.server_url), ("VAT", f"{service.vat_rate():g}%"),
                ("บิลรอส่ง", f"{status.pending_sales} ใบ"), ("ERP ไม่รับบิล", f"{status.review_sales} ใบ"),
            ]
            for index, (label, value) in enumerate(pairs):
                caption = QLabel(label)
                caption.setObjectName("muted")
                identity.addWidget(caption, index // 2, (index % 2) * 2)
                identity.addWidget(QLabel(value), index // 2, (index % 2) * 2 + 1)
            identity.setColumnStretch(1, 1)
            identity.setColumnStretch(3, 1)
            outer.addLayout(identity)
            if status.error and status.level != "ok":
                detail = QLabel(f"รายละเอียด: {status.error}")
                detail.setWordWrap(True)
                detail.setObjectName("muted")
                outer.addWidget(detail)

            table = QTableWidget(len(status.datasets), 2)
            table.setHorizontalHeaderLabels(["ข้อมูล", "sync ล่าสุด"])
            table.verticalHeader().setVisible(False)
            for row, dataset in enumerate(status.datasets):
                name = QTableWidgetItem(f"{DATASET_ICONS[dataset.state]}  {dataset.label}")
                name.setForeground(QColor(DATASET_COLORS[dataset.state]))
                table.setItem(row, 0, name)
                table.setItem(row, 1, QTableWidgetItem(dataset.detail))
            table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
            table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
            table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            table.resizeRowsToContents()
            # สูงพอให้เห็นครบทุกชุดโดยไม่ต้องเลื่อน
            table.setFixedHeight(table.horizontalHeader().sizeHint().height()
                                 + sum(table.rowHeight(r) for r in range(table.rowCount())) + 4)
            outer.addWidget(table)

            review_rows = SyncService(service.db, None).review_sales()
            if review_rows:
                review = QLabel("บิลที่ ERP ไม่รับ:\n" + "\n".join(
                    f"{row['document_no']}: {row['last_error'] or '-'}" for row in review_rows[:5]))
                review.setWordWrap(True)
                review.setStyleSheet("color:#9a5b00;font-weight:600")
                outer.addWidget(review)

            actions = QHBoxLayout()
            sync_now = QPushButton("Sync ตอนนี้")
            sync_now.setObjectName("primary")
            sync_now.clicked.connect(self.test_connection_and_sync)
            actions.addWidget(sync_now)
            if review_rows:
                resend = QPushButton(f"ส่งบิลค้างใหม่ ({len(review_rows)})")
                resend.setToolTip("กดหลังแก้ต้นเหตุบน ERP แล้ว เช่น เปิดกะหรือแก้ราคา")
                resend.clicked.connect(self.resend_review_sales)
                actions.addWidget(resend)
            logs = QPushButton("ดูบันทึก")
            logs.clicked.connect(self.show_sync_logs)
            actions.addWidget(logs)
            actions.addStretch(1)
            outer.addLayout(actions)
            outer.addStretch(1)
            return box

        def pairing_section(self) -> QWidget:
            box = QWidget()
            outer = QVBoxLayout(box)
            if data_dir is None:
                outer.addWidget(QLabel("ไม่พบโฟลเดอร์ข้อมูล POS"))
                return box
            steps = QLabel(
                "1. ที่ ERP: POS / หน้าร้าน → จัดการเครื่อง POS → กด เพิ่มเครื่อง ที่สาขานี้\n"
                "2. คัดลอก Token ที่ขึ้นบนสุดของหน้า\n"
                "3. วางด้านล่าง แล้วกด ทดสอบและบันทึก"
            )
            steps.setWordWrap(True)
            outer.addWidget(steps)
            form = QFormLayout()
            current = load_device_config(data_dir)
            self.server_url = QLineEdit(current.server_url if current else "https://erp.popstarcenter.com")
            self.server_url.setPlaceholderText("https://erp.popstarcenter.com")
            self.device_token = QLineEdit(current.device_token if current else "")
            self.device_token.setPlaceholderText("วาง Token ที่คัดลอกจาก ERP")
            self.device_token.setEchoMode(QLineEdit.Password)
            show = QCheckBox("แสดง Token")
            show.toggled.connect(lambda on: self.device_token.setEchoMode(QLineEdit.Normal if on else QLineEdit.Password))
            form.addRow("ที่อยู่ ERP", self.server_url)
            form.addRow("Token", self.device_token)
            form.addRow("", show)
            outer.addLayout(form)
            save = QPushButton("ทดสอบและบันทึก")
            save.setObjectName("primary")
            save.clicked.connect(self.save_pairing)
            outer.addWidget(save)
            note = QLabel("เปลี่ยน Token เมื่อ ERP ออก Token ใหม่ให้เครื่องนี้ · ไม่ต้องรีเซ็ต PIN พนักงาน")
            note.setObjectName("muted")
            note.setWordWrap(True)
            outer.addWidget(note)
            outer.addStretch(1)
            return box

        def printer_section(self) -> QWidget:
            box = QWidget()
            outer = QHBoxLayout(box)

            left = QWidget()
            form = QFormLayout(left)
            self.profile_name = QLineEdit(f"เคาน์เตอร์ {self.current_status().terminal}")
            self.driver = QComboBox()
            self.driver.addItems(["EPSON ESC/POS", "STAR TSP100", "Generic ESC/POS", "Mock printer"])
            self.connection = QComboBox()
            self.connection.addItems(["USB", "Serial (COM)", "Network (IP)"])
            self.address = QLineEdit("USB001")
            self.windows_printer = QComboBox()
            self.windows_printer.addItem("ยังไม่เลือกเครื่องพิมพ์ Windows", "")
            self._load_windows_printers()
            self.windows_printer.currentIndexChanged.connect(self._select_windows_printer)
            self.paper = QComboBox()
            self.paper.addItems(["80 mm", "58 mm"])
            self.paper.currentIndexChanged.connect(self.refresh_preview)
            self.drawer = QComboBox()
            self.drawer.addItems(["เปิดเมื่อรับเงินสด", "ไม่เปิด"])
            for field in (self.profile_name, self.driver, self.windows_printer, self.connection, self.address, self.paper, self.drawer):
                field.setMinimumWidth(160)
            self.windows_printer.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            self.windows_printer.setMinimumContentsLength(14)
            form.addRow("ชื่อโปรไฟล์", self.profile_name)
            form.addRow("รุ่น/Driver", self.driver)
            form.addRow("เครื่องพิมพ์ที่ติดตั้งใน Windows", self.windows_printer)
            form.addRow("การเชื่อมต่อ", self.connection)
            form.addRow("Port / Address", self.address)
            form.addRow("หน้ากระดาษ", self.paper)
            form.addRow("ลิ้นชักเงินสด", self.drawer)

            actions = QHBoxLayout()
            test = QPushButton("ทดสอบพิมพ์")
            test.clicked.connect(self.test_print)
            save = QPushButton("บันทึกโปรไฟล์เครื่องพิมพ์")
            save.setObjectName("primary")
            save.clicked.connect(self.save_printer)
            actions.addWidget(test)
            actions.addWidget(save)
            form.addRow(actions)
            outer.addWidget(left, 1)

            right = QWidget()
            right.setMinimumWidth(0)
            preview_layout = QVBoxLayout(right)
            caption = QLabel("ตัวอย่างก่อนพิมพ์ · 80mm")
            caption.setObjectName("cardHint")
            preview_layout.addWidget(caption)

            background = QWidget()
            background.setObjectName("receiptBg")
            background_layout = QVBoxLayout(background)
            background_layout.setContentsMargins(22, 22, 22, 22)
            self.preview = QLabel()
            self.preview.setObjectName("receiptPaper")
            self.preview.setAlignment(Qt.AlignTop)
            # ห่อบรรทัดได้ ไม่งั้นข้อความยาวดันหน้าต่างกว้างจนตัวอย่างล้นขอบ
            self.preview.setWordWrap(True)
            background_layout.addWidget(self.preview)
            background_layout.addStretch(1)
            preview_layout.addWidget(background, 1)
            outer.addWidget(right, 1)

            self.refresh_preview()
            return box

        def refresh_preview(self) -> None:
            if self.sample_sale_id is None:
                self.preview.setText("ยังไม่มีบิลให้ดูตัวอย่าง — ขายหนึ่งบิลก่อน")
                return
            self.preview.setText(receipt_for(service.db, self.sample_sale_id))

        def _load_windows_printers(self) -> None:
            selected = SettingsService(service.db).get_device_setting("windows_printer_queue", "")
            for printer_name in installed_printer_names():
                self.windows_printer.addItem(printer_name, printer_name)
            index = self.windows_printer.findData(selected)
            if index >= 0:
                self.windows_printer.setCurrentIndex(index)

        def _select_windows_printer(self) -> None:
            printer_name = str(self.windows_printer.currentData() or "")
            if printer_name:
                self.address.setText(printer_name)

        def test_print(self) -> None:
            printer_name = str(self.windows_printer.currentData() or "")
            if not printer_name:
                QMessageBox.warning(self, "ยังไม่ได้เลือกเครื่องพิมพ์", "เลือก printer ที่ Windows ติดตั้งก่อนทดสอบพิมพ์")
                return
            text = receipt_for(service.db, self.sample_sale_id) if self.sample_sale_id else "JET POS\nทดสอบเครื่องพิมพ์\n"
            try:
                print_text_to_windows_queue(
                    text, printer_name, paper_width_mm=active_paper_width(service.db)
                )
            except Exception as error:
                QMessageBox.critical(self, "ส่งงานพิมพ์ไม่สำเร็จ", str(error))
                return
            QMessageBox.information(self, "ทดสอบพิมพ์", f"ส่งใบเสร็จตัวอย่างไปที่ {printer_name} แล้ว")

        def save_printer(self) -> None:
            drivers = ["EPSON_ESC_POS", "STAR", "GENERIC_ESC_POS", "MOCK"]
            profile_name = self.profile_name.text().strip()
            if not profile_name:
                QMessageBox.warning(self, "บันทึกไม่ได้", "กรุณาระบุชื่อโปรไฟล์เครื่องพิมพ์")
                return
            try:
                SettingsService(service.db).save_printer_profile(PrinterProfile(
                    name=profile_name,
                    driver_type=drivers[self.driver.currentIndex()],
                    connection_type=["USB", "SERIAL", "NETWORK"][self.connection.currentIndex()],
                    address=self.address.text().strip() or None,
                    paper_width_mm=80 if self.paper.currentIndex() == 0 else 58,
                    open_drawer=self.drawer.currentIndex() == 0,
                ))
                SettingsService(service.db).set_device_setting(
                    "windows_printer_queue", str(self.windows_printer.currentData() or "")
                )
                SettingsService(service.db).set_device_setting(
                    "cash_drawer_enabled", "1" if self.drawer.currentIndex() == 0 else "0"
                )
            except Exception as error:
                QMessageBox.critical(self, "บันทึกไม่ได้", str(error))
                return
            QMessageBox.information(self, "บันทึกแล้ว", f"บันทึกโปรไฟล์ {profile_name} แล้ว")

        def scale_section(self) -> QWidget:
            box = QWidget()
            layout = QVBoxLayout(box)
            profiles = load_scale_profiles(service.db)
            if not profiles:
                layout.addWidget(QLabel("ยังไม่ได้รับรูปแบบป้ายเครื่องชั่งจาก ERP — sync ก่อนขายสินค้าชั่ง"))
                return box
            table = QTableWidget(len(profiles), 5)
            table.setHorizontalHeaderLabels(["รหัส", "ขึ้นต้น", "PLU", "มูลค่า", "check digit"])
            for row, profile in enumerate(profiles):
                for column, value in enumerate([
                    profile["code"], profile["prefix"], profile["plu_length"],
                    f"{profile['value_length']} ({profile['value_type']})", profile["check_digit"],
                ]):
                    table.setItem(row, column, QTableWidgetItem(str(value)))
            table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            layout.addWidget(QLabel("รูปแบบป้ายมาจาก ERP เครื่องนี้ไม่เดารูปแบบเอง"))
            layout.addWidget(table)
            return box

        def resend_review_sales(self) -> None:
            count = SyncService(service.db, None).requeue_review_sales()
            if online is not None and hasattr(online.worker, "wake"):
                online.worker.wake()
            QMessageBox.information(self, "ส่งบิลใหม่", f"นำบิล {count} ใบกลับเข้าคิว ระบบจะส่งขึ้น ERP ในรอบถัดไป")

        def test_connection_and_sync(self) -> None:
            if online is None:
                QMessageBox.warning(self, "ยังไม่ผูก ERP", "ไปที่ ผูกเครื่องกับ ERP แล้ววาง Token ก่อน")
                return
            try:
                profile = online.provisioning.ping()
                branch_id = int(profile.get("branch_id") or online.branch_id or 0)
                result = online.provisioning.pull_cashiers(branch_id)
                online.online = True
                online.worker.online = True
                online.worker.last_error = ""
                # ให้ worker ดึงสินค้า/ราคาใหม่ทั้งชุดแล้วส่งคิวที่ค้างในรอบถัดไปทันที
                online.worker.needs_down_sync = True
                online.worker.wake()
                QMessageBox.information(
                    self,
                    "เชื่อม ERP ได้",
                    f"สาขา: {profile.get('branch_name', '-')}\n"
                    f"อัปเดตคนขาย {result['upserted']} คน\n"
                    "กำลังดึงสินค้า/ราคา และส่งบิลค้างในเบื้องหลัง",
                )
                self.show_section("สถานะเครื่อง")
            except Exception as error:
                online.online = False
                online.worker.online = False
                online.worker.last_error = str(error)
                QMessageBox.warning(self, "เชื่อม ERP ไม่ได้", f"{error}\n\nตรวจเน็ต หรือไปที่ ผูกเครื่องกับ ERP เพื่อวาง Token ใหม่")
                self.show_section("สถานะเครื่อง")

        def show_sync_logs(self) -> None:
            rows = service.db.execute(
                "SELECT direction, status, message, created_at FROM sync_logs ORDER BY id DESC LIMIT 20"
            ).fetchall()
            auth_pending = service.db.execute("SELECT count(*) FROM auth_events_outbox WHERE synced = 0").fetchone()[0]
            text = "\n".join(f"{row['created_at']} · {row['direction']} · {row['status']} · {row['message'] or '-'}" for row in rows)
            QMessageBox.information(self, "บันทึกการเชื่อมต่อ", f"Audit รอส่ง: {auth_pending}\n\n{text or 'ยังไม่มีบันทึก'}")

        def save_pairing(self) -> None:
            url = normalize_server_url(self.server_url.text())
            token = self.device_token.text().strip()
            if not url or not token:
                QMessageBox.warning(self, "ข้อมูลไม่ครบ", "กรอกที่อยู่ ERP และ device token ให้ครบ")
                return
            insecure = url.startswith("http://")  # ยอม http เฉพาะ IP/แลบที่ผู้ใช้ตั้งใจ
            # ทดสอบกับ ERP ก่อนบันทึก — Token ผิดจะไม่ทับค่าที่ใช้งานได้อยู่
            try:
                profile = LaravelPosClient(url, token, allow_insecure=insecure).get("/api/pos/ping")
                if not profile.get("success", False):
                    raise RuntimeError(profile.get("message", "ERP ไม่ยืนยันเครื่องนี้"))
            except Exception as error:
                QMessageBox.warning(self, "เชื่อม ERP ไม่ได้", f"{error}\n\nตรวจว่า Token คัดลอกครบ และที่อยู่ ERP ถูกต้อง")
                return
            try:
                save_device_config(data_dir, DeviceConfig(server_url=url, device_token=token, allow_insecure=insecure))
            except Exception as error:
                QMessageBox.critical(self, "บันทึกไม่สำเร็จ", str(error))
                return
            QMessageBox.information(
                self, "ผูกเครื่องแล้ว",
                f"สาขา: {profile.get('branch_name', '-')}\nเครื่อง: {(profile.get('device') or {}).get('terminal_code', '-')}\n\n"
                "ปิดและเปิด POS ใหม่เพื่อ sync ข้อมูลของสาขานี้",
            )
            self.accept()

        def backup_section(self) -> QWidget:
            box = QWidget()
            layout = QVBoxLayout(box)
            layout.addWidget(QLabel("สำรอง SQLite เป็นไฟล์เดียวที่กู้คืนได้จริง โดยไม่แตะยอดขายหรือคิวที่ค้าง"))
            backup = QPushButton("สำรองฐานข้อมูลเครื่องนี้")
            backup.setObjectName("primary")
            backup.clicked.connect(self.backup_database)
            layout.addWidget(backup)
            return box

        def backup_database(self) -> None:
            if data_dir is None:
                QMessageBox.warning(self, "สำรองไม่ได้", "ไม่พบโฟลเดอร์ข้อมูล POS")
                return
            backup_dir = data_dir / "backups"
            backup_dir.mkdir(parents=True, exist_ok=True)
            path = backup_dir / f"pos-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.sqlite"
            try:
                target = sqlite3.connect(path)
                service.db.backup(target)
                target.close()
            except Exception as error:
                QMessageBox.warning(self, "สำรองไม่สำเร็จ", str(error))
                return
            QMessageBox.information(self, "สำรองแล้ว", f"บันทึกฐานข้อมูลไว้ที่\n{path}")

        def queue_section(self) -> QWidget:
            box = QWidget()
            layout = QVBoxLayout(box)
            jobs = service.db.execute(
                """SELECT s.document_no, p.status, p.attempts FROM print_jobs p
                JOIN sales s ON s.id = p.sale_id ORDER BY p.id DESC LIMIT 30"""
            ).fetchall()
            if not jobs:
                layout.addWidget(QLabel("ยังไม่มีงานพิมพ์"))
                return box
            table = QTableWidget(len(jobs), 3)
            table.setHorizontalHeaderLabels(["เลขที่บิล", "สถานะ", "ครั้งที่พยายาม"])
            for row, job in enumerate(jobs):
                for column, value in enumerate([job["document_no"], job["status"], job["attempts"]]):
                    table.setItem(row, column, QTableWidgetItem(str(value)))
            table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            layout.addWidget(table)
            return box

    class AdminAuthDialog(QDialog):
        def __init__(self, parent):
            super().__init__(parent)
            self.setWindowTitle("ยืนยันผู้ดูแลก่อนตั้งค่า POS")
            self.setMinimumWidth(390)
            layout = QVBoxLayout(self)
            hint = QLabel("เมนูตั้งค่าใช้ได้เฉพาะผู้ดูแลที่มีสิทธิ์ตั้งค่า POS")
            hint.setWordWrap(True)
            layout.addWidget(hint)
            form = QFormLayout()
            self.username = QLineEdit()
            self.username.setPlaceholderText("username / email / เบอร์โทร")
            self.password = QLineEdit()
            self.password.setEchoMode(QLineEdit.Password)
            self.password.setPlaceholderText("รหัสผ่าน ERP")
            form.addRow("ผู้ดูแล", self.username)
            form.addRow("รหัสผ่าน", self.password)
            layout.addLayout(form)
            buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            buttons.button(QDialogButtonBox.Ok).setText("ยืนยัน")
            buttons.accepted.connect(self.authorize)
            buttons.rejected.connect(self.reject)
            self.password.returnPressed.connect(self.authorize)
            layout.addWidget(buttons)

        def authorize(self):
            try:
                online.provisioning.authorize_admin(
                    self.username.text().strip(), self.password.text()
                )
            except Exception as error:
                QMessageBox.warning(self, "ยืนยันไม่สำเร็จ", str(error))
                return
            self.accept()

    class PosWindow(QMainWindow):
        def __init__(self, cashier=None):
            super().__init__()
            self.cashier = cashier
            self.order = Order()
            self.category = ALL_CATEGORIES
            self.shift_id: int | None = None
            self.opening_cash: Decimal | None = None
            self.last_sale_id: int | None = None
            self._product_columns: int | None = None
            self.layout_runtime = layout_runtime
            layout_version = layout_config.get("layout_version", layout_config.get("version", 1))
            self.setWindowTitle(f"JET POS v{APP_VERSION} — พร้อมใช้งาน · Layout {layout_version}")
            self.setStyleSheet(runtime_style)
            self.settings_shortcut = QShortcut(QKeySequence("Ctrl+Alt+S"), self)
            self.settings_shortcut.activated.connect(self.open_settings)

            root = QWidget()
            shell = QVBoxLayout(root)
            shell.setContentsMargins(0, 0, 0, 0)
            shell.setSpacing(0)
            shell.addWidget(self.build_runtime_topbar())
            columns = QHBoxLayout()
            columns.setContentsMargins(0, 0, 0, 0)
            columns.setSpacing(0)
            order_panel = self.build_order_panel()
            product_panel = self.build_product_panel()
            # The web designer controls pane order, while the splitter keeps both
            # panes usable on 14-15 inch POS screens instead of squeezing buttons.
            order_x = self._layout_x("cart", 8)
            product_x = self._layout_x("product_grid", 1)
            splitter = QSplitter(Qt.Horizontal)
            splitter.setObjectName("primarySplitter")
            splitter.setChildrenCollapsible(False)
            splitter.setHandleWidth(6)
            if order_x < product_x:
                first, second = order_panel, product_panel
                first.setMinimumWidth(360)
                second.setMinimumWidth(360)
            else:
                first, second = product_panel, order_panel
                first.setMinimumWidth(360)
                second.setMinimumWidth(360)
            splitter.addWidget(first)
            splitter.addWidget(second)
            # Keep the same product/cart ratio as the Web POS. The designer owns
            # the ratio; the minimum widths above only protect touch controls.
            first_is_product = first is product_panel
            first_ratio = layout_runtime["product_width"] if first_is_product else layout_runtime["cart_width"]
            second_ratio = layout_runtime["cart_width"] if first_is_product else layout_runtime["product_width"]
            splitter.setStretchFactor(0, first_ratio)
            splitter.setStretchFactor(1, second_ratio)
            splitter.setSizes([first_ratio * 10, second_ratio * 10])
            self.primary_splitter = splitter
            columns.addWidget(splitter)
            shell.addLayout(columns, 1)
            self.setCentralWidget(root)

            self.refresh_products()
            self.refresh_order()
            # ราคาที่มีผลตามเวลาอาจเปลี่ยนระหว่างเปิดโปรแกรม จึงวาดปุ่มสินค้า
            # ใหม่เป็นระยะโดยใช้ clock ที่ sync จาก ERP ไม่ต้อง build รุ่นใหม่
            self.price_timer = QTimer(self)
            self.price_timer.timeout.connect(self.refresh_products)
            self.price_timer.start(30000)

        def resizeEvent(self, event) -> None:
            """Keep the working area usable on common 14-15 inch POS screens."""
            super().resizeEvent(event)
            compact = self.width() <= 1450 or self.height() <= 900
            mode_changed = self.property("compact") != compact
            if mode_changed:
                self.setProperty("compact", compact)
                self.style().unpolish(self)
                self.style().polish(self)

            columns = self._product_columns_for_width()
            viewport = getattr(self, "product_scroll", None)
            view_size = (
                viewport.viewport().width(), viewport.viewport().height()
            ) if viewport is not None else None
            size_changed = getattr(self, "_product_view_size", None) != view_size
            if mode_changed or columns != self._product_columns or size_changed:
                self._product_view_size = view_size
                self.refresh_products()

        def build_runtime_topbar(self) -> QWidget:
            """Compact context bar matching the Web POS and honoring designer toggles."""
            bar = QWidget()
            bar.setObjectName("brandBar")
            layout = QHBoxLayout(bar)
            layout.setContentsMargins(10, 4, 10, 4)
            layout.setSpacing(6)

            name = QLabel("PopCentral Web POS")
            name.setObjectName("brandName")
            layout.addWidget(name)

            branch_name = (online.profile.get("branch_name") if online is not None else None) or service._setting("branch_name") or f"สาขา {branch_id}"
            context = [
                ("show_branch", "สาขา", branch_name),
                ("show_terminal", "เครื่อง", terminal_id),
                ("show_seller", "คนขาย", "ยังไม่เลือก"),
                ("show_shift", "กะ", "ยังไม่เปิดกะ"),
            ]
            self.runtime_context = {}
            for key, label, value in context:
                chip = QLabel(f"{label} {value}")
                chip.setObjectName("runtimeChip")
                chip.setProperty("contextKey", key)
                chip.setVisible(bool(layout_runtime.get(key, True)))
                layout.addWidget(chip)
                self.runtime_context[key] = chip

            layout.addStretch(1)

            self.auth_button = QPushButton("เลือกคนขายแล้ว")
            self.auth_button.setObjectName("headerAction")
            self.auth_button.setToolTip("เลือกคนขายและเปิดกะขาย")
            self.auth_button.clicked.connect(self.ensure_sale_session)
            layout.addWidget(self.auth_button)

            # ปุ่มใหญ่มีคำกำกับ — เดิมเป็น ⚙ กว้าง 36px กดด้วยนิ้วบนจอสัมผัสยาก
            self.settings_button = QPushButton("ตั้งค่า / กะ ▾")
            self.settings_button.setObjectName("menuAction")
            self.settings_button.setMinimumSize(132, 40)
            self.settings_button.setToolTip("ตั้งค่า POS · ยอดวันนี้ · เงินสด · ปิดกะ (Ctrl+Alt+S เปิดตั้งค่า)")
            settings_menu = QMenu(self.settings_button)
            settings_menu.setObjectName("bigMenu")
            settings_menu.addAction("ตั้งค่า POS", self.open_settings)
            settings_menu.addSeparator()
            settings_menu.addAction("ยอดวันนี้", self.show_daily_sales)
            settings_menu.addAction("เงินสด", self.record_cash_movement)
            settings_menu.addAction("ปิดกะ", self.close_current_shift)
            self.settings_button.setMenu(settings_menu)
            layout.addWidget(self.settings_button)
            return bar

        def refresh_runtime_context(self) -> None:
            """Refresh small context chips after selecting a cashier or closing a shift."""
            if not getattr(self, "runtime_context", None):
                return
            cashier_name = self.cashier["name"] if self.cashier is not None else "ยังไม่เลือก"
            shift_text = f"เปิดอยู่ #{self.shift_id}" if self.shift_id is not None else "ยังไม่เปิดกะ"
            self.runtime_context["show_seller"].setText(f"คนขาย {cashier_name}")
            self.runtime_context["show_shift"].setText(f"กะ {shift_text}")
            self.runtime_context["show_shift"].setProperty("shiftOpen", "true" if self.shift_id is not None else "false")
            self.runtime_context["show_shift"].style().unpolish(self.runtime_context["show_shift"])
            self.runtime_context["show_shift"].style().polish(self.runtime_context["show_shift"])
            if getattr(self, "auth_button", None) is not None:
                self.auth_button.setText(
                    f"คนขาย: {cashier_name}" if self.cashier is not None else "เลือกคนขายแล้ว"
                )

        # ---------- พื้นที่บิล ----------

        def build_order_panel(self) -> QWidget:
            panel = QWidget()
            panel.setObjectName("orderPanel")
            layout = QVBoxLayout(panel)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)

            head = QWidget()
            head.setObjectName("orderHead")
            head_layout = QVBoxLayout(head)
            head_layout.setContentsMargins(10, 6, 10, 6)
            head_layout.setSpacing(4)
            title_row = QHBoxLayout()
            title = QLabel("รายการขาย")
            title_row.addWidget(title)
            title_row.addStretch(1)
            clear_header = QPushButton("ล้างรายการ")
            clear_header.setObjectName("headerAction")
            clear_header.clicked.connect(self.clear_order)
            title_row.addWidget(clear_header)
            head_layout.addLayout(title_row)

            self.cashier_label = QLabel(f"รายการขาย · ยังไม่ได้เริ่มขาย · v{APP_VERSION}")
            self.cashier_label.setWordWrap(True)
            self.cashier_label.setVisible(False)
            head_layout.addWidget(self.cashier_label)
            layout.addWidget(head)

            self.table = QTableWidget(0, 4)
            self.table.setHorizontalHeaderLabels(["สินค้า", "จำนวน", "ราคา", "รวม"])
            self.table.verticalHeader().setVisible(False)
            self.table.setSelectionBehavior(QTableWidget.SelectRows)
            self.table.setEditTriggers(QTableWidget.NoEditTriggers)
            self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
            for column in (1, 2, 3):
                self.table.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeToContents)
            self.table.itemSelectionChanged.connect(self.on_line_selected)
            layout.addWidget(self.table, 1)

            totals = QWidget()
            totals.setObjectName("totalBox")
            totals_layout = QVBoxLayout(totals)
            self.subtotal_label = QLabel()
            self.subtotal_label.setObjectName("totalLabel")
            self.vat_label = QLabel()
            self.vat_label.setObjectName("vatLine")
            self.grand_label = QLabel()
            self.grand_label.setObjectName("grandTotal")
            self.grand_label.setAlignment(Qt.AlignRight)
            totals_layout.addWidget(self.subtotal_label)
            totals_layout.addWidget(self.vat_label)
            totals_layout.addWidget(self.grand_label)
            layout.addWidget(totals)

            layout.addWidget(self.build_numpad())

            self.status = QLabel()
            self.status.setObjectName("statusBar")
            layout.addWidget(self.status)
            return panel

        def _layout_x(self, component_type: str, fallback: int) -> int:
            return next((int(item.get("x", fallback)) for item in layout_config.get("components", [])
                         if item.get("type") == component_type), fallback)

        def build_numpad(self) -> QWidget:
            box = QWidget()
            box.setObjectName("saleKeypad")
            grid = QGridLayout(box)
            grid.setSpacing(3)

            self.mode_group = QButtonGroup(box)
            for column, (mode, label) in enumerate([(QTY, "จำนวน"), (PRICE, "ราคา"), (DISCOUNT, "ส่วนลด")]):
                button = QPushButton(label)
                button.setMinimumHeight(28)
                button.setCheckable(True)
                button.setChecked(mode == QTY)
                button.clicked.connect(lambda _, value=mode: self.set_mode(value))
                self.mode_group.addButton(button)
                grid.addWidget(button, 0, column)

            for row, keys in enumerate(NUMPAD_KEYS, start=1):
                for column, key in enumerate(keys):
                    button = QPushButton("⌫" if key == "backspace" else key)
                    button.setMinimumHeight(28)
                    button.clicked.connect(lambda _, value=key: self.press(value))
                    grid.addWidget(button, row, column)

            # ไม่มีปุ่ม +/− แล้ว บิลขายติดลบ ERP ไม่รับ คืนของต้องทำเป็นใบรับคืน
            remove = QPushButton("ลบรายการ")
            remove.setMinimumHeight(28)
            remove.setObjectName("voidBtn")
            remove.clicked.connect(self.remove_line)
            grid.addWidget(remove, 5, 0, 1, 2)

            receipt = QPushButton("ดูใบเสร็จล่าสุด")
            receipt.setMinimumHeight(28)
            receipt.clicked.connect(self.show_last_receipt)
            grid.addWidget(receipt, 5, 2)

            clear = QPushButton("ล้างบิล")
            clear.setMinimumHeight(32)
            clear.clicked.connect(self.clear_order)
            grid.addWidget(clear, 6, 0)

            pay = QPushButton("รับชำระเงิน")
            pay.setMinimumHeight(34)
            pay.setObjectName("payBtn")
            pay.clicked.connect(self.pay)
            grid.addWidget(pay, 6, 1, 1, 2)
            return box

        # ---------- พื้นที่สินค้า ----------

        def build_product_panel(self) -> QWidget:
            panel = QWidget()
            panel.setObjectName("productPanel")
            layout = QVBoxLayout(panel)
            layout.setContentsMargins(14, 12, 14, 12)
            layout.setSpacing(10)

            product_head = QWidget()
            product_head.setObjectName("productHead")
            product_head_layout = QHBoxLayout(product_head)
            product_head_layout.setContentsMargins(10, 7, 10, 7)
            product_title = QLabel("สินค้า")
            product_title.setObjectName("productTitle")
            product_hint = QLabel("โหลดทีละ 100 รายการ · ค้นหาเพิ่มได้")
            product_hint.setObjectName("productHint")
            product_head_layout.addWidget(product_title)
            product_head_layout.addStretch(1)
            product_head_layout.addWidget(product_hint)
            refresh = QPushButton("รีเฟรช")
            refresh.setMaximumWidth(78)
            refresh.clicked.connect(self.refresh_products)
            product_head_layout.addWidget(refresh)
            layout.addWidget(product_head)

            self.scan = QLineEdit()
            self.scan.setPlaceholderText("สแกนบาร์โค้ด หรือค้นหาชื่อสินค้า / SKU")
            self.scan.returnPressed.connect(self.on_scan)
            self.scan.textChanged.connect(self.refresh_products)
            layout.addWidget(self.scan)

            self.scan_hint = QLabel("สแกนแล้วกด Enter เพื่อเพิ่มอัตโนมัติ · สินค้าปกติเข้า 1 ชิ้น · สินค้าชั่งเท่านั้นที่กรอกน้ำหนักเองได้")
            self.scan_hint.setObjectName("scanHint")
            layout.addWidget(self.scan_hint)

            self.category_host = QWidget()
            self.category_bar = QHBoxLayout(self.category_host)
            self.category_bar.setSpacing(8)
            self.category_host.setVisible(False)
            layout.addWidget(self.category_host)

            self.grid_host = QWidget()
            self.grid = QGridLayout(self.grid_host)
            self.grid.setContentsMargins(0, 0, 0, 0)
            self.product_scroll = QScrollArea()
            self.product_scroll.setObjectName("productScroll")
            self.product_scroll.setWidgetResizable(True)
            self.product_scroll.setWidget(self.grid_host)
            layout.addWidget(self.product_scroll, 1)

            self.build_category_bar()
            return panel

        def _product_columns_for_width(self) -> int:
            """Use the published count, reducing only when a narrow display cannot fit it."""
            configured = int(self.layout_runtime.get("product_columns", 4))
            available = self.grid_host.width()
            if available <= 0:
                return max(2, min(8, configured))
            gap = layout_metrics["gap"]
            minimum_tile = 100 if self.property("compact") else 110
            max_fit = max(2, (available + gap) // (minimum_tile + gap))
            return max(2, min(8, configured, max_fit))

        def build_category_bar(self) -> None:
            group = QButtonGroup(self)
            for name in categories(service.db):
                button = QPushButton(name)
                button.setCheckable(True)
                button.setChecked(name == ALL_CATEGORIES)
                button.clicked.connect(lambda _, value=name: self.set_category(value))
                group.addButton(button)
                self.category_bar.addWidget(button)
            self.category_bar.addStretch(1)

        def set_category(self, name: str) -> None:
            self.category = name
            self.refresh_products()

        def refresh_products(self) -> None:
            while self.grid.count():
                self.grid.takeAt(0).widget().deleteLater()

            columns = self._product_columns_for_width()
            self._product_columns = columns
            self.grid.setHorizontalSpacing(layout_metrics["gap"])
            self.grid.setVerticalSpacing(layout_metrics["gap"])
            available = max(self.grid_host.width(), columns * 80 + (columns - 1) * layout_metrics["gap"])
            tile_width = max(80, (available - (columns - 1) * layout_metrics["gap"]) // columns)
            # Keep product cards at the published compact height. Stretching
            # them to fill the viewport made the product buttons dominate the
            # screen and left too little room for the customer-facing bill.
            # Extra products remain available by scrolling inside this panel.
            row_height = layout_metrics["card"]
            term = self.scan.text().strip()
            # ค้นได้ทั้งชื่อ รหัส และบาร์โค้ด ตัวเลขสั้นยังไม่กรอง กันตารางกระพริบระหว่างเริ่มยิงสแกน
            search = "" if term.isdigit() and len(term) < 4 else term
            for index, product in enumerate(product_grid(service.db, category=self.category, search=search)):
                price, _ = service.effective_price(int(product["id"]), product["price"] or 0)
                sku = str(product["sku"] or "").strip()
                unit = str(product["unit_name"] or "หน่วย")
                tile = QToolButton()
                tile.setObjectName("tile")
                tile.setToolButtonStyle(Qt.ToolButtonTextOnly)
                tile.setText(f"{product['name']}\n{price:,.2f} ฿ / {unit}" + (f"\n{sku}" if sku else ""))
                tile.setToolTip(str(product["name"] or ""))
                tile.setMinimumSize(QSize(tile_width, row_height))
                tile.setMaximumHeight(row_height)
                tile.clicked.connect(lambda _, row=product: self.add_product_row(row))
                self.grid.addWidget(tile, index // columns, index % columns)
            for column in range(max(PRODUCT_TILE_COLUMNS, columns)):
                self.grid.setColumnStretch(column, 1 if column < columns else 0)

        # ---------- การกระทำ ----------

        def is_scale_product(self, product) -> bool:
            name = str(product["name"] or "")
            sku = str(product["sku"] or "")
            if re.search(r"ชั่ง|น้ำหนัก", name) or re.fullmatch(r"80[01]\d{3}", sku):
                return True
            return service.db.execute(
                """SELECT 1 FROM product_barcodes
                   WHERE product_id = ? AND barcode_type IN ('SCALE_PLU', 'SCALE_WEIGHT') LIMIT 1""",
                (int(product["id"]),),
            ).fetchone() is not None

        def add_product_row(self, product) -> None:
            price, price_version = service.effective_price(int(product["id"]), product["price"] or 0)
            if price <= 0:
                QMessageBox.warning(self, "ยังไม่ได้ตั้งราคา", f"{product['name']} ยังไม่มีราคาขาย")
                return

            if self.is_scale_product(product):
                quantity, ok = QInputDialog.getDouble(
                    self, "กรอกน้ำหนัก", f"{product['name']}\nราคาต่อกิโลกรัม {price:,.2f} บาท\nน้ำหนัก (กิโลกรัม)",
                    0.001, 0.001, 999999.999, 3,
                )
            else:
                # การเลือกการ์ดสินค้าปกติเท่ากับยิงสินค้า 1 หน่วย
                # ถ้าต้องการหลายชิ้นให้กด + ในรายการขายหลังเพิ่มแล้ว
                quantity, ok = Decimal("1"), True
            if not ok:
                return

            self.order.add_product(OrderLine(
                product_id=int(product["id"]), name=product["name"], unit_name=product["unit_name"],
                qty=Decimal(str(quantity)), unit_price=price, is_vat=bool(product["is_vat"]), price_version=price_version,
            ))
            self.refresh_order()

        def on_scan(self) -> None:
            scanned = self.scan.text().strip()
            if not scanned:
                return

            # หาบาร์โค้ดที่ลงทะเบียนไว้ก่อนเสมอ แล้วค่อยตีความเป็นป้ายชั่ง
            # กันสินค้านำเข้าที่ขึ้นต้น 800 ถูกอ่านเป็นป้ายชั่งแล้วคิดเงินผิด
            product = service.lookup_barcode(scanned)
            if product:
                try:
                    cart_line = service.barcode_cart_line(scanned)
                except ValueError as error:
                    QMessageBox.warning(self, "หน่วยขาย", str(error))
                    return
                self.order.add_product(OrderLine(
                    product_id=int(product["id"]), name=product["name"],
                    unit_name=product["barcode_unit_name"] or product["unit_name"],
                    qty=cart_line.qty, unit_price=cart_line.unit_price, price_version=cart_line.price_version,
                    is_vat=bool(product["is_vat"]), barcode=product["barcode"], source_barcode=scanned,
                    barcode_type=product["barcode_type"],
                ))
                self.finish_scan()
                return

            if decode_scale_label(service.db, scanned) is not None:
                try:
                    cart_line = scale_cart_line(service.db, scanned)
                except ValueError as error:
                    QMessageBox.warning(self, "ป้ายเครื่องชั่ง", str(error))
                    return
                detail = service.db.execute(
                    "SELECT name, unit_name, is_vat FROM products WHERE id = ?", (cart_line.product_id,)
                ).fetchone()
                self.order.add_product(OrderLine(
                    product_id=cart_line.product_id, name=detail["name"], unit_name=detail["unit_name"],
                    qty=cart_line.qty, unit_price=cart_line.unit_price, is_vat=bool(detail["is_vat"]),
                    barcode=cart_line.barcode, source_barcode=cart_line.source_barcode,
                    barcode_type="SCALE_WEIGHT", price_version=cart_line.price_version, locked_qty=True,
                ))
                self.finish_scan()
                return

            QMessageBox.warning(self, "ไม่พบสินค้า", f"ไม่พบบาร์โค้ด {scanned}")

        def finish_scan(self) -> None:
            self.scan.clear()
            self.scan.setFocus()
            self.refresh_order()

        def set_mode(self, mode: str) -> None:
            if mode in (PRICE, DISCOUNT) and not self.approve_adjustment():
                # ไม่อนุมัติ = กลับไปโหมดจำนวน ปุ่มที่กดค้างไว้ต้องเด้งกลับด้วย
                self.order.set_mode(QTY)
                for button in self.mode_group.buttons():
                    button.setChecked(button.text() == "จำนวน")
                return
            self.order.set_mode(mode)

        def reset_mode_buttons(self) -> None:
            # บิลใหม่เริ่มที่โหมดจำนวนเสมอ และต้องขออนุมัติส่วนลดใหม่
            for button in self.mode_group.buttons():
                button.setChecked(button.text() == "จำนวน")

        def approve_adjustment(self) -> bool:
            """แก้ราคาหรือให้ส่วนลด = เงินหายจากลิ้นชักได้ ต้องมีคนรับผิดชอบชื่อตัวเองทุกบิล

            หัวหน้าที่เป็นคนขายอยู่อนุมัติได้เลย คนอื่นต้องให้หัวหน้าเลือกชื่อแล้วใส่ PIN ของตัวเอง
            ชื่อผู้อนุมัติถูกส่งขึ้น ERP พร้อมยอดส่วนลด
            """
            if self.order.adjustment_approved_by:
                return True
            role = str(self.cashier["role"] or "").lower() if self.cashier is not None else ""
            if role in {"manager", "supervisor"}:
                self.order.adjustment_approved_by = f"ผู้จัดการ {self.cashier['name']}"
                return True
            if not service.has_local_it_pin():
                QMessageBox.warning(
                    self, "ต้องให้ผู้จัดการอนุมัติ",
                    "การแก้ราคาและให้ส่วนลดต้องให้ผู้จัดการอนุมัติ\n"
                    "เครื่องนี้ยังไม่ได้ตั้งรหัสผู้ดูแลเครื่อง ให้ผู้จัดการเป็นคนขายบิลนี้ หรือให้ IT ตั้งรหัสใน ตั้งค่า / กะ › ตั้งค่า POS",
                )
                return False
            from PySide6.QtWidgets import QInputDialog
            pin, ok = QInputDialog.getText(
                self, "อนุมัติส่วนลด", "แก้ราคา/ให้ส่วนลดบิลนี้ ต้องให้ผู้จัดการกรอกรหัสผู้ดูแลเครื่อง", QLineEdit.Password
            )
            if not ok:
                return False
            if not service.verify_local_it_pin(pin):
                QMessageBox.warning(self, "อนุมัติไม่สำเร็จ", "รหัสผู้ดูแลเครื่องไม่ถูกต้อง")
                return False
            cashier_name = self.cashier["name"] if self.cashier is not None else "-"
            self.order.adjustment_approved_by = f"รหัสผู้ดูแลเครื่อง (คนขาย {cashier_name})"
            return True

        def press(self, key: str) -> None:
            self.order.press(key)
            self.refresh_order(keep_selection=True)

        def on_line_selected(self) -> None:
            rows = self.table.selectionModel().selectedRows()
            self.order.select(rows[0].row() if rows else None)

        def remove_line(self) -> None:
            self.order.remove_selected()
            self.refresh_order()

        def clear_order(self) -> None:
            if self.order.lines and QMessageBox.question(
                self, "ล้างบิล", "ล้างรายการทั้งบิลใช่หรือไม่"
            ) != QMessageBox.Yes:
                return
            self.order.clear()
            self.reset_mode_buttons()
            self.refresh_order()

        def pay(self) -> None:
            if not self.order.lines:
                return
            if not self.ensure_sale_session():
                return
            dialog = PaymentDialog(self, self.order)
            if dialog.exec() != QDialog.Accepted:
                return

            try:
                document_no = service.next_document_no(terminal_id)
                sale_id = service.checkout(
                    document_no=document_no,
                    branch_id=branch_id, terminal_id=terminal_id, shift_id=self.shift_id,
                    cashier_id=int(self.cashier["id"]), lines=self.order.to_cart_lines(),
                    payment_method=dialog.payment_method, paid_amount=dialog.tendered(),
                    payment_reference=str(dialog.qr_config.get("code") or "") or None,
                    qr_payload=dialog.qr_payload,
                    payment_confirmed=dialog.payment_method == "transfer" and dialog.transfer_confirmed.isChecked(),
                    transfer_account_last4=dialog.transfer_account_last4.text().strip() or None,
                    adjustment_approved_by=self.order.adjustment_approved_by,
                )
                if online is not None:
                    online.worker.wake()  # ส่งบิลขึ้น ERP ทันที ไม่รอรอบถัดไป
            except Exception as error:
                QMessageBox.critical(self, "บันทึกบิลไม่สำเร็จ", str(error))
                return

            self.last_sale_id = sale_id
            printer_name = str(SettingsService(service.db).get_device_setting("windows_printer_queue", "") or "")
            if printer_name:
                try:
                    print_text_to_windows_queue(
                        receipt_for(service.db, sale_id), printer_name,
                        paper_width_mm=active_paper_width(service.db),
                    )
                    service.db.execute(
                        "UPDATE print_jobs SET status = 'printed', attempts = attempts + 1, last_error = NULL WHERE sale_id = ?",
                        (sale_id,),
                    )
                    service.db.commit()
                except Exception as error:
                    # Sale is already committed locally. Keep it sellable and leave a
                    # diagnosable queue record instead of rolling back a paid bill.
                    service.db.execute(
                        "UPDATE print_jobs SET status = 'failed', attempts = attempts + 1, last_error = ? WHERE sale_id = ?",
                        (str(error)[:500], sale_id),
                    )
                    service.db.commit()
                else:
                    if dialog.payment_method == "cash" and SettingsService(service.db).get_device_setting("cash_drawer_enabled", "1") == "1":
                        try:
                            open_cash_drawer(printer_name)
                        except Exception as error:
                            QMessageBox.warning(self, "เปิดลิ้นชักไม่สำเร็จ", str(error))
            detail = (f"เงินทอน {self.order.change_for(dialog.tendered()):,.2f} บาท"
                      if dialog.payment_method == "cash" else "รับชำระผ่านโอน / QR แล้ว")
            QMessageBox.information(self, "รับชำระแล้ว", f"บิล {document_no}\n{detail}")
            self.order.clear()
            self.reset_mode_buttons()
            self.refresh_order()

        def pin_login(self):
            """รับ PIN 4 หลัก ยืนยันอัตโนมัติ แล้วค้นหา/ยืนยันแคชเชียร์"""
            dialog = CashierPinDialog(self)
            dialog.show()
            dialog.raise_()
            dialog.activateWindow()
            app.processEvents()
            if dialog.exec() != QDialog.Accepted:
                return None
            pin = dialog.pin_input.text()
            if len(pin) != 4 or not pin.isascii() or not pin.isdigit():
                return None
            if online is None or not online.online:
                cashier = service.find_cashier_by_pin(pin)
                if cashier is None:
                    QMessageBox.warning(self, "เข้าใช้งานไม่ได้", "PIN ไม่ถูกต้อง หรือคนนี้ยังไม่เคยล็อกอินออนไลน์ที่เครื่องนี้")
                return cashier
            try:
                # ใช้ credential ที่ตรวจใน SQLite เพื่อระบุตัวตนก่อน แล้วให้ ERP
                # ตรวจ PIN ซ้ำกับคนขายคนนั้นโดยตรง แทน bcrypt check ทุกคนในสาขา.
                cached_cashier = service.find_cashier_by_pin(pin, record_success=False)
                cached_server_id = cached_cashier["server_id"] if cached_cashier else None
                selected = online.provisioning.online_cashier_login(
                    pin,
                    cashier_server_id=int(cached_server_id) if cached_server_id else None,
                )
                if selected.get("selection_required"):
                    # PIN ซ้ำจากข้อมูลเก่า: ให้เลือกชื่อ กันบิลเข้าผิดคน
                    people = selected["cashiers"]
                    name, confirmed = QInputDialog.getItem(
                        self, "PIN ซ้ำกัน", "เลือกชื่อคนขาย", [str(p["name"]) for p in people], 0, False
                    )
                    if not confirmed:
                        return None
                    chosen = next(p for p in people if str(p["name"]) == name)
                    selected = online.provisioning.online_cashier_login(pin, cashier_server_id=int(chosen["id"]))
                online.worker.wake()
            except Exception as error:
                if "network:" not in str(error):
                    QMessageBox.warning(self, "เข้าใช้งานไม่ได้", str(error))
                    return None
                online.online = False
                return service.find_cashier_by_pin(pin)
            return service.db.execute(
                "SELECT * FROM local_cashiers WHERE id = ?", (int(selected["local_cashier_id"]),)
            ).fetchone()

        def ensure_sale_session(self) -> bool:
            """เลือกคนขาย ยืนยัน PIN ตามโหมดของ ERP แล้วเปิดกะเมื่อเริ่มขาย"""
            if self.cashier is not None and self.shift_id is not None:
                if online is not None and online.online:
                    server_shift = service.db.execute(
                        "SELECT server_id FROM shifts WHERE id = ?", (self.shift_id,)
                    ).fetchone()
                    if not server_shift or not server_shift["server_id"]:
                        online.worker.wake()
                        QMessageBox.information(
                            self,
                            "กำลังเชื่อมต่อ ERP",
                            "กะเปิดในเครื่องแล้ว แต่กำลังยืนยันกะกับ ERP\nกรุณารอสักครู่แล้วกดคิดเงินอีกครั้ง",
                        )
                        return False
                return True

            cashier = self.pin_login()
            if cashier is None:
                return False

            existing_shift = service.db.execute(
                "SELECT id, cashier_id, opening_cash FROM shifts WHERE terminal_id = ? AND status = 'open'",
                (terminal_id,),
            ).fetchone()
            if existing_shift and int(existing_shift["cashier_id"]) != int(cashier["id"]):
                QMessageBox.warning(self, "เริ่มขายไม่ได้", "เครื่องนี้มีกะของแคชเชียร์คนอื่นเปิดอยู่ ต้องปิดกะหรือส่งมอบกะก่อน")
                return False

            if existing_shift:
                existing_dialog = ExistingShiftDialog(self, existing_shift)
                existing_dialog.show()
                existing_dialog.raise_()
                existing_dialog.activateWindow()
                app.processEvents()
                if existing_dialog.exec() != QDialog.Accepted:
                    return False
                opening_cash = money(existing_shift["opening_cash"])
                if existing_dialog.close_existing:
                    # Attach the selected operator to the existing shift so the
                    # normal audited close flow can reconcile it before reopening.
                    self.cashier = cashier
                    self.shift_id = int(existing_shift["id"])
                    self.opening_cash = opening_cash
                    self.close_current_shift()
                    if self.shift_id is not None:
                        self.cashier = None
                        self.shift_id = None
                        self.opening_cash = None
                        return False
                    existing_shift = None

            opening_note = None
            if not existing_shift:
                # Use our own numeric dialog: Qt's static getDouble dialog can be
                # covered by the Windows On-Screen Keyboard on touch POS devices.
                carried_float = None
                require_opening_note = online is None or not online.online
                if online is not None and online.online:
                    cashier_server_id = cashier["server_id"]
                    if not cashier_server_id:
                        QMessageBox.warning(
                            self,
                            "คนขายยังไม่พร้อม",
                            "คนขายรายนี้ยังไม่มีรหัสจาก ERP กรุณาอัปเดตรายชื่อคนขายก่อนเปิดกะ",
                        )
                        return False
                    try:
                        float_state = online.provisioning.opening_float(
                            branch_id=branch_id,
                            cashier_server_id=int(cashier_server_id),
                        )
                        if float_state.get("carried_float") is not None:
                            carried_float = money(float_state["carried_float"])
                    except Exception as error:
                        if "network:" not in str(error):
                            QMessageBox.warning(self, "อ่านยอดยกมาต้นกะไม่ได้", str(error))
                            return False
                        online.online = False
                        require_opening_note = True
                opening_dialog = OpeningShiftDialog(
                    self, carried_float=carried_float, require_note=require_opening_note
                )
                opening_dialog.show()
                opening_dialog.raise_()
                opening_dialog.activateWindow()
                app.processEvents()
                if opening_dialog.exec() != QDialog.Accepted:
                    return False
                opening_cash = opening_dialog.opening_cash
                opening_note = opening_dialog.opening_note

            try:
                shift_id = service.open_shift(
                    branch_id, terminal_id, int(cashier["id"]), opening_cash,
                    opening_note=opening_note,
                )
            except Exception as error:
                QMessageBox.warning(self, "เริ่มขายไม่ได้", str(error))
                return False

            self.cashier = cashier
            self.shift_id = shift_id
            self.opening_cash = opening_cash
            if online is not None:
                try:
                    # Never wait for ERP from the GUI thread. The sync worker opens the
                    # server shift first, then uploads any sale that belongs to it.
                    service.queue_shift_open(self.shift_id)
                    online.worker.wake()
                except Exception as error:
                    # The local shift is already committed and remains usable. Keep the
                    # reason visible in the normal sync queue instead of blocking sales.
                    service.record_auth_event(
                        str(self.cashier["code"] or ""), "shift_open_queue",
                        False,
                        str(error)[:500],
                    )

            self.cashier_label.setText(
                f"บิลปัจจุบัน · {self.cashier['name']} · เงินทอนต้นกะ {opening_cash:,.2f} บาท"
            )
            self.refresh_runtime_context()
            self.auth_button.setText(f"คนขาย: {self.cashier['name']}")
            self.auth_button.setEnabled(False)
            layout_version = layout_config.get("layout_version", layout_config.get("version", 1))
            self.setWindowTitle(f"JET POS v{APP_VERSION} — {self.cashier['name']} · Layout {layout_version}")
            self.refresh_order(keep_selection=True)
            return True

        def record_cash_movement(self) -> None:
            if self.shift_id is None:
                QMessageBox.information(self, "ยังไม่มีกะขาย", "เริ่มขายและเปิดกะก่อนบันทึกรายการเงินสด")
                return
            from PySide6.QtWidgets import QInputDialog
            labels = {"เงินเข้าลิ้นชัก": "cash_in", "นำส่งเงิน": "drop", "เบิกจ่าย": "payout"}
            label, ok = QInputDialog.getItem(self, "รายการเงินสด", "ประเภท", list(labels), 0, False)
            if not ok:
                return
            value, ok = QInputDialog.getDouble(self, "รายการเงินสด", "จำนวนเงิน (บาท)", 0.00, 0.01, 999999999.99, 2)
            if not ok:
                return
            reason, ok = QInputDialog.getText(self, "รายการเงินสด", "เหตุผล")
            if not ok or not reason.strip():
                return
            try:
                movement_uuid = service.record_cash_movement(
                    shift_id=self.shift_id, movement_type=labels[label], amount=money(str(value)), reason=reason.strip()
                )
            except Exception as error:
                QMessageBox.warning(self, "บันทึกไม่สำเร็จ", str(error))
                return
            local = service.db.execute(
                "SELECT server_id FROM shifts WHERE id = ?", (self.shift_id,)
            ).fetchone()
            if online is not None and online.online and local and local["server_id"]:
                try:
                    online.provisioning.record_server_cash_movement(
                        server_shift_id=int(local["server_id"]), movement_type=labels[label],
                        amount=value, reason=reason.strip(), movement_uuid=movement_uuid,
                    )
                    service.db.execute(
                        "UPDATE cash_movements SET sync_status = 'synced' WHERE movement_uuid = ?", (movement_uuid,)
                    )
                    service.db.execute(
                        "UPDATE sync_outbox SET status = 'synced', synced_at = ?, last_error = NULL WHERE aggregate_uuid = ?",
                        (service._now(), f"cash:{movement_uuid}"),
                    )
                    service.db.commit()
                except Exception as error:
                    QMessageBox.warning(self, "บันทึกในเครื่องแล้ว", f"ERP ยังไม่รับรายการนี้: {error}\nระบบจะลองส่งให้อัตโนมัติ")
            summary = service.shift_cash_summary(self.shift_id)
            self.status.setText(f"ยอดในลิ้นชักที่ควรมี {summary.expected_cash:,.2f} บาท")

        def close_current_shift(self) -> None:
            if self.shift_id is None:
                QMessageBox.information(self, "ยังไม่มีกะขาย", "ยังไม่มีกะที่เปิดอยู่")
                return
            from PySide6.QtWidgets import QInputDialog
            summary = service.shift_cash_summary(self.shift_id)
            counted, ok = QInputDialog.getDouble(
                self, "ปิดกะขาย", f"เงินสดนับจริง (ควรมี {summary.expected_cash:,.2f} บาท)",
                float(summary.expected_cash), 0.00, 999999999.99, 2,
            )
            if not ok:
                return
            note, ok = QInputDialog.getText(self, "ปิดกะขาย", "หมายเหตุ (ถ้ามี)")
            if not ok:
                return
            local_shift = service.db.execute("SELECT uuid, server_id FROM shifts WHERE id = ?", (self.shift_id,)).fetchone()
            try:
                closed = service.close_shift(shift_id=self.shift_id, counted_cash=money(str(counted)), closing_note=note.strip())
            except Exception as error:
                QMessageBox.warning(self, "ปิดกะไม่ได้", str(error))
                return
            if online is not None and online.online and local_shift and local_shift["server_id"]:
                aggregate_uuid = f"shift:{local_shift['uuid']}:close"
                try:
                    online.provisioning.close_server_shift(
                        server_shift_id=int(local_shift["server_id"]), counted_cash=closed.counted_cash,
                        closing_note=note.strip() or None, idempotency_key=aggregate_uuid,
                    )
                    service.db.execute(
                        "UPDATE sync_outbox SET status = 'synced', synced_at = ?, last_error = NULL WHERE aggregate_uuid = ?",
                        (service._now(), aggregate_uuid),
                    )
                    service.db.commit()
                except Exception as error:
                    QMessageBox.warning(self, "ปิดกะในเครื่องแล้ว", f"ERP ยังไม่รับการปิดกะ: {error}\nระบบจะลองส่งให้อัตโนมัติ")
            difference = closed.cash_difference or Decimal("0")
            QMessageBox.information(self, "ปิดกะแล้ว", f"ยอดที่ควรมี {closed.expected_cash:,.2f} บาท\nส่วนต่าง {difference:,.2f} บาท")
            self.cashier = None
            self.shift_id = None
            self.opening_cash = None
            self.auth_button.setText("เลือกคนขายแล้ว")
            self.auth_button.setEnabled(True)
            self.cashier_label.setText(f"รายการขาย · ยังไม่ได้เริ่มขาย · v{APP_VERSION}")
            self.refresh_runtime_context()
            self.setWindowTitle(
                f"JET POS v{APP_VERSION} — พร้อมใช้งาน · Layout "
                f"{layout_config.get('layout_version', layout_config.get('version', 1))}"
            )

        def open_settings(self) -> None:
            SettingsDialog(self, self.last_sale_id).exec()

        def show_last_receipt(self) -> None:
            if self.last_sale_id is None:
                QMessageBox.information(self, "ใบเสร็จ", "ยังไม่มีบิลในกะนี้")
                return
            dialog = QDialog(self)
            dialog.setWindowTitle("ใบเสร็จล่าสุด")
            dialog.setWindowFlag(Qt.WindowCloseButtonHint, True)
            dialog.setMinimumWidth(420)
            layout = QVBoxLayout(dialog)
            body = QLabel(receipt_for(service.db, self.last_sale_id))
            body.setStyleSheet("background:%s;padding:16px;font-family:'Menlo','Courier New';font-size:12px;" % PALETTE["surface"])
            layout.addWidget(body)
            close = QDialogButtonBox(QDialogButtonBox.Close)
            close.rejected.connect(dialog.reject)
            layout.addWidget(close)
            dialog.exec()

        def show_daily_sales(self) -> None:
            """Show the local terminal's sales without requiring a web server."""
            summary = service.daily_sales_summary()
            dialog = QDialog(self)
            dialog.setWindowTitle("ยอดขายวันนี้ · เครื่องนี้")
            dialog.setWindowFlag(Qt.WindowCloseButtonHint, True)
            dialog.setMinimumWidth(520)
            dialog.resize(560, 560)
            layout = QVBoxLayout(dialog)

            title = QLabel(f"สรุปยอดวันที่ {summary.report_date.strftime('%d/%m/%Y')} · ข้อมูลจาก SQLite เครื่องนี้")
            title.setObjectName("cardTitle")
            layout.addWidget(title)
            status = QLabel(
                f"{summary.transaction_count} บิล · ยกเลิก {summary.void_count} บิล · "
                f"รอ sync {summary.pending_sync_count} บิล"
            )
            status.setObjectName("cardHint")
            layout.addWidget(status)

            totals = QTableWidget(4, 2)
            totals.setHorizontalHeaderLabels(["รายการ", "ยอด (บาท)"])
            totals.verticalHeader().setVisible(False)
            totals.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            for row, values in enumerate([
                ("ยอดขายก่อนส่วนลด", f"{summary.subtotal:,.2f}"),
                ("ส่วนลด", f"-{summary.discount_total:,.2f}"),
                ("VAT", f"{summary.vat_total:,.2f}"),
                ("ยอดขายสุทธิ", f"{summary.grand_total:,.2f}"),
            ]):
                totals.setItem(row, 0, QTableWidgetItem(values[0]))
                item = QTableWidgetItem(values[1])
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                totals.setItem(row, 1, item)
            totals.setFixedHeight(190)
            layout.addWidget(totals)

            payment_text = ", ".join(f"{method}: {amount:,.2f}" for method, amount in summary.payments) or "ยังไม่มีรายการรับชำระ"
            payments = QLabel(f"รับชำระตามประเภท: {payment_text}")
            payments.setWordWrap(True)
            layout.addWidget(payments)

            rows = service.db.execute(
                """SELECT document_no, sale_datetime, grand_total, sync_status
                   FROM sales WHERE is_void = 0 AND date(sale_datetime, '+7 hours') = ?
                   ORDER BY sale_datetime DESC LIMIT 10""",
                (summary.report_date.isoformat(),),
            ).fetchall()
            recent = QTableWidget(len(rows), 4)
            recent.setHorizontalHeaderLabels(["บิลล่าสุด", "เวลา", "ยอด", "Sync"])
            recent.verticalHeader().setVisible(False)
            recent.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            for row_number, sale in enumerate(rows):
                for column, value in enumerate([
                    sale["document_no"], str(sale["sale_datetime"])[11:16],
                    f"{Decimal(str(sale['grand_total'])):,.2f}", sale["sync_status"],
                ]):
                    recent.setItem(row_number, column, QTableWidgetItem(str(value)))
            layout.addWidget(recent)

            close = QDialogButtonBox(QDialogButtonBox.Close)
            close.rejected.connect(dialog.reject)
            layout.addWidget(close)
            dialog.exec()

        # ---------- วาดใหม่ ----------

        def refresh_order(self, keep_selection: bool = False) -> None:
            # โปรซื้อครบจำนวนของวันนี้ — ERP หักเองทุกบิล หน้าจอต้องหักให้ตรงตั้งแต่ก่อนรับเงิน
            self.order.promotions = active_promotions(service.db)
            selected = self.order.selected_index
            self.table.blockSignals(True)
            self.table.setRowCount(0)
            promo = self.order.promotion_by_line()
            for index, line in enumerate(self.order.lines):
                row = self.table.rowCount()
                self.table.insertRow(row)
                name = line.name if not line.locked_qty else f"{line.name}  (ชั่ง)"
                if promo.get(index):
                    name = f"{name}  (โปร -{promo[index]:,.2f})"
                for column, value in enumerate([
                    name, f"{line.qty:,.3f}".rstrip("0").rstrip("."),
                    f"{line.unit_price:,.2f}", f"{line.total - promo.get(index, 0):,.2f}",
                ]):
                    self.table.setItem(row, column, QTableWidgetItem(str(value)))
            if selected is not None and selected < self.table.rowCount():
                self.table.selectRow(selected)
            self.table.blockSignals(False)
            if not keep_selection:
                self.order.select(selected)

            rate = service.vat_rate()
            self.subtotal_label.setText(
                f"รวมสินค้า {self.order.subtotal():,.2f}    ส่วนลด {self.order.discount_total():,.2f}"
            )
            self.vat_label.setText(f"รวม VAT {rate:g}% แล้ว {self.order.vat_total(rate):,.2f} บาท")
            self.grand_label.setText(f"{self.order.grand_total():,.2f} ฿")
            if online is not None:
                pending = getattr(online.worker, "pending", None)
                pending = pending if pending is not None else service.pending_sync_count()
                link = "เชื่อม ERP" if getattr(online.worker, "online", True) else "ออฟไลน์"
                self.status.setText(
                    f"{f'กะ {self.shift_id}' if self.shift_id else 'พร้อมใช้งาน · ยังไม่ได้เริ่มขาย'} · "
                    f"{f'เงินทอนต้นกะ {self.opening_cash:,.2f} บาท · ' if self.opening_cash is not None else ''}"
                    f"{link} · บิลรอส่ง {pending} ใบ · โหมด {self.order.mode}"
                )
            else:
                self.status.setText(
                    f"{f'กะ {self.shift_id}' if self.shift_id else 'พร้อมใช้งาน · ยังไม่ได้เริ่มขาย'} · "
                    f"{f'เงินทอนต้นกะ {self.opening_cash:,.2f} บาท · ' if self.opening_cash is not None else ''}"
                    f"บิลรอส่ง {service.pending_sync_count()} ใบ · โหมด {self.order.mode}"
                )

    if app is None:
        raise RuntimeError("POS ต้องเริ่ม QApplication จาก main.py ก่อนเปิดหน้าต่าง")
    app.setStyleSheet(runtime_style)
    window = PosWindow()
    window.setMinimumSize(960, 600)
    window.resize(1280, 820)
    window.showMaximized()
    if online is not None:
        app.aboutToQuit.connect(online.worker.stop)
    return window


def _cached_layout(db) -> dict:
    """Return only the published, cached schema; malformed data falls back safely."""
    row = db.execute("SELECT value FROM device_settings WHERE key = 'pos_layout'").fetchone()
    if not row:
        return {"schema": "popcentral-pos-layout", "version": 1, "components": []}
    try:
        value = json.loads(row["value"])
    except (TypeError, ValueError):
        return {"schema": "popcentral-pos-layout", "version": 1, "components": []}
    if value.get("schema") != "popcentral-pos-layout" or not isinstance(value.get("components"), list):
        return {"schema": "popcentral-pos-layout", "version": 1, "components": []}
    return value


def _cached_json_setting(db, key: str) -> dict | None:
    row = db.execute("SELECT value FROM device_settings WHERE key = ?", (key,)).fetchone()
    if not row:
        return None
    try:
        value = json.loads(row["value"])
    except (TypeError, ValueError):
        return None
    return value if isinstance(value, dict) else None
