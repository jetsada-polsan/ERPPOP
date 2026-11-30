# Handoff — 2026-11-30 (หน้าใบจองอ่านง่ายขึ้น)

## Branch
- `ui/bookings-readability`

## ทำอะไรไป
- `resources/views/documents/partials/entry-assets.blade.php`:
  - `.doc-toolbar` ตัดบรรทัดได้
  - ลูกของ `.doc-shell` ใช้ `min-width: 0`
  - ผล: แถวเครื่องมือที่ยาวไม่ดันทั้งหน้าจนขอบขวาล้นจอ (ใช้ร่วมกับหน้าใบขายสด ใบรับคืน และใบซื้อ)
- `resources/views/bookings/index.blade.php`:
  - รวมแท็บเอกสารกับปุ่มคำสั่งเป็นแถวเดียว และเอาหัวข้อ "ใบจองสินค้า" ที่ซ้ำกับหัวหน้าออก
  - ตัวกรอง:
    - ปุ่มสถานะ ช่วงวันที่ และช่องค้นหาอยู่ในกรอบเดียว ช่องค้นหาเหลือช่องเดียว
    - ป้ายวันที่ที่ซ้ำกับช่องวันที่ถูกซ่อน
    - สมุดเอกสาร สาขา เขต/สาย และผู้รับผิดชอบย้ายไปไว้หลังปุ่ม "ตัวกรองเพิ่มเติม" ซึ่งเปิดเองเมื่อมีค่าตั้งไว้
  - ตาราง:
    - แถว "รอดำเนินการ" มีพื้นเหลืองและแถบซ้าย
    - ป้าย "แปลงเป็นใบขายแล้ว" เป็นสีอ่อน และใบยกเลิกเป็นสีจาง
    - คอลัมน์เขต/สายตัดความยาวและดูชื่อเต็มได้เมื่อชี้
    - ซ่อนคอลัมน์ผู้รับผิดชอบเมื่อทุกแถวในหน้าว่าง และซ่อนคอลัมน์สาขาเมื่อจอกว้างไม่ถึง 1400px

## ทดสอบไปแล้วแค่ไหน
- `php -d memory_limit=2G vendor/bin/phpunit`: 1,193 tests, 1,190 passed, 0 failed, 3 skipped
- เปิดหน้าจริงบนเครื่อง (SQLite จำลอง 14 ใบ):
  - กว้าง 1654px: ไม่ล้นจอ เห็นตาราง 7 แถวแรกเต็มจอ
  - กว้าง 1320px ที่เปิด sidebar: ปุ่ม "ดู" ล้นในตาราง 38px และเลื่อนในกรอบตารางได้
  - ค้นหา ลิงก์สถานะ และปุ่มตัวกรองเพิ่มเติมทำงาน

## ความเสี่ยง/งานถัดไป
- ยังไม่ deploy
- หน้าอื่นที่ใช้ `.doc-toolbar` ได้แค่การแก้ขอบล้น ยังไม่ได้จัดตัวกรองใหม่

---

# Handoff — 2026-11-30 (POS device diagnostics, workspace only)

## ทำอะไรไป
- POS Python มีปุ่มตรวจเครื่อง 3 ระดับ: เร็ว (สเปก/พื้นที่/คิว + ERP 1 ครั้ง), มาตรฐาน (SQLite quick_check + CPU sample + ERP 3 ครั้ง), ละเอียด (SQLite integrity_check เต็ม + ERP 5 ครั้ง)
- เก็บผลใน SQLite ของเครื่อง 100 รอบล่าสุด และส่งผ่าน Device Token ไป `POST /api/pos/diagnostics`; ถ้าออฟไลน์เก็บคิวไว้ส่งเมื่อเชื่อมต่อได้
- ERP เก็บแยกตาม `pos_device_id` จำกัดไม่เกิน 100 รอบต่อเครื่อง; หน้า `/pos-admin` แสดงผลล่าสุดและตารางประวัติ เลือกดูรายละเอียดได้
- รายงานไม่มี hostname, Windows username, path, Device Token หรือข้อความ error ดิบ; เก็บ OS/CPU/RAM/disk, ขนาด SQLite, จำนวนข้อมูล/คิว sync, ผล integrity check, latency ERP, เวลา/จำนวนรายการของ sync-check ล่าสุด และผลประเมิน
- `check_and_sync` เก็บ duration/ชุดที่เปลี่ยน/จำนวนรายการที่ดึงล่าสุดไว้ใน device_settings เพื่อช่วยเทียบภาระจริงของรอบ sync 5 นาที

## ตรวจสอบและข้อจำกัด
- `php artisan test --compact` ผ่าน **1,195 tests, 1,192 passed, 10,787 assertions, 0 failed, 3 skipped, 6 incomplete**; เพิ่ม `PosDeviceDiagnosticTest` ตรวจรายงานซ้ำไม่สร้างแถวซ้ำ, ต้องมี device token และไม่เขียนใบเสร็จ
- `php -l` ผ่าน controller, model, migration, routes และ PosAdminOverview ที่แก้; `git diff --check` ผ่าน
- Python POS tests ยังรันในเครื่องนี้ไม่ได้ (มีแต่ Windows Store alias); Windows build workflow ต้องรันทดสอบ Pytest/py_compile และสร้าง package ก่อนเผยแพร่
- ยังไม่ migrate/deploy และยังไม่สร้าง/ติดตั้ง EXE; workflow เดิมระบุว่าอย่าใช้ publish pipeline ที่เรียก `ssh-keyscan`
- ก่อนเปิดใช้ต้อง deploy migration/API และติดตั้ง EXE รุ่นใหม่บน POS เป้าหมาย จากนั้นทดสอบรายงาน 3 โหมดบนเครื่องจริงช่วงร้านเปิดและช่วงว่าง แล้วเทียบประวัติใน POS Admin

---

# Handoff — 2026-11-29 (Isolate BPlus duplicate document failures)

## Commit
- `77ff58e07e7dd26e4c6b4542ff3bfb74c03566fc`

## ทำอะไรไป
- `app/Services/Bplus/BplusDocumentMaterializer.php`: ประมวลผลแต่ละเอกสารใน savepoint; จับเฉพาะ PostgreSQL unique violation (SQLSTATE 23505), เก็บข้อความปัญหาไว้ที่เอกสาร BPlus และทำใบอื่นต่อ
- ข้อผิดพลาดฐานข้อมูลชนิดอื่นยังถูกโยนต่อให้รอบ sync ล้มตามเดิม; ใบที่ชนยังคง retry รอบถัดไป
- ไม่เปลี่ยนหรือซ่อมเอกสารในฐาน production โดยตรง

## ทดสอบไปแล้วแค่ไหน
- `php -l app/Services/Bplus/BplusDocumentMaterializer.php`: ผ่าน
- `git diff --check`: ผ่าน
- ชุดทดสอบเต็มยังไม่ได้รันในเครื่อง; ต้องผ่าน job test ของ Deploy ERP ก่อนขั้น deploy

## ความเสี่ยง/งานถัดไป
- เอกสารเลขซ้ำจะถูกแยกเป็นปัญหารายใบและไม่ถูกสร้างอัตโนมัติจนกว่าจะตรวจ/แก้ความขัดแย้ง; เอกสารอื่นในสายทำงานต่อ
- หลัง deploy ให้ตรวจรอบ B18 ในหน้าเอกสารสายขาย: `erp_documents` ควรมากกว่า 0 และ `problems` แสดงเฉพาะใบที่ชน
- รายงานปัญหาความเร็ว/การ rebuild เต็มเป็นงานแยกจาก patch นี้

---

# Handoff — 2026-11-27 (Fewer queries per page: AppSetting request memo & User global permission memo, Antigravity)

## Commit
- branch `antigravity/fewer-queries-per-page` ต่อจาก `antigravity/system-hardening` (`99a5f9ce` / PR #148 — **ให้ merge PR #148 ก่อน**)
- คอมมิตงานแยกตามหัวข้อ:
  - `d5c1ce99` B1: memo `AppSetting` ต่อ request ใน `request()->attributes`, เพิ่ม `AppSetting::clearCache()` + model events `saved`/`deleted`, และล้าง cache/memo ใน `PurgeLegacyMasters` กับ migration `2026_11_01_000004_activate_meaw_foods_brand`
  - `0ef7c43d` B2: memo สิทธิ์ global ต่อ `User` instance (`globalPermissionCodes()` ใช้ `??=`) ใน `app/Models/User.php` โดยไม่รวม branch roles และให้ `permissionCodes()` ใช้ต่อไม่โหลดซ้ำ
  - `528780ed` B3: เพิ่ม `tests/Feature/LayoutQueryBudgetTest.php` คุมเพดาน query ใต้ `CACHE_STORE=database` พร้อมตรวจการล้าง memo และขอบเขต branch role
- รายงานละเอียดพร้อมตารางก่อน/หลัง 6 หน้า: `docs/ai/antigravity-fewer-queries-per-page.md`

## ทำอะไรไป
- **B1 (`app/Models/AppSetting.php`, `app/Console/Commands/PurgeLegacyMasters.php`, `database/migrations/2026_11_01_000004_activate_meaw_foods_brand.php`)**: เก็บ settings ที่อ่านจาก cache ไว้ใน `request()->attributes` ต่อ request (ไม่ใช้ static property ล้วน), ล้างทั้ง cache และ memo ใน `set()`, `booted()` (`saved`/`deleted`) และจุดที่เขียนตาราง `app_settings` ตรง โดยคงค่าที่ `get()`, `company()` และ `logoUrl()` คืนไว้เหมือนเดิมทุกประการ
- **B2 (`app/Models/User.php`)**: เพิ่ม `globalPermissionCodes()` ที่โหลด global roles + permissions ครั้งเดียวต่อ instance ด้วย `??=` ให้ `hasGlobalPermission()` เช็กจาก array แทนการยิง `exists(...)` ซ้ำทุกครั้ง และให้ `permissionCodes()` นำมาใช้ต่อร่วมกับ `activeBranchRoles()`
- **B3 (`tests/Feature/LayoutQueryBudgetTest.php`)**: ตั้ง `config(['cache.default' => 'database'])` + `Cache::setDefaultDriver('database')`, warm-up `/dashboard` และ `/settings` แล้วตรวจด้วย `DB::listen` ว่าอ่าน `cache` key `app_settings.all` 1 ครั้ง, `exists` ของ roles/permissions ≤ 1 ครั้ง และ query รวม ≤ 20 (`/dashboard`) / ≤ 13 (`/settings`)
- ผลลด query (database cache): `GM` ลดจาก 31–39 → **10–17 queries/หน้า** (-50% ถึง -74%); `IT_MGR` ลดจาก 102–109 → **10–17 queries/หน้า** (-84% ถึง -91%); `cache(app_settings.all)` เหลือ **1** และ `role/perm exists` เหลือ **0** ทุกหน้า

## ทดสอบไปแล้วแค่ไหน
- `php artisan test` (Windows, PHP 8.4.27, SQLite): **1,193 tests, 1,190 passed, 10,778 assertions, 0 failed, 3 skipped, 6 incomplete** (113.7 s)
- `node --test tests/js/`: **5/5 passed** (110.5 ms)
- `composer audit --locked`: **0 advisories** (exit code 0)
- `vendor/bin/pint --test` บนไฟล์ PHP ที่แก้และเพิ่มใหม่ทั้ง 5 ไฟล์ในส่วน B: **passed**
- ตรวจ PHP 8.3 grammar ด้วย `nikic/php-parser` ทั้งโปรเจกต์: **988 ไฟล์, 0 errors**
- Mutation check: ถอด memo ใน `AppSetting::allCached()` ชั่วคราว → `LayoutQueryBudgetTest` แดงจริง (`/dashboard อ่าน cache key app_settings.all ซ้ำ 13 ครั้ง`) แล้วคืนกลับ

## ความเสี่ยง/งานถัดไป
- **ยังไม่ได้ deploy** — ให้ merge **PR #148** (`antigravity/system-hardening`) ก่อน แล้วจึง review/merge PR ของ `antigravity/fewer-queries-per-page` และสั่ง deploy เอง
- ไม่มี migration ใหม่เพิ่ม (แก้เฉพาะการเรียก `AppSetting::clearCache()` ใน migration เดิม `2026_11_01_000004_activate_meaw_foods_brand` ซึ่งรันบน production ไปแล้ว)

---

# Handoff — 2026-11-27 (System hardening PR #148 updated: Guzzle 7.x pin & global SecurityHeaders, Antigravity)

## Commit
- branch `antigravity/system-hardening` จาก `origin/main` ที่ `1e780b1f` (หลัง merge PR #146 และ PR #147 ตามคำสั่งเจ้าของ) และ merge `origin/claude/system-review-2026-11-26` (`93532500`, `db2fd132`)
- คอมมิตงานแยกตามหัวข้อ:
  - `8ab5f71a` งานที่ 1: normalize path เป็น `/` และข้ามเทสต์ `chmod(0000)` เฉพาะ Windows ในเทสต์ 5 ไฟล์
  - `eb10592f` งานที่ 2: pin `config.platform.php = "8.3.0"` และ `composer update --with-all-dependencies` ปิด 37 advisories เหลือ 0
  - `225ee81e` งานที่ 3: เพิ่ม `SecurityHeaders` middleware, `AssetVersion::url()`, ใส่ `?v=` ทุก view นอก `resources/views/pos/*`, เพิ่มเทสต์ และเพิ่มคู่มือ nginx ใน `docs/OPERATIONS.md`
  - `b3aa4c4d` งานที่ 4: แก้บรรทัดเดียวใน `.github/workflows/deploy.yml` (`php-version: '8.5.10'` → `'8.3'`)
  - `40213072` รอบ 2 A1: เพิ่ม `"guzzlehttp/guzzle": "^7.17"` และ `"guzzlehttp/uri-template": "^1.0"` ดึงตระกูล Guzzle กลับเป็น 7.17.0 / 2.13.6 / 2.6.2 / 1.0.11 (`composer audit --locked` = 0)
  - `d563834d` รอบ 2 A2: ย้าย `SecurityHeaders` เป็น global middleware (`$middleware->append(SecurityHeaders::class)`) และเพิ่มเทสต์ 302, 404, `/up`, 403 และ `api/*` JSON
- รายงานละเอียด: `docs/ai/antigravity-system-hardening.md`

## ทำอะไรไป
- **งานที่ 1**: แก้ `ConfirmPopupConsistencyTest`, `ErpStructuralGapsTest`, `LegacyPosImportQuarantineTest`, `PrintablePageSizeTest` ให้ normalize path เป็น `/` ก่อนเทียบ/แสดงชื่อไฟล์ และให้ `FinanceSecurityControlTest::test_operations_page_stays_available_when_a_backup_checksum_is_unreadable` `markTestSkipped` เฉพาะ `PHP_OS_FAMILY === 'Windows'`
- **งานที่ 2 + A1**: เพิ่ม `"platform": {"php": "8.3.0"}` ใต้ `config` และล็อก `"guzzlehttp/guzzle": "^7.17"`, `"guzzlehttp/uri-template": "^1.0"` ใน `composer.json` ลด advisory จาก 37 เหลือ 0 (`laravel/framework` `v13.17.0` → `v13.44.1`, `guzzlehttp/guzzle` `7.13.1` → `7.17.0`, `guzzlehttp/psr7` `2.12.3` → `2.13.6`, `guzzlehttp/promises` `2.5.0` → `2.6.2`, `guzzlehttp/uri-template` `v1.0.8` → `v1.0.11`, `league/commonmark` `2.8.2` → `2.10.9`, `league/flysystem` `3.35.1` → `3.36.0`, `symfony/*` `v7.4.13-14` → `v7.4.24`) พร้อมตรวจ `brick/math` `0.18.0` → `1.0.0` (พบเรียกตรง 5 ไฟล์ใน `app/` แต่ไม่มีจุดใดโดน breaking change)
- **งานที่ 3 + A2**:
  - เพิ่ม `app/Http/Middleware/SecurityHeaders.php` เป็น global middleware ใน `bootstrap/app.php` (`$middleware->append(SecurityHeaders::class)`) ให้ติดครบทั้ง `/login`, 302 guest redirect, 404, `/up`, 403 และ `api/*` JSON (ไม่เขียนทับ header ที่ response ตั้งไว้, HSTS เฉพาะ HTTPS ไม่มี `includeSubDomains` และไม่ใส่ CSP/Permissions-Policy)
  - เพิ่ม `app/Support/AssetVersion.php` และอัปเดต view นอก `resources/views/pos/*` ครบ 12 ไฟล์ (31 จุด) ให้ใช้ `AssetVersion::url()` แทน `asset()` เปล่าและแทน `filemtime(public_path(...))` ซ้ำๆ
  - เพิ่มหัวข้อ `nginx: gzip และ cache ไฟล์ static` ใน `docs/OPERATIONS.md` พร้อมคำเตือนตัวหนาให้เปิด `expires 30d` หลัง deploy งานข้อ 3.2 แล้วเท่านั้น
- **งานที่ 4**: เปลี่ยน `php-version: '8.5.10'` เป็น `'8.3'` ใน `.github/workflows/deploy.yml` บรรทัดเดียว และตรวจ syntax PHP 8.3 ทั้ง 987 ไฟล์ผ่านไม่มี error

## ทดสอบไปแล้วแค่ไหน
- `php artisan test` (Windows, PHP 8.4.27, SQLite): **1,190 tests, 1,187 passed, 10,739 assertions, 0 failed, 3 skipped, 6 incomplete** (196.6 s)
- `node --test tests/js/`: **5/5 passed** (175.7 ms)
- `composer audit --locked`: **0 advisories** (exit code 0)
- `vendor/bin/pint --test` บนไฟล์ PHP ที่แก้และเพิ่มใหม่ทั้ง 9 ไฟล์: **passed**
- Mutation checks 3 จุด: เพิ่ม `alert('x')` ชั่วคราวใน `login.blade.php` → แดงจริง; ถอด `SecurityHeaders` ชั่วคราว → แดงจริง 2 ตัว; ย้าย `SecurityHeaders` กลับไปท้ายกลุ่ม `web` ชั่วคราว → แดงจริงบน 302 `/dashboard` (คืนโค้ดครบทั้งหมด)
- ตรวจ 987 ไฟล์ PHP ด้วย `nikic/php-parser` grammar PHP 8.3: **0 errors**

## ความเสี่ยง/งานถัดไป
- **PR #148 พร้อม merge** (ยังไม่ได้ deploy — เจ้าของจะ review/merge และสั่ง deploy เอง)
- หลัง merge และ deploy โค้ดชุดนี้ขึ้น production แล้ว เจ้าของจึงคัดคอนฟิก nginx (`gzip`, `expires 30d`, `server_tokens off;`) จาก `docs/OPERATIONS.md` ไปใส่เซิร์ฟเวอร์และรัน `nginx -t && systemctl reload nginx` พร้อมตั้ง `SESSION_SECURE_COOKIE=true` ใน `.env` ของ production (ตามข้อ 3 ใน `docs/ai/claude-review.md`)
- งานต่อยอดลด query ต่อหน้าอยู่ใน branch แยก `antigravity/fewer-queries-per-page` (ต่อจาก #148)

---

# Handoff — 2026-11-26 (Pin SSH host keys in the other server workflows, Claude)

## Commit
- branch `fix/pin-ssh-host-keys` จาก `origin/main` ที่ `55cf0e14` (งานเดิมของ `fix/pin-host-keys` ที่ทำไว้ 24 พ.ย. ยกมาวางบน main ใหม่)

## ทำอะไรไป
- workflow 9 ไฟล์ที่ต่อ `DEPLOY_HOST` เลิก `ssh-keyscan` ใช้ขั้น `Trust the pinned server host key` แบบเดียวกับ `deploy.yml` (secret `DEPLOY_KNOWN_HOSTS` ใน environment `production`) และ pin `webfactory/ssh-agent` เป็น SHA ของ v0.9.0: add-large-unit-stock, classify-barcodes, erp-reset-transactions, import-bplus-barcodes, pos-cashier-check, production-check, production-inspect, uat-receive-all-products, void-pos-test-sales
- **ไม่แตะ** workflow build/publish POS (pos-desktop-release, pos-python-windows-uat, jet-pos-python-uat) เพราะเจ้าของเลิก build POS เองแล้ว ไฟล์พวกนี้ยังใช้ `ssh-keyscan` แต่ไม่ควรถูกรัน
- `docs/OPERATIONS.md`: เพิ่มว่า workflow ที่ใช้ `DEPLOY_HOST` ทุกตัวใช้ `DEPLOY_KNOWN_HOSTS`

## ทดสอบไปแล้วแค่ไหน
- ทั้ง 9 ไฟล์ใน main ไม่เปลี่ยนตั้งแต่ทำงานนี้ (diff กับฐานเดิมว่าง) จึงยกไฟล์มาทั้งไฟล์ ไม่มีของ main หาย
- ทั้ง 9 job ใช้ `environment: production` ซึ่งมี `DEPLOY_KNOWN_HOSTS` แล้ว (Deploy ERP #423 ผ่านขั้นนี้บน production เมื่อ 25 พ.ย.)
- parse YAML ทุกไฟล์ใน `.github/workflows` ผ่าน; ขั้น pin key เหมือนของ `deploy.yml` ทุกบรรทัด (เคยรันสคริปต์ด้วย bash: key ตรง→ผ่าน, host ไม่ตรง→exit 1, secret ว่าง→exit 1)
- ยังไม่ได้รัน workflow เหล่านี้บน GitHub Actions (ทุกตัวต่อ server production)

## ความเสี่ยง/งานถัดไป
- ถ้า workflow ไหนล้มที่ขั้น host key ให้ดูว่า `DEPLOY_KNOWN_HOSTS` ยังตรงกับ `DEPLOY_HOST` (เช่น server เปลี่ยน host key)

---

# Handoff — 2026-11-24 (Deploy ERP safety, Claude)

## Commit
- branch `fix/deploy-safety` from `origin/main` at `b1cbd3d`

## ทำอะไรไป
- `deploy.yml`: ปิดเว็บ (`artisan down --retry=30`) แล้ว `erp:backup` ผ่าน ssh **ก่อน** rsync (backup พัง → เปิดเว็บคืน หยุด deploy) ข้ามได้ถ้ายังไม่มีแอปติดตั้ง (deploy ครั้งแรก)
- `deploy.sh`: เลิกใช้ `trap 'php artisan up' EXIT` — เปิดเว็บกลับเฉพาะเมื่อทุกขั้นผ่านรวม `erp:health` ถ้าพังจะปิดค้างไว้ พิมพ์ `::error::` แล้ว exit non-zero ให้ workflow แดง
- เลิก `ssh-keyscan` ใช้ secret ใหม่ `DEPLOY_KNOWN_HOSTS` + `StrictHostKeyChecking yes`; pin `webfactory/ssh-agent` เป็น SHA ของ v0.9.0
- `docs/OPERATIONS.md`: เพิ่มวิธีสร้าง `DEPLOY_KNOWN_HOSTS` และพฤติกรรมเมื่อ deploy พัง

## ทดสอบไปแล้วแค่ไหน
- `bash -n scripts/deploy.sh` ผ่าน, parse YAML ด้วย js-yaml ผ่าน
- รัน `deploy.sh` จริงกับ stub `php`/`composer`: สำเร็จ→up, migrate พัง→ค้าง down exit 1, health พัง→ค้าง down exit 3, กู้ด้วย deploy ซ้ำ→up; สคริปต์ปิดเว็บก่อน upload ทดสอบทั้งกรณีไม่มีแอปและมีแอป/ปิดอยู่แล้ว
- ยังไม่ได้รันบน GitHub Actions/เครื่องจริง (ห้าม deploy)

## ความเสี่ยง/งานถัดไป
- เพิ่ม secret `DEPLOY_KNOWN_HOSTS` ใน environment `production` แล้ว (25 พ.ย. เทียบ fingerprint ED25519 `SHA256:Uqi6RRXT…` ตรงกับเครื่องจริง) — `staging` ยังไม่มี secret ใดๆ
- ตั้ง Required reviewers ให้ environment `production` (Settings → Environments)
- workflow อื่นอีก ~12 ไฟล์ยังใช้ `ssh-keyscan` อยู่ (แก้ 9 ไฟล์ของ `DEPLOY_HOST` แล้วใน `fix/pin-ssh-host-keys`; ไฟล์ build POS ไม่แตะเพราะเลิก build POS เอง)

---

# Handoff — 2026-11-25 (ความเร็วทั้งระบบ, Claude)

## Commit
- branch `perf/system-speed` จาก `origin/main` (`b1cbd3dc`)

## วัดอะไรไป
- เปิด GET ทุกหน้าที่ไม่ต้องใส่รหัส (137 หน้า) ด้วย admin บน SQLite ว่าง: รอบแรกเฉลี่ย 280 ms (คอมไพล์ view), รอบสองเฉลี่ย 8 ms, 13 query/หน้า → โค้ดเปล่าไม่ช้า ความช้าบน production มาจากข้อมูลจริง/เซิร์ฟเวอร์
- เปิด `preventLazyLoading` ชั่วคราวแล้วรันเทสต์ทั้งชุด: lazy load 53 ครั้ง เกือบทั้งหมดคือ `UnitQty::format` (แสดงจำนวนสองหน่วยทุกบรรทัดเอกสาร) → หลังแก้เหลือ 1
- ไล่ foreign key ทุกตัวหลัง migrate: 276 คอลัมน์ไม่มี index (PostgreSQL ไม่สร้างให้เอง) เช่น `stock_movements.document_id`, `customer_ledger.document_id`, `pos_receipts.document_id`, `payment_lines.payment_document_id`

## ทำอะไรไป
- `UnitQty::format`: โหลด baseUnit + barcodes.unit ครั้งเดียวต่อสินค้าต่อ request (30 บรรทัด: 90 → 4 query) + เทสต์ `UnitQtyQueryCountTest` (ถอดโค้ดที่แก้ออกแล้วเทสต์แดงจริง)
- `PaymentController::print`: eager load รายการสินค้าของบิลที่รับชำระ
- migration `2026_11_25_100000_add_foreign_key_indexes_for_speed`: index 71 คอลัมน์ FK ที่ชี้ไปตารางเอกสาร/สินค้า/ลูกค้า/ซัพพลายเออร์/บิล POS แบบเดียวกับ migration 2026_11_20 (เช็ค hasTable/hasColumn/hasIndex, rollback ได้)
- `layout.blade.php`: ฟอนต์ Google ไม่บล็อกการวาดหน้าแล้ว

## ทดสอบไปแล้วแค่ไหน
- เทสต์ทั้งชุด 1183: ผ่าน 1175, ล้ม 6 ตัวเดิมที่ล้มบน main อยู่แล้วบน Windows (เทสต์สแกนไฟล์/path) ไม่เกี่ยวกับงานนี้
- migrate / rollback / migrate บน SQLite ผ่าน; **ยังไม่ได้รันบน PostgreSQL** (เครื่องนี้ไม่มี) — `postgres-uat` จะรันเมื่อเปิด PR

## ความเสี่ยง/งานถัดไป
- สร้าง index บนตารางใหญ่จะล็อกการเขียนระหว่าง migrate — deploy ปิดเว็บก่อน migrate อยู่แล้ว
- ยังไม่ได้วัดบน production: ให้เจ้าของเช็ค opcache, `CACHE_STORE`/`SESSION_DRIVER` (ถ้าเป็น `database` ควรเปลี่ยนเป็น `redis` หรือ `file`), gzip ของ nginx, `pg_stat_statements` หา query ที่ช้าสุด
- ทุกหน้าส่ง HTML ~116 KB (เมนูทั้งชุด ~76 KB) ถ้า nginx ไม่ gzip จะช้าบนเน็ตร้าน

---

# ส่งต่องานชุดส่งสำนักงานบัญชีและการเปิด/ปิดเมนู — 19 พฤศจิกายน 2569

## Commit

- `3c35df9` บน branch `codex/accounting-package-menus` จาก `origin/main` ที่ `81bda0d`

## ทำอะไรไป

- เพิ่มชุดส่งสำนักงานบัญชีรายเดือน แยกสายขาย มี Excel เจ็ดไฟล์และสรุปภาษาไทย รวมยอดลูกหนี้ ณ สิ้นเดือน
- เพิ่มบทบาทสำนักงานบัญชีสำหรับดูและส่งออก และหน้าผู้ดูแลสำหรับเปิด/ปิดเมนู โดยบังคับสถานะเมนูที่เส้นทางเว็บด้วย
- รายงานพร้อมรายการไฟล์ รายชื่อเมนู และวิธีผูกบทบาทอยู่ใน `docs/ai/codex-accounting-package-menus.md`

## ทดสอบไปแล้วแค่ไหน

- SQLite ชุดเฉพาะผ่าน 4 เทสต์ 54 assertions ชุดเต็มจบด้วย exit code 0 ตัวรันรายงาน 1,181 เทสต์, 1,179 passed, 10,584 assertions, 2 skipped และ 6 incomplete
- ทดสอบถอดสิทธิ์ส่งออก ตัวกรองสาย middleware เมนู และการยกเว้น API ทีละจุด ทั้งสี่กรณีทำให้เทสต์แดง คืนโค้ดก่อนทดสอบชุดเต็ม
- เพิ่มรายการที่คาดหวังหนึ่งบรรทัดใน PermissionMatrixTest ตามที่เจ้าของอนุญาต

## ความเสี่ยง/งานถัดไป

- ให้ผู้ตรวจทวนสิทธิ์สาขาและการคำนวณยอดย้อนหลังจากประวัติที่มีอยู่ใน ERP การทดสอบรอบนี้ใช้ SQLite
- เจ้าของเป็นผู้สร้างบัญชีสำนักงานบัญชีและกำหนดสาขาหลังนำรุ่นไปใช้

---

# Handoff — 2026-11-19 (System status page)

## Commit
- Implementation/report: `2dab6d7` (`feat: add system status dashboard and POS release pruning`), branch `codex/system-status-page`, based on `origin/main` at `e315113`.
- Branch implementation pushed to `origin/codex/system-status-page`; this handoff will be committed separately on the same branch.

## ทำอะไรไป
- เพิ่มหน้าอ่านอย่างเดียว `GET /system/status` (route `system.status`) จำกัด `settings.manage`, ลิงก์ในเมนูตั้งค่า และการ์ดสถานะ 9 ส่วนแบบ responsive พร้อมข้อมูล B18/GL.
- เพิ่ม `pos:prune-releases`, `--dry-run`, เรียกหลัง publish ผ่าน Settings และตั้ง schedule รายวัน 03:30. รุ่นล่าสุดและไฟล์ที่ `latest.json` อ้างถูกเก็บไว้; ลบรุ่นเก่า `.previous.exe` และ `.sig` กำพร้า.
- รายงานรายละเอียดอยู่ `docs/ai/codex-system-status-page.md`. Workflow อัปโหลด SFTP-only เรียก Artisan ปลายทางไม่ได้โดยไม่ใช้ SSH/endpoint ลบไฟล์ จึงใช้ daily prune สำหรับไฟล์จาก SFTP.

## ทดสอบไปแล้วแค่ไหน
- `php artisan test`: 1,177 tests; 1,175 passed, 10,475 assertions, 2 skipped, 6 incomplete; ไม่มี failure/error.
- `php artisan test --filter=SystemStatusPageTest`: 5 passed / 48 assertions; `pint --test` สำหรับไฟล์ PHP ใหม่และส่วนที่เกี่ยวข้องผ่าน, PHP lint และ `git diff --check` ผ่าน.
- Mutation สิทธิ์, การแสดง token hash, และการลบไฟล์ prune ทำให้เทสต์แดงตามคาด แล้วคืนโค้ดเดิมก่อน suite สุดท้าย.
- ตรวจจากโค้ด uploader/workflow เท่านั้น; ไม่ SSH, ไม่ deploy, ไม่ merge, ไม่แตะ production/.201. เทสต์ใช้ SQLite; ยังไม่ได้ทดสอบ PostgreSQL จริง.

## ความเสี่ยง/งานถัดไป
- ให้ Claude ตรวจ branch `codex/system-status-page` ก่อน merge. ไม่มีการ deploy ในงานนี้.
- Installer ที่เข้าผ่าน SFTP จะถูก prune ตาม schedule รายวัน; upload ผ่านหน้า Settings prune ทันทีหลัง publish.

---

# Handoff — 2026-11-17 (bplusAPI and ERP sync settings)

## Commit
- ERP implementation + report: `a01d2628579052f7e2a60d35036224b128351217`, pushed to `origin/codex/bplusapi-erp`; branch starts from `codex/b18-credit-notes` HEAD `7317407db5a1691f5fbff3bad09c2a9f38b1b4cc`.
- Standalone `bplusAPI`: local commit `d91bb8706dd90072348f1b0709f55bbc863ebc4d` on `codex/bplusapi`, no remote; copied with `.git` to `/Users/jetsadapolsan/Documents/Codex/2026-07-18/sites-plugin-sites-openai-bundled/outputs/bplusAPI`.
- This handoff is committed after the implementation on `codex/bplusapi-erp` and pushed only to that branch.

## ทำอะไรไป
- ปรับ ERP token ให้ `route_code=NULL` ใช้ทุกสาย, เพิ่ม `--all-routes` และ GET ping แบบอ่านอย่างเดียว; B18 scoped token เดิมยังจำกัดสาย และ all-route token เท่านั้นที่สร้าง `sales_areas` + เล่ม BOOKING บน HQ เมื่อ route หาย.
- ทำโปรแกรม Python แยก `bplusAPI`: เว็บไทยตั้งสาย/วันเริ่ม/ตารางเวลา/การเชื่อมต่อ, background scheduler ทุก 30 วินาที, ซิงค์รายสาย/ทุกสาย, ประวัติ/log, secret fields แบบเขียนอย่างเดียว, PBKDF2 admin password, CSRF/session, DPAPI LocalMachine บน Windows, import ini เก่า, install/uninstall PowerShell.
- คัดลอก exporter ล่าสุดจาก ERP branch งานใบลดหนี้; เปลี่ยนเฉพาะการรับ host/database จาก environment, ไม่เปลี่ยน SQL/query extraction. ไฟล์ภาพรวมอยู่ `docs/ai/codex-bplusapi.md`.

## ทดสอบไปแล้วแค่ไหน
- Python: `PYTHONPYCACHEPREFIX=/private/tmp/bplusapi-pycache python3 -m compileall -q .` ผ่าน; `python3 -m pytest -q` **15 passed**; loopback `http.server` mock สำเร็จ/401/409, exporter และ `pymssql` ถูก mock. Mutation 6 จุด (secret HTML, CSRF, since lock, duplicate sync, scheduler marker, ERP 401) expected red และคืนครบ.
- Python runtime ที่ทดสอบใน dev คือ 3.9.6; target/install script คือ Python 3.12. ยังไม่ได้ทดสอบ DPAPI หรือ PowerShell บน Windows.
- ERP: `php artisan test --filter=BplusDocumentsTest` **42 passed / 528 assertions**; `php artisan test` **1,172 tests, 1,170 passed, 10,423 assertions, 2 skipped, 6 incomplete**, ไม่มี failure/error. PHP lint และ `git diff --check` ผ่าน. Mutation ERP 4 จุด (all-route scope, provision, nullable scope, ping/revoked) expected red แล้วคืน source.
- Migration รันผ่าน SQLite in-memory; ยังไม่ได้ execute PostgreSQL จริง. ไม่มีการเชื่อม BPlus/ERP จริง, ไม่ได้ออก token, ไม่ได้รัน installer, ไม่ได้แตะเครื่อง `.201`.

## ความเสี่ยง/งานถัดไป
- ให้ Claude/ผู้ตรวจทบทวน report, Python app, `install.ps1` และตรวจการรัน Python 3.12/DPAPI/Task Scheduler/firewall บนเครื่อง Windows ที่ไม่ใช่ production ก่อน; `install.ps1` ยังไม่ได้ execute.
- หลังผู้ดูแล ERP ออก token ด้วยตัวเองและกรอกบนหน้า settings ให้ตรวจ BPlus `SELECT 1`, ERP ping, ตั้งวันเริ่ม/เวลา และดู history. ห้ามส่ง token หรือรหัสจริงใน repo/แชท.
- ห้าม port-forward TCP 8765; installer จำกัด firewall ที่ `LocalSubnet`. ยังไม่ merge/deploy และไม่ push `main`.

---

# Handoff — 2026-11-17 (B18 credit notes)

## Commit
- Implementation/report commit: `c727d1e` (`feat(bplus): sync B18 credit notes`), branch `codex/b18-credit-notes`, base `codex/b18-report-audit` HEAD `f1bcbec`.
- Handoff นี้ commit แยกหลัง implementation; push เฉพาะ `codex/b18-credit-notes` หลัง commit นี้. ไม่ push `main`, ไม่ merge และไม่ deploy.

## ทำอะไรไป
- เพิ่ม export/import/materialize ใบลดหนี้ IS/IS-N ของสาย B18 โดยใช้ `TRD_REFER_DI` กรองใบขายเชื่อของสาย และ `TRD_REFER_REF` เก็บเลขบิลต้นทาง. ERP ผูก `source_document_id`, ลด `customer_open_items` จากยอด gross เดิมแบบทำซ้ำได้ และลง GL Dr รายได้/VAT, Cr ลูกหนี้ตาม role เดียวกับใบขายเชื่อ.
- ยกเลิกใบลดหนี้แล้วกลับ GL และคืนยอดลูกหนี้; ไม่สร้าง stock document/movement. รายงานสรุปขาย, ขายรายวัน, VAT และ Statement หักใบลดหนี้; BPlus credit-sales reports คงยอด gross. เปิดใบลดหนี้จากเอกสารย้อนหลังและแสดงเลขบิลอ้างอิงบนหน้าซิงค์.
- รายละเอียดไฟล์และคอลัมน์/สมมติฐาน BPlus อยู่ที่ `docs/ai/codex-b18-credit-notes.md`.

## ทดสอบไปแล้วแค่ไหน
- `php artisan test --no-coverage`: 1,168 tests, 1,166 passed, 10,398 assertions, 2 skipped, 6 incomplete; ไม่มี failure/error.
- PHP lint ไฟล์ที่แก้, `python3 -m py_compile scripts/bplus-route-export.py` และ `git diff --check` ผ่าน.
- Mutation checks ถอด kind/validation/dispatch/link, AR reduction, GL direction/idempotency/cancellation, report signs, IS-N VAT rate, browser route และ exporter route/sign normalization แล้วเทสต์แดงตามคาด; คืน source เดิมก่อน suite สุดท้าย.

## ความเสี่ยง/งานถัดไป
- ไม่ได้เชื่อม BPlus หรือรัน exporter; ต้องให้เจ้าของตรวจเครื่องหมายจริงของ `DI_AMOUNT`, กรณีเอกสารอ้างหลาย `TRD_REFER_REF`, และเทียบจำนวน/ยอดจริงกับค่าคาด IS 9 ใบ 8,265.00 และ IS-N 4 ใบ 442.00 หลัง export.
- Migration ผ่าน SQLite in-memory จาก full suite แต่ยังไม่ได้ execute บน PostgreSQL จริง. ไม่มีการ deploy หรือเขียนข้อมูล BPlus.
- หลัง push branch นี้แล้ว จึงเริ่มงานคิวถัดไป `/Applications/MAMP/htdocs/erp/CODEX_TASK_BPLUS_SYNC_SETTINGS.md` บน branch `codex/bplus-sync-settings` ตามคำสั่งเจ้าของ.

# Handoff - 2026-11-17
- Commit: `18c62c5` — branch `codex/b18-bplus-reports`, based on `origin/claude/b18-exporter-vat-login`.
- ทำอะไร: ส่ง `salesman_code` จาก BPlus, ผูกพนักงานขายเฉพาะใบขายเชื่อโดยไม่ fallback สายขาย, เพิ่มรายงานขายเชื่อ BPlus แยกเอกสาร/สินค้าและตัวกรองวันที่-พนักงาน-ลูกค้า-เล่ม DS/DSN; รายละเอียดอยู่ใน `docs/ai/codex-b18-bplus-reports.md`.
- ทดสอบ: BplusDocumentsTest ผ่าน 29 tests/245 assertions; `php artisan test` ผ่าน 1,159 tests (1,157 passed), 10,137 assertions, 2 skipped, 6 incomplete. Mutation ถอด salesperson filter ทำให้เทสต์แดง: คาด 1 ใบ แต่ได้ 3; คืนโค้ดและรัน suite สุดท้ายผ่าน.
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่เทียบข้อมูลหลัง B18 sync รอบใหม่กับ `.xls`; ไม่มี `xlrd` ใน runtime นี้. SQLite ผ่าน แต่ยังไม่ได้ execute migration บน PostgreSQL จริง. PHP lint, Python AST parse และ `git diff --check` ผ่าน.
- Deploy: ยังไม่ deploy, ไม่เชื่อม/เขียน BPlus, ไม่แตะ production, ไม่ merge และไม่ push `main`.
- งานถัดไป: push เฉพาะ `codex/b18-bplus-reports`; หลังเจ้าของ sync ข้อมูลใหม่ เทียบ 16/11/2569 พนักงาน 09 กับ `b18.xls` / `18.xls` ตามยอดในรายงานส่งมอบ แล้วตรวจ PostgreSQL migration ก่อนอนุมัติ deploy.

# Handoff — 2026-11-09 (Reports Phase 2 — workspace only)

## Commit
- Branch `codex/reports-phase2`, base HEAD `44f02b1`. ทำตาม `docs/ai/codex-reports-phase2.md`.
- Pull ถูกปฏิเสธที่ FETCH_HEAD; หลังทดสอบ git add ถูกปฏิเสธที่ index.lock เพราะ Git metadata นอก writable workspace. **ยังไม่ commit/push และแยก commit ต่อเฟสไม่ได้** เก็บงานตามข้อยกเว้นใน brief; ไม่ push main.
- ก่อนเริ่มมี untracked brief เพียงไฟล์เดียว อ่านเป็น input ไม่ได้แก้. ไม่เรียก agent อื่น ไม่แตะ production ไม่ deploy ไม่เชื่อม MSSQL ไม่สร้าง PIN/password/token และไม่รัน migration บนฐานถาวร. ไม่แก้ POS/installer.

## ทำอะไรไป
- **เฟส0 เสร็จ:** เพิ่ม `app/Services/Reports/ReportScope.php`; แก้ ReportController, ExecutiveDashboardController, FinancialStatementController, ManagementControlController, MonthlyAccountingController, BplusOperationController, FleetController, PosOfflineSaleController. ตัด cost/profit จาก columns/rows และ paginator collection ก่อน render/export; ปิด alias กำไรสำหรับผู้ไม่มีสิทธิ์ คง IT bypass. Scope AR/AP/GL/งบ/monthly index-export-download/cashbook/fleet report/offline list-count-retry-resolve. GL ไม่มี branch_id จึง scope ผ่าน document/payment document. Report URL เดิม clamp สาขาปลอมกลับสาขาที่ได้รับมอบหมาย; ancillary endpoints ปฏิเสธ403; assignment หมดอายุไม่กลายเป็นทุกสาขา.
- **เฟส0 สูตรเสร็จ:** ReportController และ `app/Services/Accounting/MonthlyAccountingExportService.php` ใช้ VAT snapshot ไม่ใช่อัตราปัจจุบัน; POS VAT0 คง0; รวม credit/debit notes แบบ signed; ซื้อเฉพาะ active+claim_input_vat. Gross margin/loss ใช้ cost_amount snapshot ไม่ใช้ product.average_cost. กำไรใช้รายได้ไม่รวม VAT, daily/margin แสดง unknown/coverage แทนทุนสมมติ; loss ครอบคลุมเฉพาะรายการมีทุนบันทึกไว้.
- **เฟส1 เสร็จ:** เพิ่ม `DailySalesReport.php`, shared Blade `resources/views/components/reports/{filter-bar,kpi-card,report-table}.blade.php`; แก้ reports index/result-table และ executive index. sales_postings กัน POS linked ซ้ำแล้วเติม active signed returns/credit/debit notes ที่ document grain. COGS snapshot พร้อม coverage; สาขา/พนักงานใช้ dataset เดียวกัน (แคชเชียร์ salesman ก่อน user). Alias รายวันเดิมรองรับ. KPI ทั้งผลลัพธ์, pagination, CSV/XLSX filter เดียวกัน; ขวา/comma/14px; ถอดลูกศร sort ที่กดไม่ได้. Export แสดงไม่ทราบและแจ้ง cap50,000. Executive ยอดหลัก/trend/channel/branch ใช้ signed dataset.
- **เฟส2 เสร็จ:** `StockBalanceReport.php`, `StockQuantityFormatter.php`, ReportController. ใช้ qty_per_base_unit ของหน่วย barcode active ที่ผูกสินค้า ไม่ใช้ factor ในชื่อหรือ barcode factor ที่ขัดกัน; Decimal8 รวมลบ/เศษ. แสดงฐาน+จำนวน+ที่เก็บ, drillด้วย product/location/วันที่/สาขา. Stock card มี pagination/opening ก่อนช่วง และ scope คลังหลักหรือ warehouse owner. ทุน Lot แยกสิทธิ์และระบุว่าเป็นทุนปัจจุบัน; ไม่มี Lot แสดงไม่ทราบ.
- **เฟส3 เสร็จ:** เพิ่ม `BookingSalesReport.php`. ใช้วันที่จอง แยกยอดจองที่ไม่ใช่รายได้, DS/A, DSN/B, VAT snapshot, ยอดขายรวม, ส่วนต่าง, เล่มไม่ทราบประเภท, เลขขายทั้งหมด. source_document_id เป็นหลัก; confirmed_document_id fallbackเฉพาะใบเก่าไม่มี source. ไม่บวกจองกับขาย/ไม่ join items ให้คูณ/ไม่รวมยกเลิก; pending หลัง undo confirm ไม่มียอดขายที่แปลง. มี page/export.
- **เฟส4 เสร็จ:** `ReceivableReport.php` Aging current-only ระบุวันที่ปัจจุบันชัดเจน, scope สาขา invoice ไม่ใช่ customer ที่ย้ายสาขาได้; Decimal buckets ขอบ30/60/90วัน, search/export scope เดียวกัน. ไม่สร้าง as-of ย้อนหลังจาก allocation history ที่ไม่พอ.
- **เฟส5 เสร็จ:** `PaymentReport.php`, MonthlyAccountingController/ExportService รวม POS payments + active customer payment_lines ที่ money-line grain ไม่ join allocations/statement ให้เงินคูณ; void/bounced ไม่รวม. รอพิสูจน์เป็น subset ของรับแล้ว ไม่บวกรายรับซ้ำ; matched ใช้ exists(status=matched), KPI ไม่บวก subset ซ้ำ. ดาวน์โหลด run ตรวจสาขาก่อนเปิดไฟล์; ผู้ใช้เฉพาะสาขาเปิดไฟล์ ALL ไม่ได้.
- **เฟส6 เสร็จ:** `DeliveryReport.php` และทะเบียน booking.delivery_status ที่ booking grain แสดงกำหนดส่ง/สถานะ/เวลาขึ้นรถและส่งจริง/late days/เงินปลายทาง. ตัดใบจองยกเลิก; scope/search/page/export ตรงกัน. เงินเก็บไม่สร้างรายได้ซ้ำ; ไม่เปลี่ยน state machine/posting.

### Migration / เปิดปิด
- เพิ่ม `database/migrations/2026_11_09_000003_apply_reports_phase_two_access.php` ใช้ Query Builder ไม่เปลี่ยนตารางธุรกรรม. ให้ ACC management.view+reports.all_branches; EXECUTIVE/BRANCH_MGR management.view ตามคำตอบเจ้าของล่าสุด. BRANCH_MGR ไม่มี all branches. ไม่เพิ่มสิทธิ์แก้เอกสารให้บัญชี/Executiveเพียงเพื่อดูรายงาน.
- เปิดทะเบียนที่พิสูจน์ยอดรอบนี้: daily_by_channel, stock_card_detail, received_and_unidentified, vat_sales, vat_purchase; เพิ่ม delivery_status. P0 อื่นที่ยังไม่พิสูจน์คงปิดเดิม.
- `config/reports.php`: REPORTS_PHASE_TWO_ENABLED=false เป็น emergency stop ให้รายงานชุดนี้ตอบ503 ไม่ย้อนสูตรผิด/ไม่ปิด security fixes; default=true. Registry enabled ยังคุมเมนู.
- Migration down ปิดทะเบียนชุดนี้/ลบ delivery/ถอน grants ที่เพิ่ม; ก่อน rollback ต้องตรวจการตั้งค่าที่เจ้าของเปลี่ยนภายหลังเพื่อไม่ทับงานนั้น.

## ทดสอบไปแล้วแค่ไหน
- แยก vendor symlink ที่เคยชี้อีก workspace เป็นสำเนา vendor ใน workspace นี้ก่อนรับรองผล. ไม่แก้ composer.json/lock; vendor ถูก ignore.
- **PHP_INI_SCAN_DIR=/tmp/reports-php-conf php artisan test --compact ผ่าน 863 tests / 7316 assertions; runner passed=861, skipped=2, incomplete=6 ไม่มี failure/error.** iniชั่วคราวให้ memory_limit=2G ถึง PHPUnit child; php -d ที่ Artisan อย่างเดียวเคยทำ child หมดmemory128M จึงไม่ใช้ผลรอบนั้นรับรอง.
- เพิ่ม `tests/Feature/ReportsPhaseTwoTest.php` **18 tests** ครอบคลุมยอดเทียบเอกสาร, signed notes/POS linked, snapshot/masterเปลี่ยน, missing cost, historical loss, page/KPI/CSV/XLSX/print, seeded BRANCH_MGR/ACC/EXECUTIVE/IT, expired assignment, DS+DSN/undo confirm, qty305/25+เศษ/ลบ/หลายbarcode/ชื่อfactorผิด, stock opening+movements=balance/forged drill, customerย้ายสาขา, GL/งบ/monthly IDOR, VAT0/claim/active, payments allocations/matching/bounced, delivery/collection, emergency switch.
- ปรับ test fixtures/assertions เดิมตาม contract ใหม่: profit permission/unknown cost, role matrix/governance, stock export schema, P0 payment มี figures test แล้ว, finance/offline manager ระบุสาขาหรือ all-branches ชัดเจน. ไม่เพิ่ม skipped/incomplete หลบ failure.
- **Mutation6จุดแดงจาก assertionจริงและคืนครบ:** redaction, signed returns, invoice branch, barcode factor, GL source scope, booking confirmation. หลังคืน full suite ผ่านข้างต้น.
- PHP lint29ไฟล์, git diff --check ผ่าน. Pint ผ่าน services/testใหม่/migration/config; ไม่ format controller เดิมทั้งไฟล์.
- SQLite migration executeจริงผ่าน RefreshDatabase. PostgreSQL **compile-only** ด้วย Laravel PostgreSQL grammar+pretend สร้าง SQL up/down20คำสั่งรวม ON CONFLICT; PDO SQLiteใช้quoteเท่านั้น ไม่ execute SQL. **ยังไม่ได้ execute PostgreSQLจริง** ไม่มี binary/serviceทดสอบพร้อม; ไม่ใช้ productionทดสอบ.
- ไม่รัน erp:health กับ default DB, ไม่แก้ POSจึงไม่ต้อง build/typecheck. UIตรวจผ่าน Blade rendering/feature responses; ไม่อ้าง browser pixel/Windows/เครื่องพิมพ์/production UAT ผ่าน.

## ความเสี่ยง/งานถัดไป
- ไม่ใช่คำสั่ง deploy. ก่อน deployตามคำสั่งเจ้าของในอนาคต ให้ตรวจ PostgreSQL integration/migration up-down, permission changes และ UAT/พิมพ์ข้อมูลจริง ตาม docs/OPERATIONS.md.
- ไม่ backfill/เดา cost/VATที่ขาด. Daily/margin unknown+coverage; lossเฉพาะมีหลักฐาน. Stock cardเป็นทุน Lotปัจจุบัน ไม่ใช่ movement costย้อนหลัง; Aging current-only.
- ไม่เปลี่ยน canonical sales_postings view; Phase2/Executiveยอดหลักใช้ signed read dataset ใหม่. เฟส7–8 (gap/จัดซื้อ/POS/metricsอื่น/official reconciliation) ยังเป็นงานอนาคต.
- Daily/booking aggregate/pageใช้ Collection; fixturesถูกต้องแต่ยังไม่ได้ benchmark productionขนาดใหญ่. Export capไม่ใช่ database-scan cap; ต้องวัด SQL/index/query plans ก่อนขยาย.
- ผู้รับช่วงตรวจ diffแล้ว commitแยกเฟสบน codex/reports-phase2 เมื่อเข้าถึง Git metadataได้ และ push branchนี้เท่านั้น. อย่า commit briefเดิม/.codex/.claude/vendor/stateทดสอบ.

---

# Handoff — 2026-11-09 (Workflow master A / B / C — workspace only)

## Commit / ขอบเขต
- Branch `claude/workflow-improvement`, base HEAD `1653b49` (`Merge pull request #6 ...`). **ไม่ commit ไม่ push ตามคำสั่งเจ้าของ**; เก็บไฟล์ใน workspace.
- พยายาม `git pull origin main` ก่อนแก้แล้ว ถูกปฏิเสธ `FETCH_HEAD: Operation not permitted` เพราะ metadata ของ worktree อยู่นอก writable roots. ไม่เปลี่ยน branch/ไม่ checkout ทับงานใคร จึงยังยืนยันว่าเทียบ remote ล่าสุดไม่ได้.
- ก่อนเริ่มมี untracked `docs/ai/codex-workflow-master.md` และ `docs/ai/reports-inventory.md` อยู่แล้ว อ่านเป็น input และไม่แก้ทั้งสองไฟล์.
- **ไม่แตะ production ไม่ deploy ไม่เชื่อม MSSQL ไม่รัน migration บนฐานถาวร** ไม่มี migration ใหม่ ไม่แก้ Python POS/installer/release ไม่สร้าง PIN/password/device token ให้ใคร.

## ทำอะไรไป — A
- เพิ่ม `docs/ai/workflow-audit.md` ภาษาไทย ครบ executive summary, System Audit, Gap Analysis Existing/Incomplete/Missing/Bug แยก Phase 1–9, workflow แต่ละแผนก, DB/API impact, UI/UX, P0→P1→P2, 20 acceptance scenarios และ Open Questions พร้อมไฟล์:บรรทัด.
- เทียบ Laravel/Blade/Alpine, routes/auth/permissions, services/FK/status/transactions/stock/GL และโมดูล Sales/Reservation/Purchasing/Inventory/Warehouse/Production/Delivery/Accounting/POS/Reports/Settings จาก source จริง ไม่รับรองข้อมูล production.
- จุดที่ต้องเจ้าของยืนยัน: DS/DSN เป็น CREDIT_SALE books และ DSN ถูกตั้ง no_vat ใน migration เดิม แต่ไม่ใช่หลักฐานความหมายภาษีตามกฎหมาย; legacy source มี IB/IB-N ไม่ได้ยืนยัน alias IBN; A/B, Confirm/revision, tax priority, IT grants ยังไม่เดา.
- พบความจำกลางขัดกับ source: BookingService กัน reserved_qty จริง และ CreditSaleService อนุญาต Confirm ระหว่างส่ง ไม่แก้กติกาส่วนนี้ใน Phase 1.

## ทำอะไรไป — B (ลงมือเฉพาะ Phase 1.1–1.4)

| ข้อ | ไฟล์ที่เพิ่ม/แก้ | ผล |
|---|---|---|
| 1.1 ฟอร์ม | `public/document-workflow.js` (ใหม่), `resources/views/bookings/index.blade.php`, `resources/views/bookings/edit.blade.php`, `resources/views/documents/partials/entry-assets.blade.php`, `resources/views/documents/partials/entry-modal.blade.php`, `resources/views/purchase-orders/index.blade.php` | ถอด click-outside ที่ปิดฟอร์ม; เตือนปิด/ออกเมื่อมีร่าง; กัน Enter submit ระหว่างคีย์และ submit ซ้ำ; native validation; เก็บรายการ+header/party ใน sessionStorage ต่อ user/path/action 8 ชั่วโมง; ถามก่อนกู้คืน; ไม่เพิ่ม auto-print |
| 1.1 บันทึกสำเร็จ | `app/Http/Controllers/BookingController.php`, `app/Http/Controllers/PurchaseOrderController.php`, `resources/views/layout.blade.php` | flash `document_draft_saved` เฉพาะ store/update สำเร็จ และล้าง pending draft เฉพาะ action ที่ตรงกัน; validation failure ไม่ทำเหมือนบันทึกแล้ว; ไม่เปลี่ยน posting/ยอด/เลขเอกสาร |
| 1.2 refresh | `resources/views/pos/index.blade.php`, `resources/views/executive/index.blade.php` | เว็บ POS เดิมมี Alpine auto-init + x-init=init() ซ้ำ: ถอด x-init เพิ่ม init guard, clear clock/catalog/host intervals, ยกเลิก listeners/background reads เมื่อ destroy และไม่ตั้ง timers หลัง async offline init ที่ถูก dispose; ping ไม่ซ้อน; Executive start ครั้งเดียว ≥30 วินาที/skip hidden/guard in-flight/timeout15วินาที/abort+cleanup; ไม่มี full reload ใหม่ |
| 1.3 ค้นหา | `app/Http/Controllers/SearchController.php`, shared entry assets/modal และ web POS | customer/supplier/branch partial case-insensitive ใช้ LOWER LIKE; schema/limit/permission เดิม; ลูกค้า abort+sequence+clear selected id เมื่อพิมพ์ใหม่ และ keyboard เลือกผล; stock preview ไม่เอา branch/product เก่าทับใหม่; web POS product query/category/branch ตอบย้อนลำดับไม่ทับผลใหม่; ใช้ shared product picker ที่มี debounce/keyboard อยู่แล้ว |
| 1.4 popup ปิดกะ | `resources/views/pos/index.blade.php`, `apps/pos-desktop/src/App.vue`, `apps/pos-desktop/src/styles.css` | web/Vue แยกหัว/เนื้อหาเลื่อน/ปุ่มท้ายใน viewport, จำกัด width/dvh; web เริ่มเงินนับว่าง ตรวจค่าก่อนส่ง กันส่งซ้ำรวมช่วง sync offline; busy ไม่ปิด popup; Vue guard busy และ Escape; API failure คงกะ/ยอดนับ |
| เทสต์ | `tests/Feature/WorkflowPhaseOneTest.php`, `tests/browser/workflow-dom.cjs`, `tests/browser/workflow-phase-one.cjs` (ใหม่) | feature search+PR success/failure flash+render fixtures, DOM actual Blade/Alpine และ browser regression script สำหรับรันเมื่อ Chrome เปิดได้ |
| C ส่งมอบ | `docs/ai/task.md` | สรุปไฟล์/ผลจริง/ข้อจำกัดและงาน Python ด้านล่าง; เก็บ handoff เก่าไว้ถัดจากรายการนี้ |

## ทดสอบไปแล้วแค่ไหน — ผลจริง

- `composer install --no-interaction --prefer-dist --no-scripts` สำเร็จ (เดิมไม่มี vendor). ไม่รัน composer setup/key generation/migrate; PHP tests ใช้ `phpunit.xml` SQLite `:memory:` + testing key เท่านั้น.
- `php -d memory_limit=2G vendor/bin/phpunit`: **841 tests, 7,082 assertions; runner รายงาน passed=839, skipped=2, incomplete=6, ไม่มี failure/error**. skip/incomplete เดิมไม่ได้เพิ่มเพื่อหลบเทสต์. ก่อนเพิ่ม tests ชุดเดิม 837 tests / 7,051 assertions ไม่มี failure/error เช่นกัน.
- `WF_BROWSER_FIXTURES=/tmp/wf-browser-fixtures php -d memory_limit=2G vendor/bin/phpunit tests/Feature/WorkflowPhaseOneTest.php`: **4 tests / 31 assertions ผ่าน**. ทดสอบ partial code/ชื่อไทย/barcode, active filters, supplier/branch search, PR invalid ไม่สร้างเอกสารหรือ flash saved, valid PR จำนวน2.5×25=62.50 และ render cleanup หลังสำเร็จ. HTML fixtures สร้างจาก SQLite memory ไม่มี HTTP ถึง ERP.
- `NODE_PATH=/tmp/wf-browser/node_modules node tests/browser/workflow-dom.cjs`: **53 checks ผ่าน** ด้วย jsdom + Alpine ที่ repo ใช้จริง: 50รายการ, Enter/Escape/picker, decline/accept close, reloadกู้ qty+header, expired/user-isolated draft, beforeunload, party/product stale results, Executive timer/in-flight/destroy, success cleanup ตรง action, POS init/listener cleanup และ API close failure/duplicate click/empty count. **DOM tests ไม่พิสูจน์ pixel/layout หรือ browser engine**.
- `cd apps/pos-desktop && ./node_modules/.bin/vue-tsc --noEmit`: **exit 0**. ติดตั้ง dependency ด้วย `npm install --ignore-scripts --package-lock=false --no-audit --no-fund --cache /tmp/wf-npm-cache` ก่อน; ไม่แก้ lock/package source. `npm ci` เคยลองแล้วใช้ไม่ได้เพราะโปรเจกต์ไม่มี package-lock.json จึงใช้ install แบบไม่สร้าง lock.
- `APP_ENV=testing DB_CONNECTION=sqlite DB_DATABASE=:memory: DB_URL= CACHE_STORE=array php artisan view:cache`: **ผ่าน**.
- `php -l` controllers ที่แก้ + test ใหม่, `node --check` public JS/DOM/browser scripts และ `git diff --check`: **ผ่าน**.
- `php vendor/bin/pint tests/Feature/WorkflowPhaseOneTest.php`: สำเร็จ. เคยรัน Pint บน controllers ด้วย แล้วคืนเฉพาะ formatting ที่ไม่เกี่ยวข้องจาก HEAD ให้ diff เหลือ logic ของงานนี้ จึงไม่อ้างว่า controller เดิมทั้งไฟล์ผ่าน style check ใหม่.
- `NODE_PATH=/tmp/wf-browser/node_modules node tests/browser/workflow-phase-one.cjs`: **รันไม่สำเร็จตั้งแต่ launch Chrome** (`Target page/context/browser closed`, โปรเซส `SIGABRT`; log มี kill `EPERM`). ไม่มี browser assertion หรือ screenshot ที่ยืนยันว่าผ่าน. ไม่พยายามข้าม sandbox. Script รองรับ `CHROMIUM_PATH`/`PLAYWRIGHT_MODULE` สำหรับเครื่องทดสอบที่เปิด browser ได้.
- ไม่รัน `erp:health` กับ default config/ฐานจริง, ไม่ execute PostgreSQL หรือ Windows/Tauri/เครื่องพิมพ์/เครื่องชั่ง ไม่มีการอ้างว่าผ่านส่วนเหล่านี้.

### Mutation checks — ถอดตัวแก้แล้วแดงจริงและคืนครบ

| Mutation | ผลที่ตรวจพบ |
|---|---|
| ปิด draft recovery | DOM assertion `1 !== 50` หลัง reload |
| เอา guard stale party response ออก | ผล OLD ทับ NEW ทำ assertion fail |
| เอา guard stale web POS products ออก | product id1 ทับ id2 ทำ assertion fail |
| เอา POS init guard ออก | timer starts `2 !== 1` |
| เอา Executive start guard ออก | interval starts `2 !== 1` |

ทั้ง 5 กรณี exit1 จาก assertion จริง ใช้สำเนา source/fixtures คืนใน finally ไม่เก็บ mutation ใน application; จากนั้น suite+DOM+typecheck สุดท้ายผ่านตามด้านบน. รายละเอียด log รอบนี้อยู่ `/tmp/wf-*.log` และ `/tmp/wf-mutations.json` (ไฟล์ชั่วคราว ไม่ใช่ artifact ถาวรของ repo).

## ความเสี่ยง / งานถัดไป
- ร่างเป็น **แท็บเดียว/เครื่องเดียว best effort**; ปิดแท็บ/พื้นที่เก็บ unavailable/เกิน8ชั่วโมงอาจกู้ไม่ได้ ไม่ใช่ server draft. ไม่เก็บ CSRF/password/PIN/token; ข้อมูลที่กู้ยังต้องผ่าน backend validation/permission เดิม. ยังต้อง UAT network failure/validation roundtrip ใน browser จริง รวม mobile/จอเตี้ย/ซูม/Windows touch.
- UI ปุ่มปิดกะจัดโครงสร้างแล้ว แต่ **ยังไม่ยืนยันการเรนเดอร์จริงที่ 375×420/1024×600 หรือ Vue บน Windows** เพราะ Chrome launch ถูกปฏิเสธ; browser script เตรียมไว้ ต้องรันก่อนปล่อยจริง. ไม่แก้ installer/version.
- Backend ปิดกะยังใช้ ownership/permission/transaction/locks/DecimalMath/preview เดิม; suites เดิม PosShiftFloat/PosWebCheckoutReal/PosTransactionSafety ยังคงรันใน full suite ครอบคลุมเงินสด/วิธีอื่น/ส่วนต่าง/rollback ไม่เปลี่ยน cashier identity หรือ payment contract.
- ไม่มี DB migration รอบนี้ จึงไม่อ้าง PostgreSQL concurrency ผ่าน; Phase2–9/production rollout ยังต้อง policy และ tests ตาม audit. Open Questions ไม่ได้ขวาง Phase1 ที่ทำได้ และไม่ได้ถูกเดาคำตอบ.
- Deploy: **ยังไม่ deploy และห้ามใช้ handoff นี้เป็นคำสั่ง deploy**.

## งาน Python POS — จดไว้ ไม่แก้ใน branch นี้
- ทำใน `claude/pos-python-settings-popup`: close-shift popup ต้องใช้ขนาดตาม available screen, body scroll และ footerยืนยันถึงได้เมื่อขยายตัวช่วยนับเงิน/จอเตี้ย; keyboard Escape ไม่ปิดระหว่าง request.
- รองรับ ERP preview/float_kept/deposit_reference ตาม capability, เก็บ counted_cash เมื่อ APIล้ม, ป้องกัน double-click/closeซ้ำ, offline queue ต้องส่งครบก่อนปิด; เงินใช้ Decimal(str(...)) ไม่ใช้ float. ไม่เดา expected_cash/แคชเชียร์จาก user token.
- ทดสอบเงินสด/โอน/mixed/เกิน/ขาด/timeout/retry/PIN-device ownership และพิมพ์ Z บน Windows จริง. งานโลโก้/น้ำหนักfont/สำเนาท้าย/ไม่พิมพ์ตามsetting อยู่ Phase7 แยก ห้ามปน production transaction ระหว่าง UAT.

## รันซ้ำในเครื่องทดสอบ

```bash
npm install --prefix /tmp/wf-browser jsdom playwright --ignore-scripts --cache /tmp/wf-npm-cache
WF_BROWSER_FIXTURES=/tmp/wf-browser-fixtures php -d memory_limit=2G vendor/bin/phpunit tests/Feature/WorkflowPhaseOneTest.php
NODE_PATH=/tmp/wf-browser/node_modules node tests/browser/workflow-dom.cjs
NODE_PATH=/tmp/wf-browser/node_modules node tests/browser/workflow-phase-one.cjs
php -d memory_limit=2G vendor/bin/phpunit
(cd apps/pos-desktop && ./node_modules/.bin/vue-tsc --noEmit)
```

Browser script intercepts network เพื่อใช้เฉพาะ fixtures/public assets และ mocked JSON ไม่ต่อ production; ต้องมี Chrome ที่ launch ได้ หรือส่ง `CHROMIUM_PATH` ของ test browser. ไม่ใช้ shell env/credentials production. ไฟล์ที่มีอยู่ก่อนเริ่ม (`codex-workflow-master.md`, `reports-inventory.md`) ยังเป็น untracked เดิม ไม่ใช่ไฟล์ที่สร้างในงานนี้.

---

# Handoff — 2026-11-06 (P0 money integrity — workspace only)

## Commit / ขอบเขต
- Branch ปัจจุบัน `claude/p0-money-integrity`; base HEAD `659cbc5`. ไม่เปลี่ยน branch และเริ่มจาก working tree สะอาด.
- **ยังไม่มี commit/push ใหม่**: `git pull origin main` ถูกปฏิเสธการเขียน `FETCH_HEAD`; `git add` สำหรับข้อ 1 ถูกปฏิเสธ `index.lock` (`Operation not permitted`). Git metadata อยู่ภายนอกพื้นที่ที่ workspace เขียนได้ จึงไม่พยายามข้ามสิทธิ์หรือ push HEAD เก่าทดแทนงานใหม่. ไฟล์ที่แก้และไฟล์ใหม่ทั้งหมดอยู่ใน workspace นี้ตามคำสั่งเจ้าของ.
- **ไม่ deploy ไม่แตะ production** ไม่มีการรัน migration/คำสั่งซ่อมบนฐานข้อมูลถาวร. Database tests ใช้ SQLite `:memory:` ตาม phpunit.xml; PostgreSQL ตรวจเฉพาะ DDL compilation โดย callback จะ throw หากพยายามเชื่อมฐานจริง.
- ไม่แก้ `apps/pos-python`, Vue, API request/response contract, installer, release, credentials หรือข้อมูลธุรกรรมเก่าใน migration.

## ตารางส่งมอบครบ 6 ข้อ

| ข้อ | ไฟล์หลัก | เทสต์ / ผล | ผลกระทบข้อมูลเก่า | คำสั่งซ่อม |
| --- | --- | --- | --- | --- |
| 1 โอนระหว่างทาง | `StockTransferService`, `StockTransferReceiptService`, `FifoStockService`, `StockIssueService`, `StockDocument`, `StockTransferReceiptController`, views `stock-transfers/*`; migration `2026_11_06_100001_add_transfer_transit_location.php` | `InventoryFlowEndToEndTest`; P0 tests partial receipt, legacy receipt, transferred cost; ผ่าน | `transit_location_id=NULL` คงพฤติกรรมใบโอนเก่าที่เพิ่มปลายทางแล้ว ไม่โอนซ้ำเมื่อสแกนรับ; ใบใหม่ใช้ in_transit | ไม่มี backfill ใบโอนเก่า |
| 2 GL append-only | `GlPostingService`, `GlJournal`; migration `2026_11_06_100002_create_gl_posting_batches.php` | P0 tests repost/retry/void, open/closed periods, same-day statements, sales COGS idempotency; DocumentVoid/SalesAdjustment/InventoryLedger tests เดิมผ่าน | ไม่ลบ/แก้ journal เก่า; batch/reversal references เป็น nullable; รับ legacy unbatched main/COGS ได้ | ไม่จำเป็นสำหรับ journal ที่ถูกต้อง; ประวัติที่เคยถูกลบก่อนแก้ไม่สามารถสร้างคืนจากการเดา |
| 3 POS วิธีชำระ | `CashSaleService`, `PosController`, `GlPostingService`, `ChartOfAccount`, command `PosSettlementReclassify` | `PosWebCheckoutRealTest` ช่องทาง cash/transfer/card/cheque/mixed, close cashbook once, legacy repair dry-run/apply/retry; ผ่าน | บิลเก่าคงเดิมจนใช้คำสั่งซ่อม; เก็บยอดรายได้ VAT COGS และ original journal เดิมครบ | `php artisan erp:pos-settlement-reclassify` (dry-run); เพิ่ม `--apply` จึงเขียน; จำกัดด้วย `--from=YYYY-MM-DD` / `--receipt-id=ID` ได้ |
| 4 ปรับต้นทุนซื้อ | `PurchaseCostAdjustmentService`, `PurchaseCostAdjustmentController`, view `purchases/cost-adjustments/create` | P0 tests reconciliation เพิ่ม/ลดทุน, transferred lots, half-cent boundary; ผ่าน | ไม่แก้ใบซื้อ/AP/VAT หรือ FIFO cost snapshot ของบิลเก่า; บันทึก GL ผลต่างใหม่เฉพาะการปรับครั้งใหม่; audit ก่อนแก้ที่ไม่ได้ลง GL ยังต้องตรวจบัญชีแยก | ไม่มี auto-backfill เพราะข้อมูลเก่าอาจนับของที่โอนเป็น consumed และต้องกระทบยอดจริงก่อน ห้ามเดาลง GL |
| 5 โปรหลายบรรทัด | `PosPricingGuard`; `PosPricingGuardTest` | 2+2 ครบ 3, legacy less-discounted queue, underpayment rejection, data provider ครบ 8 ประเภท + เทสต์เดิม; ผ่าน | ยอมรับบิลคิวเก่าที่ส่วนลดน้อยกว่าสิทธิ์ใหม่ ภายในเพดานส่วนต่างที่คำนวณจาก algorithm เดิม ไม่เพิ่มช่องให้ขายต่ำกว่าสิทธิ์ | ไม่มีแก้ยอดบิลเก่า; Python ต้องปรับใน branch อื่น |
| 6 ตรวจภาษี | `TaxComplianceService`; P0 tax filing/e-Tax tests | exclude draft/pending/rejected/cancelled/void purchases/sales และ cancelled/draft expense VAT/WHT; ผ่าน | ไม่เปลี่ยนกฎหรือวันที่รับรู้; รายงาน/ไฟล์ภาษีที่สร้างไว้แล้วไม่ถูกเขียนทับ | ให้บัญชีตรวจแล้วสร้างรายงานงวดนั้นใหม่ ไม่แก้ยอดยื่นเก่าอัตโนมัติ |

## รายละเอียดควบคุมเงิน/สต๊อก
- ข้อ 1: อนุมัติ lock เอกสารแล้วตรวจ pending ภายใน transaction; reject ตรวจใต้ lock เช่นกัน. โอนตรงใช้ flow เดียวกัน. แยก location ระหว่างทางต่อใบโอน โดย lot มี `quality_status=in_transit`; FIFO ปฏิเสธ location นี้แม้เปิด negative stock/allowRestricted. เก็บ source_lot_id, unit_cost, lot number, received date, expiry/manufacture dates เดิม; movement date เป็นวันที่เคลื่อนไหวจริง.
- ตรวจรับ lock เอกสารและใบตรวจรับ ย้ายเฉพาะจำนวนสแกนเข้าปลายทาง; รับเกินใบส่งถูกปฏิเสธ. รับขาด/เสียหายต้องมีหมายเหตุอ้างอิงหลักฐาน และสร้างใบ STOCK_DAMAGE `pending_approval` แยกอัตโนมัติ. ส่วนขาดยังอยู่ระหว่างทางด้วยต้นทุนเดิม จนอนุมัติใบตัดชำรุดตาม segregation of duties เดิม จึงตัดสต๊อกและ GL. ไม่ตัดขาดหายเงียบ. UI แยกใบเก่า/ใหม่, แสดงระหว่างทาง/ปุ่มตรวจรับ และไม่ยืนยันหาก sync scans ล้มเหลว. ตรวจสิทธิ์ปลายทางก่อนสร้างใบตรวจรับ.
- ไม่มี role บัญชีสินค้าระหว่างทางแยกในผังบัญชีปัจจุบัน จึงคงมูลค่าภายใต้ role `inventory` เดิม (subledger แยก location/lot ระหว่างทางและยังรวมมูลค่านี้). การโอนไม่เปลี่ยนสินทรัพย์รวม ไม่สร้างรายได้/COGS. จะใช้บัญชี inventory-in-transit แยกต้องกำหนดนโยบาย/role และกระทบยอดรายสาขาเพิ่มเติมก่อนใช้งาน.
- ข้อ 2: component main/COGS แยก batches; fingerprint จาก account/debit/credit ที่รวมด้วย DecimalMath ภายใต้ document lock. เหมือนเดิมไม่ลงซ้ำ; เปลี่ยนยอด append reversal ของชุดก่อนและชุดใหม่. ยกเลิกกลับ net ของทุกชุด รวม cost-adjustment components; ไม่ลบ journal. ยอดเคลื่อนไหว Dr/Cr รวมเพิ่มตาม audit trail แต่ยอดสุทธิรายบัญชี/งบหักล้างถูกต้อง. GL วันที่ชนิด DATE เก็บ `Y-m-d` ชัดเจน ป้องกัน SQLite report ตกหล่นรายการวันสุดท้าย.
- รอบแรกลงตาม doc_date ที่ต้องเปิด; repost ที่มีชุดเดิมและ reversal ใช้วันนี้ และ AccountingPeriodGuard ต้องผ่าน. วันนี้ปิดให้ปฏิเสธ ไม่เลือกงวดในอนาคตเอง. Payment reversals เดิมเพิ่ม transaction/row lock/period guard ด้วย. DocumentVoidService ยังบังคับนโยบายเดิมที่ไม่ให้ void เอกสารในงวดเดิมที่ปิด; งานนี้ไม่เปิดทางข้าม guard นั้น.
- ข้อ 3: บิล POS เตรียม VAT ก่อนทำ receipt แต่ลง GL หลัง pos_payments เกิด ใน transaction เดียวกัน; เงินสดใช้ role `cash`; non-cash ใช้ `pos_transfer`, `pos_card`, `pos_cheque`. ให้บัญชีผูก role เหล่านี้กับธนาคาร/บัญชีพักโอน, ลูกหนี้บัตร, เช็ครับตามนโยบายจริง.
- ถ้ายังไม่ผูก non-cash role ใช้ role `pos_clearing`; ถ้าไม่มีจะสร้างบัญชี asset รหัสเชิงชื่อ `POS-CLEARING` พร้อม role นี้ใน transaction ของบิล ไม่ hardcode เลขบัญชีและไม่ลงเงินสดแทน พร้อม warning log ระบุ method/document. หากรหัสนี้ถูกบัญชีอื่นใช้แล้วแต่ไม่ใช่ role clearing ให้ปฏิเสธอย่างชัดเจนแทนลงผิดบัญชี. บัญชีพักต้องให้ฝ่ายบัญชีกระทบยอดและโอนไปธนาคาร/ลูกหนี้เฉพาะช่องทางภายหลัง ไม่ใช่รายได้ใหม่.
- CashBookPostingService::postShiftClose (`app/Services/Accounting/CashBookPostingService.php:93`) ยังลงเฉพาะยอดเงินสดจากกะครั้งเดียว ไม่ลงรายบิลซ้ำ. bank reconciliation ของ `pos_payments` ยังจับ source_type/source_id เดิม (`MonthlyAccountingController::incomeMatch`); ไม่สร้าง payment/revenue ใหม่และไม่ได้โพสต์ GL อีกครั้งตอน match. การ match อย่างเดียวไม่ใช่การเคลียร์ยอดบัญชีพัก.
- คำสั่งซ่อมข้อ 3 default read-only จริง รวมไม่สร้าง master clearing ใน dry-run; ใช้เฉพาะ completed receipt/active document, ตรวจยอด payment กับเอกสารและ GL เดิม. --apply append reversal+replacement เฉพาะ main; ไม่คำนวณ VAT ปัจจุบันย้อนหลัง ไม่แตะ receipt, stock, COGS หรือ cashbook. ทำซ้ำไม่เพิ่มรายการ. งวดปัจจุบันปิด/ยอดเดิมไม่ตรงให้รายงาน failure และข้ามใบนั้นโดย rollback.
- ข้อ 4 เป็น **valuation correction** ตามขอบเขตเดิม ไม่ใช่การแก้ราคาตกลงกับผู้ขาย: contra คือ role `purchase_cost_clear` (บัญชีพัก liability รอยืนยันเอกสารผู้ขาย; หากยังไม่ผูกจะสร้าง `COST-CLEARING` พร้อม role นี้ใน transaction ไม่ใช้บัญชีค่าใช้จ่ายผลต่างสต๊อกแทน); ส่วนคงเหลือ Dr/Cr inventory, ส่วนที่ตัดไปแล้ว Dr/Cr COGS. หากเป็นการเปลี่ยนยอดหนี้จริงต้องสร้างใบเพิ่ม/ลดหนี้ผู้ขายแยก ไม่แก้ AP จากหน้าปรับทุน. หาก mapping ไม่ครบ rollback lot/average/audit/GL ทั้งชุด.
- ปรับทุนตาม lot family ผ่าน source_lot_id รวมของโอนไปแล้ว/ระหว่างทาง; ไม่ถือการโอนเป็นยอดขาย. lock product/balances/lots และตรวจสถานะใบซื้อ/งวดต้นทุน/งวดบัญชี. มูลค่า GL คำนวณส่วนต่างของยอดมูลค่าก่อนและหลังปัดสตางค์ ไม่ใช่ปัด delta อย่างเดียว (0.004 → 0.005 ต้องเพิ่ม 0.01); ส่วน COGS รับเศษปัดที่เหลือเพื่อให้ debit=credit. คอลัมน์ audit `unconfirmed_variance_amount` เดิมยังเก็บค่าผลต่างก่อนปัดตามสูตร ไม่ใช่ตัวพิสูจน์ว่า GL เคยลงหรือยัง; ดู posting batch ประกอบ.
- ข้อ 5 รวม qty ตาม product_id ก่อนคิดโปรโดยราคาเป็นราคาฐานจาก server masters เสมอ ใช้ DecimalMath คำนวณโปรทั้ง 8 แบบ. สำหรับคิวเก่าคำนวณสิทธิ์แบบ first-line เดิมควบคู่ ให้รับยอดตั้งแต่ entitlement ใหม่ถึง legacy amount ที่พิสูจน์ได้และไม่เกิน gross; ไม่ใช้ราคาที่ cashier ส่งมาเป็นราคาฐาน. คง tolerance การปัดเศษเดิม 0.02 ของ API เพื่อ compatibility ไม่เพิ่ม tolerance ขายต่ำกว่าสิทธิ์ใหม่.
- **Python follow-up ที่บังคับจด:** `apps/pos-python/pos_python/promotions.py` บน branch `claude/pos-python-settings-popup` ต้องรวม qty สินค้าเดียวกันและตรวจ parity ทั้ง 8 แบบตาม ERP/Vue; ไม่แก้ Python ใน branch นี้.

## Audit จุดรับรู้ภาษีปัจจุบัน (เป็นข้อเท็จจริงจากโค้ด ไม่ใช่การรับรองกฎหมายภาษี)
- VAT ขาย: PP30 เลือก CASH_SALE/CREDIT_SALE/SALE_RETURN/CREDIT_NOTE/DEBIT_NOTE ที่ active ด้วย **documents.doc_date**; ใบรับคืน/ลดหนี้กลับเครื่องหมาย (`app/Services/Accounting/TaxComplianceService.php:89`). e-Tax เลือก active cash/credit sales ด้วย doc_date เช่นกัน (`:40`).
- VAT ซื้อ: PURCHASE active + claim_input_vat ใช้ **documents.doc_date** (`TaxComplianceService.php:99`), ไม่ใช้วันรับใบกำกับภาษีแยก. Supplier credit/debit notes ใช้ doc_date และกลับเครื่องหมายตาม kind (`:112`).
- VAT ค่าใช้จ่าย: ใช้ **branch_expenses.expense_date** (`TaxComplianceService.php:105`), แม้มี tax_invoice_date ใน schema. เพิ่มกรองเอกสารแม่ active; ไม่เปลี่ยนวันรับรู้.
- WHT เจ้าหนี้: ใช้ **supplier_withholdings.paid_on** และ payment_documents active (`TaxComplianceService.php:123`).
- WHT ค่าใช้จ่าย: ใช้ **branch_expenses.expense_date** (`TaxComplianceService.php:132`) ไม่ใช่ paid_on; เพิ่มกรองเอกสารแม่ active โดยไม่เดากฎใหม่.
- ต้องให้ผู้สอบบัญชียืนยัน: tax point สินค้า/บริการ/เงินล่วงหน้า, VAT ซื้อเมื่อใบกำกับมาทีหลัง/ข้ามงวด, VAT expense_date เทียบ tax_invoice_date, WHT expense_date เทียบวันจ่ายจริง/การจ่ายบางส่วน, วันที่ใบเพิ่มลดหนี้/คืนและการแก้แบบที่ยื่นแล้ว, การใช้อัตรา VAT ปัจจุบันใน salesBreakdown เมื่อบันทึกย้อนหลัง. ไม่เปลี่ยนข้อเหล่านี้ในงานนี้.

## การทดสอบจริง
- `php -d memory_limit=2G vendor/bin/phpunit`: **837 tests; runner รายงาน 835 passed, 7,051 assertions, 2 skipped, 6 incomplete; ไม่มี failure/error**. skipped/incomplete เป็นรายการเดิมของโครงการ ไม่ได้เพิ่มเพื่อหลบเทสต์.
- `php vendor/bin/pint <เฉพาะ PHP ที่แก้/เพิ่ม>` ผ่าน; `git diff --check` ผ่าน.
- `APP_ENV=testing DB_CONNECTION=sqlite DB_DATABASE=:memory: DB_URL= CACHE_STORE=array php artisan view:cache` ผ่าน (Blade compiled ทั้งหมด โดยไม่ใช้ฐานถาวร).
- PostgreSQL migration up/down DDL compilation ผ่านพร้อม callback ที่ห้ามเชื่อมต่อ; migration เพิ่มเฉพาะ schema ไม่มี INSERT/UPDATE/DELETE ข้อมูลเก่า. ไม่มี psql/initdb ในเครื่อง จึงยังไม่ execute PostgreSQL จริง.
- New P0 integration suite ครอบคลุม transfer partial/legacy, cost descendant/cent reconciliation, GL retry/reversal/period/financial statements และ tax statuses. POS real checkout tests ครบ 5 วิธีชำระและ repair idempotency; promotions มี data provider ครบ 8 ประเภท.

### Mutation checks (คืนโค้ดครบแล้วก่อนรัน suite สุดท้าย)

| ถอด/ทำให้ตัวแก้เสีย | เทสต์ที่แดงจริง | สิ่งที่จับได้ |
| --- | --- | --- |
| ข้าม pending guard ตอนอนุมัติโอน | InventoryFlowEndToEndTest | retry ไม่ถูกปฏิเสธด้วยสถานะ pending ตามที่กำหนด |
| กลับไป delete GL ก่อนโพสต์ | P0 GL repost test | journal เดิมหาย จำนวนและประวัติไม่ตรง |
| บังคับทุก payment ใช้ cash | POS actual payment channels test | expected non-cash Dr 102.00 กลายเป็น 0.00 |
| ไม่ลง GL ตอนปรับทุน | P0 cost reconciliation test | inventory 60.00 แทน 72.06 |
| ไม่ aggregate qty ก่อนโปร | split product promotion test | บิลถูกสิทธิ์ 370.00 ถูกปฏิเสธ |
| คืน purchase tax filter เป็น != cancelled | P0 tax status test | draft/rejected/void ถูกนับใน PP30 |
| เอา DATE format GL ออก | P0 sales repost financial statement test | รายได้วันสุดท้ายเป็น 0 แทน 84.04 ใน SQLite |
| ปัด delta ทุนแทน before/after valuation | P0 half-cent boundary test | inventory 0.00 แทน 0.01 |

ทุก mutation จบด้วย PHPUnit exit 1 จาก assertion failure; คืนไฟล์ด้วย finally แล้ว suite สุดท้ายผ่าน. ไม่เก็บโค้ด mutation ไว้ใน application.

## ความเสี่ยง / งานถัดไป / Deploy
- ยังไม่ได้ execute migration หรือทดสอบ concurrency บน PostgreSQL จริง; SQLite ไม่พิสูจน์ row-level locks. ต้องทดสอบในฐาน PostgreSQL ทดสอบแยกก่อนปล่อยจริง รวม approve/receipt/repost พร้อมกันและ rollback.
- ยังไม่ได้ browser UAT/สแกนเครื่องจริงสำหรับ flow ตรวจรับใหม่; Blade compilation และ integration tests ผ่าน.
- ไม่ซ่อม historic purchase-cost adjustments ที่ขาด GL อัตโนมัติ; ตรวจยอดก่อน/หลังและประวัติการโอนกับบัญชีก่อนลงรายการปรับ. POS reclassification ก็ต้องตรวจ dry-run ก่อน --apply.
- เมื่อเปิด workspace ที่เขียน Git metadata ได้ ให้ pull/reconcile origin/main โดยรักษา branch/ไฟล์นี้ ทดสอบ แล้ว commit แยก 6 ข้อตามตาราง (GL service มี hunks หลายข้อ ต้อง stage แยก), push branch นี้หลังเทสต์ผ่าน. ห้าม stage .claude/.codex/credentials.
- **Deploy: ยังไม่ deploy และไม่มีสิทธิ์ deploy จากคำสั่งนี้**. ต้องมีคำสั่งใหม่จากเจ้าของและทำตาม docs/OPERATIONS.md.

---

# Handoff — 2026-11-05 (Shift float / blind count — ERP + Vue)

## Commit
- Branch: `claude/shift-float`; base HEAD `53d114c`.
- **ยัง commit/push ไม่ได้**: `git pull origin main` ถูกปฏิเสธตอนเขียน `FETCH_HEAD`; `git add` ถูกปฏิเสธตอนสร้าง `index.lock` เพราะ Git metadata ของ worktree อยู่ใน `/Users/jetsadapolsan/Documents/Codex/2026-07-18/sites-plugin-sites-openai-bundled/outputs/jeterp/.git/worktrees/shift` ซึ่งอยู่นอกขอบเขตที่ workspace นี้เขียนได้ (`Operation not permitted`). ไม่เปลี่ยน branch และไม่พยายามเขียนข้ามสิทธิ์.
- งานทั้งหมดเป็น working-tree changes ยังไม่มี commit ใหม่ ห้ามถือว่าส่งขึ้น remote แล้ว.
- `apps/pos-desktop/node_modules` เป็น untracked ที่มีอยู่ก่อนเริ่มงาน ไม่ได้แก้หรือ stage.

## ทำอะไรไป
- Migration เพิ่มเฉพาะ default/nullable columns: terminal `default_float=2000`, `cash_warning_threshold=10000`, `blind_count=true`; shift `carried_float`, `opening_variance`, `float_kept`, `deposit_amount`, `deposit_reference`. ไม่ backfill หรือแก้ธุรกรรมเก่า.
- เพิ่มนโยบายลิ้นชักในหน้า POS admin แท็บฮาร์ดแวร์ ใช้ `settings.manage` เดิม พร้อม audit log; validation รับเงินไม่เกินสองทศนิยม.
- เปิดกะอ่าน float ของกะปิดล่าสุดของเครื่องเดียวกัน (ค่า 0 เป็นค่าจริง); กะเก่าที่ไม่มีข้อมูล float ใช้นโยบายเครื่อง ไม่เดายอดจาก counted_cash; ผลต่าง opening_cash ต้องมีเหตุผล เก็บส่วนต่างเป็น snapshot.
- เครื่องหนึ่งมีกะเปิดได้ครั้งเดียว; lock terminal ตอนรับ/ส่งเงินกะ และ lock shift ตอนปิด/ขาย/เงินเข้าออก/ยกเลิก/รับคืน เพื่อไม่ให้ยอดเงินเปลี่ยนหลังปิดกะ. API ตรวจเครื่องเจ้าของกะด้วย.
- เปิดโหมด blind โดย default: ไม่คืน expected หรือยอดองค์ประกอบให้แคชเชียร์ระหว่างกะ; manager ใช้สิทธิ์ของ user ที่ผูกคนยืนยัน PIN ไม่ใช้สิทธิ์เจ้าของ Device Token. Z ของกะที่ยังเปิดอยู่ถูกบล็อกสำหรับ blind cashier.
- ปิดกะมี preview หลังส่งยอดนับ; preview ไม่เขียนกะหรือสมุดเงินสด. ERP คำนวณ expected, difference, deposit เองทุกครั้ง ไม่เชื่อ expected/deposit ที่ client ส่ง.
- ค่าเริ่ม float_kept=min(counted_cash, default_float); รับค่าแก้ได้แต่ต้องไม่เกินยอดนับ; counted < float แสดงเตือนและเก็บเท่าที่มี.
- คำนวณยอดรับกะ/ปิดกะ/ผลต่าง/เงินนำส่งด้วย DecimalMath; การรวม payments/returns/cash movements ไม่ใช้ SQLite floating-point SUM เป็นฐานของการกระทบยอด. สมุดเงินสดบวก/ลบ running balance ด้วย DecimalMath ด้วย.
- ปิดกะกับ post cashbook อยู่ transaction เดียวกัน; post ล้ม rollback ปิดกะ. ยอดขายเงินสดลงครั้งเดียวตามเดิม; opening variance เป็นรายการปรับเงินสดแยก `pos_opening_variance:<shift id>`; float/carried/deposit เป็นการเก็บ/ส่งเงินภายใน ไม่ใช่ยอดขายใหม่ ไม่ลงรายได้ซ้ำ. เงินนำส่งระหว่างกะคง flow เดิม.
- แก้ expected_cash cache หลังรับคืนให้รวม cash_in/drop/payout ด้วย.
- Vue มีเหตุผลรับกะ, ตัวช่วยนับธนบัตร/เหรียญ, ยอดนับเริ่มว่าง, preview ผลต่างสี, float_kept, เลขซอง และเตือนเงินสดเกินเกณฑ์. ตรวจยอดจาก ERP ก่อนยืนยัน และไม่ใช้ expected มาเติมยอดนับ.
- Z ทั้ง ERP และ Vue มี 2 ใบ (ใบนำส่ง/ใบเก็บ), ยอดตามวิธีจ่าย, จำนวนบิล/void/return, ส่วนลด, carried/opening variance/note, cash movements, expected/count/difference, deposit/reference, float_kept และช่องผู้ส่ง/ผู้รับหัวหน้า.
- Vue ตรวจ capability จาก `default_float` ที่มีใน shift; ERP รุ่นเก่าที่ไม่มีข้อมูลนี้จะใช้ close เดิม ไม่ส่ง preview ไปให้ ERP เก่า (ป้องกัน preview กลายเป็นปิดจริง). ไม่แก้ Python POS, installer, version หรือ release.

## สเปก API สำหรับ Python POS รอบถัดไป
ทุก endpoint ใช้ Device Token เดิมและ cashier session ที่ยืนยัน PIN แล้ว. ตัวตน/สาขา/เครื่องถูกบังคับจาก server อย่าเชื่อค่าที่ Python เก็บเอง. เงินเป็น JSON number เพื่อรองรับ client เดิม; Python ต้องใช้ `Decimal(str(value))` และส่งเป็น decimal string ได้ ห้ามใช้ binary float คำนวณหรือส่งยอดคาดหวังแทน ERP.

### 1. ก่อนเปิดกะ — GET `/api/pos/shift?branch_id=<id>&cashier_id=<salesman id>`
```json
{
  "shift": null,
  "default_float": 2000,
  "carried_float": 2000,
  "cash_warning_threshold": 10000,
  "blind_count": true
}
```
- `shift` เป็น object ถ้ามีกะเปิดของคนและเครื่องนี้; field ระดับบนใช้เตรียมรับกะครั้งถัดไป.
- ถ้าไม่เคยมีกะปิด หรือกะเก่าล่าสุดไม่มี float_kept ใช้ default_float; ถ้า float_kept=0 คืน 0.
- กะใหม่บันทึก carried_float ณ ตอนเปิดไว้ถาวร. อย่านำค่าของกะที่ปิดทีหลังไปแทน snapshot.
- ระหว่างกะ blind cashier ไม่มี `expected_cash`, `cash_sales`, `transfer_sales`, `card_sales`, `cheque_sales`, `cash_in`, `cash_drops`, `cash_payouts` ใน shift. อย่าเติมเป็นศูนย์แล้วแสดงให้ผู้ใช้เข้าใจผิด.
- Manager (`pos.cash.manage` ของคนที่ยืนยัน PIN) หรือเครื่องปิด blind เห็นยอดได้. `cash_warning` เป็น boolean จาก ERP ไม่ใช่การให้ client คำนวณยอดลิ้นชัก.

### 2. รับกะ — POST `/api/pos/shift/open`
```json
{"branch_id":1,"cashier_id":2,"opening_cash":"1950.00","opening_note":"รับเงินจริงขาด 50"}
```
- opening_cash คือยอดนับจริง. ถ้าต่างจาก carried_float แม้ 0.01 ต้องมี opening_note ที่ไม่ใช่ whitespace มิฉะนั้น 422.
- client ส่ง carried_float/opening_variance มาไม่มีผล. response `shift` มี carried_float, opening_variance, opening_note และนโยบายเครื่อง.
- เครื่องที่ยังมีกะเปิดของคนอื่นตอบ 422; เปิดซ้ำกะตนที่ยังเปิดคืนกะเดิม.

### 3. นับและตรวจยอด — POST `/api/pos/shift/close`
```json
{"shift_id":123,"counted_cash":"15432.75","float_kept":"2000.00","deposit_reference":"BAG-001","preview":true}
```
- counted_cash ต้องมี, 0 ขึ้นไป, ทศนิยม 0–2 ตำแหน่ง; ปฏิเสธเศษสตางค์แทนการปัด input โดยเงียบ.
- float_kept optional; ค่าเริ่ม min(counted_cash, default_float); ถ้ามีต้อง 0 ≤ float_kept ≤ counted_cash. เกินยอดนับตอบ 422.
- deposit_reference optional string ไม่เกิน 80 ตัวอักษร; closing_note optional ไม่เกิน 500.
- response `preview:true`, `low_float:<boolean>` และ `shift` มี cash_sales/transfer_sales/card_sales/cheque_sales, expected_cash, counted_cash, cash_difference, float_kept, deposit_amount, deposit_reference ที่ ERP คำนวณ.
- สูตร expected = opening_cash + cash_sales(net of cash refunds) + cash_in − cash_drops − cash_payouts; difference=counted−expected; deposit=counted−float_kept.
- preview ไม่ persist จำนวนเงิน/ปิดกะ/ลงสมุดเงินสด. Python ต้องซ่อน expected ก่อนรับยอดนับจริง และเรียก preview หลังนับเท่านั้น. ยอดนับ/เงินเก็บ/เลขซองเปลี่ยนให้ทิ้ง preview เก่าและขอใหม่.

### 4. ยืนยันปิดกะ — POST endpoint เดิม
ส่งข้อมูลนับ/float/เลขซองเดิมโดย omit `preview` หรือ `preview:false`. ERP คำนวณใหม่ภายใน transaction; อย่าส่ง expected/deposit จาก client เป็นแหล่งความจริง. response `success:true`, `shift.status:"closed"`, `report_url`; shift มีข้อมูลครบพิมพ์ Z และ `z_report_url`.
- ปิดแล้วเรียกซ้ำตอบ 422 และไม่ลงบัญชีซ้ำ. ถ้าขาด response ให้ตรวจสถานะก่อนส่งงานต่อ ห้ามสร้างกะทดแทนโดยเดายอด.
- หลังปิดเก็บ `float_kept` เป็น carry ของกะถัดไปของเครื่องนี้. ยอดนับน้อยกว่า default เตือนผู้ใช้และ deposit=0 เมื่อเก็บทั้งหมด.
- ปิดจากต่างเครื่อง/ต่างคน/ต่างสาขาตอบ 403.

### 5. Z print และ backward compatibility
- Z payload เพิ่ม `carried_float`, `opening_variance`, `opening_note`, `float_kept`, `deposit_amount`, `deposit_reference`, `void_count`, `return_count`, `discount_total` นอกเหนือจากยอดเดิม.
- พิมพ์สองใบชัดเจนและเซ็นผู้ส่ง/ผู้รับ (หัวหน้า); ข้อมูลกะเก่าที่ field เป็น null ให้แสดงว่าไม่มีข้อมูล อย่าเดายอดเป็น float ใหม่.
- ถ้า API รุ่นเก่าไม่มี `default_float`/`carried_float` อย่าเรียก preview เพราะรุ่นเก่าจะละเลย preview และปิดกะจริง. ให้ fallback flow เดิมชัดเจน.

## ทดสอบไปแล้วแค่ไหน
- `php -d memory_limit=2G vendor/bin/phpunit`: 762 tests, 760 passed, 2 skipped, 6 incomplete, 6,275 assertions; no failures/errors.
- New float suite: 11 tests / 75 assertions, including real HTTP device authentication, permission checks, decimal cents, preview without persistence, cross-terminal isolation, rollback and PostgreSQL DDL compilation.
- Real checkout integration closes two shifts and verifies cashbook sales are posted once; `uat:reconcile` passes.
- `git diff --check` passes.
- Mutation checks: เปลี่ยน deposit เป็น 0 / ยกเลิก blind filtering / ยกเลิก required opening reason ทีละจุด → เทสต์แดงทั้งสาม (exit 1) แล้วคืนโค้ดครบ.
- `vue-tsc --noEmit` ผ่าน; `vitest run` เริ่มไม่ได้เพราะ Rollup native library ต่าง Team ID กับ Node ของ Codex. ไม่รัน `vite build` ตามข้อกำหนด.
- ตรวจ PostgreSQL DDL ผ่าน grammar แบบ pretend โดยบังคับ connection callback ให้ throw ถ้ามีการต่อฐานจริง. ไม่มี PostgreSQL server ในเครื่อง จึงยังไม่ได้ execute migration บน PostgreSQL จริง.
- ไม่ได้ภาพหน้าจอ Vue หรือทดสอบเครื่องพิมพ์ Windows จริง; ต้องตรวจ print preview 2 ใบและ UI บนเครื่องทดสอบก่อนใช้งาน.

## Deploy / งานถัดไป
- **ไม่ deploy, ไม่ release, ไม่แตะ production**, ไม่รัน migration บนฐานข้อมูลถาวร. ทุก database test ใช้ SQLite in-memory.
- ต้องเปิด workspace ที่เขียน Git metadata ของ worktree นี้ได้ จากนั้น pull/reconcile main โดยรักษา branch เดิมและ working changes, commit เป็นขั้น แล้วทดสอบ/push `claude/shift-float`. อย่า stage node_modules, .claude, .codex หรือ credentials.
- แนะนำแยก commit: (1) schema/models + ERP controls/accounting/tests; (2) Vue UI/API/types + Z/Admin views/routes; (3) handoff/memory. ทุกขั้นใช้ชื่อไฟล์ชัดเจน ไม่ `git add .`.
- Python ใช้สเปกด้านบนทำใน branch อื่นตามโจทย์. ยังไม่ควรเปิดใช้ blind API กับ Python รุ่นเดิมที่สมมติว่า expected_cash มีทุกครั้ง โดยไม่ปรับ client ก่อน.

---

# Handoff — 2026-11-02 (แก้สีหน้า Executive Dashboard)

## ทำอะไรไป
- แก้หน้า `/executive` ที่จางเพราะอ้าง CSS variable `--erp-info` ซึ่งไม่มีการประกาศ
- เปลี่ยนการ์ด KPI, เส้นกราฟ, จุดกราฟ, แถบยอดขาย และข้อความเน้น ไปใช้สีหลักของธีมที่มีอยู่จริง

## ทดสอบไปแล้วแค่ไหน
- `php artisan view:cache` ผ่าน
- Executive, layout และ POS install tests: 21 tests / 100 assertions ผ่าน
- `git diff --check` ผ่าน

# Handoff — 2026-11-03 (ย่อคอลัมน์รายงานสินค้าคงเหลือ)

## ทำอะไรไป
- ปรับรายงานสินค้าคงเหลือให้แสดงเฉพาะ รหัส, ชื่อ, จำนวน
- ใช้ชุดคอลัมน์เดียวกันกับหน้าจอ, พิมพ์, CSV และ XLSX
- คงข้อมูลสาขาไว้ที่หัวเอกสาร ไม่แสดงซ้ำในแต่ละแถว

## ทดสอบ
- `php artisan test --filter='StockBalanceReportTest|ReportSmokeTest' --no-coverage`: 10 tests ผ่าน, 1 skipped
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

# Handoff — 2026-11-03 (แสดงหน่วยใหญ่และหน่วยย่อยในจำนวนคงเหลือ)

## ทำอะไรไป
- คงรายงานไว้ 3 คอลัมน์: รหัส, ชื่อ, จำนวน
- แปลงจำนวนหน่วยฐานเป็นรูปแบบหน่วยใหญ่และหน่วยย่อย เช่น `2 ลัง 3 ชิ้น`
- ใช้ตัวคูณหน่วยใหญ่ที่มากที่สุดของสินค้า โดยไม่แก้ยอดสต็อกจริง

## ทดสอบ
- `php artisan test --filter='StockBalanceReportTest|ReportSmokeTest' --no-coverage`: 10 tests ผ่าน, 1 skipped
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

## งานถัดไป
- Deploy production และตรวจหน้า Executive หลัง cache clear

# Handoff — 2026-11-03 (มาตรฐานพิมพ์เอกสารและหน่วยคงเหลือ)

## ทำอะไรไป
- ปรับธีมพิมพ์ร่วมของเอกสาร A4 ให้ตารางไม่ถูก `overflow` ตัดหลังหน้าแรก, หัวตารางซ้ำทุกหน้า และแถว/ลายเซ็นไม่แตกกลางหน้า
- เอาความสูงหน้ากระดาษที่บังคับไว้และมุมตกแต่งออกเฉพาะตอนพิมพ์ เพื่อไม่สร้างหน้าว่างและไม่กินพื้นที่หัวเอกสาร
- ไม่ประกาศ `@page` ในธีมร่วม จึงคง A5 ใบส่งของและกระดาษความร้อน 80mm ของ Z Report ตามแม่แบบของแต่ละเอกสาร
- ย้ายการแสดงยอดสต๊อกเป็น `StockQuantityFormatter` กลาง: รายงานสินค้าคงเหลือและสต๊อกต่ำ/ติดลบแสดง `หน่วยหลัก + หน่วยย่อย` จาก pack ใหญ่ที่สุด เช่น `2 ลัง 3 ชิ้น`

## ทดสอบ
- `php artisan view:cache` ผ่าน
- `php artisan test --filter='QuotationConversionTest|BookingDeliveryAndCashTransferTest|SalesDocumentEndToEndTest|PrintablePageSizeTest|StockBalanceReportTest' --no-coverage`: 40 tests / 303 assertions ผ่าน
- `git diff --check` ผ่าน

## งานถัดไป
- ยังไม่ได้ deploy; ต้องเปิด Chrome print preview เอกสารหลายหน้าอย่างน้อยใบเสนอราคา, ใบจอง/ขาย, ใบส่งของ A5 และรายงานสต๊อก ก่อนสั่งพิมพ์จริง
- ระบบหลักเป็น Laravel multi-page; Vue ใช้เฉพาะ POS/launcher จึงไม่สามารถปิดวงกลมของ Chrome ได้ ต้อง profile response/query และค่อยวาง navigation layer แบบ Turbo/Inertia หากต้องการเปลี่ยนประสบการณ์ทั้งระบบ

# Handoff — 2026-11-02 (ใช้โลโก้ MPM และชื่อระบบ JET ERP)

## ทำอะไรไป
- ให้โลโก้มุมซ้ายกลับมาใช้โลโก้บริษัท MPM จากการตั้งค่าปัจจุบัน
- แสดงชื่อระบบ `JET ERP` แยกจากชื่อบริษัทบน navigation และแผงเมนู
- บังคับฟอนต์ของปุ่มและช่องกรอก รวมถึงหัวข้อ ให้สืบทอดฟอนต์กลางของระบบเพื่อให้ทุกหน้าสมดุล

## ทดสอบไปแล้วแค่ไหน
- ตรวจ Blade cache และทดสอบ layout ที่เกี่ยวข้องหลังแก้ไข

## งานถัดไป
- Deploy เมื่อเจ้าของสั่ง และตรวจหน้าองค์กร/แดชบอร์ดทั้ง classic กับ Odoo

# Handoff — 2026-11-02 (แยกโลโก้ระบบ JET ERP จากโลโก้บริษัท)

## ทำอะไรไป
- ปรับ layout ให้เมนูระบบใช้ตรา `logo-jet-erp-mark.svg` ที่พอดีกับพื้นที่ แทนโลโก้บริษัทที่อัปโหลด
- แสดงชื่อระบบ `JET ERP` บนแถบระบบและข้างโลโก้เมนูย่อย
- คง `$companyLogo` และชื่อบริษัทไว้สำหรับส่วนเอกสาร/การตั้งค่าที่เกี่ยวข้อง ไม่เปลี่ยนข้อมูลโลโก้บริษัท

## ทดสอบไปแล้วแค่ไหน
- `git diff --check` ผ่าน
- ยังไม่ได้รัน full test suite; เป็นการเปลี่ยน Blade/CSS เฉพาะ layout

## งานถัดไป
- ตรวจหน้า dashboard ทั้ง layout แบบ classic และ Odoo หลัง deploy/cache clear

# Handoff — 2026-11-01 (ลบเล่มใบจอง TMP ที่ว่างและเตรียม deploy)

## Commit
- `cd2f8f8` — `Remove empty legacy booking books`

## ทำอะไรไป
- ลบเล่มใบจอง legacy `BOOKING-TMP-*` เฉพาะรายการที่ไม่มีเอกสารผูกอยู่; รายการที่มีประวัติจะคงไว้แต่ปิดใช้งาน
- เพิ่มเมนูตรง `นโยบายขายติดลบ` ในหมวดตั้งค่าระบบ; ยังคุมการแก้ไขเฉพาะบทบาท `IT_MGR`
- ปิดการแก้ไขตัวเลือกสาขาสำหรับผู้ใช้ที่ไม่มีสิทธิ์ IT และขยายโลโก้บน rail ให้แสดงผลอ่านง่ายขึ้น

## ทดสอบไปแล้วแค่ไหน
- `php -d memory_limit=1G vendor/bin/phpunit --filter='NegativeStockPolicy|DocumentBook'`: 10 tests / 48 assertions ผ่าน
- `php -d memory_limit=1G vendor/bin/phpunit`: 698 tests, 697 ผ่าน, 1 skipped, 6 incomplete, 5,903 assertions
- `git diff --check` และ PHP syntax check ผ่าน

## ความเสี่ยง/งานถัดไป
- Deploy Production สำเร็จผ่าน GitHub Actions run `41315819875`; tests, build, upload และ deploy script ผ่าน
- migration ลบเฉพาะเล่ม `BOOKING-TMP-*` ที่ไม่มีเอกสารผูก และปิดใช้งานตัวที่มีประวัติ ไม่ลบเอกสารย้อนหลัง
- ตรวจหน้า `/document-books`, `/settings/stock-policies`, dashboard และใบพิมพ์หลัง deploy

# Handoff — 2026-11-01 (เปิดใช้แบรนด์ Meaw Foods)

## Commit
- `09e7bfb` — `Activate Meaw Foods branding`

## ทำอะไรไป
- เปิดใช้ชื่อแบรนด์ `เหมียวฟู๊ด / Meaw Foods` และโลโก้ที่ติดตั้งไว้ ผ่าน migration แบบ key-value โดยไม่ลบหรือแก้ธุรกรรมเดิม
- ปรับ login, ERP header/sidebar, favicon และจุดแสดงเอกสารให้ใช้โลโก้/ชื่อแบรนด์ปัจจุบันแทนค่าที่ hardcode
- คงโครงสร้าง single-brand เดิมไว้ตามคำสั่ง เพื่อขยาย multi-brand ภายหลัง

## ทดสอบไปแล้วแค่ไหน
- `php -d memory_limit=1G vendor/bin/phpunit --filter='SystemSetting|ReceiptTemplate|MemberPortal|PrintablePageSize'`: 9 tests / 34 assertions ผ่าน
- `php -d memory_limit=1G vendor/bin/phpunit`: 698 tests, 697 ผ่าน, 1 skipped, 6 incomplete, 5,903 assertions
- `git diff --check` และ PHP syntax check ผ่าน

## ความเสี่ยง/งานถัดไป
- Deploy Production สำเร็จผ่าน GitHub Actions run `41312221640`; เทสต์, frontend build, upload และ deploy script ผ่าน
- migration จะเปลี่ยนเฉพาะค่า branding และไม่แตะ tax/address/ยอดขาย
- ควรตรวจหน้า login, sidebar, ใบส่งของ และ POS receipt บน browser หลัง cache หมดอายุ

# Handoff — 2026-10-31 (แสดงบาร์โค้ดและค้นหาสินค้าอัตโนมัติ)

## Commit
- `a58769d` — `Show product barcodes and auto-search catalog`

## ทำอะไรไป
- ตารางสินค้าแสดงบาร์โค้ดทุกชุดของสินค้า; บาร์โค้ดที่ปิดใช้งานแสดงสีจางและขีดฆ่า โดยไม่มีการแก้รหัสหรือบาร์โค้ดในข้อมูล
- ค้นหาได้จาก SKU, ชื่อไทย, ชื่ออังกฤษ และบาร์โค้ด; ค้นหาอัตโนมัติหลังหยุดพิมพ์ 0.5 วินาที และยังกด Enter/ปุ่มค้นหาได้
- โหลดบาร์โค้ดของสินค้าในหน้าเดียวกันแบบ eager load เพื่อไม่ยิง query แยกต่อแถว

## ทดสอบไปแล้วแค่ไหน
- `php -d memory_limit=1G vendor/bin/phpunit --filter ProductCatalogFilterTest`: 3 tests / 34 assertions ผ่าน
- `php -d memory_limit=1G vendor/bin/phpunit`: 683 tests (682 ผ่าน, 1 skipped), 5,771 assertions; incomplete 6
- `vendor/bin/pint --test app/Http/Controllers/ProductController.php tests/Feature/ProductCatalogFilterTest.php` และ `git diff --check` ผ่าน
- `php artisan erp:health` ในเครื่อง dev: ฐานข้อมูล, ขาย-GL, ตรวจนับ, storage และ queue ผ่าน; migration ค้าง 25 รายการและไม่พบไฟล์ backup ใน local environment

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้ deploy; ไม่มี migration หรือการแก้ข้อมูล production ในงานนี้
- ส่งขึ้น `main` แล้ว; deploy เมื่อเจ้าของสั่งตาม `docs/OPERATIONS.md` จากนั้นตรวจค้นหา SKU/ชื่อ/บาร์โค้ดและการแสดงบาร์โค้ดบนหน้า production

# Handoff — 2026-10-31 (เขียนทุนซื้อล่าสุดกลับ ERP และตรวจส่วนลด POS)

## Commit
- Deploy production จาก `58069af` ผ่าน GitHub Actions run `#109` (`41187776749`)
- งานนี้แก้ handoff เท่านั้น ไม่มีการแก้ source code

## ทำอะไรไป
- เขียน `last_purchase_cost` และ `last_purchase_cost_at` จากคิว BPlus ให้ ERP 1,380 SKU ใน transaction เดียว
- ข้าม SKU `208010`: ERP มีต้นทุนลงวันที่ 29 ต.ค. ใหม่กว่า BPlus วันที่ 28 ต.ค.; เทียบหน่วยครบ 1,381 SKU รวมรูปแบบ `กิโลกรัม*1` ที่เท่ากับหน่วยฐานคูณ 1
- ตรวจหลังเขียนครบ 1,380 แถว; `average_cost`, ราคาขาย, รหัสสินค้า, บาร์โค้ด, สต๊อก, บิลขายและบัญชีไม่ถูกแก้
- เก็บค่าก่อนเขียนเพื่อ rollback ไว้ที่ `outputs/01a17cae-92e2-7d10-8969-5e71afd637de/erp-latest-cost-writeback-before-20261031.csv`; ไฟล์มีข้อมูลต้นทุนและไม่ได้ commit
- ตรวจบิล POS วันที่ 31 ต.ค. แบบอ่านอย่างเดียว: 16 บิล มี 5 บิลระบุส่วนลดรวม 165 บาท แต่ยอดสุทธิ/ใบขาย/รับเงินจริงเท่ากับยอดก่อนลด บิลเหล่านี้เกิดก่อนโค้ดแก้สรุปส่วนลดถูก deploy; ไม่แก้ประวัติการขายเพื่อไม่ให้ยอดรับเงินจริงและ GL คลาดเคลื่อน
- ตรวจ source ที่ production ใช้อยู่ พบการส่งสรุปยอดสุทธิจาก `PosPricingGuard`; ยังไม่มีบิลส่วนลดหลังแก้ไขให้ยืนยันใน live โดยไม่สร้างยอดทดสอบจริง

## ทดสอบ
- `PosWebCheckoutRealTest` และ `PosWorkbenchTest`: 9 tests / 61 assertions ผ่าน
- `apps/pos-python/tests/test_sync_service.py`: 12 tests ผ่าน
- GitHub Actions: `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 682 tests (681 passed, 1 skipped, 6 incomplete); pnpm install/build ผ่าน
- Production `php artisan erp:health` ก่อนและหลัง deploy ผ่าน: DB, migrations, backup, ขาย-GL, ตรวจนับ, storage และ queue
- `php artisan test` บนเครื่อง dev ใช้หน่วยความจำ subprocess 128MB จนล้มใน XLSX export; คำสั่งเดียวกับ workflow ที่กำหนด 1GB ผ่านครบ
- Writeback เป็น transaction และตรวจยืนยันทุกค่า; ไม่มี SKU/บาร์โค้ด/ราคา/ทุนเฉลี่ยเปลี่ยน

## ความเสี่ยง/งานถัดไป
- ให้บัญชี/เจ้าของตรวจหลักฐานของ 5 บิลเก่าก่อนตัดสินใจแก้เอกสารหรือคืนเงิน; ห้ามปรับยอดย้อนหลังจากค่า discount อย่างเดียว เพราะยอดรับเงินจริงยังเต็มราคา
- ยังต้องยืนยันส่วนลดด้วยบิลขายหลังแก้ไข; รอบนี้ไม่สร้างบิลทดสอบ Production
- deploy production สำเร็จ; run `41187776749` จบ `success`

---

# Handoff — 2026-10-31 (ต้นทุนซื้อล่าสุด BPlus พร้อมรหัสสินค้าและบาร์โค้ดเดิม)

## Commit
`9e3dfe6` — ฐานโค้ดล่าสุด; งานนี้ไม่มีการแก้ source code, SKU, barcode, ราคาขาย หรือฐานข้อมูล ERP

## ทำอะไรไป
- สร้างรายงานในเครื่อง `outputs/01a17cae-92e2-7d10-8969-5e71afd637de/bplus-latest-purchase-costs-sku-barcodes.xlsx`; ไม่ commit ไฟล์เพราะมีข้อมูลต้นทุน
- รวม BPlus 4,201 SKU และบาร์โค้ด 10,685 แถว พร้อมเทียบ ERP; ยืนยันค่ารหัสสินค้า, บาร์โค้ด และราคาขายตรงกับ snapshot เดิมทุกแถว
- เลือกใบซื้อไม่ถูกลบ/ยกเลิก (IB, IB-N, CB) ล่าสุดตามวันที่/DI_KEY; ใช้ `TRD_B_UPRC` เทียบ `SKU_LAST_UCCOST` และจับคู่หน่วยสต๊อก `SKU_K` กับหน่วยฐาน ERP
- ผ่านเกณฑ์ 1,440 SKU: 1,381 แถวเป็นคิวปรับเฉพาะ `last_purchase_cost`; 59 แถวต้นทุน ERP ตรงอยู่แล้ว; 77 แถวต้องตรวจ; 47 SKU ที่มีใบซื้อยังไม่มีใน ERP; 2,637 SKU ไม่มีใบซื้อที่เข้าเงื่อนไข
- สรุป barcode: 8,998 exact matches, 1,687 ไม่พบ exact match, ราคาขายต่าง 7 คู่; ใช้ตรวจสอบเท่านั้น ไม่มีการแก้ราคา

## ทดสอบไปแล้วแค่ไหน
- BPlus ใช้ SELECT อย่างเดียว; ไม่มีการเขียนฐานข้อมูลต้นทาง
- สร้าง/เปิดไฟล์ XLSX กลับและ render ตรวจครบ 5 แผ่น; ตรวจจำนวนแถวและยืนยันว่า SKU, บาร์โค้ด และราคาขายทุกแถวตรงกับข้อมูลอ้างอิงเดิม
- ไม่มีการรันชุดทดสอบโค้ด เพราะไม่มีการเปลี่ยน source code

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้เขียนต้นทุนกลับ ERP; ไม่แตะ `average_cost`, SKU, barcode หรือราคาขาย
- ก่อนนำเข้า ให้ทบทวน 77 รายการที่ต้นทุน/หน่วย/หลายบรรทัดไม่ผ่าน และ 47 SKU ที่ยังไม่มีสินค้าใน ERP; ใช้แผ่น “คิวอัปเดตต้นทุน” สำหรับ 1,381 ค่าเฉพาะ `last_purchase_cost` ที่ผ่านเกณฑ์
- ยังไม่ deploy

---

# Handoff — 2026-10-31 (ค้นหาสินค้าด้วยบาร์โค้ดและเทียบทะเบียน BPlus)

## Commit
- `a110746` — `Search products by barcode without auto-refresh`

## ทำอะไรไป
- หน้า `/products` ค้นหาได้ด้วย SKU, ชื่อ และบาร์โค้ด; กด Enter หรือปุ่มค้นหาเพื่อส่งคำค้น ไม่มี full-page refresh อัตโนมัติระหว่างพิมพ์
- เพิ่ม regression test สำหรับค้นหาด้วยบาร์โค้ด
- เทียบแค็ตตาล็อก BPlus กับ ERP แบบอ่านอย่างเดียวและทำรายงาน `outputs/01a17cae-92e2-7d10-8969-5e71afd637de/product-reconciliation.xlsx` ในเครื่อง รายงานไม่ได้ commit เพราะมีข้อมูลต้นทุน
- พบ SKU BPlus 4,201 รายการ, ERP 4,057, ขาดใน ERP 144 (ในนั้น BPlus เปิดใช้ 91); บาร์โค้ดเดิม 10,685, จับคู่ SKU+barcode ได้ 8,998, ไม่พบ exact match 1,687 (103 รายการเป็นบาร์โค้ดและ SKU ที่เปิดใช้ทั้งคู่)
- ราคาขายที่เทียบได้ 7,656 คู่ ต่าง 7 คู่; ไม่มีการแก้ SKU, barcode หรือราคาขาย
- ต้นทุน BPlus (`SKU_STD_COST`, `SKU_LAST_UCCOST`) และ ERP (`average_cost`, `last_purchase_cost`) แสดงในรายงานพร้อมหน่วยและตัวคูณ: เทียบฐานหน่วยตรง 1,605 SKU; standard-vs-average มีค่าทั้งคู่และหน่วยตรง 1,317 คู่ โดยต่างเกิน 0.01 จำนวน 27 คู่; last-cost เทียบตรงได้ 8 คู่และต่างเกิน 0.01 จำนวน 1 คู่ จึงยังไม่เขียน/นำเข้าต้นทุนอัตโนมัติ
- อ่าน BPlus ด้วย SELECT เท่านั้น; อ่าน ERP ใน read-only transaction แล้ว rollback; ไม่มีการเขียนข้อมูล production และไม่ได้ deploy

## ทดสอบ
- `ProductCatalogFilterTest`: 2 tests / 16 assertions ผ่าน
- PHP suite after rebase on latest `origin/main`: 680 tests, 679 passed, 1 skipped, 6 incomplete, 5,739 assertions
- Pint และ `git diff --check` ผ่าน

## งานถัดไป
- หากจะนำต้นทุนเข้า ERP ให้กำหนดนโยบายว่าจะใช้ standard cost หรือ last cost และตรวจการแปลงหน่วย/ต้นทุน 28 รายการต่างเกิน 0.01 ก่อน; ห้ามเปลี่ยนบาร์โค้ดหรือราคาขายตามขอบเขตรอบนี้

# Handoff — 2026-10-31 (แก้สิทธิ์เครื่อง POS และยอดส่วนลด ERP)

## Commit
`9a2f8a9c677577731a1a41f44f9f62c1d3a99ea0` — `Correct POS device access and discount reporting`

## ทำอะไรไป
- `/api/pos/ping` ใช้สาขาจากเครื่องก่อน และ fallback ไปสาขาบัญชีเมื่อ token ยังไม่ได้ผูกสาขา ให้ตรงกับข้อมูลที่ ping ส่งคืน
- ยืนยันขอบเขตสิทธิ์เดิม: `pos.use` เปิดดู POS, `pos.sell` เปิดกะ/ขาย; `IT_MGR` ใช้เครื่องข้ามสาขาได้โดยไม่ต้องเพิ่มบทบาท GM ส่วนผู้จัดการสาขาที่มีเพียงสิทธิ์ดูยังขายไม่ได้ ต้องใช้บัญชีผู้ขายที่มี `pos.sell`
- ให้ `PosPricingGuard` ส่งสรุปยอดที่คำนวณจากราคาฝั่ง ERP และส่วนลดที่ตรวจสอบแล้ว; ใบรับ POS เก็บยอดก่อนลด/ส่วนลด/สุทธิ และหน้าเครื่องมือ POS แสดงทั้งสามยอด
- ข้อความแจ้งสิทธิ์บนหน้า POS ระบุ `CASHIER` หรือ `IT_MGR` ตามหน้าที่ แทนการแนะนำให้เพิ่มผู้จัดการทั่วไป

## ทดสอบไปแล้วแค่ไหน
- `php -d memory_limit=1G vendor/bin/phpunit`: 670 tests, 669 passed, 1 skipped, 6 incomplete, 5,700 assertions
- ชุดเฉพาะสิทธิ์/checkout/report: 40 tests, 1,197 assertions ผ่าน
- Pint และ `git diff --check` ผ่าน
- `php artisan test` ใช้ memory limit เริ่มต้น 128MB แล้วล้มที่ `ReportExportTest` ขณะตรวจ MIME ของไฟล์ XLSX; รัน PHPUnit โดยตรงพร้อม 1GB แล้วผ่านครบ

## Deploy รอบนี้
- เจ้าของสั่ง `deploy`; ก่อน deploy รัน Production check #9 บน commit `d7ec7bf` ผ่าน: backup `erp-db-20261031-102916.sql.gz` (804 KB), restore drill ผ่านและลบทิ้ง, health `ok`, migrations pending `0`
- Snapshot อ่านอย่างเดียว: POS วันนี้ 6 บิล, offline needs review `0`, desktop rejects วันนี้ `0`; ไม่มีการสร้างหรือแก้บิลจาก check
- ปรับ `.github/workflows/deploy.yml` ให้รัน `php -d memory_limit=1G vendor/bin/phpunit` โดยตรง เพราะ `artisan test` spawn PHPUnit ใหม่และชน memory limit 128MB แม้ parent process ใช้ 1GB; คำสั่งตรงรันครบ 670 tests ผ่าน
- Deploy ERP [run #101](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41164725214) บน commit `f760f989a27d7f81cd003c5d14ecfc24a62dea5b` สำเร็จ: เทสต์ 670 รายการ (669 ผ่าน, 1 skipped, 6 incomplete; 5,700 assertions), build frontend และ deploy script ผ่าน
- Production check หลัง deploy [run #10](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41164972015) ผ่าน: backup `erp-db-20261031-103452.sql.gz` (804 KB), restore drill PostgreSQL ผ่านและลบฐานทดสอบแล้ว, counts ตรงกัน, `health=ok`, migrations pending `0`, failed queue `0`
- Snapshot หลัง deploy แบบอ่านอย่างเดียว: POS วันนี้ 6 บิล, offline needs review `0`, desktop rejects วันนี้ `0`; ไม่มีการสร้างหรือแก้บิลจาก check

## ความเสี่ยง/งานถัดไป
- เครื่อง POS ใช้งานได้ตามรายงานของทีม; ยังต้องทดสอบบัญชีจริงตามบทบาท โดย `IT_MGR` เข้าเครื่องข้ามสาขาได้ ส่วนการเปิดกะ/ขายต้องใช้ผู้ขายที่มี `pos.sell` (ไม่จำเป็นต้องเพิ่ม GM ให้ IT)
- GitHub แจ้งเตือนว่า actions/checkout@v4 และ webfactory/ssh-agent@v0.9.0 จะถูกบังคับใช้ Node.js 24 แทน Node.js 20; ไม่กระทบผล deploy รอบนี้ แต่ควรอัปเดต actions ก่อนการเปลี่ยน runtime รอบหน้า
- `docs/servers.md` เป็นไฟล์ untracked เดิมและไม่ได้แก้หรือรวมใน commit

# Handoff — 2026-10-30 (Codex: ตรวจ matrix สิทธิ์ทุก role และ route)

## Commit
- `dd8fce3` — `Audit role permissions and branch scopes`

## ทำอะไรและผลตรวจ
- เพิ่มชุดทดสอบเทียบ permission grants ของทั้ง 13 role กับสิทธิ์ทั้ง 35 รายการ รวมสิทธิ์ system.admin และตรวจ route เว็บที่ตั้งชื่อ 431 เส้นว่า map permission หรือเป็น public exception ที่ระบุชัด
- ตรวจ middleware allow/deny สำหรับ permission ที่ map อยู่, route อนุมัติสำคัญ และ API POS 24 เส้น, member 6 เส้น, OCR 9 เส้น; OCR API บังคับ `purchasing.manage` ที่ controller อยู่แล้วและมี regression test ครบทุก endpoint
- ปิดช่องอ่านยอดสต็อก/lot ข้ามสาขาจาก search endpoint, ไม่ส่ง `average_cost` ผ่าน product picker และแก้กรณี assignment สาขาที่ inactive/future/expired แล้วสิทธิ์ global เปิดทางกลับมาทุกสาขา
- `PermissionMatrixTest`: 9 tests / 1,091 assertions ผ่าน
- PHP suite ทั้งชุด: 665 tests, 664 ผ่าน, 1 skipped, 6 incomplete, 5,680 assertions
- Pint และ `git diff --check` ผ่าน

## Deploy และงานถัดไป
- `docs/servers.md` เป็นไฟล์ untracked เดิมและไม่ได้รวมใน commit; production check ใช้ฐาน restore drill แยกและลบทิ้งหลังตรวจเสร็จ
- PostgreSQL UAT [run 41076076617](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41076076617) ผ่านครบ: PHP suite, ยิงพร้อมกัน 30 process สร้างเลขเอกสาร, ขายพร้อมกัน 30 process และ reconcile stock/COGS/GL/sales_postings
- ยังไม่ได้ทดสอบอุปกรณ์หน้าร้านจริง

## Deploy production — 2026-10-30
- Production check [run 41078569501](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41078569501): backup `erp-db-20261030-221252.sql.gz` ขนาด 800 KB, restore drill ผ่านและจำนวนแถว 8 ตารางตรงกัน, ฐาน drill ถูกลบ, health ผ่าน, migrations pending 0, failed queue 0
- Deploy ERP [run 41078964196](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41078964196) บน release commit `72dc05f52cd79a60d29f26ed8f23a590b726fdbf`: test และ frontend build ผ่าน, deploy สำเร็จ, `Nothing to migrate`, `erp:health` ผ่าน และแอปกลับมา live
- ยังไม่มี `rclone` และไฟล์ offsite backup config บน production; backup ปัจจุบันเป็น local-only และควรตั้งค่า/ทดสอบ DR แยกต่างหาก

# Handoff — 2026-10-30 (Codex: regression audit ERP และ POS ทั้งระบบ)

## Commit
- `8971126` — `Use valid branch codes in PostgreSQL tests` (push แล้ว)

## ทำอะไรและผลตรวจ
- รัน ERP suite บน SQLite: 656 tests, 655 ผ่าน, 1 skipped, incomplete 6, 4,589 assertions
- `RouteIntegrityTest`: 3 tests / 928 assertions ผ่าน; ตรวจ 476 routes, GET pages, route references และ method ของฟอร์มโดยไม่ยิง mutation ไป production
- PostgreSQL UAT [run 41071605247](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41071605247): full suite ผ่าน 656 tests / 4,590 assertions (incomplete 6); migration และ workflow concurrency ผ่าน
- UAT concurrency: 30 process สร้างเลขเอกสารและ 30 process ขายจริง (รวม 150 sales documents) พบ error/deadlock/เลขซ้ำ 0; reconcile ผ่านทุกเกณฑ์ — GL ดุล, GL ต้นทุน 7,125.00 ตรงกับบรรทัดขาย, ยอดขาย 15,000.00 ตรงกับรายได้ 14,509.50 + VAT 490.50 และสต๊อกตัด 150 ตรงรายการขาย 150
- POS Python รุ่นใช้งาน [Windows UAT run 41069707946](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41069707946): 244 tests ผ่าน, Windows build, packaged smoke test และ installer verification ผ่าน; upload เป็น UAT artifact และ publish ถูกข้ามตาม `publish=false`
- POS Central candidate [Windows UAT run 41066981240](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41066981240): 52 tests, Windows build และ ZIP artifact ผ่าน
- Legacy POS desktop CI [run 41070454333](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41070454333): Vue typecheck, unit tests, web build และ Rust build ผ่าน

## สิ่งที่พบและแก้
- PostgreSQL ครั้งแรกจับ fixture ใน `BookingSalesAreaTest` และ `SalesDocumentEndToEndTest` ใช้รหัสสาขายาวเกิน schema `branches.code` ที่กำหนด 10 ตัว (SQLite ไม่บังคับความยาว); ย่อเฉพาะรหัสทดสอบแล้วรัน SQLite และ PostgreSQL suite ผ่าน

## ขอบเขตที่ยังต้องทดสอบหน้างาน
- ไม่ได้คลิกทุกปุ่มที่สร้าง/อนุมัติ/ลบข้อมูลบน production และไม่มี production data ถูกสร้างหรือแก้ไขในรอบนี้; route/form contract และ end-to-end ใช้ test DB แทน
- ยังไม่ได้ต่อเครื่องจริงเพื่อทดสอบ scanner, เครื่องชั่ง, ลิ้นชักเงิน และเครื่องพิมพ์ใบเสร็จ; ควรทำ UAT ด้วยอุปกรณ์และสินค้าเดโมก่อนเปิดขาย
- ไม่มีการ deploy ในงานนี้; production deploy workflow เป็น manual-only

# Handoff — 2026-10-30 (คำนวณยอดขาย POS Central ให้ตรง ERP)

## Commits
- `aa4686a` — `Fix POS Central transaction calculations`
- `9a1873b` — `Align POS Central regression tests with precise values`
- `ef082eb` — `Correct POS receipt test totals`

## ทำอะไรไป
- ใช้ Decimal และกติกาปัดครึ่งขึ้นแบบ ERP: จำนวน/ราคาหน่วยเก็บ 8 ตำแหน่ง, รวมบรรทัดก่อนปัดยอดบิล, ส่วนลด/เงินทอน/VAT ปัดเป็นสตางค์; กระจายเศษส่วนลดและยอดแสดงรายบรรทัดให้รวมตรงกับยอดบิล
- คำนวณโปรซื้อครบ/ชุดราคา/แถมจากแคช ERP ระหว่าง offline และส่งจำนวน/ราคาความละเอียดเต็มกลับ API; ราคาลดต้องจัดสรรได้ตรงยอดก่อนอนุญาตให้รับเงิน
- เก็บข้อมูลหน่วยบาร์โค้ด น้ำหนัก และราคาให้ครบตอนพัก/เรียกบิล; ใบเสร็จแสดงน้ำหนักที่ขายจริง; บิลยกเลิกเก็บยอดก่อนลด ส่วนลดโปร และยอดที่ต้องชำระแยกกัน
- รองรับการตรวจยอดเงินสด, QR, เงินสด+โอน, บัตรเครดิต และเช็ค รวมถึงยอดแยกแต่ละช่องทางในรายงานกะ

## ทดสอบ
- Windows UAT run [41066981240](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41066981240) ผ่านครบ: 52 pytest, PyInstaller build, ZIP package และ upload artifact
- Artifact `PopCentral-POS-Central-UAT-0.1.0-dev`, ID `12984470046`, ขนาด 285,957,118 bytes; ดาวน์โหลดจากหน้า [GitHub Actions run](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41066981240)
- AST parse ทุกไฟล์ Python ใน `apps/pos-central` ผ่าน; สุ่มตรวจสูตรส่วนลด/ปัดยอดรายบรรทัด 10,000 กรณีผ่าน; ทดสอบ VAT และตัวอย่างโปรซื้อครบผ่าน
- `php -d memory_limit=512M artisan test --filter='PosWebCheckoutRealTest|PosPricingGuardTest'` ผ่าน 16 tests / 41 assertions; `git diff --check` ผ่าน
- รัน pytest/PySide UI tests บน Mac นี้ไม่ได้ เพราะไม่มี `pytest`, PySide6 และ SQLAlchemy; ใช้ Windows UAT runner ยืนยันชุด UI tests แทน

## Deploy production
- Deploy ERP workflow [41068609157](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41068609157) สำเร็จจาก commit `40175f6a41852701813bd1ff0613f3c80d57140f` หลัง full PHP tests และ frontend build ผ่าน
- Production deploy อัปโหลด release, รัน deployment script, migration (คง current), clear/cache routes/views และ `erp:health`; database, migrations, backup freshness, sales-to-GL, pending stock count, storage และ queue ผ่าน
- ก่อน deploy รัน Production check [41068504714](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41068504714): backup `erp-db-20261030-210355.sql.gz` ขนาด 800 KB; restore drill ผ่านและจำนวนแถว 8 ตารางตรงกัน; health ผ่าน, migrations pending 0
- Production check พบ `pos_receipts_today=22`, `offline_needs_review=0`, `desktop_rejects_logged_today=0`; deployment ไม่ได้สร้างบิลขายใหม่

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้ตรวจเครื่องชั่ง/เครื่องสแกน/เครื่องพิมพ์จริง; ทดสอบอุปกรณ์จริงและเทียบยอดก่อนใช้ demo
- `apps/pos-central` ยังเป็น candidate; installer หลักยังชี้ `apps/pos-python`; deploy รอบนี้อัปเดต ERP/API ไม่ได้เปลี่ยนช่องทาง installer POS
- ส่วนลดที่ต้องลดเฉพาะรายการชั่ง/โปรที่ลงกับฉลากชั่งยังไม่รองรับ; ระบบบล็อกกรณีที่กระจายส่วนลดให้ ERP ตรวจราคาได้ไม่ตรง ต้องทดสอบป้ายชั่งจริงร่วมกับโปรก่อนเปิดใช้กรณีนั้น
- Production inspect พบไม่มี `rclone` และ `scripts/backup/production.env`; local backup กับ restore drill ผ่าน แต่การตั้งค่า offsite backup ยังเป็นงานค้าง

# Handoff — 2026-10-30 (ปรับ UI ทุก flow ของ POS Central)

## Commit
`cb4f0a8` — `Polish POS Central screens with shared theme`

## ทำอะไรไป
- เพิ่มธีมร่วมให้ทุกหน้าต่างหลักและ dialog ของ POS Central: หน้าขาย, เข้าระบบ/ผูกเครื่อง, เปิด-ปิดกะ, สแกน/ชั่งน้ำหนัก, ส่วนลด, พักบิล, ชำระเงิน, ใบเสร็จ, ซิงก์, คู่มือ, จอแสดงลูกค้า และรายงานกะ
- ปรับโทนสีหลักให้สอดคล้องกัน เพิ่มรูปแบบช่องกรอก ตาราง ปุ่ม โฟกัส และแถบเลื่อน พร้อมคงสีเขียว/แดงสำหรับสถานะสำเร็จและข้อผิดพลาดตามความหมาย
- ไม่เปลี่ยนกติกาขาย การคำนวณ หน่วยสินค้า การตัดสต็อก การชำระ หรือการส่ง API; เพิ่มการทดสอบสัญญาธีมส่วนกลาง

## ทดสอบ
- `git diff --check` ผ่าน
- `PYTHONPYCACHEPREFIX=/private/tmp/poscentral-theme-pycache python3 -m compileall -q apps/pos-central/ui apps/pos-central/tests` ผ่าน
- ตรวจ AST ครบ 17 window/dialog constructors และยืนยันว่าเรียกธีมส่วนกลางครบ
- รัน `python3 -m pytest -q apps/pos-central/tests` ในเครื่อง dev ไม่ได้ เพราะไม่มี `pytest`/PySide6/SQLAlchemy ติดตั้ง; หลัง push, workflow `POS Central Desktop UAT for Windows` run `41058958611` ผ่านครบทั้ง tests, Windows build, ZIP และ upload artifact
- Artifact `PopCentral-POS-Central-UAT-0.1.0-dev` (SHA-256 `b79e8e17afa816176cd22b1be68201a30deb37b63569ef005667a9f18ffce1f0`), ใช้ดาวน์โหลดจาก [GitHub Actions run](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41058958611)

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้ตรวจภาพจริงบนเครื่อง Windows POS; ให้ติดตั้ง artifact UAT แล้วลองขนาดตัวอักษร/หน้าจอและอุปกรณ์สัมผัสก่อน demo
- เป็น UI ของ candidate `apps/pos-central`; POS หลัก `apps/pos-python` และ ERP Web ไม่ได้เปลี่ยน
- ไม่ deploy production และไม่สร้าง/แก้บิล production จากงาน UI รอบนี้

# Handoff — 2026-10-30 (ผ่อนเงื่อนไขตั้งรหัสผ่าน ERP)

## Commit
91f92e6 — Simplify ERP password requirements

## ทำอะไรไป
- เปลี่ยนการสร้าง/แก้ผู้ใช้และหน้าเปลี่ยนรหัสให้ใช้รหัสอย่างน้อย 8 ตัว มีตัวอักษรและตัวเลข
- เอาข้อบังคับตัวพิมพ์ใหญ่และเล็กออก; ไม่ได้บังคับอักขระพิเศษอยู่แล้ว และปรับข้อความช่วยให้ระบุชัด
- ไม่ตั้งหรือส่งรหัสผ่านให้ผู้ใช้; ไม่ deploy

## ทดสอบ
- php -d memory_limit=1G vendor/bin/phpunit ผ่าน: 655 passed, 1 skipped, 6 incomplete (656 tests)
- vendor/bin/pint --test สำหรับไฟล์ PHP ที่แก้ผ่าน
- git diff --check ผ่าน

## งานถัดไป
- deploy เมื่อเจ้าของสั่ง และแจ้งผู้ใช้ให้ตั้งรหัสใหม่ที่มีตัวอักษรกับตัวเลขอย่างน้อย 8 ตัว

# Handoff — 2026-10-30 (Codex: แก้สแกนฉลากชั่งใน POS Central)

## Commit
`9b8361cbcf5c45e0dbdefe288fbcfe817c7eb490` — `Fix scale-label scanning in POS weight dialog`

## ทำอะไรไป
- หน้าต่าง “ใส่ กก.” ใช้ `/api/pos/scan` เหมือนช่องสแกนหลัก; ฉลากเครื่องชั่งใส่น้ำหนักจาก ERP ให้อัตโนมัติและล็อกค่าตามฉลาก ส่วนบาร์โค้ด/SKU สินค้าปกติเลือกสินค้าแล้วให้กรอกน้ำหนักเอง
- เมื่อ ERP ใช้งานไม่ได้ ใช้ parser และ ScaleProfile ที่ซิงก์ไว้ในเครื่อง; เปิดหน้าต่างมาไม่เลือกสินค้าตัวแรกเองแล้ว
- เพิ่ม UI regression tests สำหรับฉลากชั่งและบาร์โค้ดสินค้าปกติ

## ทดสอบไปแล้วแค่ไหน
- `git diff --check` ผ่าน
- `ast.parse` ผ่านสำหรับ dialog, main window และ regression tests; `compileall` ผ่านเมื่อกำหนด `PYTHONPYCACHEPREFIX=/private/tmp/poscentral-pycache`
- ยังรัน pytest/PySide UI tests ในเครื่องนี้ไม่ได้ เพราะไม่มี `pytest`, `PySide6` และ SQLAlchemy ติดตั้งไว้; push แล้วให้ `POS Central Windows UAT` workflow รัน tests และ build

## ความเสี่ยง/งานถัดไป
- ต้องทดสอบฉลากจริงจากเครื่องชั่งและทดสอบสแกนผ่านอุปกรณ์ POS; ยังไม่ได้สแกน/ขายเข้าฐาน Production จากรอบนี้
- `apps/pos-python` ยังเป็นแอปหลัก; การเปลี่ยนนี้ใช้กับ candidate `apps/pos-central` เท่านั้น

## Handoff - 2026-10-30 (Codex: รีเซ็ตล็อกอิน ERP+POS และ UAT ผ่าน API)
- Commit implementation: `991a497`
- ทำอะไร: รวมปุ่มผู้ดูแลให้รีเซ็ตรหัส ERP และ PIN POS ในครั้งเดียวสำหรับผู้ขาย; รหัสใหม่ใช้ได้ทันที ไม่บังคับเปลี่ยนซ้ำ, ถอนการยืนยันคนขายเดิมจากอุปกรณ์ทุกเครื่อง, แสดงข้อมูลให้คัดลอกครั้งเดียว; ผู้ใช้ที่ไม่ขาย POS รีเซ็ตเฉพาะ ERP. การเพิ่ม/แก้รหัสผ่านโดยแอดมินก็เข้าใช้ได้ทันที. อัปเดต POS Central README ตามคำสั่งเจ้าของให้ใช้ Production ERP API ในช่วง UAT และจดเลขเอกสารเพื่อเคลียร์ผ่าน ERP ก่อนวันขาย.
- ทดสอบ: `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 652 tests (651 passed, 1 skipped, 6 incomplete; 4,567 assertions); Pint, PHP lint และ `git diff --check` ผ่าน. ทดสอบ reset ครอบคลุม ERP login, PIN POS login, ถอน verified cashier และ audit. Windows workflow run `41026951380` ผ่าน POS Central tests, PyInstaller build, ZIP packaging และ upload artifact `PopCentral-POS-Central-UAT-0.1.0-dev` (`sha256:a6e123dcee3607fa4310af36e2678a66d8ed1e89d3c07a251632fc4568bb5b83`).
- ยังไม่ทดสอบ/ความเสี่ยง: `php artisan test` ติดข้อจำกัด child process 128 MB ใน `ReportExportTest` (full PHPUnit ตรงผ่าน); ยังไม่ได้ทดลองแพ็กเกจกับเครื่อง POS/เครื่องพิมพ์/เครื่องชั่งจริง และยังไม่มีรายการทดสอบส่งเข้า API production. ไม่มี migration และไม่ได้สร้าง/รีเซ็ตรหัสหรือบิล production.
- Deploy: Production preflight ผ่านแบบ read-only — health ทุกหัวข้อผ่าน, backup อายุ 4.3 ชั่วโมง, migrations current, `migrate --pretend` ไม่มีงานค้าง. ยังไม่ได้เรียก Deploy ERP production เพราะ GitHub Actions ใน Chrome ออกจากระบบและ GitHub CLI token ใช้ไม่ได้; รอให้เจ้าของลงชื่อเข้าใช้เพื่อ dispatch workflow ตาม `docs/OPERATIONS.md`.

## Handoff - 2026-10-30 (Codex: นำ POS Central มาเตรียมเป็น candidate)
- Commit: `12750a085f1ae223cf62f33fc2c66fa7e2024176`
- ทำอะไร: นำ upstream `nongpee321/posCentral` commit `000a924b` มาไว้ที่ `apps/pos-central` โดยคง `apps/pos-python` เป็นตัวหลัก; ปรับเชื่อม Laravel API ให้ไม่สร้างสินค้า/ไม่เดาสาขา แก้การยืนยัน QR/โอน การสแกนหน่วยบรรจุ และ worker ปิดสะอาด; แก้ฝั่ง ERP ให้ป้ายชั่งแบบกรัมแปลงเป็นกิโลกรัมก่อนคำนวณราคาและตรวจซ้ำก่อน checkout.
- ทดสอบ: candidate `pytest -q` ผ่าน 27 tests; `compileall` ผ่าน; POS หลักผ่าน 244 tests; `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 651 tests (650 passed, 1 skipped, 6 incomplete; 4,543 assertions); Pint และ `git diff --check` ผ่าน.
- ข้อจำกัดการตรวจ: `php -d memory_limit=1G artisan test` ยังล้มใน child process ที่จำกัด memory 128 MB ระหว่าง `ReportExportTest`; รัน PHPUnit ตรงด้วย memory 1 GB ผ่าน. `php artisan erp:health` รายงานฐานข้อมูล local มี migration ค้าง 25 รายการและยังไม่พบ backup; ไม่ได้รัน migration หรือเปลี่ยนข้อมูล.
- ความเสี่ยง/งานถัดไป: ยังไม่ใช่ตัวแทนพร้อมตัดสลับ — POS หลักมีคิว shift open, sale void, cash movement, shift close และ auth events ซึ่ง candidate ยังไม่ซิงก์ครบ; SQLite path/schema ต่างกันและยังไม่มี migration ของคิว/ตัวตนออฟไลน์; candidate ยังใช้ Float. ต้องทำ parity + migration และทดสอบ installer/เครื่อง Windows/เครื่องชั่งจริงก่อนเปลี่ยน release path.
- Deploy: ยังไม่ deploy.

# Handoff - 2026-10-28 (Codex: เจ้าของให้สคริปต์อ่าน Token เดิมเอง)
- Commit implementation: `ccb9873`; ต่อจาก smoke guards `0fff401`
- คำสั่งล่าสุดของเจ้าของเปลี่ยนเฉพาะขั้น Token: อนุญาตให้อ่าน Token ที่มีอยู่แล้วมาใช้แทนการให้เจ้าของกรอก; PIN ยังให้เจ้าของกรอกเองแบบซ่อนตัวอักษร ห้ามตั้ง/เดา PIN หรือออก/หมุน Token ใหม่
- เพิ่ม `--token-from-ssh` ใน `apps/pos-python/e2e/pos_smoke_production.py`: อ่าน Token เดิมที่เข้ารหัสผ่าน SSH alias `jeterp` จากเครื่อง `POS-B001-01` ที่ยังไม่ revoked เพียงเครื่องเดียว ตรวจ hash ตรงก่อนใช้; เก็บผล subprocess เฉพาะในหน่วยความจำ ไม่พิมพ์/ใส่ command arguments/env/file/log และไม่ส่ง stdout/stderr ของ SSH ออกเมื่อ error
- Token ที่อ่านอัตโนมัติส่งได้เฉพาะ `https://erp.popstarcenter.com`; หาก POS_SMOKE_URL ชี้ที่อื่นให้หยุดก่อนอ่าน credentials; SSH ใช้ BatchMode และการตรวจ host key ตาม config เดิม ไม่เปลี่ยนสิทธิ์หรือการเชื่อมต่อ
- ทดสอบ: Python unit tests ผ่าน **230 tests**, `--help` และ `git diff --check` ผ่าน; ตรวจ production แบบอ่านอย่างเดียวพบ device ตรง 1 เครื่องและมี Token เดิมอ่านคืนได้ จากนั้นลอง helper จริงสำเร็จ พิมพ์เฉพาะผล boolean ไม่แสดง Token; ไม่ได้แก้ backend จึงใช้ผล ERP suite ที่บันทึกใน handoff ก่อนหน้า
- Production smoke: **ยังไม่รันการขาย**, เลขบิล ERP และ server shift id **ยังไม่มีจากรอบนี้**; ทุกขั้น ping/catalog/login/open/sell/sync/payout/close ยังรอการรันเต็มจาก Terminal ของเจ้าของ
- คำสั่งใหม่สำหรับเจ้าของบน Mac เครื่องนี้ (แทนคำสั่งที่ต้องกรอก Token ด้วยมือด้านล่าง):
  ```bash
  cd '/Users/jetsadapolsan/Documents/ChatGPT/ERP POPCenter/apps/pos-python'
  set -o pipefail
  python3 -u e2e/pos_smoke_production.py --token-from-ssh | tee /private/tmp/popstar-pos-smoke-20261028.log
  ```
  จะถามเฉพาะ PIN ของ B001 (เปลี่ยนคนขายด้วย POS_SMOKE_CASHIER ได้) เครื่องมือควบคุมหน้าจอยังปฏิเสธ Terminal จึงต้องให้เจ้าของรันเองและกรอก PIN; ห้ามส่ง PIN กลับแชต
- งานถัดไป: เจ้าของรันแล้วแจ้ง จากนั้นอ่านผล log เฉพาะผลขั้น/เลขบิล/เลขกะและเติมผลจริง; ไม่ deploy หรือแก้ข้อมูล production ด้วยมือ และยังไม่ล้างบิลเอง ต้องแจ้งเจ้าของจัดการก่อน 5 พ.ย. 2569

# Handoff - 2026-10-28 (Codex: เตรียม POS production smoke — รอเจ้าของกรอก credentials)
- Commit implementation: `0fff401` (ต่อจาก `acdcd93`; สคริปต์ต้นฉบับ `1d09b21`)
- ทำอะไร: อ่านสคริปต์ `apps/pos-python/e2e/pos_smoke_production.py` และ flow API; แก้ให้ยืนยันเครื่อง `POS-B001-01`, ไม่เลือกคนขายคนแรกแทนรหัสที่ระบุ, หยุดหากต้องเปลี่ยน PIN หรือมีกะเดิมเปิดอยู่ และพิมพ์ server id ทันทีที่เปิดกะสำเร็จ เพื่อไม่ให้รอบทดสอบไปขาย/ปิดกะเดิมโดยไม่ตั้งใจ
- ทดสอบ: ก่อนแก้ Python `python3 -m unittest discover -s tests` ผ่าน 215 tests; หลังเพิ่ม regression tests ผ่าน 224 tests; `git diff --check` ผ่าน
- ERP tests: `php artisan test` หยุดที่ memory_limit 128 MB ใน ReportExportTest; รัน suite เดิมด้วย `php -d memory_limit=512M vendor/bin/phpunit` สำเร็จ (runner: tests 630, passed 629, skipped 1, incomplete 6, assertions 4,371)
- สถานะ production: **ยังไม่ได้รัน** เพราะเจ้าของต้องกรอก Device Token/PIN เอง และเครื่องมือควบคุมหน้าจอปฏิเสธการเปิดแอป Terminal จึงไม่ได้พยายามเปิด Terminal ด้วยช่องทางอื่น ไม่ได้ขอหรือรับ credentials ผ่านแชต/ไฟล์/log
- เลขบิล ERP: **ยังไม่มีจากรอบนี้**
- เลขกะ server id: **ยังไม่มีจากรอบนี้**
- ขั้น production ที่ยังรอ: ping/catalog, login PIN, เปิดกะ 1,000, ขายเงินสดหลายรายการ, ขายเงินสดรายการเดียว, ขายโอน, sync 3 บิล, นำเงินออก 20, ปิดกะ, sync เงินออก/ปิดกะ — ทุกขั้นยังไม่เริ่ม ไม่ใช่ผลทดสอบผ่าน
- ให้เจ้าของรันใน Terminal บน Mac จาก checkout นี้ (กรอก Token และ PIN เฉพาะ prompt ซ่อนตัวอักษร):
  ```bash
  cd '/Users/jetsadapolsan/Documents/ChatGPT/ERP POPCenter/apps/pos-python'
  set -o pipefail
  python3 -u e2e/pos_smoke_production.py | tee /private/tmp/popstar-pos-smoke-20261028.log
  ```
  `tee` เก็บเฉพาะ stdout ผลขั้นทดสอบ; getpass อ่านจาก terminal แบบไม่ echo และไม่พิมพ์ค่าลง stdout ห้ามใส่ Token/PIN ใน command/env หรือส่งกลับแชต หากเปลี่ยนคนขายใช้ `POS_SMOKE_CASHIER` ตามคำสั่งเจ้าของ
- งานถัดไป: เมื่อเจ้าของรันแล้ว อ่านเฉพาะผลขั้นทดสอบ/เลขบิล/เลขกะจาก log ด้านบน; หากมี ✘ ตรวจสาเหตุโดยไม่สร้างบิลซ้ำหรือแก้ production ด้วยมือ แล้วเติมผลจริงใน handoff นี้
- Deploy/ข้อมูลจริง: ไม่ deploy, ไม่แก้ฐาน production ด้วยมือ, ไม่ล้างบิลทดสอบ; หลังรันจริงต้องแจ้งเจ้าของให้จัดการชุดทดสอบก่อนเปิดขาย **5 พ.ย. 2569** ตามขอบเขตที่เจ้าของอนุมัติ
- ไม่แตะ `docs/servers.md` ซึ่งเป็นไฟล์ untracked เดิม

# Handoff - 2026-10-27 (นำประวัติและรายงาน BPlus ออกจาก ERP)
- Commit: `942befc` (implementation)
- ทำอะไร: เอาส่วนเอกสารเก่า BPlus ออกจากหน้าเอกสารย้อนหลัง ปิด URL รายละเอียดเก่า และถอดเมนู/หน้า/เส้นทางรายงาน BPlus เดิม
- ทดสอบ: `php artisan test` ผ่าน 569 tests, skipped 1, incomplete 6; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ไม่ได้ลบข้อมูลในฐาน/ไฟล์ต้นฉบับ BPlus ตามนโยบาย read-only; ไม่ deploy production
- Deploy: ยังไม่ deploy
- งานถัดไป: deploy ตามคำสั่งเจ้าของหากต้องการให้เมนูและหน้า production หายไป

# Handoff — 2026-08-23 รอบที่ 4 (Claude) — **Deploy แล้ว**

## Handoff - 2026-10-03 (QR/Barcode คู่มือและตรวจระบบ)

- ทำอะไร: เพิ่มคู่มือใช้งาน/ติดตั้ง/ความปลอดภัย/UAT/แก้ปัญหาสำหรับ QR และ Barcode ครบทั้งสินค้า,
  POS, รับเข้า/นับสต็อก, กล้องมือถือ, keyboard-wedge และการพิมพ์ฉลาก A4 ที่ `docs/QR-BARCODE-POS-GUIDE.md`
- ทดสอบ: `npm run build` ผ่าน, PHP syntax ของไฟล์ที่แก้ผ่าน, `git diff --check` ผ่าน
- ทดสอบที่ยังทำไม่ได้: `php artisan test` และ migration integration เพราะ Composer download จาก Packagist/GitHub
  ใช้งานไม่ได้ในสภาพแวดล้อมนี้; Android/iPhone/กล้อง/เครื่องสแกน/เครื่องพิมพ์ต้องทำ UAT จริง
- Deploy: ยังไม่ deploy
- งานถัดไป: ติดตั้ง `vendor` บนเครื่องที่มี network หรือ production staging แล้วรัน full test, migrate แบบ backup ก่อน,
  จากนั้นทำ UAT ตามตารางในคู่มือ

## Handoff - 2026-10-03 (Production Deploy QR/Barcode)

- Commit ที่ deploy: `e535a05` (รวม `600ca96`, `e2ad911` และ lockfile dependency)
- ทำอะไร: สำรองฐานข้อมูล production, อัปโหลดโค้ดและ compiled assets โดยไม่ลบไฟล์ปลายทาง,
  รัน Composer production install, migration, Laravel cache และเปิดระบบกลับ
- ผล production: migration `2026_10_02_000001_create_product_scan_logs_table` ผ่านเป็น batch `[125]`
- Health: ฐานข้อมูล, migration, backup, ขาย-GL, storage และ queue ผ่านทั้งหมด
- Smoke test: `https://erp.popstarcenter.com/` ตอบ HTTP 200 และ `build/manifest.json` ตอบ HTTP 200
- Deploy: deploy แล้ว; ยังเหลือ UAT กล้อง Android/iPhone, เครื่องสแกนจริง และเครื่องพิมพ์ A4

## Handoff - 2026-10-03 (Post-deploy smoke check)

- ตรวจ `https://erp.popstarcenter.com/login`, `/pos` และ `/wh`: ทุก URL ตอบ HTTP 200 และ flow ที่ยังไม่ login
  กลับไปหน้าเข้าสู่ระบบตามปกติ
- ตรวจ production migration status: `product_scan_logs` เป็น `[125] Ran`
- ตรวจ asset manifest: `/build/manifest.json` ตอบ HTTP 200
- หมายเหตุ: browser automation timeout ก่อนเข้าหน้า authenticated จึงยังไม่อ้างผลกล้อง/เครื่องสแกนจริงผ่าน browser

## Handoff - 2026-10-02 (QR/Barcode Web POS)

- ทำอะไร: เพิ่มเครื่องสแกน html5-qrcode ในหน้า POS รองรับกล้อง, เปลี่ยนกล้อง, หยุด/ปิด, สแกนจากรูป,
  manual input และ keyboard-wedge จาก USB/Bluetooth พร้อม debounce 1 วินาที, สั่น/เสียงเมื่อพบสินค้า
  และปิดกล้องเมื่อออกจากหน้า; เพิ่ม `ProductScanLog` และ migration สำหรับ audit ที่ไม่ขวางการขาย
- เพิ่ม BarcodePolicy สำหรับ Code128, Code39 และ QR Code โดยคงข้อมูล barcode เดิมและ SKU เป็น fallback
- ปรับฉลาก A4 ให้สร้าง Code128/Code39/EAN-13 และ QR จาก barcode หรือ SKU ด้วย bwip-js พร้อมชื่อสินค้า,
  SKU, ราคา และข้อมูลหน่วยเดิม
- ทดสอบ: `git diff --check` ผ่าน, `npm run build` ผ่าน, PHP syntax ผ่าน; `php artisan test` ยังรันไม่ได้
  เพราะ checkout นี้ยังไม่มี `vendor/autoload.php` (ยังไม่ได้ติดตั้ง Composer dependencies)
- Deploy: ยังไม่ deploy; ต้องติดตั้ง dependency ตาม `package.json`, รัน migration และทดสอบกล้องจริงบน Android/iPhone
- งานถัดไป: UAT กล้อง/เครื่องสแกนจริง, ตรวจฉลากกับเครื่องพิมพ์ A4, และ deploy หลังเจ้าของอนุมัติ

## Handoff - 2026-09-23 (CRM Phase 0)

- ทำอะไร: ตรวจสถาปัตยกรรม CRM, Customer, Member, Point, POS และ LINE integration บน `main` และจัดทำ
  `docs/crm/EXISTING_SYSTEM_ANALYSIS.md`
- ผลวิเคราะห์: ระบบมี `customers` สำหรับลูกค้าธุรกิจ, `members` สำหรับสมาชิก POS, แต้มมี ledger เดิมแต่ยัง
  พึ่ง `members.points` และขาด idempotency; LINE ที่มีอยู่เป็น notification integration ยังไม่ใช่ customer linking
- ความเสี่ยงที่บันทึก: migration/model ของ `line_integrations` ไม่ตรงกันเรื่อง `target_id`, token ถูกจัดการผ่าน
  fillable/controller, point settlement ยังกัน replay ซ้ำไม่ได้
- ทดสอบ: `git diff --check`; ยังไม่รัน test suite เพราะรอบนี้เพิ่มเฉพาะเอกสารวิเคราะห์
- Deploy: ยังไม่ deploy และไม่มีการแก้ production
- งานถัดไป: ขอใช้ผลวิเคราะห์เป็นฐานออกแบบ Phase 1 โดยเริ่มจาก point ledger/idempotency และ reconciliation

## Handoff - 2026-09-23 (CRM Phase 1 foundation)

- ทำอะไร: เพิ่ม migration `2026_09_23_000001_harden_member_point_ledger.php` ให้ ledger มี `source`,
  `source_id`, `reversal_of_id`, index และ unique idempotency key ต่อสมาชิก/เหตุการณ์/ทิศทาง
- ปรับ `MemberPointService::settle()` ให้ replay เอกสารเดิมไม่สร้างรายการ earn/redeem ซ้ำ โดยยังใช้ row lock
- ปรับ `MemberController` ไม่รับ `points` จากฟอร์มอีกต่อไป เพื่อไม่ให้แก้ยอดแต้มข้าม ledger
- ปรับ `MemberPointTransaction` ให้รองรับข้อมูล source และ reversal
- ทดสอบ: `git diff --check`; `php artisan test --filter='Pos|Sales|Crm'` ผ่าน 152 tests / 683 assertions / incomplete 2
- Deploy: ยังไม่ deploy; migration ต้องตรวจข้อมูลซ้ำและ reconciliation บน production ก่อนรัน
- งานถัดไป: เพิ่ม reconciliation command/report, reversal service สำหรับ void/return และทดสอบ migration บน PostgreSQL

## Handoff - 2026-09-23 (CRM Phase 1 reconciliation)

- เพิ่มคำสั่ง `loyalty:reconcile-points` ตรวจ `members.points` เทียบผลรวม ledger แบบ read-only
- รองรับตรวจทั้งระบบหรือเฉพาะ `--member=<id>` และคืน exit code 1 เมื่อพบส่วนต่าง
- เพิ่ม feature tests กรณียอดตรง/ไม่ตรง โดยยืนยันว่า command ไม่แก้ข้อมูลเอง
- ทดสอบ: `php artisan test --filter='ReconcileMemberPoints|Pos|Sales|Crm'`
- Deploy: ยังไม่ deploy; ใช้คำสั่งนี้ตรวจ production หลัง backup และก่อน migration
- งานถัดไป: เพิ่ม reversal service ให้ void/return สร้าง ledger กลับรายการอย่าง idempotent

## Handoff - 2026-09-23 (CRM Phase 1 void reversal)

- เพิ่ม `MemberPointService::reverseDocument()` สำหรับย้อน earn/redeem ของเอกสารโดยเขียน `adjust` ledger
  และอ้าง `reversal_of_id`; ไม่ลบรายการเดิม และ retry ซ้ำได้
- เชื่อม reversal เข้ากับ `PosController::voidReceipt()` หลังเอกสารถูกยกเลิกและ reverse GL สำเร็จ
- ทดสอบ: `php artisan test --filter='Pos|Sales|ReconcileMemberPoints|Crm'` ผ่าน 154 tests / 686 assertions / incomplete 2
- Deploy: พร้อมเรียก workflow `Deploy ERP` production หลัง commit; workflow จะรัน full test, build, backup/migrate/cache/health ผ่าน `scripts/deploy.sh`
- หมายเหตุ: ใบรับคืนสินค้าหลังปิดกะยังเป็นงานต่อเนื่อง ต้องเชื่อม reversal กับ return service แยกจาก void

## Handoff - 2026-09-23 (Member registration API)

- เพิ่ม `MemberRegistrationService` สำหรับ normalize เบอร์ไทยและป้องกันสมาชิก active ใช้เบอร์ซ้ำ
- เพิ่ม POS device API สำหรับค้นหา/สร้าง/ดูสมาชิกที่ `/api/pos/members*`
- เพิ่ม `phone_normalized` พร้อม index โดยไม่ทำลายข้อมูลเบอร์เดิม
- เพิ่ม tests สำหรับเบอร์รูปแบบ `+66`, duplicate และเบอร์ไม่ถูกต้อง
- ยังไม่ deploy รอบนี้จนกว่า full test และ review flow POS registration จะผ่าน

## Handoff - 2026-09-23 (LINE points webhook)

- เพิ่ม `member_line_accounts` สำหรับความสัมพันธ์ member ↔ LINE user แบบแยกตาราง
- เพิ่ม `/api/line/webhook` ตรวจ `x-line-signature` ด้วย HMAC-SHA256 จาก raw body ก่อน parse/process
- เมื่อบัญชีถูกผูกแล้วและสมาชิกส่งข้อความที่มีคำว่า `แต้ม` ระบบตอบยอดแต้มผ่าน LINE Reply API
- เพิ่ม config ผ่าน `LINE_CHANNEL_ID`, `LINE_CHANNEL_SECRET`, `LINE_CHANNEL_ACCESS_TOKEN` ใน environment เท่านั้น
- เพิ่ม tests signature invalid/valid; test suite ที่เกี่ยวข้องผ่าน 158 tests / 692 assertions / incomplete 2
- ข้อจำกัด: ยังไม่มี LINE Login/LIFF + OTP linking จริง จึงยังไม่ควรเปิด webhook กับผู้ใช้ทั่วไปจนกว่าจะทำ flow ผูกบัญชี

## Commit

```
bf0bec5 Keep imported POS receipts out of the new sales figures
af47dbe Post stock adjustments and write-offs to the ledger
92dfcd1 Make erp:health notice sales that never reached the ledger
```

## Deploy: ขึ้น production แล้ว 2 รอบ

| รอบ | migration | ผล |
|---|---|---|
| 1 | `143`-`147` (ทะเบียนรายงาน, ใบจอง, เจ้าหนี้, สมุดเงินสด, นโยบายสิทธิ์) | batch [89] ผ่าน |
| 2 | `148`-`149` (flag บิลนำเข้าเก่า, บัญชีผลต่างสต๊อก) | batch [90]-[91] ผ่าน |

ขั้นตอนที่ใช้ทุกรอบ: `erp:backup` + ตรวจ sha256 → `rsync --dry-run --itemize-changes` ตรวจรายการ →
rsync จริง (**ไม่ใช้ `--delete`** ตามกติกา) → `scripts/deploy.sh` → `erp:health`

backup ที่ถ่ายไว้: `erp-db-20260823-062945.sql.gz` (ก่อนรอบ 1) และ `erp-db-20260823-063836.sql.gz` (ก่อนรอบ 2)

**ตรวจก่อน deploy ตามแผน**: `cash_books` = 0 แถวจริง migration จึงสร้างตารางใหม่ได้ปลอดภัย

## ผลที่ได้

### ยอด sales_postings เทียบ GL: 4.58 ล้าน → 2,383 บาท

| ก่อน | หลัง |
|---|---|
| sales_postings 4,599,908.50 · GL 23,479.77 · **ต่าง ~4.58 ล้าน** | sales_postings 22,183.50 · GL รายได้ 18,505.15 + ภาษีขาย 1,295.35 · **ต่าง 2,383.00** |

บิลนำเข้าเก่า 16,537 ใบถูก flag และกันออกจากยอด — **ข้อมูลยังอยู่ครบ 16,557 แถว ไม่ได้ลบ**
rollback migration `148` แล้วยอดกลับมาเหมือนเดิมทันที

### ปรับสต๊อก/ตัดชำรุด ลง GL แล้ว

เพิ่มบัญชี `5030 ผลต่างจากการปรับปรุงสินค้าคงเหลือ` แล้วต่อเข้า
`StockAdjustmentService::approve` และ `StockIssueService::approveDamage`
ของเกิน Dr สินค้าคงเหลือ ของขาด Cr — **มูลค่าคิดจาก Lot ที่ FIFO ตัดจริง** ไม่ใช่ต้นทุนเฉลี่ยปัจจุบัน

ยังไม่ลง GL: แปรรูป, รับผลิต, ค่าเสื่อมราคา (ค่าเสื่อมต้องมีบัญชีค่าเสื่อมสะสมก่อน ผังบัญชียังไม่มี)

## ผลต่าง 2,383 บาทที่เหลือ — หา root cause เจอแล้ว ยังไม่แก้ข้อมูล

**สาเหตุ**: เอกสารขาย 5 ใบแรก (`CS000720260706001` ถึง `CS000720260712001`, 6-12 ก.ค. 2026)
**ไม่มีรายการ GL เลย** เพราะขายก่อนที่ระบบจะต่อ GL — `gl_journals` แถวแรกคือ document 6
สร้าง 12 ก.ค. 09:52 ส่วน 5 ใบนั้นสร้างก่อนหน้านั้นทั้งหมด

| doc | เลขที่ | วันที่ | ยอด | cost_amount |
|---|---|---|---|---|
| 1 | CS000720260706001 | 2026-07-06 | 102.00 | 0 |
| 2 | CS000720260706002 | 2026-07-06 | 464.00 | 0 |
| 3 | CS000720260707001 | 2026-07-07 | 1,038.00 | 0 |
| 4 | CS000720260709001 | 2026-07-09 | 20.00 | 0 |
| 5 | CS000720260712001 | 2026-07-12 | 759.00 | 0 |

**ทำไมผมไม่แก้ให้เอง**

`GlPostingService::postCashSale()` เรียกซ้ำได้ (ลบของเดิมก่อนลงใหม่) และงวด ก.ค. ยัง `open`
ทางเทคนิคจึงกด repost ได้ทันที **แต่ทั้ง 5 ใบมี `cost_amount = 0`**
แปลว่าต้นทุนขายของบิลชุดนั้นไม่เคยถูกบันทึก และสร้างย้อนหลังไม่ได้เพราะไม่รู้ว่าตัด Lot ไหนไป

ถ้า repost ตรง ๆ จะได้เฉพาะขา เงินสด/รายได้/ภาษีขาย ส่วนต้นทุนขายกับสินค้าคงเหลือจะยังขาด
= แก้ตัวเลขหนึ่งให้ตรงแล้วทำอีกตัวเพี้ยนแทน ถ้าจะเดาต้นทุนจากราคาเฉลี่ยปัจจุบันก็คือ
**เขียนตัวเลขที่เดาเอาลงสมุดบัญชีจริง** ซึ่งเป็นการตัดสินใจของนักบัญชี ไม่ใช่ของผม

คำสั่งที่พร้อมรันเมื่อได้ข้อสรุปแล้ว (ทำใน tinker บน production):

```php
foreach (App\Models\Document::whereIn('id', [1,2,3,4,5])->get() as $d) {
    app(App\Services\Accounting\GlPostingService::class)->postCashSale($d);
}
```

## กันไม่ให้เกิดซ้ำ

`erp:health` ตรวจเพิ่มแล้วว่า **เอกสารขายที่ยืนยันแล้วต้องมีรายการ GL เสมอ**
ตอนนี้บน production ขึ้น `ไม่ผ่าน — เอกสารขาย 5 ใบไม่มีรายการ GL รวม 2,383.00 บาท`
ซึ่งจะเขียวเองทันทีที่แก้ข้อมูลเสร็จ

เดือน ก.ค. ไม่มีอะไรจับเรื่องนี้ได้เลย กว่าจะรู้ก็ตอนกระทบยอดสองเดือนถัดมา

## ทดสอบไปแล้วแค่ไหน

`php artisan test` → **178 passed / 2,110 assertions / incomplete 6** (เดิม 171)

เพิ่ม: `InventoryLedgerPostingTest` 4 เคส (ของขาด/ของเกิน/ตัดชำรุด/นับตรงไม่สร้างเอกสาร),
`ErpHealthSalesLedgerTest` 2 เคส, และเคสบิลนำเข้าเก่าใน `SalesReportChannelOverlapTest`

ระหว่างทางเจอว่า `StockAdjustmentService` ปฏิเสธการสร้างเอกสารตั้งแต่ต้นถ้านับตรงกับระบบ
(ดีกว่าที่ผมเดาไว้ เลยเขียนเทสต์ยืนยันพฤติกรรมนั้นแทน)

## ยังไม่ทดสอบ / ความเสี่ยง

- **ยังไม่ได้ทดสอบ migration `148`-`149` บน PostgreSQL แยกก่อน deploy** — รอบนี้ deploy ตรง
  (รันผ่านจริงบน production แล้วและ verify ผลถูกต้อง แต่ไม่ได้ dry-run บนฐานทดสอบเหมือนรอบก่อน)
- ปรับสต๊อก/ตัดชำรุดที่ลง GL ใหม่ **ยังไม่มีใครใช้จริงบน production** (`documents` มีใบปรับสต๊อก 1 ใบ
  ที่สร้างก่อนหน้านี้ ไม่ได้ลง GL ย้อนหลังให้)
- ผู้ใช้ MARKETING ยังเห็นรายงานว่างเปล่าตามนโยบายที่ตกลง ยังไม่ได้กำหนดสาขาให้
- รายงาน P1/P2 29 ตัวยังปิดอยู่ รวม VAT ซื้อ/ขาย — ถ้าบัญชีต้องใช้ปิดเดือนต้องเปิดกลับ

## งานถัดไป

1. **นักบัญชีตัดสินเรื่องต้นทุนของ 5 ใบนั้น** แล้วผมรัน repost ให้ — `erp:health` จะเขียวเอง
2. กำหนดสาขาให้ MARKETING หรือให้สิทธิ์ `reports.all_branches`
3. เปิดรายงาน VAT กลับถ้าบัญชีต้องใช้ปิดเดือน
4. เตรียม parallel run: เปิดบัญชีธนาคาร + ยอดยกมาต้นงวด + เลือกสาขา
5. เครื่อง SQL Server สำหรับวิเคราะห์ BPlus (ยังติดอยู่)

## Handoff - 2026-08-26 (Codex)
- ทำอะไร: แก้ Odoo navigation ให้กดหมวดบนแถบบนแล้วเปิด sidebar กลุ่มตรงกัน และเชื่อมกับตัวกรองหมวด Vue บนหน้า App Launcher
- ทดสอบ: `npm run build`, `php artisan test` (380 tests, 379 passed, 1 skipped, 6 incomplete), `php artisan view:cache`, `git diff --check`
- Deploy: deploy ขึ้น production แล้วหลัง `erp:backup`; rsync แบบ dry-run และจริงโดยไม่ใช้ `--delete`; production `erp:health` ผ่านครบ; manifest และ Launcher JS ตอบ HTTP 200
- หมายเหตุ: deploy เฉพาะ `layout.blade.php`, `AppLauncher.vue`, `manifest.json` และ asset App Launcher ไม่รวมงาน POS/คลังมือถือที่ยังไม่ commit

## Handoff - 2026-08-26 (Codex runtime fix)
- เปลี่ยนจากการจำลอง `.click()` ของปุ่ม Vue เป็น custom event `erp:select-section` ให้ AppLauncher รับคำสั่งโดยตรง; รอบนั้นยังไม่ได้พิสูจน์ root cause ด้วย Browser จึงไม่ควรสรุปว่า `.click()` เป็นเหตุหน้าว่าง
- ทดสอบ: `npm run build`, `php artisan test` (380 tests, 379 passed, 1 skipped, 6 incomplete), `php artisan view:cache`, `git diff --check`
- Deploy: backup `erp-db-20260826-212725.sql.gz`, rsync แบบ dry-run/จริงโดยไม่ใช้ `--delete`, ล้าง cache และ `erp:health` production ผ่านครบ; ตรวจ asset/manifest HTTP 200 และตรวจ source/asset บน Host แล้ว

## Handoff - 2026-10-20 (Codex — Backup memory fix)
- Commit: `a35bd59`
- ทำอะไร: แก้ `erp:backup` จากการอ่าน dump ทั้งไฟล์ด้วย `File::get()` เป็นการบีบอัดแบบ streaming ทีละ 1 MB และส่งสำเนา offsite ผ่าน stream เพื่อลดการใช้ RAM; เพิ่ม `ErpBackupTest`
- ทดสอบ: `php artisan test` ผ่าน 480 tests / 3,615 assertions (ผ่าน 479, skipped 1, incomplete 6); `php -l` และ `git diff --check` ผ่าน
- Production ที่ตรวจ: migration ครบถึง `2026_10_16_000002`, ดิสก์เหลือประมาณ 9.2 GB; 500 เกิดจาก PHP memory limit 128 MB ระหว่าง `erp:backup` และมีไฟล์ `.sql` ดิบค้าง 3 ไฟล์
- Deploy: ยังไม่ deploy; push ขึ้น `origin/main` แล้ว รอเจ้าของสั่ง Deploy ผ่าน GitHub Actions
- ความเสี่ยง: Production มี local modifications/untracked files จำนวนมากและ branch ต่างจาก origin จึงห้าม `git pull`, `reset` หรือ cleanup ทับโดยไม่ได้ทบทวน
- งานถัดไป: รัน workflow `Deploy ERP` environment `production`, ตรวจ backup ใหม่, `php artisan erp:health`, และค่อยพิจารณาลบไฟล์ `.sql` ดิบค้างหลังยืนยันว่าไม่ต้องเก็บ

## Handoff - 2026-10-22 (Codex — System overview for developer)
- Commit: `2c9399a`
- ทำอะไร: เพิ่ม `docs/POPSTAR_SYSTEM_HANDOFF.md` สรุป architecture, technology stack, ERP/POS/warehouse modules, API contract, normal/scale product flow, offline sync, database ownership, security rules และ developer checklist สำหรับส่งต่อให้นักพัฒนา
- ทดสอบ: `git diff --check` ผ่าน และตรวจเอกสารไม่พบ credential หรือ token จริง
- Deploy: ไม่เกี่ยวกับ runtime และยังไม่ deploy
- งานถัดไป: ให้นักพัฒนาอ่านเอกสารนี้ร่วมกับ `docs/POS_DEVELOPER_HANDOFF.md` ก่อนแก้ POS/API

## Handoff - 2026-08-26 (Codex verified navigation and warehouse)
- Commit โค้ด: `7db1cbf` บนฐาน `7b143e9` ของ Claude
- Launcher: เมนูบนส่งหมวดให้ Vue โดยตรง, การเลือกหมวดด้านในส่งสถานะกลับเมนูบน, "ทั้งหมด" ล้างสถานะหมวดบน, ตัวเลขนับเฉพาะการ์ดที่แสดง และเก็บการเลือกหมวดระหว่างรอโหลด module
- คลังมือถือ: ยืนยันว่า Blade render `tab: &#039;receive&#039;` ทำให้ JavaScript parse ไม่ผ่านและทุก panel ถูก x-cloak ซ่อน; เปลี่ยนเป็น `@js`, เพิ่ม regression tests ทั้งผู้รับสินค้าและผู้เช็คสต๊อกอย่างเดียว
- Stock endpoint: กรองตามสาขาที่เลือก และบังคับสาขาของผู้ใช้ที่ถูกผูกสาขาเสมอ; เพิ่ม tests ป้องกันขอดูข้ามสาขา
- ทดสอบ: `php artisan test --compact` ไม่มี failure (runner รายงาน 384 tests / 383 passed / 1 skipped / 6 incomplete / 2914 assertions); `npm run build`, `php artisan view:cache`, `git diff --check` ผ่าน
- Browser: ใช้ HTML ที่ Laravel render ด้วยบัญชี fixture ใน SQLite in-memory พร้อม asset build จริง บน local server; ทดสอบ Launcher เลือกหมวดทั้งสองทาง/ทั้งหมด/ค้นหาข้ามหมวด, sidebar ปกติและ Escape ล้างคำค้น, คลังมือถือสลับรับเข้า/รับตาม PO/เช็คสต๊อก; ตรวจ screenshot ที่ 1366x900 และ 390x844 ไม่พบหน้าว่างหรือ overflow แนวนอน; ไม่พบ JS error ใน flow เหล่านี้
- ขอบเขต Browser: PO endpoint เป็น fixture คืนรายการว่าง ไม่ใช่การรับสินค้าจริง; ยังไม่ทดสอบเขียนเอกสาร, กล้องมือถือจริง หรือ Windows POS จริง; production Browser ยังติดหน้า login จึงไม่ได้ยืนยันการคลิกบน production
- Assets: ตรวจ manifest 13 entries / 15 files รวม shared chunks ครบใน local build; รอบ deploy ต้องส่ง asset ทั้งชุดก่อนเปลี่ยน manifest ไม่ใช่เฉพาะ launcher JS/CSS; HTTP 200 ของ manifest อย่างเดียวไม่พอ
- Deploy: **รอบแก้ล่าสุดนี้ยังไม่ deploy**; production มีเพียง hotfix รอบก่อนข้างบน ห้ามถือว่า source บน main กับ host ตรงกันแล้ว
- POS: ไม่ได้เรียก `pos:web-mode` หรือเปลี่ยนค่า production; โค้ดปัจจุบันเป็น **global AppSetting** ไม่มี `--branch` จึงยัง cutover รายสาขาไม่ได้ ต้องเพิ่ม branch-scoped flag ก่อนหากต้องการ rollout ทีละสาขา; รอทดสอบ 0.4.0 บน Windows จริงก่อนตัด Web POS
- Deployment warning: `scripts/deploy-ssh.sh` ปัจจุบันยังมี `--delete` ซึ่งขัดกติกา WORKFLOW/PROJECT_MEMORY; ห้ามรันตามเดิม ให้ทำ backup + explicit dry-run/rsync ที่ไม่มี `--delete` ตาม OPERATIONS
- ไฟล์ `package-lock.json` ที่ไม่ tracked ไม่รวมใน commit; ไม่แตะงาน Python POS, DB migration, tokens หรือ PIN

## Handoff - 2026-08-26 (Codex production deploy)
- Commit deployed: `f4ca475`
- Deploy: ขึ้น production `/var/www/jeterp` แล้วด้วย rsync แบบ explicit และ **ไม่ใช้ `--delete`**; exclude `.env`, `storage`, `vendor`, `node_modules`, `.claude`, `.codex`, `package-lock.json` และไฟล์ runtime
- Backup: รันบน host ก่อน deploy สำเร็จที่ `storage/app/backups/erp-db-20260826-223203.sql.gz` พร้อม checksum ตาม `erp:backup`
- Build/assets: รัน `npm run build` ในเครื่อง dev ก่อน deploy; ส่ง `public/build` ทั้งชุดขึ้น host; ตรวจ production manifest ผ่าน `manifest ok 13` และ `/build/manifest.json` ตอบ HTTP 200
- Production commands: `php artisan optimize:clear`, `config:clear`, `route:clear`, `view:clear`, `chown -R www-data:www-data storage bootstrap/cache`, `php artisan migrate --force`
- Health: production `php artisan erp:health` ผ่านครบหลัง deploy: database, migrations, backup, sales-GL, storage, queue
- Routes checked: `/apps`, `/wh/*`, `/pos` และ POS API routes อยู่ครบบน production; `pos_web_mode` ยังเป็น `sell` จึงยังไม่ได้ตัด Web POS ไป redirect
- Browser: In-app Browser production redirect ไปหน้า login และ Chrome connector unavailable จึงยังไม่ได้คลิกยืนยัน `/apps` และ `/wh` ด้วย session จริงบน production; ตรวจได้เฉพาะ HTTP/route/asset/server health
- Local verification before deploy: `php artisan test --compact` ไม่มี failure (384 tests / 383 passed / 1 skipped / 6 incomplete / 2914 assertions), `npm run build` ผ่าน, manifest local ครบ 13 entries

## Handoff - 2026-08-26 (Codex POS menu split)
- Commit: `3ad2144`
- ทำอะไร: แยกหมวดเมนูใหม่ `POS / หน้าร้าน` ออกจาก `ขาย / เอกสาร`; ย้าย `เปิด POS ขาย`, `ศูนย์ควบคุม POS`, `เครื่องมือ POS`, `ส่งข้อมูลไป POS`, `QR รับเงิน / จอแสดงราคา` ไปหมวดใหม่
- รายละเอียด: `ขาย / เอกสาร` เหลือเอกสารขาย/CRM; `SystemSettingController::defaultMenuOrder()` รู้จักหมวดใหม่; `ErpMenu::forUser()` แทรกหมวดใหม่หลัง `งานประจำวัน` แม้ production จะมี `menu_section_order` เก่าที่ยังไม่มี label นี้
- ทดสอบ: `php artisan test tests/Feature/AppLauncherTest.php tests/Feature/ErpMenuIconTest.php` ผ่าน 10 tests / 48 assertions; `php artisan test --compact` ไม่มี failure (386 tests / 385 passed / 1 skipped / 6 incomplete / 2927 assertions); `npm run build` ผ่าน; `git diff --check` ผ่าน
- Deploy: deploy ขึ้น production แล้ว; backup `erp-db-20260826-224714.sql.gz`; rsync dry-run/จริงแบบไม่ใช้ `--delete`; `php artisan migrate --force` ไม่มี migration ค้าง; production `erp:health` ผ่านครบ; ตรวจ production menu order ได้ `ภาพรวม | งานประจำวัน | POS / หน้าร้าน | ...`; manifest production ผ่าน `manifest ok 13`
- หมายเหตุ: ไม่เปลี่ยนสิทธิ์ route เดิม; `QR รับเงิน / จอแสดงราคา` ยังใช้ `settings.manage` ตามเดิมเพราะเป็นงานตั้งค่าอุปกรณ์/PromptPay

## Handoff - 2026-08-26 (Codex Python POS workbench copy)
- Commit: `f81f828`
- ทำอะไร: แก้หน้า `เครื่องมือ POS` ไม่ให้โปรโมต Vue/Tauri รุ่น 0.1.7 แล้ว; ปุ่มหลักและปุ่มอัปเดตเปลี่ยนไป `python-pos.download`; copy ระบุ `PopCentral Python POS`, `Python + PySide6`, `Local SQLite`, และ sync เข้า PopCentral
- ทดสอบ: `php artisan test tests/Feature/PosWorkbenchTest.php` ผ่าน 1 test / 8 assertions; `php artisan test --compact` ไม่มี failure (387 tests / 386 passed / 1 skipped / 6 incomplete / 2934 assertions); `npm run build` ผ่าน; `git diff --check` ผ่าน
- Deploy: deploy ขึ้น production แล้ว; backup `erp-db-20260826-225337.sql.gz`; rsync dry-run/จริงแบบไม่ใช้ `--delete`; ล้าง Laravel cache; production `erp:health` ผ่านครบ; ตรวจ source บน host แล้วมี `Python + PySide6` และ `python-pos.download` โดยไม่มี `Vue + Tauri` หรือ `0.1.7`
- หมายเหตุ: ยังไม่เปลี่ยน `Web POS` route หรือ flag `pos_web_mode`; รอบนี้แก้เฉพาะหน้าเครื่องมือ POS ที่แสดงข้อความผิด

## Handoff - 2026-08-27 (Codex Python POS direction cleanup)
- Commit: `5c09e05`
- ทำอะไร: ให้ Python/PySide6 เป็น POS หลักในข้อความและเอกสารกลาง; เปลี่ยน `/download/pos` เดิมให้ redirect ไป `/download/python-pos`; ปรับหน้า Settings และคำอธิบายแอปไม่ให้ชี้ว่า Vue/Tauri เป็นช่องทางใช้งาน
- ทดสอบ: focused POS tests ผ่าน 7 tests / 25 assertions; `php artisan view:cache`; `git diff --check`
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ทดสอบ installer บน Windows จริง และยังไม่ได้เปิด `pos:web-mode redirect`; การเปิดขายจริงต้องผ่าน Windows/hardware UAT ก่อน
- Deploy: ยังไม่ deployรอบนี้ เพราะต้อง commit/push และตรวจการเชื่อมต่อ GitHub ก่อน
- งานถัดไป: push แล้ว deploy source + clear cache + `erp:health`; จากนั้นทดสอบดาวน์โหลดบน host และติดตั้ง Python POS บน Windows จริง

## Handoff - 2026-08-27 (Codex POS web visual parity)
- Commit: pending
- ทำอะไร: ปรับ `/pos` ให้เรียงและใช้โทนตาม Python/PySide6 build: บิล/ตะกร้าซ้าย, สินค้าขวา, แถบค้นหาและหมวดอยู่ด้านบน, แผงสีขาวบนพื้นเทาอ่อน, header และปุ่มใช้ชุดสีเดียวกับ build; มือถือยังเรียงสินค้าไว้ด้านบนเพื่อให้เลือกสินค้าได้สะดวก
- ทดสอบ: ยังรันทดสอบหลัง patch ไม่เสร็จ
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ตรวจ screenshot บน production เพราะ source รอบนี้ยังไม่ push/deploy
- Deploy: ยังไม่ deploy
- งานถัดไป: รันทดสอบ, push และ deploy เมื่อ GitHub เชื่อมต่อได้ แล้วตรวจ `/pos` ด้วย browser

## Handoff - 2026-08-27 (Codex enterprise login skin)
- Commit: pending
- ทำอะไร: ปรับ `resources/views/auth/login.blade.php` เป็น enterprise login แบบ SAP-inspired: พื้นหลัง neutral, split panel คม, สีหลักเดียว, ฟอร์มด้านขวา, ข้อความ UI ภาษาอังกฤษแบบสากล และ responsive สำหรับมือถือ โดยไม่แตะ authentication flow
- ทดสอบ: `php artisan test tests/Feature/ExampleTest.php tests/Feature/DashboardLayoutTest.php --compact` ผ่าน 12 tests / 41 assertions; `php artisan view:cache`; `git diff --check`
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ screenshot บน production เพราะ commit นี้ยังไม่ push/deploy
- Deploy: ยังไม่ deploy
- งานถัดไป: push และ deploy แล้วตรวจ `/login` บน host ที่ความกว้าง desktop/mobile

## Handoff - 2026-08-28 (Codex POS permission access)
- Commit: `5a7e362`
- ทำอะไร: ให้สิทธิ์ `pos.sell` ซึ่งเป็นสิทธิ์ขาย POS ที่สูงกว่า รวมสิทธิ์เปิดหน้า `pos.use` อัตโนมัติ แก้กรณีแคชเชียร์มีสิทธิ์ขายแต่เมนู POS ถูกซ่อนหรือเข้า `/pos` แล้วได้ 403; ผู้ใช้ที่มี `pos.use` อย่างเดียวยังดูได้แต่เปิดกะ/คิดเงินไม่ได้
- ทดสอบ: `php artisan test tests/Feature/PosWebModeTest.php tests/Feature/PosDeviceConnectionTest.php tests/Feature/UserManagementTest.php --compact` ผ่าน 14 tests / 63 assertions; `php artisan view:cache`; `git diff --check`
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ deploy; ต้องตรวจผู้ใช้จริงที่ติด `must_change_password` ให้เปลี่ยนรหัสชั่วคราวก่อนเข้าเมนูตามนโยบายความปลอดภัย
- Deploy: ยังไม่ deploy
- งานถัดไป: push แล้ว deploy พร้อมล้าง cache และตรวจ `/pos` ด้วยบัญชีแคชเชียร์จริง

## Handoff - 2026-08-28 (Codex POS sync production test)
- Commit: `8d6d9cb` (source ที่ push แล้ว; deploy ส่งไฟล์โดยไม่ใช้ `--delete`)
- ทำอะไร: นำ source ล่าสุดของ POS Python, Laravel POS API และ permission fix ขึ้น production เพื่อเตรียมทดสอบ sync จริง; ไม่เปลี่ยน `pos_web_mode` และไม่แตะข้อมูลขายเดิม
- ทดสอบ: Python POS unittest ผ่าน 128 tests; production backup สำเร็จที่ `storage/app/backups/erp-db-20260828-220108.sql.gz`; `php artisan migrate --force` ไม่มี migration ค้าง; `php artisan erp:health` ผ่าน database, migration, backup, sales-GL, storage และ queue
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ยิง checkout จริงจากเครื่อง POS เพราะต้องใช้ device token/PIN/terminal ที่ผูกสาขาจริง; production ยังเป็น HTTP จึงต้องตั้ง `allow_insecure=true` ในไฟล์ pair ของเครื่องตามที่ระบบบังคับให้ผู้ใช้ยืนยันเอง
- Deploy: deploy แล้ว พร้อมล้าง Laravel cache และตรวจ health ผ่าน
- งานถัดไป: บน Windows เปิดแอป → pair เครื่อง → ping → sync catalog/cashier → login PIN → เปิดกะ → ขาย 1 บิล → ตรวจเลข receipt และรายการบน `/bplus/pos-workbench`

## Handoff - 2026-08-28 (Codex web POS designer)
- ทำอะไร: เพิ่มหน้า `settings/pos-designer` แบบลากวาง, component whitelist, บันทึก draft และ Build & Publish พร้อม version; เพิ่ม `pos_layout` ใน POS ping เพื่อให้ Python POS แคช layout ใช้งานออฟไลน์ได้
- ทดสอบ: Blade cache, PHP syntax, route list และ Python provisioning 10 tests ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: การจัดวางยังเป็น schema สำหรับ renderer; ต้องทดสอบการแสดงผลบนเครื่อง Windows จริงก่อนเปิดใช้เป็น layout หลัก

## Handoff - 2026-08-28 (Codex profit, CRM and replenishment insights)
- Commit: `4255ca9`
- ทำอะไร: เพิ่ม Profit Intelligence เตือนสินค้าที่ margin ต่ำกว่า 10% ย้อนหลัง 30 วัน; CRM สรุป Pipeline ที่เปิดอยู่และงานติดตามเกินกำหนด; Replenishment แสดงวันคงเหลือและระดับเร่งด่วนพร้อมจำนวนที่ต้องสั่งด่วน
- ทดสอบ: Executive 4 tests / 22 assertions และ CRM + Replenishment 7 tests / 39 assertions ผ่าน; `view:cache`; `git diff --check`; production `erp:health` และ `erp:readiness` ผ่านครบ
- ยังไม่ทดสอบ/ความเสี่ยง: ตัวเลขกำไรขึ้นกับ cost_amount ที่ลงในเอกสารขาย; คำแนะนำเติมเต็มยังควรเทียบกับผู้จัดซื้อและฤดูกาลจริงก่อนอนุมัติ; CRM ยังไม่แทนการยืนยันเครดิตโดยฝ่ายบัญชี
- Deploy: deploy เฉพาะ 6 ไฟล์ที่แก้ขึ้น `/var/www/jeterp` หลัง backup `erp-db-20260828-222527.sql.gz`; clear cache สำเร็จ
- งานถัดไป: ทดลองเปิดหน้า Executive/CRM/Purchase Planning กับสิทธิ์ผู้ใช้จริง และทำ UAT 1 รอบโดยใช้ข้อมูลสาขาจริง

## Handoff - 2026-08-28 (Codex production-host isolated POS UAT)
- Commit: `79de91a`
- ทำอะไร: เพิ่มคำสั่ง `pos:uat-seed` ที่บังคับ `APP_ENV=staging/local/testing` และฐานข้อมูลลงท้าย `_uat`; ใช้เตรียม UAT database แยกบน production host โดยไม่แตะฐาน `jeterp`
- ทดสอบ: สร้าง `jeterp_uat` บน host, migrate 165 migrations, seed 50 สินค้า/50 lots/20 ลูกค้า, pair device, sync catalog 50 รายการและ cashier 19 ราย, login PIN, เปิดกะ, ยิงขายจาก Python ผ่าน Laravel server จริง ได้ receipt `CSUAT20260828001`; `uat:reconcile` ผ่าน 7/7 (GL, เลขซ้ำ, posting, COGS, revenue+VAT, stock)
- ยังไม่ทดสอบ/ความเสี่ยง: void ถูกปฏิเสธ 401 เพราะ fixture ไม่มีสิทธิ์ `pos.void` ซึ่งเป็น policy ที่ถูกต้อง; ยังไม่ได้ทดสอบเครื่องพิมพ์/ลิ้นชักเงินจริง
- Deploy: UAT server หยุดแล้วและ drop ฐาน `jeterp_uat` หลังทดสอบ; ฐาน production `jeterp` ไม่ถูกแก้โดยชุดทดสอบนี้
- งานถัดไป: ทดสอบ void ด้วยบัญชีที่ได้รับ `pos.void` บนฐาน UAT ใหม่เมื่อจำเป็น และทำ Windows hardware UAT

## Handoff - 2026-08-28 (Codex production readiness gate)
- Commit: `6bc534b`
- ทำอะไร: เพิ่มคำสั่งอ่านอย่างเดียว `php artisan erp:readiness` ตรวจฐานข้อมูล, migration, backup+checksum, เอกสารขายลง GL, POS device binding, idempotency ที่ค้าง และคำเตือน queue/E-Tax ก่อนเปิดใช้งานจริง
- ทดสอบ: focused Laravel 15 tests / 67 assertions ผ่าน; Python POS 128 tests ผ่าน; full Laravel 395 tests, 393 passed, 1 skipped, 6 incomplete, 1 unrelated quarantine failure; production `erp:health` และ `erp:readiness` ผ่านครบ
- ยังไม่ทดสอบ/ความเสี่ยง: คำสั่งนี้ตรวจโครงสร้างและความสมบูรณ์ ไม่แทนการขายจริงบน Windows, การตรวจโดยนักบัญชี หรือการตอบรับ E-Tax provider
- Deploy: deploy แล้วที่ `/var/www/jeterp`; backup ก่อน deploy สำเร็จที่ `storage/app/backups/erp-db-20260828-220843.sql.gz`; clear cache และ migrate สำเร็จ
- งานถัดไป: บน Windows เปิดแอป → pair เครื่อง → ping → sync catalog/cashier → login PIN → เปิดกะ → ขาย 1 บิล → ตรวจเลข receipt และรายการบน `/bplus/pos-workbench`

## Handoff - 2026-08-31 (Claude ต่อจาก Codex — User เป็นตัวตน POS/ERP)

- Commit: pending (ยังไม่ commit/push ตามคำสั่ง — รอทดสอบและรับอนุญาตก่อน)
- สถานะที่รับต่อ: Codex แก้ค้างอยู่ตอนย้าย identity POS จาก `salesmen` ไปเป็น `User` (ใช้ครบโควตาเมื่อ 2026-08-31)
  ไฟล์ที่แก้ไว้แล้วตอนรับงาน: migration `2026_08_31_000157_make_users_the_pos_identity.php`,
  `UserPosCredential.php` (ใหม่), `User.php`, `PosApiController.php`, `UserController.php`,
  `BookingController.php`, `BookingService.php`, `users/index.blade.php`, `bookings/index.blade.php`,
  `entry-modal.blade.php`, `entry-assets.blade.php`

### ตรวจแล้วและแก้เพิ่ม
1. **`resources/views/users/index.blade.php`** มีโค้ดตายที่ยังอ้าง `$posCashier` ที่ไม่มีตัวแปรแล้ว
   (ซ่อนอยู่ใต้ `@if(false)` เก่า) — ลบบล็อกนั้นออกแล้ว ไม่กระทบ runtime (เพราะเป็น false branch)
   แต่เป็นโค้ดค้างที่ไม่ควรทิ้งไว้ตามที่สั่ง
2. **`BookingController::index()`** รายการผู้รับผิดชอบใบจอง (`$salesUsers`) เดิมกรองเฉพาะคนที่มีสิทธิ์
   `sales.manage/sales.assign` แบบ role ระดับบริษัทเท่านั้น ไม่รวมคนที่ได้สิทธิ์ผ่าน `branchRoles`
   (สิทธิ์รายสาขา) และไม่รับประกันว่าจะมี current user อยู่ในลิสต์เสมอ (ตรงกับความเสี่ยงที่ระบุไว้) —
   แก้ให้รวมทั้งสอง scope และ `orWhere('id', $currentUser->id)` เสมอ
3. **`app/Console/Commands/SetPosPin.php`** (คำสั่ง `pos:pin` ที่เจ้าของโปรเจกต์รันเองเพื่อออก PIN) —
   พบว่าเขียน PIN ลงเฉพาะ `salesmen.pos_pin_hash` เท่านั้น แต่การล็อกอินตอนนี้อ่าน
   `user_pos_credentials` ก่อนเสมอ (`PosApiController::pinHash()`) ถ้า user มี credential แถวนี้อยู่แล้ว
   คำสั่งนี้จะรันสำเร็จแต่ PIN ที่ตั้งใหม่ใช้ล็อกอินจริงไม่ได้ — แก้ให้ dual-write เข้า
   `user_pos_credentials` ด้วยเมื่อ salesman ผูก user_id พร้อมเช็คชนกับ credential เดิมด้วย
4. **`tests/Feature/UserManagementTest.php`** เทสต์ reset PIN เดิมตรวจแค่ตาราง `salesmen` และ
   audit log ที่ `table_name = salesmen` — เพิ่มให้ตรวจ `user_pos_credentials` (pin_hash,
   force_pin_change, credential_version) และแก้ audit assertion เป็น `table_name = users`,
   `record_id = $user->id` ให้ตรงกับโค้ดใหม่
5. **`tests/Feature/BookingSalesAreaTest.php`** มี 2 เคสที่ยังคาดหวังพฤติกรรมเดิม (ตามที่สั่งให้แก้):
   - เคสที่เคย assert ว่าลูกค้าไม่มีเจ้าของจะถูก "claim" เป็นของผู้สร้างใบจอง — พฤติกรรมนี้ถูกถอดออกแล้ว
     ตามกติกาใหม่ (ไม่ผูก user กับลูกค้าทีละราย) เปลี่ยนเป็นยืนยันว่าลูกค้า**ไม่ถูก claim**
   - เคสที่เคย reject การจองเพราะ "ลูกค้ามีเจ้าของเป็นคนอื่น" — เปลี่ยนเป็นยืนยันว่าตอนนี้จองได้ปกติ
     (เพราะไม่เช็คเจ้าของลูกค้าอีกต่อไป) และเพิ่มเทสต์ใหม่แทนที่คุมกติกาจริงคือ
     "มอบใบจองให้คนอื่นโดยไม่มีสิทธิ์ sales.assign ต้องถูกปฏิเสธ"

### ยังไม่ได้ทำ / ยังไม่ตรวจ (สำคัญ)
- **ยังไม่ได้รัน `php artisan test`, `npm run build`, หรือเทสต์ Python POS เลย** — เครื่องมือที่ผมมีในรอบนี้
  เป็น sandbox แยกที่ไม่มี PHP/Composer/Node ติดตั้ง และไม่มีสิทธิ์ apt/root เพื่อติดตั้งเอง
  (Codex เดิมรันบนเครื่อง Mac จริงโดยตรงจึงมีเครื่องมือครบ) **ต้องรันชุดทดสอบก่อน commit/push จริง**
  ตามกติกา `docs/ai/WORKFLOW.md`
- Python POS (`apps/pos-python`) ยังไม่ถูกแตะเลยในรอบนี้ (ยังอิง flow เดิม) — ตามแผนเดิมต้อง sync ด้วย
  `user_id` แต่ backward-compat ใน API (ส่ง `code`/`legacy_cashier_id` คู่กับ `user_id`/`user_name`)
  ทำให้ POS รุ่นที่ติดตั้งอยู่ยังใช้งานต่อได้ระหว่างนี้
- ยังมี `cashier_code` (ค่า legacy) หลงเหลือใน audit log payload อีก 2 จุด
  (`UserController::alignPosBranch`, `PosApiController::changeCashierPin`) — เป็นแค่ metadata ใน
  audit_logs ไม่ใช่ UI ที่ผู้ใช้เห็น จึงไม่ได้แก้ในรอบนี้ (ไม่กระทบฟังก์ชัน)
- ยังไม่ได้ตรวจ migration `148`-อื่นๆ บน PostgreSQL แยกก่อน — เช็คเฉพาะไวยากรณ์ (Schema builder,
  insertOrIgnore/updateOrInsert) ที่ใช้เป็นแบบเดียวกับ migration เก่าที่ผ่าน production มาแล้ว

### งานถัดไป (ก่อน commit/push)
1. รัน `php artisan test` ให้ผ่านทั้งหมด (โดยเฉพาะ `UserManagementTest`, `BookingSalesAreaTest`,
   `PosPinChangeTest`, และเทสต์ POS อื่นๆ ที่แตะ `PosApiController`)
2. รัน `git diff --check` และ `npm run build` ถ้าแตะ asset
3. ถ้าเทสต์ผ่านครบค่อย commit เป็นชุดเล็กที่มีความหมาย แล้วอัปเดต handoff นี้ด้วย commit hash + ผลทดสอบจริง
4. ห้าม deploy จนกว่าเจ้าของโปรเจกต์สั่ง

## Handoff - 2026-09-06 (Codex ตรวจและแก้ HTTP 500 production)
- Commit: `6dfbfdc` (source ตรงกับ `origin/main`; ไม่มีโค้ดใหม่ในรอบตรวจนี้)
- ทำอะไร: ตรวจ PHP syntax ทั้งโปรเจกต์, route/view cache, Laravel tests, production health และ HTTP smoke test; พบว่า production ยังใช้ source เก่ากว่า `main` จึง deploy source/assets ปัจจุบันแบบ explicit โดยไม่ใช้ `rsync --delete`
- จุดที่แก้หายจาก production source เก่า: product detail ใช้ตัวแปรผิด, sale/print รองรับ stock document หรือ product ที่หายไป, price-table รองรับ orphaned product price และ Vite manifest ของ POS shared CSS
- ทดสอบ: `php artisan test --compact` ผ่าน 420 tests / 419 passed / 1 skipped / 6 incomplete / 3165 assertions; `php artisan view:cache` ผ่าน; `npm run build` ผ่าน; regression route/POS/users ผ่าน 122 tests / 1276 assertions; production `erp:health` ผ่านครบ; production HTTP smoke ทุกหน้าหลัก 200/302 และไม่มี 500; error count หลัง deploy window = 0
- Deploy: สำรองก่อน deploy ที่ `storage/app/backups/erp-db-20260906-110031.sql.gz`; production migration เป็นปัจจุบัน, route/view/config cache ผ่าน, health ผ่าน
- ยังไม่ทดสอบ: POST workflow ที่ต้องใช้ session/สิทธิ์จริงและเครื่อง POS Windows/Printer จริง; รอบนี้ตรวจเฉพาะเส้นทาง GET/HEAD และชุด test ที่ไม่ทำลายข้อมูล

## Handoff - 2026-09-06 (POS transfer identity and reconciliation)
- Commit: pending (ยังไม่ได้ commit/push/deploy รอบนี้)
- ทำอะไร: ให้ข้อมูลการรับชำระแบบโอน/QR เก็บเลขท้ายบัญชีผู้โอน 4 หลักใน ERP และ SQLite โดยไม่เก็บเลขบัญชีเต็ม; เพิ่มช่องกรอกและ validation ใน POS Web/Python; ส่งต่อข้อมูลใน sync payload และพิมพ์ลงใบเสร็จ
- ERP: หน้า POS Control, Monthly Accounting, รายงานใบเสร็จ POS และหน้าเอกสารขาย/ขายสดแสดงวันที่เวลาเต็มและเลขท้ายบัญชีผู้โอนเพื่อเทียบ Statement; เพิ่ม migration `2026_09_06_000158_add_transfer_account_last4_to_pos_payments.php`
- การผูกเครื่อง: ใช้ `pos_devices.user_id` เป็นผู้ใช้ประจำเครื่องอยู่แล้ว; API จะดึง cashier ที่ผูกกับ device user เท่านั้น ขณะที่สิทธิ์สาขา/โมดูลยังคุมการทำงานแต่ละส่วนตามเดิม จึงไม่ต้องสร้าง user POS แยกซ้ำ
- UI: คงหน้าขายเดิม แต่ขยายพื้นที่บิล/รายการทางขวาและบีบพื้นที่สินค้าให้เหมาะกับจอ POS; ปรับ placeholder ให้แยกเลขอ้างอิงการโอนออกจากเลขท้ายบัญชีอย่างชัดเจน
- ทดสอบ: Laravel `php artisan test --compact` ผ่าน 420 tests / 419 passed / 1 skipped / 6 incomplete / 3167 assertions; Python POS unittest ผ่าน 174 tests; POS control regression ผ่าน 7 tests / 33 assertions; `php artisan view:cache` ผ่าน; `git diff --check` ผ่าน
- ยังไม่ทดสอบ: migration และการขายจริงบน production, statement matching จริง, เครื่องพิมพ์ Windows/XPrinter จริง; ต้องทำ backup และขออนุมัติก่อน deploy
- งานถัดไป: review diff แล้ว commit; เมื่อต้องการขึ้น production ให้ migrate แบบมี backup ก่อน แล้วทดสอบบิลโอน 1 ใบและเปิดรายงานเทียบ Statement

## Handoff - 2026-09-06 (Booking stock availability before reservation)
- Commit: pending (ยังไม่ได้ commit/push/deploy รอบนี้)
- ทำอะไร: หน้าใบจองส่ง `branch_id` ไปค้นหาสต๊อกและแสดง `มีอยู่ / จองแล้ว / พร้อมจอง` ต่อสินค้า; เมื่อเปลี่ยนสาขาจะ refresh ยอดให้ตรงคลังสาขานั้น และเตือนก่อน submit หากจำนวนที่กรอกเกินยอดพร้อมจอง
- Server guard: `BookingService` รวมรายการซ้ำเป็นยอดต่อสินค้า, lock `stock_balances` ใน transaction กันการจองชนกัน, ปฏิเสธเมื่อยอดพร้อมจองไม่พอ และไม่สร้างเอกสาร/ไม่เพิ่ม `reserved_qty` เมื่อปฏิเสธ; ไม่ลบหรือแก้ข้อมูลเดิม
- Compatibility: product search ใช้ `LOWER(...) LIKE` แทน `ILIKE` ในส่วนค้นหาสินค้า เพื่อให้ endpoint ที่เพิ่มการแสดงสต๊อกทำงานได้ทั้ง PostgreSQL และ SQLite tests; หากสาขายังไม่มี balance จะแสดงพร้อมจองเป็น 0 และ server จะไม่อนุญาตให้จองเกินจริง
- ทดสอบ: `BookingSalesAreaTest` + `BookingDeliveryDueTest` ผ่าน 10 tests / 38 assertions; `BookingDeliveryAndCashTransferTest` + `CashTransferScreenTest` ผ่าน 13 tests / 50 assertions; PHP lint และ Blade view cache ผ่าน; `git diff --check` ผ่าน
- Full suite: 421 tests, 417 passed, 3 failures อยู่ใน `ErpResetTransactionsTest` เดิม (คำสั่ง reset/UAT ไม่เกี่ยวกับงานนี้), 1 skipped, 6 incomplete; ไม่มี failure จาก booking stock guard
- ยังไม่ได้ทำ: ยังไม่ได้ commit/push/deploy รอบนี้

## Handoff - 2026-09-06 (Claude — เติมสต๊อกข้ามสาขา + ตรวจรับสแกน + แก้ 500 เพิ่มเติม)
- Commit: `a6fafa6`, `92ccf73`, `51d6e6e` (ผู้ใช้ push ขึ้น `origin/main` แล้วตามที่แจ้ง — sandbox นี้ไม่มีเน็ต ตรวจ push จริงที่ origin ไม่ได้ด้วยตัวเอง)
- ทำอะไร:
  1. `a6fafa6` เพิ่มเครื่องมือ "แนะนำเติมสินค้าระหว่างสาขา" — ตาราง `branch_stock_policies` (Min/Max/จุดสั่งเติมแยกต่อสาขา ต่างจาก `products.minimum_stock/maximum_stock` ที่เป็นค่ากลางของ `ReplenishmentService` เดิมซึ่งใช้สั่งซื้อจาก supplier เท่านั้น), `BranchReplenishmentService` คำนวณจากสต๊อกปลายทาง/ยอดขายย้อนหลัง(รวม POS)/ใบขอโอนที่รออยู่แล้ว/เพดานของจริงต้นทาง, หน้าจอเลือกรายการแล้วสร้างเป็น "ใบขอโอน" ผ่าน `StockTransferService::createRequest()` เดิม (ไม่ตัดสต๊อกเอง รออนุมัติปกติ)
  2. `92ccf73` เพิ่ม "ตรวจรับสินค้าโอนย้ายด้วยสแกนบาร์โค้ด" — ตาราง `stock_transfer_receipts`/`stock_transfer_receipt_items` ใหม่ทั้งหมด (แยกจาก stock_documents เดิม), หน้าจอสแกนสไตล์เดียวกับใบตรวจนับสต๊อก, ปิดใบต้องสแกนครบทุกรายการ พบยอดไม่ตรงจะบันทึกไว้เป็นหลักฐานเท่านั้น **ไม่แก้ stock_balances เอง** (ต้องไปสร้างใบปรับสต๊อกแยกถ้ายืนยันว่าจริง)
  3. `51d6e6e` ไล่หา service methods ที่ throw RuntimeException แล้วเช็คว่า controller ที่เรียกครอบ try/catch หรือยัง (สืบเนื่องจากอีก session ที่ทำ security/error-handling audit ค้างไว้ก่อนหมดโควต้า) แก้ 4 จุดที่เงื่อนไขทางธุรกิจปกติหลุดไปเป็น 500: `ProductController::store()`, `MasterDataSetupController::apply()`, `TaxComplianceController::prepare()/prepareEtax()`, `Api\OcrDocumentController` (process/review/approve/reject/postToGoodsReceipt) — แพทเทิร์นเดียวกับที่แก้ `SystemSettingController::issuePosToken()` ไปก่อนหน้านี้ (try/catch RuntimeException → `back()->withErrors()` หรือ JSON 422 แทน 500)
- ทดสอบ: **ยังไม่ได้รัน `php artisan test`/`migrate`/`npm run build` เลย** — เครื่องมือรอบนี้เป็น sandbox ที่ไม่มี PHP/Composer ติดตั้ง (เหมือนที่เคยบันทึกไว้ในรอบ 2026-08-31) ตรวจได้แค่ static analysis: อ่านโค้ดจริงทุกจุดที่แก้, เช็ค brace/paren สมดุลด้วย python, เช็ค `git status --short` ก่อนแตะทุกไฟล์กันชนกับที่ Codex แก้ค้างอยู่ (ไม่มีจุดชนกันเลยในรอบนี้)
- ยังไม่ทดสอบ/ความเสี่ยง:
  - Migration ใหม่ 2 ตัว (`2026_09_06_000200_create_branch_stock_policies_table`, `2026_09_06_000300_create_stock_transfer_receipts_table`) ยังไม่เคยรัน `php artisan migrate` เลยแม้แต่ครั้งเดียว — ต้อง migrate ก่อนถึงจะเปิดหน้าใหม่ทั้งสองได้จริง
  - พบช่องโหว่สิทธิ์เพิ่มเติมที่**ยังไม่ได้แก้**: route `search.customers`/`search.products`/`search.stock-balance` ไม่ผูกสิทธิ์โมดูลใน `RoutePermissions.php` เลย ผู้ใช้ที่ login แล้วทุกคนเรียกตรงได้ เห็น `credit_limit` ลูกค้า/`average_cost` สินค้า/สต๊อกข้ามสาขาได้หมด — ตั้งใจไม่แก้เองเพราะ endpoint ถูกใช้ร่วมหลายหน้าคนละสิทธิ์ (ขาย/จัดซื้อ/คลัง/POS) เสี่ยงตัดสิทธิ์คนอื่นถ้าใส่ผิด ต้องไล่เช็คทีละหน้าก่อน
  - ไม่มี account lockout ถาวรหลังเดารหัสผ่านผิดครบจำนวนครั้ง (มีแค่ rate limit 5 ครั้ง/นาทีต่อ username+IP ใน `AuthController` ซึ่งดูเพียงพอ) — เป็นทางเลือกเชิงออกแบบที่รอเจ้าของโปรเจกต์ตัดสินใจ ไม่ใช่บั๊ก
  - GitHub Actions workflow "Deploy ERP" ยัง fail 100% ค้างจาก session ก่อนหน้า (secrets/vars ระดับ Environment ว่างอยู่) — ยังไม่มีคำตอบว่า production deploy จริงทำผ่านช่องทางไหน
- Deploy: **ยังไม่ deploy ขึ้น production** ต้อง `php artisan migrate` (2 ตารางใหม่) ก่อน แล้วค่อย deploy ตามขั้นตอนปกติของโปรเจกต์ (backup ก่อนเสมอ)
- งานถัดไป: รัน `php artisan test` ยืนยันว่าของเดิมไม่พัง (โดยเฉพาะ 4 controller ที่แก้ 500) และ `php artisan migrate` บนเครื่องที่มี toolchain จริง; ทดสอบ UI ฟีเจอร์เติมสต๊อก/ตรวจรับสแกนกับผู้ใช้จริงก่อนพึ่งพา; ตัดสินใจเรื่อง `search.*` permission gap และ account lockout ก่อนดำเนินการต่อ; ฟีเจอร์ที่ 3-4 ตามแผน (ปิดต้นทุนผลิต+รายงานประสิทธิภาพ, ปรับต้นทุนซื้อย้อนหลัง) ยังไม่เริ่ม

## Handoff - 2026-09-06 (Claude — ปิดช่องโหว่สิทธิ์ search.* + ปิดต้นทุนผลิต/รายงานประสิทธิภาพ)
- Commit: `016f265`, `9587d7c`, `22eeff2` (ยังไม่ได้ push — sandbox นี้ไม่มีเน็ต ผู้ใช้ต้อง `git push origin main` เอง)
- ทำอะไร:
  1. `016f265` เอา `credit_limit` ลูกค้าออกจากผลลัพธ์ `/search/customers` — ตรวจแล้วว่าไม่มีหน้าไหนใช้ค่านี้จาก endpoint นี้เลย (ทุกหน้าที่ต้องใช้ credit_limit จริงดึงจาก `Customer` model ตรงๆ) ตัดออกได้โดยไม่กระทบของเดิม
  2. `9587d7c` ผูกสิทธิ์ให้ `SearchController::customers()/products()/stockBalance()` ที่เดิมเปิดให้ผู้ใช้ login แล้วทุกคนเรียกได้โดยไม่เช็คสิทธิ์เลย (ต้นเหตุจาก audit ค้างของอีก session ก่อนหน้า) — ใช้ `authorizeAny()` (OR permission ในตัว controller เอง) เพราะ endpoint พวกนี้ถูกเรียกร่วมจากหลายหน้าคนละสิทธิ์ (ขาย/จัดซื้อ/คลัง/POS) ระบบ `RoutePermissions` เดิมรองรับได้แค่ 1 permission ต่อ 1 route เท่านั้น ไล่เช็ค consumer ทุกจุด (grep ทั้ง view/controller/route('search.xxx')) ก่อนกำหนด permission set ให้แต่ละ endpoint กันตัดสิทธิ์คนที่ใช้งานจริงอยู่โดยไม่ตั้งใจ; `suppliers()/salesmen()/branches()` ปล่อยเปิดต่อ (โค้ด+ชื่อเท่านั้น ความเสี่ยงต่ำ)
  3. `22eeff2` เพิ่ม "ปิดใบสั่งผลิตด้วยมือ" (`ProductionOrder.closed_at/closed_by/close_note` + `ProductionController::closeOrder()`) แก้ปัญหาที่ใบสั่งผลิตค้างสถานะ `in_progress` ถาวรถ้าผลิตได้น้อยกว่าแผน (เดิมมีแค่ปิดอัตโนมัติตอนผลิตครบ/เกินแผนใน `ProductionReceiptService::receive()` เท่านั้น ไม่เคยมีทางปิดงานที่ขาดแผนมาก่อน) และเพิ่มหน้า "รายงานประสิทธิภาพการผลิต" (`production.efficiency`) เทียบแผน vs จริงของระบบผลิต 2 ระบบที่แยกกันและไม่เคยมีรายงานมาก่อนทั้งคู่: (ก) ใบสั่งผลิตตามสูตร - ต้นทุนตามแผนคำนวณจากสูตร x ต้นทุนเฉลี่ยวัตถุดิบปัจจุบัน (ไม่ใช่ต้นทุน ณ วันผลิตจริงเพราะระบบไม่ snapshot ต้นทุนไว้ในสูตร) เทียบต้นทุนจริงจากเอกสาร `PRODUCTION_RECEIPT` ที่ตัด FIFO จริงอยู่แล้ว (ข) งานแปรรูปชั่งน้ำหนัก - แค่รวมยอด yield/margin/ต้นทุน/มูลค่าสูญเสียที่ `StockTransformService` บันทึกไว้ต่อรอบอยู่แล้ว ไม่ได้คำนวณใหม่; ใช้สิทธิ์ `stock.manage` เดิมของ prefix `production.` ผ่าน `RoutePermissions` (ไม่ต้องเพิ่ม mapping ใหม่)
- ทดสอบ: **ยังไม่ได้รัน `php artisan test`/`migrate`/`npm run build`** — sandbox นี้ไม่มี PHP/Composer เหมือนทุกรอบก่อนหน้า ตรวจได้แค่ static analysis: อ่านโค้ด/relation/field ทุกจุดที่อ้างอิงเทียบกับ model จริงด้วย grep, เช็ค brace ทุกไฟล์ PHP สมดุลด้วย python, เช็คคู่ `@if/@endif`/`@foreach/@endforeach`/`@forelse/@endforelse` ในไฟล์ blade ใหม่/ที่แก้สมดุลครบ, เช็ค `git status --short` ก่อนแตะทุกไฟล์กันชนกับที่ Codex แก้ค้างอยู่ (ไม่มีจุดชนกันเลยในรอบนี้)
- ยังไม่ทดสอบ/ความเสี่ยง:
  - Migration ใหม่ `2026_09_06_000400_add_closure_to_production_orders_table` ยังไม่เคยรัน `php artisan migrate` เลย — ต้อง migrate ก่อนถึงจะปิดใบสั่งผลิตด้วยมือหรือเปิดหน้ารายงานประสิทธิภาพได้จริง (หน้ารายงานอ้างคอลัมน์/relation `closed_at`/`closedBy` ที่ยังไม่มีจริงในฐานข้อมูลจนกว่าจะ migrate)
  - ยังไม่เคยทดสอบกับข้อมูลจริงว่าปุ่ม "ปิดงาน" ทำงานถูกต้องกับใบสั่งผลิตที่มีอยู่จริง หรือรายงานประสิทธิภาพคำนวณตัวเลขตรงกับที่คาดไว้หรือไม่ (โดยเฉพาะเคสสูตรผลิตถูกลบ/ไม่ผูกไว้ ที่ควรขึ้น "ไม่มีสูตร" แทนต้นทุนผิด)
  - ผลกระทบจากการผูกสิทธิ์ `search.products`/`search.stock-balance`/`search.customers` ใหม่ยังไม่ได้ทดสอบกับผู้ใช้จริงทุก role — ถ้ามีหน้าจอที่ไม่อยู่ใน permission set ที่กำหนดไว้ (`sales.manage`/`purchasing.manage`/`pos.use`/`stock.manage`/`stock.request`/`masterdata.manage`) จะเจอ 403 ทันที ต้องให้ผู้ใช้ทดสอบทุกบทบาทก่อนเชื่อมั่น 100%
  - GitHub Actions "Deploy ERP" ยัง fail 100% ค้างจาก session ก่อนหน้า (secrets/vars ระดับ Environment ว่างอยู่) — ยังไม่มีคำตอบว่า production deploy จริงทำผ่านช่องทางไหน
  - Feature 4 ตามแผนเดิม (ปรับต้นทุนซื้อย้อนหลัง) ยังไม่เริ่ม
- Deploy: **ยังไม่ push/deploy ขึ้น production** ผู้ใช้ต้อง `git push origin main` เอง แล้ว `php artisan migrate` (คอลัมน์ใหม่ 3 คอลัมน์ใน `production_orders`) ก่อน ค่อย deploy ตามขั้นตอนปกติของโปรเจกต์ (backup ก่อนเสมอ)
- งานถัดไป: `git push origin main`; รัน `php artisan test` + `php artisan migrate` บนเครื่องที่มี toolchain จริง; ทดสอบปุ่มปิดงาน/หน้ารายงานประสิทธิภาพ/สิทธิ์ search.* ใหม่กับผู้ใช้จริงทุกบทบาทก่อนพึ่งพา; ตัดสินใจเรื่อง GitHub Actions deploy pipeline; Feature 4 (ปรับต้นทุนซื้อย้อนหลัง) ยังไม่เริ่ม รอคำสั่งต่อไป


## Handoff - 2026-09-06 (Claude — ปรับต้นทุนซื้อย้อนหลัง Feature 4)
- Commit: `8da5cae` (ยังไม่ได้ push — sandbox นี้ไม่มีเน็ต/SSH key เข้า GitHub ผู้ใช้ต้อง `git push origin main` เอง)
- ทำอะไร: เพิ่มฟีเจอร์ที่ 4 ตามแผนเดิม "ปรับต้นทุนซื้อย้อนหลัง" — หน้าจอเข้าจากปุ่มในใบซื้อ (purchases.show) ให้แก้ต้นทุนต่อหน่วยของ Lot ที่มาจากใบซื้อนั้น (เช่น กรอกราคาผิดตอนรับของ/ใบแจ้งหนี้จริงราคาต่างจากที่บันทึกไว้)
  - จับคู่รายการในใบซื้อกับ Lot แบบตำแหน่งต่อตำแหน่ง (seq/id ตามลำดับที่สร้างตอนบันทึกใบซื้อ) เพราะ `stock_document_items` ไม่ได้เก็บ `stock_lot_id` ย้อนกลับไว้
  - แก้เฉพาะ `stock_lots.unit_cost` (ผลกับ FIFO ตัดสต๊อกครั้งถัดไป) และ nudge `products.average_cost` ตามสัดส่วนจำนวนคงเหลือของ Lot ต่อยอดคงเหลือทั้งหมด — เป็นค่าประมาณสอดคล้องวิธี moving average เดิมของระบบ ไม่ใช่การคำนวณใหม่ทั้งหมดจาก Lot ทุกใบ (ระบบไม่มีโครงสร้างรองรับการ replay ธุรกรรมทั้งหมด)
  - **ตั้งใจไม่แตะ** `documents.total_amount`/`stock_document_items.unit_cost`/`supplier_ledger`/GL ที่โพสต์ไปแล้วของใบซื้อเดิมเลย และ**ไม่ย้อนแก้ต้นทุนขาย/COGS**ของจำนวนที่ตัดสต๊อกออกไปแล้ว (ตามกฎห้ามแก้ยอดขายย้อนหลัง) — เก็บมูลค่าผลต่างส่วนที่ตัดไปแล้วไว้ในตารางใหม่ `purchase_cost_adjustments` (audit trail แบบ immutable ไม่มี updated_at) ให้บัญชีพิจารณาปรับผ่าน journal แยกเอง
  - เคารพงวดที่ปิดต้นทุนแล้วผ่าน `InventoryCostCloseGuard::assertOpen()` (เดิมมีแค่ observer ผูกอัตโนมัติกับการสร้าง `StockMovement` เท่านั้น ฟีเจอร์นี้ไม่สร้าง movement เพราะไม่มีการเคลื่อนไหวจำนวน จึงต้องเรียก guard เองตรงๆ ในเซอร์วิส)
  - จำกัดสิทธิ์ด้วย `inventory.cost.close` (อยู่ใน `NON_BYPASS_PERMISSIONS` อยู่แล้ว บล็อกแม้ admin ต้องได้รับมอบสิทธิ์ชัดเจนก่อน) เพิ่ม route permission mapping `purchases.cost-adjustments.` แยกจาก `purchases.` เดิมที่ใช้แค่ `purchasing.manage`
- ทดสอบ: **ยังไม่ได้รัน `php artisan test`/`migrate`** — sandbox นี้ไม่มี PHP/Composer เหมือนทุกรอบก่อนหน้า ตรวจได้แค่ static analysis: grep เทียบ field/relation ทุกจุดกับ model จริง (`StockLot`, `Product`, `StockBalance`, `Document`, `DecimalMath`), เช็ค brace ทุกไฟล์ PHP สมดุลด้วย python, เช็คคู่ `@if/@endif`/`@foreach/@endforeach` ในไฟล์ blade สมดุลครบ, เช็ค `git status --short` ก่อนแตะทุกไฟล์กันชนกับที่ Codex แก้ค้างอยู่ (ไม่มีจุดชนกันเลยในรอบนี้)
- ยังไม่ทดสอบ/ความเสี่ยง (สำคัญมาก เพราะฟีเจอร์นี้กระทบมูลค่าสต๊อกโดยตรง):
  - Migration ใหม่ `2026_09_06_000500_create_purchase_cost_adjustments_table` ยังไม่เคยรัน `php artisan migrate` เลย
  - สูตร nudge `average_cost` เป็น**ค่าประมาณ**ไม่ใช่การคำนวณที่แม่นยำ 100% สำหรับระบบ moving average (อธิบายเหตุผล/ข้อจำกัดไว้ละเอียดในคอมเมนต์ `PurchaseCostAdjustmentService`) — ควรให้ผู้มีความรู้บัญชี/ต้นทุนตรวจทานตรรกะนี้กับเคสจริงก่อนใช้งานจริงกับใบซื้อที่มีมูลค่าสูง โดยเฉพาะเคสที่มีการซื้อ/ขายสินค้าตัวเดียวกันหลายครั้งหลังใบซื้อที่จะปรับ
  - ยังไม่เคยทดสอบเคสที่จำนวนรายการในใบซื้อกับจำนวน Lot ไม่ตรงกัน (โค้ดโยน RuntimeException บล็อกไว้ แต่ยังไม่เคยเจอเคสจริงว่าเกิดขึ้นได้ในระบบหรือไม่)
  - ยังไม่ได้ทดสอบร่วมกับ `InventoryCostCloseGuard` จริง (ต้องมีข้อมูล `inventory_cost_close_periods` ที่ปิดจริงถึงจะยืนยันว่าบล็อกได้ถูกต้อง)
  - GitHub Actions "Deploy ERP" ยัง fail 100% ค้างจาก session ก่อนหน้า — ยังไม่มีคำตอบว่า production deploy จริงทำผ่านช่องทางไหน
- Deploy: **ยังไม่ push/deploy ขึ้น production** ผู้ใช้ต้อง `git push origin main` เอง แล้ว `php artisan migrate` ก่อน ค่อย deploy ตามขั้นตอนปกติ (backup ก่อนเสมอ) — แนะนำให้ทดสอบฟีเจอร์นี้กับใบซื้อทดสอบในสภาพแวดล้อม staging ก่อนใช้กับข้อมูลจริงเป็นพิเศษ เพราะกระทบมูลค่าสต๊อก
- งานถัดไป: `git push origin main`; รัน `php artisan migrate` + `php artisan test` บนเครื่องที่มี toolchain จริง; ให้ผู้มีความรู้บัญชีตรวจทานตรรกะ nudge average_cost กับเคสจริงก่อนเปิดใช้งานกับผู้ใช้ทั่วไป; Feature 1-4 ตามแผนเดิมครบแล้วทั้งหมด รอผู้ใช้ตรวจสอบและทดสอบก่อนใช้งานจริง

## Handoff - 2026-09-06 (Claude — คู่มือใช้งานแต่ละหน้าจอ ทำหน้าที่อะไร กดอะไรได้บ้าง)
- Commit: `8ca7772` (ยังไม่ได้ push — sandbox นี้ไม่มีเน็ต/SSH key เข้า GitHub ผู้ใช้ต้อง `git push origin main` เอง)
- ทำอะไร: ผู้ใช้ขอ "คู่มือแต่ละ module ทำหน้าที่อะไร กดอะไรบ้าง" — พบว่าระบบมีหน้าคู่มือ "คู่มือ PopStar 4M" (`core-modules.index` ผ่าน `ManualController`) อยู่แล้ว แต่เนื้อหาเดิม (`pillars()`) เน้นสายข้อมูลเข้า-ออกระหว่างโปรแกรม ไม่ใช่ระดับปุ่ม/การกระทำ จึงเพิ่มเมธอดใหม่ `moduleGuide()` เสริมเข้าไปแทนที่จะสร้างหน้าคู่มือแยกใหม่ (ตามหลักใช้ของเดิมที่มีอยู่แล้ว)
  - ไล่อ่าน `routes/web.php` ทุก route group + Controller ที่เกี่ยวข้องจริง (เขียนสคริปต์ python แกะ `Route::prefix()->name()->group()` ทั้งไฟล์เพื่อให้ได้ mapping เมนู → controller → action ที่แม่นยำ ไม่เดาเอาจากชื่อเมนู)
  - จัดกลุ่มตามเมนูจริงใน `App\Support\ErpMenu` ทั้ง 9 หมวด ครบทุกเมนู (~65 รายการ) — แต่ละเมนูมี "ทำหน้าที่อะไร" (1 ประโยคสั้น) และ "กดอะไรได้บ้าง" (bullet list อ้างอิงจากชื่อ method จริงในคอนโทรลเลอร์ เช่น store=เพิ่ม, approve/reject=อนุมัติ/ไม่อนุมัติ)
  - รวมฟีเจอร์ใหม่ที่เพิ่งเพิ่มเข้าระบบในรอบนี้ไว้ในคู่มือด้วย: แนะนำเติมสินค้าสาขา, ตรวจรับสินค้าโอนย้ายด้วยสแกน, ปิดใบสั่งผลิตด้วยมือ, รายงานประสิทธิภาพผลิต, ปรับต้นทุนซื้อย้อนหลัง
  - เพิ่ม accordion ใหม่ในหน้า `core-modules/index.blade.php` (ใช้ pattern เดียวกับ "คู่มือควบคุมระบบ" เดิมที่มีอยู่แล้วในหน้านี้ - CSS class เดิมทั้งหมด ไม่เพิ่มไลบรารีใหม่) แต่ละเมนูมีปุ่ม "เปิด" ที่ซ่อน/แสดงตามสิทธิ์จริงของผู้ใช้ (ใช้ `$routeAccess` closure เดิมของหน้านี้ที่มีอยู่แล้ว)
- ทดสอบ: **ยังไม่ได้เปิดดูจริงในเบราว์เซอร์** เพราะ sandbox นี้ไม่มี PHP ให้รัน server ทดสอบเหมือนทุกรอบก่อนหน้า ตรวจได้แค่ static analysis: เช็ค brace/bracket/paren สมดุลทั้งไฟล์ PHP ด้วย python, เช็คคู่ `@if/@endif`/`@foreach/@endforeach`/`<div>/</div>` ในไฟล์ blade สมดุลครบ, ตรวจว่าทุก route name ที่ใช้ใน `moduleGuide()` เป็น route ที่ไม่ต้องมี parameter (ตรงกับที่ `ErpMenu.php` ใช้อยู่แล้วทุกตัว จึงไม่น่าเกิด `route()` error เวลาสร้างลิงก์)
- ยังไม่ทดสอบ/ความเสี่ยง:
  - ยังไม่เคยเห็นหน้าตาจริงว่า accordion ใหม่ render สวยงามถูกต้องหรือไม่ (โดยเฉพาะบนมือถือ/จอเล็ก) ก่อนใช้งานจริงควรเปิดหน้า "คู่มือ PopStar 4M" ดูด้วยตาเปล่าก่อน
  - เนื้อหา "ทำหน้าที่อะไร/กดอะไรได้บ้าง" เขียนจากการอ่านโค้ด (route/controller method names) ไม่ใช่จากการนั่งดูหน้าจอจริงทีละหน้า อาจมีบางจุดที่ปุ่มจริงบนหน้าเว็บใช้คำเรียกไม่ตรงกับที่เขียนในคู่มือเป๊ะๆ ควรให้ผู้ใช้งานจริงช่วยตรวจทานเทียบกับหน้าจอจริงอย่างน้อยรอบแรก
  - เมนูบางตัว (เช่น settings.index ที่รวมหลาย sub-controller) เขียนสรุปรวมเป็นก้อนเดียว อาจไม่ละเอียดเท่าที่ผู้ใช้บางคนต้องการ
- Deploy: **ยังไม่ push/deploy** ผู้ใช้ต้อง `git push origin main` เอง (ไม่ต้อง migrate เพิ่มเพราะรอบนี้ไม่มีการแก้ฐานข้อมูล เป็นแค่เนื้อหาคู่มือ)
- งานถัดไป: `git push origin main`; เปิดหน้า "คู่มือ PopStar 4M" ดูจริงแล้วให้ feedback ว่าอยากได้ระดับความละเอียดเพิ่ม/ลดตรงไหน; ยังค้างจากรอบก่อนหน้าเหมือนเดิม: `php artisan migrate` (migration สะสม 5 ตัวจาก Feature 1-4), `php artisan test`, ตัดสินใจเรื่อง GitHub Actions deploy pipeline และ account lockout

## Handoff - 2026-09-06 (Claude — แก้ 2 บั๊กที่ผลเทสจริงจับได้หลัง push+migrate)
- Commit: `763070f` (ยังไม่ได้ push — ผู้ใช้รัน push-migrate-test.sh ไปแล้วรอบหนึ่งก่อนหน้านี้ commit นี้เป็นของใหม่ที่ commit ทีหลัง ต้อง `git push origin main` เพิ่มอีกครั้ง)
- บริบท: ผู้ใช้รัน `push-migrate-test.sh` บนเครื่องจริงสำเร็จ (push ขึ้น origin/main แล้ว, migrate 5 migration ผ่านแล้ว) แล้วส่งผล `php artisan test` จริงมาให้ดู: **4 failed, 6 incomplete, 1 skipped, 410 passed** — นี่คือรอบแรกที่ได้เห็นผลเทสจริงของงาน Feature 1-4 ทั้งหมดในรอบนี้ (ก่อนหน้านี้ตรวจได้แค่ static analysis เพราะ sandbox ไม่มี PHP)
- ทำอะไร: ไล่ดู 3 ใน 4 เคสที่ fail (ผู้ใช้ส่งภาพมาไม่ครบทั้ง 4) พบว่าเป็นบั๊กจริงที่เกิดจากงานของ session นี้เอง 2 จุด:
  1. `ErpResetTransactionsTest` fail ทั้ง 3 เคส (clears transactions / dry run / rollback message) — สาเหตุ: ตาราง `purchase_cost_adjustments` ใหม่จาก Feature 4 มี FK ไปที่ `documents`/`stock_lots` (อยู่ใน whitelist ของ `ErpResetTransactions::TRANSACTIONAL`) แต่ตัวมันเองไม่ได้อยู่ใน whitelist ทำให้ `foreignKeysFromOutsideWhitelist()` มองว่าเป็น "ตารางนอก whitelist ที่อ้างถึงตารางที่จะล้าง" แล้วบล็อกคำสั่งทั้งหมด (exit 1) ทุกโหมดรวม `--dry-run` ด้วย — แก้โดยเพิ่ม `purchase_cost_adjustments` เข้า `TRANSACTIONAL` (เป็นข้อมูลธุรกรรมที่ควรล้างตอน reset UAT เหมือนตารางอื่น)
  2. `BookingSalesAreaTest::test_booking_shows_and_enforces_available_stock_after_reservations` — สาเหตุ: สร้าง user ทดสอบโดยไม่มีสิทธิ์เลยแล้วเรียก `search.products` ตรง ๆ, `withoutMiddleware(ErpAuthorize::class)` ปิดแค่ route middleware แต่ `authorizeAny()` ที่ผูกเข้า `SearchController::products()` ใน commit `9587d7c` ของรอบก่อนหน้าเช็คสิทธิ์เองในตัว controller แยกต่างหาก จึงได้ 403 — แก้เทสให้สร้าง Role+Permission `sales.manage` ให้ user ก่อนเรียก (จำลองสิทธิ์จริงที่ผู้ใช้หน้าจองต้องมีอยู่แล้วตาม `RoutePermissions: 'bookings.' => 'sales.manage'`) แทนที่จะลดสิทธิ์การเช็คหรือเปิดกว้างขึ้น
- ทดสอบ: เช็ค brace/paren/bracket สมดุลด้วย python (sandbox นี้ไม่มี PHP เหมือนเดิม) และ `git status --short` ก่อนแตะไฟล์ (ไม่มีจุดชนกับ Codex) — **ยังไม่ได้รัน `php artisan test` ซ้ำเพื่อยืนยันว่าแก้ผ่านจริง** ต้องรอผู้ใช้รันอีกรอบ
- ยังไม่ทดสอบ/ความเสี่ยง:
  - เคสที่ 4 ใน "4 failed" (ภาพแรกที่ผู้ใช้ส่งมา ตัดที่ `BookingSalesAreaTest.php:220` แต่ไม่เห็นหัว `FAILED` เพราะภาพตัดตอนบน) ยังไม่ยืนยันว่าเป็นเคสเดียวกับข้อ 2 ที่แก้ไปแล้วหรือเป็นคนละเคส — ต้องรอผลเทสรอบใหม่
  - ยังไม่ได้ดู 6 เคส incomplete และ 1 เคส skipped ว่าเกี่ยวข้องกับงานรอบนี้หรือเป็นของเดิมอยู่แล้ว (ผู้ใช้ไม่ได้ส่งรายละเอียดมาให้)
  - ยังไม่ได้ตรวจว่ามีจุดอื่นที่ใช้ pattern เดียวกับ `ErpResetTransactions::TRANSACTIONAL` (เช่น สคริปต์ backup/restore อื่น ๆ) ที่อาจลืมเพิ่ม `purchase_cost_adjustments` เหมือนกัน
- Deploy: ต้อง `git push origin main` เพิ่มอีกครั้ง (commit `763070f` ใหม่กว่ารอบที่ push ไปแล้ว) ไม่ต้อง migrate เพิ่ม (ไม่มี migration ใหม่ในรอบนี้)
- งานถัดไป: `git push origin main`; รัน `php artisan test` ซ้ำอีกรอบแล้วส่งผลมาดูว่าเหลือ fail กี่เคสและเป็นเคสไหนบ้าง (โดยเฉพาะเคสที่ 4 ที่ยังไม่ชัดเจน + 6 incomplete + 1 skipped); ที่เหลือค้างเหมือนเดิม: ตัดสินใจเรื่อง GitHub Actions deploy pipeline และ account lockout

## Handoff - 2026-09-06 (Claude — ปิดรอบ Feature 1-4: test ผ่านครบหลังแก้ 3 บั๊ก whitelist)
- Commit: `6f7a8d9` (push แล้ว — ผู้ใช้ยืนยันผลเทสหลัง push+migrate+test บนเครื่องจริงครบ 3 รอบ)
- ผลเทสสุดท้ายจากผู้ใช้: **0 failed, 414 passed (3196 assertions), 6 incomplete, 1 skipped** — ผ่านครบ ไม่มี fail เหลือ
  - incomplete 6 เคสเป็นของ `ErpStructuralGapsTest` (ตั้งใจเขียนไว้บันทึกช่องว่างที่ยังไม่แก้ ไม่ใช่บั๊ก) และ skipped 1 เคสเป็นของ `ReportSmokeTest` (รันได้เฉพาะ PostgreSQL เครื่องผู้ใช้ทดสอบด้วย SQLite) — ทั้งสองกลุ่มไม่เกี่ยวกับงานรอบนี้เลย ตรวจแล้วว่าเป็นของเดิม
- สรุปที่แก้เพิ่มจากผลเทสจริงรอบนี้ (ต่อจาก `763070f`): พบว่า `stock_transfer_receipts`/`stock_transfer_receipt_items` (จาก migration `2026_09_06_000300` ของรอบก่อนหน้า Feature 3-4) ก็ไม่ได้อยู่ใน `ErpResetTransactions::TRANSACTIONAL` เหมือนกัน (มี FK ไปที่ `documents`) ทำให้เทส "a failure midway rolls everything back" fail ด้วยสาเหตุเดียวกับ `purchase_cost_adjustments` ก่อนหน้า — เพิ่มเข้า whitelist แล้ว (`6f7a8d9`) พร้อมไล่ตรวจ FK ทุกจุดในทุก migration ของทั้งโปรเจกต์ด้วยสคริปต์ python ยืนยันว่าไม่มีตารางไหนหลุด whitelist แบบนี้อีก
- สถานะ Feature 1-4 ทั้งหมด: **เสร็จ + push + migrate + test ผ่านครบแล้ว** พร้อมใช้งาน แต่ยังต้องการการตรวจทานเพิ่มก่อนใช้งานจริงเต็มรูปแบบ (ดูหัวข้อถัดไป)
- ยังไม่ทดสอบ/ความเสี่ยง (ของเดิมที่ยังค้างอยู่ ไม่เกี่ยวกับบั๊กที่เพิ่งแก้):
  - ยังไม่เคยทดสอบ UI จริงของปุ่ม "ปิดงาน", หน้ารายงานประสิทธิภาพผลิต, หน้าปรับต้นทุนซื้อย้อนหลัง, หน้าคู่มือ PopStar 4M (accordion ใหม่) กับข้อมูลจริงในเบราว์เซอร์
  - สูตร nudge `average_cost` ใน Feature 4 เป็นค่าประมาณ ควรให้ผู้มีความรู้บัญชีตรวจทานก่อนใช้กับใบซื้อมูลค่าสูง
  - สิทธิ์ `search.*` ใหม่ (`authorizeAny` ใน `SearchController`) ผ่านเทสแล้วแต่ยังไม่ได้ทดสอบกับผู้ใช้จริงทุก role ในระบบ (เทสอัตโนมัติครอบคลุมแค่เคสที่เขียนไว้)
  - GitHub Actions "Deploy ERP" ยัง fail ค้างจาก session ก่อนหน้า (secrets/vars ว่าง) — ยังไม่มีคำตอบเรื่อง production deploy
  - ยังไม่มี account lockout ถาวร (ทางเลือกเชิงออกแบบ รอเจ้าของโปรเจกต์ตัดสินใจ)
- งานถัดไป: `git push origin main` (commit เอกสารนี้), ทดสอบ UI ฟีเจอร์ใหม่ทั้งหมดกับผู้ใช้จริงก่อนพึ่งพา 100%, ให้ผู้มีความรู้บัญชีตรวจทาน Feature 4, ทดสอบสิทธิ์ search.* กับผู้ใช้ทุก role, ตัดสินใจเรื่อง deploy pipeline และ account lockout — ไม่มีงานเขียนโค้ดใหม่ค้างจากแผนเดิมแล้ว รอคำสั่งต่อไป
## Handoff - 2026-09-09
- Commit: `497f213` และงานเปลี่ยนตัวสแกนรอ commit
- ทำอะไร: เพิ่ม flow คลังมือถือสำหรับนับสต๊อกแบบ draft: เปิดรอบนับ partial, สแกน QR/บาร์โค้ด, แสดงยอดระบบ, กรอกยอดจริงและบันทึกทีละรายการ; เพิ่ม endpoint ที่ใช้ StockCountService เดิม และเปลี่ยนกล้องเป็น ZXing Browser (`@zxing/browser`, MIT) รองรับ QR/EAN และ 1D/2D หลายแบบ
- ทดสอบ: `php artisan route:list --name=wh.stock-counts --no-ansi` ผ่าน; `php artisan test --compact` ผ่าน 419/422 โดยมี 2 เคสเดิมใน `PosPaymentValidatorTest` ล้มเหลวเพราะข้อความ error ถูกเปลี่ยนจากงานก่อนหน้า
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ทดสอบกล้องจริงบนมือถือและยังใช้ CDN ของ html5-qrcode; ยังไม่ได้ deploy production
- Deploy: ยังไม่ deploy
- งานถัดไป: ติดตั้ง bundle ของ html5-qrcode ภายในโปรเจกต์แทน CDN หากต้องรองรับ offline/PWA และทดสอบ flow ด้วยข้อมูลสาขาจริง
## Handoff - 2026-09-10
- Commit: `a70aaf5`
- ทำอะไร: เพิ่มโมดูลบอร์ดขนส่ง `/fleet/board` ผูกใบจอง delivery กับรถและสถานะใบจอง/ขึ้นรถ/กำลังขนส่ง/ส่งแล้ว/รับเงินแล้ว/ยกเลิก พร้อมบันทึกเงินสดหรือโอน จำนวนเงิน และเลขบัญชีท้าย 4 หลัก; เก็บ `transport_jobs` เป็นประวัติถาวรและไม่รวมใน reset transactions
- ทดสอบ: `php artisan test --compact` ผ่าน 421/422, `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ deploy production; งานขนส่งเก่าที่ไม่มี job จะถูกสร้างเมื่อเปิดบอร์ดครั้งแรก
- Deploy: ยังไม่ deploy
- งานถัดไป: deploy migration และทดสอบบอร์ดกับใบจองจริง
# Handoff — 2026-09-10 (Codex Fleet report)

## Commit
`d4e9a31`

## ทำอะไรไป
- เพิ่ม route และหน้า `fleet/report` สำหรับกรองช่วงวันที่/รถ และสรุประยะทาง น้ำมัน ค่าน้ำมัน ค่าซ่อม และค่าใช้จ่ายต่อกิโลเมตรแยกรถ
- ปรับการบันทึกการวิ่งและซ่อมให้ปฏิเสธเลขไมล์ที่น้อยกว่าเลขไมล์ปัจจุบันของรถ
- เพิ่มลิงก์เข้ารายงานจากหน้าจัดการรถ

## ทดสอบไปแล้วแค่ไหน
- `php artisan test --compact` ผ่าน 421 tests, 1 skipped, 6 incomplete, 3,217 assertions
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- deploy production แล้วผ่าน GitHub Actions run `34447570421`
- รายงานคำนวณจากข้อมูลการวิ่ง/ซ่อมที่มีอยู่ ยังไม่ลงบัญชีค่าใช้จ่ายอัตโนมัติ
# Handoff — 2026-09-10 (Codex Transport driver flow)

## Commit
`2ca6ec7`

## ทำอะไรไป
- เพิ่มหน้าคนขับมือถือที่ `/fleet/driver` สำหรับเลือกงานและเปลี่ยนสถานะ ขึ้นรถแล้ว → เริ่มส่งของ → ส่งสำเร็จ
- เพิ่มลิงก์จากบอร์ดขนส่งไปหน้าคนขับ
- ป้องกันปุ่มสถานะที่ไม่ถูกลำดับและปิดการแก้ไขเมื่อส่งสำเร็จ

## ทดสอบไปแล้วแค่ไหน
- `php artisan test --compact` ผ่าน 421 tests, 1 skipped, 6 incomplete, 3,221 assertions
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- deploy production แล้วผ่าน GitHub Actions run `34450358978`
- ใบขึ้นของแบบตรวจมี/ไม่มีและแก้จำนวนยังเป็นงานถัดไป
# Handoff — 2026-09-10 (Codex transport load sheet)

## Commit
pending

## ทำอะไรไป
- เพิ่ม `transport_load_items` สำหรับใบขึ้นของ ผูกกับรายการสินค้าในใบจอง พร้อมสถานะมีครบ/มีบางส่วน/ไม่มี และจำนวนขึ้นรถจริง
- เพิ่มหน้า `/fleet/load-sheet/{booking}` สำหรับตรวจ แก้จำนวน และพิมพ์ใบส่งของ
- เพิ่ม endpoint บันทึกใบขึ้นของและป้องกันจำนวนส่งเกินจำนวนในใบจอง
- เพิ่ม migration table ใบขึ้นของในรายการ reset transactions

## ทดสอบไปแล้วแค่ไหน
- `php artisan test --compact` ผ่าน 421 tests, 1 skipped, 6 incomplete, 3,226 assertions
- `php artisan test tests/Feature/ErpResetTransactionsTest.php --compact` ผ่าน 8 tests / 40 assertions
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้ deploy production รอบนี้
- ยังไม่ได้บังคับให้สถานะขึ้นรถต้องผ่านการบันทึกใบขึ้นของครบทุกบรรทัด; ควรเพิ่มเป็น policy ก่อนเปิดใช้งานจริง
# Handoff — 2026-09-10 (Codex transport flow guard)

## Commit
pending

## ทำอะไรไป
- เพิ่มการตรวจลำดับสถานะขนส่ง ไม่ให้ข้ามจากใบจองไปส่งสำเร็จโดยตรง
- บังคับให้บันทึกใบขึ้นของครบก่อนเปลี่ยนเป็นขึ้นรถ
- บังคับสินค้าที่ระบุว่าไม่มีต้องมีจำนวนขึ้นรถเป็นศูนย์
- ป้องกันจำนวนขึ้นรถเกินจำนวนในใบจอง

## ทดสอบไปแล้วแค่ไหน
- `php artisan test --compact` ผ่าน 421 tests, 1 skipped, 6 incomplete, 3,226 assertions

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้ deploy production รอบนี้
- การตัดสต๊อกเกิดตอนแปลงใบจองเป็นใบขายตาม flow เดิม จึงไม่ตัดซ้ำตอนใบขึ้นของ
# Handoff — 2026-09-10 (Codex access revocation)

## Commit
pending

## ทำอะไรไป
- แก้การแก้ไขผู้ใช้ให้ถอนสิทธิ์สาขาที่เอาออกจากฟอร์มจริง โดยปิด `user_branch_roles` และกำหนดวันสิ้นสุด
- ปรับคำอธิบายหน้า Users ให้ชัดว่าสาขาที่เอาออกจะถูกปิดสิทธิ์
- เพิ่มเทสต์ยืนยันการถอนสิทธิ์สาขาเสริม

## ทดสอบไปแล้วแค่ไหน
- `php artisan test --compact` ผ่าน 422 tests, 1 skipped, 6 incomplete, 3,230 assertions
- UserManagementTest ผ่าน 9 tests / 59 assertions
- `php artisan view:cache` และ `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้ deploy production รอบนี้
- สิทธิ์ระดับ role และ branch access มีอยู่แล้ว; ควรทำ UAT ด้วยบัญชีจริงของแต่ละแผนกก่อนเปิดใช้งานเต็มรูปแบบ
# Handoff — 2026-09-10 (Codex reset transport dependency)

## Commit
pending

## ทำอะไรไป
- แก้คำสั่ง reset ให้ลบ `transport_jobs` พร้อมเอกสารที่อ้างถึง ไม่ทิ้ง foreign key ข้าม whitelist
- ยืนยันว่าคำสั่ง production รอบแรก rollback และไม่มีข้อมูลถูกลบ

## ทดสอบไปแล้วแค่ไหน
- `ErpResetTransactionsTest` ผ่าน 8 tests / 40 assertions
- `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- ต้อง deploy commit นี้ก่อนจึงจะรันล้าง production จริงได้
- backup production เดิม `erp-db-20260910-152534.sql.gz` ยังพร้อมกู้คืน
# Handoff — 2026-09-10 (Production transaction reset)

## Commit
`2704379`

## ทำอะไรไป
- แก้และ deploy คำสั่ง reset ให้ลบ `transport_jobs` พร้อมเอกสารที่อ้างถึง
- สำรอง production ก่อนล้าง: `erp-db-20260910-152534.sql.gz` checksum ผ่าน
- ล้างธุรกรรม production ตามที่ยืนยัน: 977 แถวจาก 74 ตาราง และตั้ง `stock_balances` 2,527 แถวเป็นศูนย์

## ทดสอบไปแล้วแค่ไหน
- Production `erp:health` ผ่าน database, migration, backup, sales-GL, storage และ queue
- หลังล้าง: products 5,280, users 114, employees 107, documents 0, receipts 0, transport_jobs 0

## ความเสี่ยง/งานถัดไป
- ข้อมูลธุรกรรมเดิมกู้ได้จาก backup ที่ระบุเท่านั้น
- ลูกค้า สาขา สิทธิ์ และข้อมูลระบบยังคงอยู่เพื่อให้ระบบทำงานได้
# Handoff - 2026-09-19 (document approval lifecycle foundation)
- Commit: `038118d`
- ทำอะไร: เพิ่มคอลัมน์และ model relations สำหรับส่งตรวจ/อนุมัติเอกสาร, เพิ่ม `DocumentLifecycleService` และ endpoint submit/approve/reject พร้อมกันผู้ส่งอนุมัติเอกสารตัวเองไม่ได้; migration รองรับ SQLite view `sales_postings` และ PostgreSQL
- ทดสอบ: `php artisan test tests/Feature/ErpStructuralGapsTest.php` ผ่าน 7 tests / 26 assertions (ยังมี incomplete 6 รายการตามช่องว่างที่ประกาศไว้); `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่มี UI ปุ่มในแต่ละหน้าเอกสาร และ service การสร้างใบขายเดิมยังสร้างเป็น `active` ทันที จึงยังไม่ถือว่า approval flow เสร็จสมบูรณ์; ยังไม่ deploy production
- งานถัดไป: ผูกปุ่ม/หน้าจอเอกสารกับ lifecycle และกำหนดกติกาการตัด stock/ลง GL ก่อนเปิดใช้จริง
# Handoff - 2026-09-19 (document lifecycle UI)
- Commit: `82df0a4`
- ทำอะไร: เพิ่มปุ่มส่งตรวจ/อนุมัติ/ตีกลับในหน้ารายละเอียดใบขายและใบขายสด เชื่อม endpoint lifecycle และแสดงสถานะ/เหตุผลการอนุมัติ
- ทดสอบ: `php artisan view:cache` ผ่าน; `php artisan test tests/Feature/ErpStructuralGapsTest.php` ผ่าน 7 tests / 26 assertions; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่เปิดให้ service สร้างใบขายเป็น draft เพราะต้องกำหนดกติกาตัดสต๊อก/GL และทดสอบกับ flow POS ก่อน; ยังไม่ deploy รอบนี้
- งานถัดไป: เพิ่ม feature tests ของ lifecycle และกำหนด transition สำหรับเอกสารแต่ละประเภทก่อนเปิดใช้งานจริง

# Handoff - 2026-09-19 (POS seller selection without PIN)
- Commit: `9e2a511`
- ทำอะไร: เปลี่ยน POS Python จากหน้าล็อกอิน/PIN เป็นเลือกชื่อคนขายอย่างเดียว แล้วเปิดกะ → ขาย → ปิดกะได้ตาม flow เดิม; online ผูกชื่อกับ Device Token และ offline ใช้รายชื่อที่ sync ไว้; ตั้ง audit passwordless เป็น `cashier_selected`; คง Local IT PIN ไว้เฉพาะการตั้งค่าเครื่อง
- ทดสอบ: Python POS `python3 -m unittest discover -s tests` ผ่าน 174 tests; Laravel `php artisan test --compact` ผ่าน 422 tests, 1 skipped, 6 incomplete, 3,241 assertions; focused POS identity/device 19 tests / 51 assertions; Python AST syntax check และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: Mac เครื่องนี้ไม่มี PySide6/PyInstaller จึงสร้าง Windows `.exe` ในเครื่องไม่ได้; GitHub Actions run `35429997668` ผ่านครบและสร้าง artifact `PopCentral-POS-UAT-0.1.0-dev` แล้ว; production ต้องเปิดโหมดด้วย `php artisan pos:passwordless enable` ก่อน และต้องทำ Windows/hardware UAT จริง
- Deploy: ยังไม่ deploy ERP และยังไม่เปลี่ยนค่า production
- งานถัดไป: push commit นี้และ commit handoff, รอ/ตรวจ GitHub Actions Windows installer, จากนั้นติดตั้ง UAT แล้วทดสอบเลือกชื่อคนขาย เปิดกะ ขายเงินสด 1 ใบ ปิดกะ และตรวจ receipt/ยอด ERP

# Handoff - 2026-09-19 (POS passwordless production deploy)
- Commit: `63d37eb`
- ทำอะไร: deploy POS รุ่นเลือกชื่อคนขายโดยไม่ใช้ login/PIN ไป production ผ่าน GitHub Actions run `35430375079`; อัปโหลด release, ติดตั้ง dependencies, migrate, clear/cache Laravel และนำระบบกลับ live
- ผลตรวจ production: `erp:health` ผ่าน database, migration, backup, sales-GL, storage และ queue; migration เป็นปัจจุบัน และ workflow test/build ผ่าน
- ยังไม่เปลี่ยนค่า production setting `pos_passwordless_login`; ต้องรัน `php artisan pos:passwordless enable` บน production ก่อนใช้งาน flow เลือกชื่อแบบไม่ใช้ PIN
- งานถัดไป: เปิด setting ตามคำสั่งเจ้าของระบบ แล้วทำ Windows/hardware UAT: เลือกชื่อคนขาย → เปิดกะ → ขายเงินสด 1 ใบ → ปิดกะ → ตรวจ receipt/ยอด ERP

# Handoff - 2026-09-19 (POS installer published on web)
- Commit/source: `main` หลัง `ab439c7`
- ทำอะไร: สร้างและอัปโหลด Windows POS รุ่นใหม่ผ่าน GitHub Actions run `35431977569`; เว็บเลือกไฟล์ `PopCentral-POS-UAT-0.6.17-setup.exe` รุ่นใหม่แล้ว ขนาด 174,653,534 ไบต์
- ตรวจจริง: controller production เลือกไฟล์ `0.6.17`; `https://popstarcenter.com/download/python-pos` ตอบ HTTP 200 และ Content-Type เป็น Windows executable
- หมายเหตุ: เดิม publish job รายงานล้มเหลวเฉพาะ health-check เพราะใช้ HTTP raw IP ซึ่ง Nginx ปฏิเสธ; ปรับ workflow ให้ตรวจโดเมน HTTPS จริงแล้ว
- งานถัดไป: ทดสอบดาวน์โหลด/ติดตั้งบน Windows และเปิด `pos_passwordless_login` ด้วย `php artisan pos:passwordless enable` ก่อน UAT flow เลือกชื่อคนขาย

# Handoff - 2026-09-19 (portal and POS entry-point)
- Commit: pending
- ทำอะไร: ปรับหน้า `popstarcenter.com` ให้เป็นศูนย์รวมระบบมาตรฐาน และเปลี่ยนการ์ด POS เป็นลิงก์ดาวน์โหลด PopCentral POS Python สำหรับเครื่องแคชเชียร์ แทนการอ้างถึง Web POS ที่ไม่มีใช้งานจริง; เมื่อเข้า root ผ่าน `pos.popstarcenter.com` ให้ redirect ไปหน้าดาวน์โหลด POS
- ทดสอบ: `php artisan view:cache` ผ่าน; route list ยืนยัน root route; `php artisan test tests/Feature/AppLauncherTest.php --compact` ผ่าน 8 tests / 38 assertions; `git diff --check` ผ่าน
- Deploy: ยังไม่ deploy production รอบนี้ รอคำสั่ง deploy โดยตรง
- งานถัดไป: หลังเจ้าของยืนยัน deploy ให้ backup production แล้ว deployเฉพาะ `routes/web.php` และ `resources/views/portal.blade.php`, clear/cache และรัน `erp:health`; ตรวจลิงก์ดาวน์โหลดบนโดเมนจริง

# Handoff - 2026-09-20 (public portal and passwordless POS live)
- Commit: `af876fc`
- ทำอะไร: deploy public portal/POS download entry และแก้ smoke test ให้ root public portal ไม่คาดหวัง redirect ไป login; หน้าเว็บแยก POS download ออกจากการ์ดและลบ JetTime HR แล้ว
- Deploy: GitHub Actions run `35434385619` ผ่านครบ; production migration/cache/health ผ่าน
- Production setting: รัน `php artisan pos:passwordless enable` แล้ว ตรวจค่า `pos_passwordless_login` ได้ `1`; การเลือกชื่อคนขายไม่ต้องใช้ PIN และยังจำกัดตาม Device Token กับสาขา
- ทดสอบ: Laravel `php artisan test --compact` ผ่าน 422 tests, 1 skipped, 6 incomplete, 3,241 assertions; ตรวจ live `popstarcenter.com` พบ POS download bar และไม่พบ JetTime HR; download endpoint ตอบ HTTP 200
- ความเสี่ยง/งานถัดไป: ต้องทำ Windows/hardware UAT จริง: เลือกชื่อคนขาย → เปิดกะ → ขายเงินสด 1 ใบ → พิมพ์ใบเสร็จ 80 มม. → ปิดกะ → ตรวจ receipt/ยอด ERP

# Handoff - 2026-09-20 (browser POS prototype)
- Commit: `6e25698`
- ทำอะไร: เปลี่ยน `pos.popstarcenter.com` จากหน้าดาวน์โหลดเป็นหน้า Web POS สาธารณะสำหรับเครื่องที่มี Device Token; ใช้ API POS เดิมสำหรับ ping, เลือกคนขายแบบไม่ใช้ login/PIN, เปิดกะ, โหลดสินค้า, ขายเงินสดหรือโอน, ออกใบเสร็จ และปิดกะ; เพิ่มปุ่มตั้งค่า Token และพิมพ์ใบเสร็จ thermal 80 มม.
- ทดสอบ: `php artisan test --compact` ผ่าน 423 tests, 1 skipped, 6 incomplete, 3,248 assertions; `php artisan view:cache`; `php artisan test tests/Feature/PosBrowserTest.php tests/Feature/PrintablePageSizeTest.php`; `git diff --check`; `php artisan erp:health` เชื่อมฐานข้อมูล/ขาย-GL/storage/queue ผ่าน แต่รายงาน migration ค้าง 6 รายการและยังไม่พบ backup ตามสถานะเดิมของเครื่องพัฒนา
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ยิงขายจริงจากเบราว์เซอร์ด้วย Device Token จริง; ต้องใช้ Token ที่ผูกเครื่อง/สาขาและมีสิทธิ์ POS, หน้าเว็บเป็น online-only ไม่มี offline queue; ยังไม่ได้ deploy production
- Deploy: ยังไม่ deploy รอคำสั่งเจ้าของโดยตรง
- งานถัดไป: push commit แล้ว หากสั่ง deploy ให้ backup production, ส่ง `routes/web.php`, `resources/views/pos/browser.blade.php`, test และ handoff, clear/cache, รัน health และตรวจ `pos.popstarcenter.com`

# Handoff - 2026-09-20 (browser POS production deploy)
- Commit/source: `bc2c5fb`
- Deploy: สำรอง production ที่ `storage/app/backups/erp-db-20260920-144250.sql.gz`; ส่ง `routes/web.php` และ `resources/views/pos/browser.blade.php` ขึ้น `/var/www/jeterp` แบบ dry-run ก่อนและไม่ใช้ `--delete`; clear/cache Laravel และตรวจ `erp:health` ผ่านครบ
- ตรวจ live: `https://pos.popstarcenter.com/` ตอบ HTTP 200 และแสดง `PopCentral Web POS`; `/api/pos/ping` เมื่อไม่ส่ง Device Token ตอบ HTTP 401 ตามที่ควรเป็น
- หมายเหตุ: Web POS พร้อมใช้งานแบบ online-only; ต้องใส่ Device Token ที่ผูกเครื่อง/สาขาเพื่อเลือกคนขายและทำรายการจริง; ยังไม่ได้ยิงขายจริงด้วย token ของสาขา

# Handoff - 2026-09-20 (activate Warin web POS user)
- ทำอะไร: สำรอง production ที่ `storage/app/backups/erp-db-20260920-145810.sql.gz`; เปิดใช้งาน User POS เดิมของสาขาวาริน (user id 4) และเปลี่ยน username จาก `pos0002` เป็น `warin`; คง role `CASHIER`, สิทธิ์ `pos.sell`, โปรไฟล์คนขาย และ Device Token/อุปกรณ์เดิมไว้ ไม่ตั้งรหัสผ่าน/PIN และไม่ออก Token ใหม่
- ตรวจผล: อุปกรณ์ POS id 3 และ 9 ยัง active และผูกกับ `warin`; `erp:health` production ผ่านครบ
- งานถัดไป: refresh `https://pos.popstarcenter.com`, ใช้ Device Token เดิมของเครื่องวาริน แล้วเลือกชื่อคนขายเพื่อเปิดกะ; ยังต้องทดสอบขายจริง 1 บิลก่อนใช้งานเต็มรูปแบบ

# Handoff - 2026-09-20 (compact Web POS context bar)
- ทำอะไร: ลดพื้นที่แถบสาขา/เครื่อง/กะ/คนขายและทำรายชื่อคนขายเป็นแถบสั้น; ขยายพื้นที่ catalog และรายการขายให้เน้นข้อมูลการขายมากขึ้น; คงปุ่มตั้งค่าไว้เล็กที่มุมขวาและคงใบเสร็จ 80 มม.
- ทดสอบ: `php artisan view:cache`; `php artisan test --compact tests/Feature/PosBrowserTest.php tests/Feature/PrintablePageSizeTest.php` ผ่าน 4 tests / 10 assertions; `git diff --check`
- Deploy: ยังไม่ deploy รอบนี้
- งานถัดไป: หากสั่ง deploy ให้ส่ง `resources/views/pos/browser.blade.php`, clear/cache และตรวจภาพจริงบน `pos.popstarcenter.com`

# Handoff - 2026-09-20 (SeniorSoft-inspired selling UI)
- ทำอะไร: ปรับ Web POS และ Python POS ให้ใช้ภาษาหน้าขายเดียวกันแบบเครื่องแคชเชียร์: แถบหัวสีน้ำเงินเข้ม, พื้นที่สินค้า/ปุ่มสัมผัสเด่น, บิลแยกด้านขวา, ยอดรวมและปุ่มรับชำระเด่น, ข้อมูลคนขาย/ตั้งค่าเป็นข้อมูลรองขนาดเล็ก; เพิ่มหัวข้อสินค้าและคำแนะนำการแตะสินค้าใน Python POS โดยไม่เปลี่ยน business logic
- ทดสอบ: `PYTHONPATH=apps/pos-python python3 -m unittest discover -s apps/pos-python/tests` ผ่าน 174 tests; `php artisan test --compact` ผ่าน 423 tests, 1 skipped, 6 incomplete, 3,248 assertions; `php artisan view:cache`; `git diff --check`
- ขอบเขต: ใช้แบรนด์ PopCentral และโค้ดของโครงการเอง โดยนำแนวทาง workflow/การจัดวางของ POS เครื่องแคชเชียร์มาเป็นแรงบันดาลใจ ไม่ได้นำโลโก้หรือ asset ของ SeniorSoft มาใช้
- Deploy: ยังไม่ deploy รอบนี้ รอคำสั่ง `deploy` โดยตรง
- งานถัดไป: push commit นี้; หากสั่ง deploy ให้ส่ง view Web POS และ source/build Python POS ตาม workflow แล้วตรวจภาพจริงบน `pos.popstarcenter.com` และเครื่อง POS

# Handoff - 2026-09-20 (SeniorSoft-inspired POS UI production deploy)
- Commit/source: `6056832`
- Deploy: GitHub Actions run `35501050060` production ผ่านครบทั้ง Laravel test, frontend build, upload release และ `scripts/deploy.sh`
- ตรวจ live: `https://pos.popstarcenter.com/` ตอบ HTTP 200 และมี Web POS รุ่นใหม่; `/api/pos/ping` เมื่อไม่ส่ง Device Token ตอบ HTTP 401 ตามที่ควรเป็น
- Python build: GitHub Actions run `35500582391` สร้าง Windows executable/installer และ upload artifact สำเร็จ; ยังไม่ publish installer ทับลิงก์ดาวน์โหลด production
- งานถัดไป: ใช้ Device Token ของเครื่องจริงเพื่อทดสอบเลือกคนขาย → เปิดกะ → ขาย → พิมพ์ใบเสร็จ 80 มม. → ปิดกะ; ตรวจภาพบนจอ POS จริง

# Handoff - 2026-09-20 (bounded Web POS product loading)
- ทำอะไร: เอา `all=1` ออกจาก Web POS; หน้าแรกโหลดสินค้าไม่เกิน 100 รายการตาม API limit และช่องค้นหาจะเรียกค้น server-side ตามชื่อ/SKU/บาร์โค้ด พร้อม debounce และกันผลลัพธ์จาก request เก่าทับผลใหม่
- ทดสอบ: `php artisan view:cache`; `php artisan test --compact tests/Feature/PosBrowserTest.php tests/Feature/PrintablePageSizeTest.php` ผ่าน 4 tests / 13 assertions; `git diff --check`
- Deploy: ยังไม่ deploy รอบนี้ รอคำสั่งเจ้าของระบบ
- งานถัดไป: push commit นี้แล้ว deploy view Web POS เมื่อได้รับคำสั่ง; ตรวจว่าหน้า live โหลดไม่เกิน 100 รายการแรกและค้นหาสินค้ารหัสที่อยู่นอกชุดแรกได้

# Handoff - 2026-09-20 (bounded Web POS product loading production deploy)
- Commit/source: `1f064bd`
- Deploy: GitHub Actions run `35502019720` production ผ่านครบทั้ง Laravel test, frontend build, upload release และ `scripts/deploy.sh`
- ตรวจ live: `https://pos.popstarcenter.com/` มีข้อความ `โหลดทีละ 100 รายการ · ค้นหาเพิ่มได้`, มี `URLSearchParams` สำหรับค้นหา server-side และไม่พบ `all=1`; `/api/pos/ping` ไม่ส่ง token ตอบ HTTP 401
- งานถัดไป: ทดสอบด้วย Device Token จริง โดยค้นหาสินค้าที่อยู่นอก 100 รายการแรก แล้วเลือกขาย 1 รายการเพื่อยืนยันผลลัพธ์จาก API และ flow ขายจริง

# Handoff - 2026-09-20 (single-screen POS selling layout)
- ทำอะไร: ปรับ Web POS ให้หน้าขายอยู่ใน viewport เดียวบน desktop; ย่อ summary สาขา/เครื่อง/คนขาย/กะและ seller bar, ล็อกความสูง workspace, ให้ scroll เฉพาะ product grid/cart list และตรึงยอดรวมกับปุ่มรับชำระไว้ด้านล่างของบิล; ปรับ Python POS ให้ header/ยอดรวม/numpad/ปุ่มตั้งค่าใช้พื้นที่กะทัดรัดแบบเดียวกัน
- ทดสอบ: Python UI style 23 tests; Python ทั้งชุด 174 tests; `php artisan view:cache`; `php artisan test --compact tests/Feature/PosBrowserTest.php tests/Feature/PrintablePageSizeTest.php` ผ่าน 4 tests / 13 assertions; `git diff --check`
- Deploy: ยังไม่ deploy รอบนี้ รอคำสั่งเจ้าของระบบ
- งานถัดไป: push และ build Python installer; เมื่อสั่ง deploy ให้ตรวจภาพ live บนจอ 1366x768/1440x900 ว่าปุ่มรับชำระอยู่ในจอโดยไม่ต้องเลื่อนหน้า

# Handoff - 2026-09-20 (single-screen POS selling layout production deploy)
- Commit/source: `9bec2d3`
- Deploy: GitHub Actions run `35511324665` production ผ่านครบทั้ง Laravel test, frontend build, upload release และ `scripts/deploy.sh`
- ตรวจภาพ live: เปิด Web POS ใน Chrome viewport 1440x810 หลังเลือกคนขายแล้ว เห็นแถบข้อมูลย่อ, grid สินค้า, รายการขาย, ยอดรวม และปุ่ม `รับชำระ`/`ปิดกะ` ครบในจอเดียว; scroll อยู่เฉพาะรายการด้านใน
- หมายเหตุ: ภาพแคปจากหน้า live อยู่ในผลการตรวจของงานนี้; Python source อยู่ใน commit ก่อนหน้าและ Windows installer build ผ่านแล้ว แต่ยังไม่ได้ publish installer ใหม่ทับลิงก์ดาวน์โหลด production
- งานถัดไป: UAT ด้วย Device Token/เครื่อง POS จริง โดยเพิ่มสินค้า 1 รายการ ตรวจปุ่มรับชำระและพิมพ์ใบเสร็จ 80 มม.; ตรวจ Python installer บน Windows จริง

# Handoff - 2026-09-20 (POS QR, discount scan, and touch layout)
- Commit/source: `97b9874`
- ทำอะไร: เพิ่ม API ตรวจสอบบัตรส่วนลดสำหรับ Web POS ผ่าน Device Token; เพิ่มช่องสแกน/พิมพ์รหัสบัตรส่วนลดในตะกร้าและส่งส่วนลดไป checkout อย่างปลอดภัย; เพิ่ม QR PromptPay แบบยอดตามบิลในหน้ารับชำระ; ขยายฝั่งสินค้าและทำการ์ด/ปุ่มสินค้าและปุ่มปรับจำนวนให้เหมาะกับการแตะ; ปรับ Python POS ให้ฝั่งสินค้าใหญ่ขึ้น การ์ดสูง/กดง่ายขึ้น และคง QR ในหน้าชำระเงินเดิม
- ทดสอบ: `php artisan test` ผ่าน 424 tests (423 passed, 1 skipped, 6 incomplete); `PYTHONPATH=apps/pos-python python3 -m unittest discover -s apps/pos-python/tests -p 'test_*.py'` ผ่าน 174 tests; `php artisan view:cache`; ตรวจ syntax JavaScript และ `git diff --check` ผ่าน
- Deploy: ยังไม่ deploy production; push `main` แล้ว รอคำสั่ง `deploy` โดยตรง
- ความเสี่ยง/งานถัดไป: ต้องตรวจ QR กับบัญชี PromptPay ที่ตั้งค่าไว้จริง และยิงบัตรส่วนลด/ขาย 1 บิลบน Web POS ด้วย Device Token จริง; Python installer ยังต้อง build/publish รุ่นที่มี layout นี้ก่อนใช้งานบน Windows

# Handoff - 2026-09-20 (POS QR, discount scan, and touch layout production deploy)
- Commit/source: `a1d21af` (รวมโค้ด POS จาก `97b9874`)
- Deploy: GitHub Actions run `35520214673` ผ่านครบใน production; test 56 วินาที, deploy 29 วินาที, รวม 1 นาที 32 วินาที; workflow แสดงสถานะ `Success`
- ตรวจ live: `https://pos.popstarcenter.com/` โหลดได้หลังเลือกคนขายสาขาวาริน; พบช่อง `ส่วนลดบัตร / สแกนบาร์โค้ด` และปุ่ม `ใช้บัตร`; เปิดหน้ารับชำระและเลือก `โอนเงิน / QR` พบ QR PromptPay พร้อมยอด ฿15.00 และชื่อบัญชี `เจษฎา พลแสน`
- ความปลอดภัยการตรวจ: ไม่ได้กดออกใบเสร็จและไม่เกิดการขายจริง; ปิดหน้าทดสอบและล้างรายการกลับเป็นว่างแล้ว
- งานถัดไป: UAT ด้วยบัตรส่วนลดจริงและขายจริง 1 บิลบนเครื่องสาขาวาริน; Python installer รุ่น layout นี้ยังต้อง build/publish ทับลิงก์ดาวน์โหลด production หากต้องการแจกเวอร์ชันใหม่

# Handoff - 2026-09-20 (three-row product catalog and wider sale list)
- ทำอะไร: ปรับ Web POS desktop ให้ catalog แสดงสินค้าเป็น 3 แถวใหญ่ในพื้นที่ที่เห็นทันที และให้สินค้านอก 3 แถวเลื่อนภายในกรอบเดิม; ขยายฝั่ง `รายการขาย` เป็นสัดส่วนประมาณ 40% ของพื้นที่ พร้อมเพิ่มขนาดการ์ดสินค้า/ตัวอักษรราคา; responsive mobile ยังคงไหลตามหน้าเดิม
- ทดสอบ: `php artisan test` ผ่าน 424 tests (423 passed, 1 skipped, 6 incomplete); `php artisan view:cache`; `git diff --check`
- Deploy: ยังไม่ deploy production; ต้องรอคำสั่ง `deploy` โดยตรง
- งานถัดไป: ตรวจภาพจริงที่ viewport POS 1366x768/1440x900 แล้ว deploy เมื่อเจ้าของยืนยัน

# Handoff - 2026-09-20 (three-row product catalog and wider sale list production deploy)
- Commit/source: `e67f320`
- Deploy: GitHub Actions run `35522011991` production ผ่านครบ; test 55 วินาที, deploy 29 วินาที, รวม 1 นาที 30 วินาที; สถานะ `Success`
- ตรวจ live: รีโหลด `https://pos.popstarcenter.com/` และเลือกคนขายสาขาวารินแล้ว พบ catalog ใช้กรอบ 3 แถวพร้อม scroll ภายใน และฝั่ง `รายการขาย` กว้างขึ้นประมาณ 40% ของพื้นที่ขาย; ช่องส่วนลดและปุ่มรับชำระยังอยู่ครบ
- หมายเหตุ: ใน viewport ความสูงต่ำมาก แถวที่สามอาจถูกตัดบางส่วนตามพื้นที่จริง แต่จะเลื่อนต่อได้ภายในกรอบสินค้า; layout desktop เป้าหมายคือ 3 แถวในจอ POS มาตรฐาน
- งานถัดไป: ตรวจบนจอเครื่อง POS จริงที่ความละเอียดใช้งานประจำ และพิจารณาปรับ breakpoint หากมีเครื่องจอเตี้ยกว่ามาตรฐาน

# Handoff - 2026-09-20 (compact POS context and settings)
- ทำอะไร: ย้ายข้อมูลสาขา/หมายเลขเครื่อง/คนขาย/กะไปไว้ในแถบด้านบนแบบกะทัดรัด; ย้ายการเลือกคนขายและปุ่มเปิด/ปิดกะเข้าเมนูฟันเฟือง; ปรับพื้นที่ขายเป็น 55% สินค้า / 45% รายการขาย; บีบการ์ดสินค้าและจำกัดชื่อสินค้า 2 บรรทัดเพื่อป้องกันการทับซ้อน โดยยังคง 3 แถวบน desktop
- ทดสอบ: `php artisan test` ผ่าน 424 tests (423 passed, 1 skipped, 6 incomplete); `php artisan view:cache`; `git diff --check`
- Deploy: ยังไม่ deploy production; push source แล้ว รอคำสั่ง `deploy` โดยตรง
- งานถัดไป: ตรวจภาพ live หลัง deploy ที่ viewport POS จริง และยืนยันว่าการเลือกคนขาย/เปิด-ปิดกะจากเมนูฟันเฟืองทำงานครบ

# Handoff - 2026-09-20 (compact POS context and settings production deploy)
- Commit/source: `56f401f`
- Deploy: GitHub Actions run `35522602336` production ผ่านครบทั้ง Laravel test, frontend build, upload release และ `scripts/deploy.sh`; สถานะ `Success`
- ตรวจ live: `https://pos.popstarcenter.com/` ตอบ HTTP 200 และ HTML production มี `topContext`, `settingsShiftButton`, สัดส่วน `55fr`/`45fr` และ product grid 3 แถวตาม release ใหม่; ไม่พบ `sellerPanel` เดิม
- งานถัดไป: ทดสอบด้วย Device Token จริงบนจอ POS โดยเลือกคนขาย/เปิดกะจากเมนูฟันเฟือง และตรวจภาพว่าการ์ดสินค้าไม่ทับซ้อน

# Handoff - 2026-09-21 (fix collapsed Web POS product cards)
- ทำอะไร: แก้ CSS product grid ที่ทำให้แถวสินค้าจำนวนมากถูกย่อจนข้อความซ้อน/อ่านไม่ได้; ล็อก 3 แถวแรกให้มีความสูงขั้นต่ำ 124px, แถวถัดไปไม่น้อยกว่า 124px และให้เลื่อนภายในกรอบสินค้าแทนการบีบการ์ด
- ทดสอบ: `php artisan test` ผ่าน 424 tests (423 passed, 1 skipped, 6 incomplete); `php artisan view:cache`; `git diff --check`
- Deploy: ยังไม่ deploy production; push source แล้ว รอคำสั่ง `deploy`
- งานถัดไป: ตรวจภาพ live หลัง deploy ที่จอ POS จริงว่าชื่อสินค้า/ราคา/สต๊อกแสดงครบโดยไม่ซ้อนกัน

# Handoff - 2026-09-21 (fix collapsed Web POS product cards production deploy)
- Commit/source: `6e8dffa`
- Deploy: GitHub Actions run `35555496230` production ผ่านครบทั้ง Laravel test, frontend build, upload release และ `scripts/deploy.sh`; สถานะ `Success`
- ตรวจ live: `https://pos.popstarcenter.com/` ตอบ HTTP 200 และ HTML production มี `repeat(3, minmax(124px, 1fr))` กับ `grid-auto-rows: minmax(124px, auto)`; ไม่พบ CSS เดิมที่ทำให้แถวสินค้ายุบเป็นแถบบาง
- งานถัดไป: รีเฟรชหน้า POS แล้วเลือกคนขายเพื่อยืนยันภาพการ์ดสินค้า 3 แถวบนเครื่องจริง

# Handoff - 2026-09-21 (manual weight entry for Web POS)
- ทำอะไร: เพิ่มหน้ากรอกน้ำหนักสำหรับสินค้าที่ API ระบุ `is_scale`; กดการ์ดสินค้าชั่งจะกรอกน้ำหนักเป็นกิโลกรัมและเห็นยอดคำนวณทันที, เพิ่มน้ำหนักเข้าบิลได้, แก้ไขน้ำหนักจากรายการขายได้ และสินค้าปกติยังใช้ปุ่มจำนวนเดิม
- ความถูกต้อง: checkout เดิมรองรับ `qty` แบบทศนิยมและ server pricing guard คำนวณยอดจากราคาต่อหน่วยฐาน; เพิ่มเทสต์ยืนยันน้ำหนัก `0.25` ที่ราคา 100 บาทคำนวณเป็น 25 บาท
- ทดสอบ: `php artisan test` ผ่าน 425 tests (424 passed, 1 skipped, 6 incomplete); `php artisan view:cache`; `node --check` inline Web POS JavaScript; `git diff --check`
- Deploy: ยังไม่ deploy production; push source แล้ว รอคำสั่ง `deploy`
- งานถัดไป: ตรวจบนหน้า live ด้วยสินค้าชั่งจริง เช่นค้นหา SKU/PLU แล้วกรอก 0.250 กก. ก่อนขายจริง

# Handoff - 2026-09-21 (manual weight entry for Web POS production deploy)
- Commit/source: `c616a7c`
- Deploy: GitHub Actions run `35558291161` production ผ่านครบทั้ง Laravel test, frontend build, upload release และ `scripts/deploy.sh`; สถานะ `Success`
- ตรวจ live: `https://pos.popstarcenter.com/` ตอบ HTTP 200 และ HTML production มี `weightModal`, `weightInput`, `confirmWeight`, `แก้น้ำหนัก` และ `is_scale`
- งานถัดไป: ค้นหาสินค้าชั่งจริงบนหน้า POS กดการ์ด กรอก `0.250` กก. ตรวจยอด แล้วทดสอบขายจริงตามขั้นตอน UAT

# Handoff - 2026-09-21 (scan versus manual quantity/weight flow)
- ทำอะไร: แยก Web POS เป็น 2 โฟลว์ชัดเจน — สแกนบาร์โค้ดแล้วเพิ่มเข้าบิลอัตโนมัติ, ฉลากเครื่องชั่งคำนวณน้ำหนักจากยอดที่ฝังในฉลาก, ส่วนการกดการ์ดสินค้าเองเปิดกรอกจำนวนหรือกรอกน้ำหนักตามชนิดสินค้า; เพิ่ม endpoint `POST /api/pos/scan` และปรับ Python POS ให้แตะการ์ดแล้วถามจำนวน/น้ำหนักเหมือนกัน
- ทดสอบ: `php artisan test --compact` ผ่าน 427 tests (426 passed, 1 skipped, 6 incomplete); `php artisan view:cache`; `node --check` inline Web POS JavaScript; Python POS `python3 -m unittest discover -s tests` ผ่าน 174 tests; ตรวจ AST Python และ `git diff --check`
- Deploy: ยังไม่ deploy production; รอคำสั่ง `deploy` โดยตรง
- ความเสี่ยง/งานถัดไป: ต้องทดสอบสแกนบาร์โค้ดมาตรฐานและฉลากเครื่องชั่งจริงด้วย Device Token/เครื่อง POS จริงก่อนเปิดขายจริง

# Handoff - 2026-09-21 (scan versus manual quantity/weight flow production deploy)
- Commit/source: `4658660`
- Deploy: GitHub Actions run `35561210225` production ผ่านครบทั้ง Laravel test, frontend build, upload release และ `scripts/deploy.sh`; สถานะ `Success`
- ตรวจ live: `https://pos.popstarcenter.com/` ตอบ HTTP 200 และ HTML production มี `quantityModal`, `weightModal`, `scanProduct`, `/scan`, `กรอกจำนวน` และ `กรอกน้ำหนัก`; เรียก `POST /api/pos/scan` โดยไม่มี Device Token ได้ HTTP 401 ตามการป้องกันที่คาดไว้
- งานถัดไป: ทดสอบสแกนบาร์โค้ดมาตรฐาน/ฉลากเครื่องชั่งจริงด้วย Device Token และตรวจขาย 1 บิลบนเครื่อง POS จริง

# Handoff - 2026-09-21 (harden Python POS installer build)
- ทำอะไร: เพิ่ม `--self-check` ให้ executable เปิดตรวจ import และ build metadata โดยไม่เปิดหน้าต่าง, เพิ่ม CI smoke test หลัง PyInstaller, ตรวจว่า Inno Setup สร้าง installer เพียง 1 ไฟล์ที่เป็น Windows executable ขนาดสมเหตุผล และเขียน `build_info.py` เป็น UTF-8 แบบไม่มี BOM อย่างแน่นอน
- แก้สาเหตุ publish ที่ทำให้ดูเหมือน build พัง: ค่าเริ่มต้นของ `scripts/publish-pos-python.sh` เปลี่ยนจาก raw IP/HTTP เป็น `https://popstarcenter.com`; log เดิมพบว่าไฟล์ถูกอัปโหลดแล้ว แต่ health-check ไปโฮสต์ผิดจึงได้ 404
- ทดสอบ: Python POS `python3 -m unittest discover -s apps/pos-python/tests` ผ่าน 175 tests; packaged-entrypoint self-check ผ่านในเครื่อง dev; `git diff --check`
- Deploy: ยังไม่ publish installer รุ่นใหม่และยังไม่ deploy production; เปลี่ยนเฉพาะ pipeline/สคริปต์ build รอคำสั่งเจ้าของระบบ
- งานถัดไป: สั่ง workflow `Build PopCentral POS UAT for Windows` แบบ `workflow_dispatch` ด้วย version ใหม่เพื่อสร้าง artifact และค่อยเลือก `publish=true` เมื่อต้องการเปลี่ยนลิงก์ดาวน์โหลดจริง

# Handoff - 2026-09-21 (POS Layout Designer ใช้งานจริง — Claude, branch `claude/pos-layout-ui`)

> **ไม่ได้แตะ `main` และไม่ได้ push** งานอยู่บน branch `claude/pos-layout-ui` รอ Codex review/merge
> ไม่ได้ deploy อะไรทั้งสิ้น

## ทำอะไร

- เพิ่ม `app/Support/PosLayout.php` เป็นแหล่งความจริงเดียวของ POS layout
  เดิมค่า default ถูกคัดลอกไว้ 3 ที่ (`SystemSettingController`, `PosController`, `Api\PosApiController`)
  แล้ว clamp ไม่เหมือนกัน — `savePosLayout` clamp `w` เป็น 1-12 แต่ `preview()` clamp เป็น `13 - x`
  หน้า Designer จึงบันทึกค่าหนึ่งแต่หน้าพรีวิวแสดงอีกค่าหนึ่งได้ ตอนนี้ normalize ที่เดียว
- เพิ่มชุดค่า `runtime` ที่ปลอดภัยต่อการรันจริง: `product_width`, `cart_width`, `product_rows`,
  `product_columns`, `density`, `button_size` และ `show_branch/terminal/seller/shift`
  รายละเอียดสัญญาอยู่ที่ `docs/pos-layout-contract.md`
- หน้า POS Designer ใช้งานได้จริง ไม่ใช่แค่พรีวิว: มีแผงตั้งค่า runtime, preview สัดส่วน/จำนวนช่อง/
  ขนาดปุ่มแบบสด, validation ทั้งฝั่งเบราว์เซอร์และเซิร์ฟเวอร์, ปุ่ม **คืนค่าเริ่มต้น** และบอกรุ่นที่ publish อยู่
- Web POS (`pos/browser.blade.php`) เลิก hard-code `55fr/45fr` และ `repeat(3, minmax(124px,1fr))`
  เปลี่ยนเป็นตัวแปร CSS ที่ server render มาจาก layout ที่ publish และทับอีกรอบด้วย
  `config.pos_layout.css` หลัง `/api/pos/ping` สำเร็จ (ฟังก์ชัน `applyPosLayout`)
  ชิปสาขา/เครื่อง/คนขาย/กะ ถูกซ่อนตั้งแต่ HTML ก้อนแรกเมื่อปิดไว้ ไม่ต้องรอ JavaScript
- `/pos/preview` ใช้ตัวแปรชุดเดียวกัน ทำให้ "ดูหน้าที่ Build แล้ว" ตรงกับของจริง
- `/api/pos/ping` ส่ง `runtime`, `layout_version` และ `css` เพิ่มเข้ามา โดย `schema/version/canvas/components`
  เหมือนเดิมทุกประการ — POS Python รุ่นที่ติดตั้งไปแล้วจะข้ามคีย์ใหม่ไปเอง ไม่พัง
- `PosLayout::published()` ถอยไปใช้ค่าเริ่มต้นเมื่ออ่าน AppSetting ไม่ได้ เพื่อไม่ให้หน้าขาย
  บนโดเมน `pos.*` กลายเป็น 500 ตอนฐานข้อมูลมีปัญหา

## ไฟล์ที่แก้

| ไฟล์ | สถานะ |
|---|---|
| `app/Support/PosLayout.php` | ใหม่ |
| `app/Http/Controllers/SystemSettingController.php` | แก้ (validation + reset, เลิกถือ default เอง) |
| `app/Http/Controllers/PosController.php` | แก้ (`preview()` ใช้ PosLayout, เพิ่ม `browser()`) |
| `app/Http/Controllers/Api/PosApiController.php` | แก้ (`publishedPosLayout()` ใช้ PosLayout + css) |
| `routes/web.php` | แก้ (โดเมน `pos.*` เรียก `PosController::browser()`) |
| `resources/views/settings/pos-designer.blade.php` | แก้ (แผง runtime + preview + reset) |
| `resources/views/pos/browser.blade.php` | แก้ (CSS variables + `applyPosLayout`) |
| `resources/views/pos/preview.blade.php` | แก้ (ใช้ตัวแปรเดียวกัน) |
| `tests/Feature/PosBrowserTest.php` | แก้ (assert ตัวแปรแทนค่าที่ฝังไว้) |
| `tests/Feature/PosLayoutDesignerTest.php` | ใหม่ (9 เทสต์) |
| `docs/pos-layout-contract.md` | ใหม่ |

## ทดสอบไปแล้วแค่ไหน

- `php artisan test` → **438 tests, 436 passed, 1 failed, 3357 assertions**
  ตัวที่แดงคือ `FinanceSecurityControlTest::test_operations_page_stays_available_when_a_backup_checksum_is_unreadable`
  ซึ่ง **แดงอยู่ก่อนแล้วตั้งแต่ commit ฐาน `6ab2775`** (รัน baseline ก่อนแก้: 427 tests, 425 passed, 1 failed ตัวเดียวกัน)
  สาเหตุคือสภาพแวดล้อมที่รันเทสต์เป็น root จึงอ่านไฟล์ที่ `chmod 0000` ได้ ข้อความ "อ่าน checksum ไม่ได้" เลยไม่ขึ้น
  ไม่เกี่ยวกับงานรอบนี้ และบนเครื่อง dev ปกติ (ไม่ใช่ root) ควรผ่าน
- `php artisan view:cache` → `Blade templates cached successfully.`
- `git diff --check` → ไม่มี whitespace error
- **ข้อจำกัดที่ต้องรู้**: เครื่องที่รันงานรอบนี้ไม่มี PHP ติดตั้ง จึงรันเทสต์บน PHP 8.4 ในคอนเทนเนอร์แยก
  ไม่ได้รันบน PHP 8.3 (production) หรือ 8.5 (เครื่อง dev) — ไม่ได้ใช้ไวยากรณ์ 8.4+ แต่ควรรันซ้ำก่อน merge

## ยังไม่ได้ทดสอบ / ความเสี่ยง

- ยังไม่ได้เปิดหน้าจริงบนเบราว์เซอร์ ทดสอบเป็น assertion บน HTML ที่ render เท่านั้น
- `repeat(var(--pos-product-columns), ...)` ใช้ได้ในเบราว์เซอร์ปัจจุบันทั้งหมด แต่ควรดูด้วยตาบนเครื่อง POS จริง
- ยังไม่ได้ทดสอบกับ Device Token จริง — เทสต์ ping ใช้ token ที่ออกในเทสต์
- layout เดิมที่ publish ไว้แล้วจะถูก normalize ตอนอ่าน ถ้ามีบล็อกที่ล้นขอบ canvas (`x + w > 13`)
  จะถูกหดให้พอดีตั้งแต่ตอนแสดงผล — ตรงกับที่ `preview()` ทำอยู่เดิม แต่ต่างจากที่ `savePosLayout` เคยเก็บ

## งานฝั่ง Python ที่ยกให้ Codex ทำต่อ (รอบนี้ไม่แตะตามที่สั่ง)

ข้อมูลเดินทางถึงเครื่องแล้ว — `provisioning.py` เก็บ `pos_layout` ทั้งก้อนลง `device_settings`
และ `_cached_layout()` ตรวจแค่ `schema` กับ `components` จึงปล่อย `runtime`/`css` ผ่านมาอยู่แล้ว
**ไม่ต้องแก้ sync** เหลือแค่เอาไปใช้ใน `apps/pos-python/pos_python/ui.py`:

1. `runtime.product_width` / `cart_width` → `QSplitter` ใน `PosWindow.__init__`
   ตอนนี้ล็อก `setMinimumWidth(620/460)` ตายตัว ควรใช้ `splitter.setSizes()` ตามสัดส่วนที่ตั้งไว้
   (`_layout_x()` ยังใช้ตัดสินลำดับซ้าย/ขวาเหมือนเดิมได้)
2. `runtime.product_columns` → `_product_columns_for_width()` ปัจจุบันคำนวณจากความกว้างล้วน
   ควรใช้ค่าที่ตั้งไว้เป็นหลัก แล้วลดลงเฉพาะตอนที่กว้างไม่พอจริงๆ
3. `runtime.product_rows` → ใช้คุม `tile_height` / จำนวนที่โหลดต่อหน้าใน `refresh_products()`
4. `runtime.density` → `contentsMargins`/`setSpacing`/`gap` ที่ตอนนี้ฝังเป็น 14/12/10
5. `runtime.button_size` → ความสูงปุ่มใน `STYLE`
6. `runtime.show_branch/terminal/seller/shift` → ชิปบนแถบบนของหน้าต่าง POS
7. `layout_version` → ตอนนี้ title ใช้ `layout_config.get("version", 1)` เปลี่ยนไปอ่าน
   `layout_version` ก่อนแล้วค่อย fallback เป็น `version` จะตรงกับเลขรุ่นที่แอดมินเห็นในหน้า Designer

ค่าที่ควรใช้แปลงเป็นหน่วย px คือชุดเดียวกับฝั่งเว็บ อยู่ใน `PosLayout::DENSITY_METRICS`
และ `PosLayout::BUTTON_METRICS` (ping ส่งมาให้แล้วใน `pos_layout.css`)

## งานถัดไปฝั่ง ERP

- ยังไม่ได้อัปเดต `docs/ai/PROJECT_MEMORY.md` เพื่อเลี่ยง conflict ตอน merge
  ถ้ารับงานนี้แล้วควรเพิ่มบรรทัดเรื่อง `pos_layout` runtime contract เข้าไป
- ยังไม่ push และยังไม่ deploy รอคำสั่งเจ้าของโปรเจกต์

# Handoff - 2026-09-21 (Codex ต่อ runtime layout ให้ POS Python)

> งานต่อจาก Claude commit `c0898d8` บน branch `codex/pos-layout-runtime`
> ยังไม่ได้ push และยังไม่ได้ deploy production

## ทำอะไร

- POS Python อ่าน `pos_layout.runtime` จาก `device_settings` หลัง sync แล้ว normalize ค่าให้ปลอดภัย
- ใช้ `product_width` / `cart_width` คุมสัดส่วน QSplitter ให้ตรงกับ Web POS
- ใช้ `product_rows` / `product_columns` คุมจำนวนแถวที่เห็นและคอลัมน์ปุ่มสินค้า
- ใช้ `density` คุมระยะห่าง ขนาดการ์ด และตัวอักษรสินค้า
- ใช้ `button_size` คุมความสูง/ฟอนต์/ระยะ padding ของปุ่มและปุ่มคิดเงิน
- ใช้ `pos_layout.css` ที่ Laravel คำนวณมาเป็น source ของ metric ฝั่ง Python ก่อน fallback ค่าเดิม
  จึงปรับ density/button จากเว็บแล้วไม่ต้อง build installer ใหม่
- เพิ่มแถบบนแบบ Web POS พร้อมชิปสาขา เครื่อง คนขาย และกะ ซึ่งเปิด/ซ่อนได้จาก Designer
- แสดง `layout_version` ใน title/แถบบน เพื่อยืนยันว่าเครื่องอ่าน layout รุ่นใด
- เพิ่ม unit tests กัน cache layout ผิดรูปและยืนยันว่า runtime เปลี่ยน QSS ได้โดยไม่ต้อง build ใหม่

## ทดสอบ

- Python POS: `python3 -m unittest discover -s apps/pos-python/tests -p 'test_*.py'` → **178 tests ผ่าน**
- Laravel POS tests: `php artisan test --filter='Pos(Browser|Layout|Controller)'` → **12 tests ผ่าน**
- Python AST parse และ `git diff --check` ผ่าน

## งานถัดไป

- review diff แล้ว push branch นี้เพื่อให้ owner/Claude ตรวจร่วมกัน
- เมื่อ owner สั่ง deploy ให้รัน production workflow ตาม `docs/OPERATIONS.md`
- หากต้องส่ง installer ใหม่ ต้องรัน Windows UAT build workflow แยก ไม่ใช่ production deploy

## Handoff - 2026-09-21 (Codex ปรับหน้าตา POS Python ให้ตรง Web POS)

- Branch: `codex/pos-python-web-layout`
- ทำอะไร: ปรับแถบบนเป็น `PopCentral Web POS` พร้อมชิปสาขา/เครื่อง/คนขาย/กะ, เพิ่มปุ่มเลือกคนขายและเมนูฟันเฟืองสำหรับตั้งค่า/ยอดวันนี้/เงินสด/ปิดกะ, ย้ายปุ่มล้างรายการไว้หัวบิล, ซ่อนแถบหมวดที่กินพื้นที่, เพิ่มข้อความช่วยสแกน/กรอกจำนวนหรือน้ำหนัก และเพิ่มปุ่มรีเฟรชสินค้า
- ทำอะไรเพิ่มเติม: คง logic ขาย/ชำระเงิน/ออฟไลน์/num pad เดิมไว้ เปลี่ยนเฉพาะการจัดวางและข้อความให้ใกล้ Web POS ที่สุด
- ทดสอบ: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=apps/pos-python python3 -m unittest discover -s apps/pos-python/tests -p 'test_*.py'` → **178 tests ผ่าน**; Python AST parse ผ่าน; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้เปิด Qt บนเครื่องจริงเพื่อถ่ายภาพยืนยัน
- Deploy: production workflow `35578390373` ผ่านครบ และเผยแพร่ installer `0.6.19` ผ่าน Windows workflow `35578559621`; ตรวจ `pos.popstarcenter.com` และ `/download/python-pos` ได้ HTTP 200 แล้ว
- งานถัดไป: ติดตั้ง `PopCentral-POS-UAT-0.6.19-setup.exe` บนเครื่อง POS จริงแล้วตรวจภาพ/การใช้งานหน้างาน

## Handoff - 2026-09-24 (Codex ลดความซับซ้อนหน้า POS)

- Branch: `codex/simplify-pos-customer-flow`
- ทำอะไร: แก้ Vue cart ให้มีพื้นที่ scroll ของตัวเอง ป้องกันรายการขายหลายบรรทัดดันทับส่วนลด/ยอดรวม/ปุ่มชำระเงิน
- ทำอะไรเพิ่มเติม: ย้ายการค้นหาลูกค้าและสมาชิกไปไว้ในปุ่มพับ `ลูกค้า / สมาชิก (ถ้ามี)` เพื่อให้การขายปกติเริ่มจากสินค้าและรายการขายได้ทันที
- ทำอะไรเพิ่มเติม: จัด desktop layout เป็นสินค้า 55% / รายการขาย 45% และคงการทำงาน customer/member เดิมไว้เมื่อผู้ใช้เปิดส่วนเสริม
- ทำอะไรเพิ่มเติม: ล็อกพื้นที่สินค้าให้เห็น 3 แถวที่อ่านง่าย การ์ดไม่ยุบจนข้อความซ้อน และให้สินค้าที่เหลือเลื่อนใน panel สินค้า
- ทำอะไรเพิ่มเติม: แก้ Web POS ที่ `pos.popstarcenter.com` โดยตรงให้การ์ดสินค้ารักษาความสูงตาม runtime ไม่ยุบเป็นแถบ แม้มีค่า layout เก่าหรือผิดพลาด และคงหน้าหลักให้ไม่มีฟอร์มสมาชิก
- ทดสอบ: Laravel POS regression 21 tests / 147 assertions ผ่าน; Python POS 178 tests ผ่าน; `pnpm build` ผ่าน; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ deploy production และยังไม่ได้ถ่ายภาพจาก browser หลัง build; production download URL เดิมยังตอบ HTTP 200 และไฟล์ installer ปัจจุบันคือ `0.6.19`
- งานถัดไป: review diff แล้ว commit/push branch นี้; ก่อน deploy ให้เปิดตรวจบน browser/เครื่อง POS จริงอีกครั้ง

## Handoff - 2026-09-25 (ERP control modules and POS hardware path)

- Branch: `codex/simplify-pos-customer-flow`
- ทำอะไร: เพิ่ม flow ใบรับคืนแบบรออนุมัติก่อนคืนสต๊อก/ปรับลูกหนี้/ลง GL, Supplier Credit/Debit Note แบบ maker-checker, WHT ฝั่งเจ้าหนี้พร้อมใบรับรองและรายการภาษี, Approval Matrix กลาง, และเชื่อมรายงาน/รีเซ็ตข้อมูลกับตารางใหม่
- ทำอะไรเพิ่มเติม: เพิ่มการล็อกสต๊อกก่อนออกขายเชื่อเพื่อไม่ให้ reservation ของเอกสารตัวเองทำให้ขายไม่ได้, เพิ่ม POS Windows printer queue และ raw ESC/POS cash-drawer pulse ที่เปิดได้เฉพาะการรับเงินสด, คง Void แบบไม่ลบบิลและส่ง event ขึ้น ERP
- ทดสอบ: `php artisan test --compact` → 450 tests, 449 passed, 1 skipped, 6 incomplete; `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s apps/pos-python/tests -p 'test_*.py' -q` → 178 passed; `php artisan migrate --pretend --database=sqlite` ผ่าน; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่มีเครื่องพิมพ์/ลิ้นชักจริงในเครื่องพัฒนา จึงต้องทำ hardware UAT บน Windows POS; `compileall` บน macOS เขียน bytecode ไป cache ของระบบไม่ได้ แต่ unittest/import ผ่าน
- Deploy: รอ commit/push และรัน production workflow หลังตรวจสถานะ GitHub; ไม่ล้างข้อมูล production
- งานถัดไป: ตรวจ production health หลัง deploy และทดสอบ UAT ซื้อ → รับของ → ขาย → ลูกหนี้ → รับเงิน → GL/รายงาน รวมถึงเครื่องพิมพ์/ลิ้นชักจริง

## Handoff - 2026-09-26 (Codex แก้กล้อง EAN-13 คลังมือถือ)

- Branch: `codex/simplify-pos-customer-flow`
- Commit: `a201622`
- ทำอะไร: แก้ปัญหา `element width` ตอนเปิดกล้อง โดยรอให้ `#qr-reader` มีความกว้างจริงก่อนเริ่มอ่าน, จำกัด `qrbox` ตามพื้นที่หน้าจอ, เพิ่ม `min-width: 0` ให้กล่องกล้อง และคง fallback ไป ZXing
- ทดสอบ: `php artisan test tests/Feature/WarehouseMobileTest.php` ผ่าน 4 tests / 22 assertions; `git diff --check` ผ่าน
- Deploy: workflow `36226683076` deploy production สำเร็จแล้ว; รวม commit แก้ `a201622` และ handoff `977e4e1`
- งานถัดไป: เปิด `/wh/` บนมือถือทดสอบกล้องจริงกับฉลาก EAN-13 และรีโหลดหน้าให้ได้ asset ล่าสุด

## Handoff - 2026-09-26 (Codex เพิ่ม fallback เมื่อสิทธิ์กล้องถูกปฏิเสธ)

- Branch: `codex/simplify-pos-customer-flow`
- Commits: `66667d2`, `cff7972`
- ทำอะไร: รองรับ `Permission dismissed` ด้วยการถ่ายภาพบาร์โค้ดผ่าน input `capture="environment"` แล้วอ่านภาพด้วย Html5Qrcode; แสดงปุ่ม `ถ่ายภาพบาร์โค้ดแทน` ตั้งแต่เปิด overlay เพื่อไม่ให้ค้างแม้คำขอสิทธิ์กล้องยังไม่ตอบกลับ; เพิ่มข้อความแนะนำให้อนุญาตกล้องใน Chrome
- ทดสอบ: `php artisan test tests/Feature/WarehouseMobileTest.php` ผ่าน 4 tests / 25 assertions; `git diff --check` ผ่าน
- Deploy: workflow `36227161895` ผ่านครบและเผยแพร่ production แล้ว
- ข้อจำกัด: การกดอนุญาตกล้องใน Chrome/ระบบปฏิบัติการยังต้องทำโดยผู้ใช้; หากไม่อนุญาต ให้ใช้ปุ่มถ่ายภาพแทนบนมือถือ

## Handoff - 2026-09-26 (Codex แก้ ZXing ต้องใช้ video element)

- Branch: `codex/simplify-pos-customer-flow`
- Commit: `4e4fbfc`
- ทำอะไร: แยก `<video id="qr-video">` สำหรับ `ZXingBrowser.decodeFromConstraints()` และไม่ส่ง `<div id="qr-reader">` ให้ ZXing อีกต่อไป; สลับแสดง/ซ่อน element ตามตัวอ่านที่กำลังทำงาน และคืน layout เมื่อปิดกล้อง
- ทดสอบ: `php artisan test tests/Feature/WarehouseMobileTest.php` ผ่าน 4 tests / 28 assertions; `git diff --check` ผ่าน
- Deploy: workflow `36227490051` ผ่านครบและเผยแพร่ production แล้ว; ตรวจหน้า `/wh` หลัง reload พบ element `qr-video` แสดงใน overlay และไม่มี error `must be a video element`

## Handoff - 2026-09-26 (Codex เติมเลขศูนย์หน้า EAN-13 จากกล้อง)

- Branch: `codex/simplify-pos-customer-flow`
- Commit: `4262409`
- ทำอะไร: `whApp.scan()` ลองค้นหาเลขที่อ่านได้ก่อน และถ้าเป็นตัวเลข 12 หลักจะลองเติม `0` เป็นเลข EAN-13 13 หลักอัตโนมัติ; รองรับช่องว่างที่ตัวอ่านอาจส่งมา
- ทดสอบ: `php artisan test tests/Feature/WarehouseMobileTest.php` ผ่าน 4 tests / 30 assertions; `git diff --check` ผ่าน
- Deploy: workflow `36227925305` ผ่านครบและเผยแพร่ production แล้ว; ตรวจ source หน้า production พบ `barcodeCandidates`, fallback เติม `0` และ `qr-video` ครบ

## Handoff - 2026-09-26 (Codex Python POS API/layout fix)
- Commit: `daa7af9`
- ทำอะไร: แก้ POS Python ให้แปลง URL เก่า `http://erp.popstarcenter.com` เป็น HTTPS อัตโนมัติก่อน ping/API โดยยังคงรองรับ IP ภายในแบบ HTTP; ลด layout เป็นสินค้า 45% / รายการขาย 55%, compact/small, การ์ดสินค้าไม่ยืดเต็ม viewport และลด numpad เพื่อให้รายการที่ยิงกับยอดรวมเห็นเด่นขึ้น; เครื่องที่ยัง cache layout รุ่น 1 แบบเดิมจะ migrate เป็น layout ใหม่อัตโนมัติ
- ทดสอบ: Python POS `183 tests` ผ่าน; Laravel full test ผ่าน; Laravel POS/layout focused `23 tests / 152 assertions` ผ่าน; `py_compile` และ `git diff --check` ผ่าน
- Deploy: ยังไม่ deploy ERP; รอ Windows workflow build/publish installer รุ่นใหม่
- งานถัดไป: push branch, build installer รุ่นใหม่, ตรวจ artifact/self-check และตรวจลิงก์ดาวน์โหลดก่อนส่งให้ติดตั้งบนเครื่อง POS จริง

## Handoff - 2026-09-26 (Codex Python POS 0.6.21 build)
- Commit: `f8768c2` (source `daa7af9`)
- Build: GitHub Actions `36230896987` ผ่าน `test-and-package` และ `publish` ครบ; Windows executable self-check และ Inno Setup artifact verification ผ่าน
- Publish: `https://popstarcenter.com/download/python-pos` และ `https://erp.popstarcenter.com/download/python-pos` ตอบ HTTP 200, Content-Disposition เป็น `PopCentral-POS-UAT-0.6.21-setup.exe`, ขนาด 174,671,155 bytes
- Deploy: publish เฉพาะ installer แล้ว; ยังไม่ได้ deploy source Laravel/layout default ขึ้น production
- งานถัดไป: ติดตั้งรุ่น 0.6.21 บนเครื่อง POS Windows, ตรวจ ping/API, เลือกคนขาย → เปิดกะ, ยิงสินค้า 1 รายการ และตรวจบิล/คิว sync กับ ERP

## Handoff - 2026-09-26 (Codex แก้หน้าโหลดและ HTTPS startup)
- Commit: `91f652d`
- ทำอะไร: รวมปุ่มดาวน์โหลด Python POS ในหน้า Workbench ให้เหลือปุ่มหลักเดียวพร้อมเลขรุ่น/ชื่อไฟล์/ขนาด/เวลาที่อัปเดต, ปรับการ์ดดาวน์โหลดและข้อความ HTTPS ให้ทันสมัยขึ้น, และแสดงเลขรุ่นใน Settings/Build Center
- ทำอะไรเพิ่มเติม: แยกตัวค้นหา installer กลางเพื่อเลือกไฟล์รุ่นสูงสุดจากทั้งโฟลเดอร์ใหม่และ legacy, บันทึกกติกาใน `PROJECT_MEMORY.md` ว่าหน้าดาวน์โหลดต้องบอกรุ่นและห้ามมีปุ่มซ้ำ
- ทำอะไรเพิ่มเติม: POS Python ล้าง BOM/ช่องว่างและ canonicalize `HTTPS://ERP.POPSTARCENTER.COM`, ยอมรับ scheme ตัวพิมพ์ต่างกัน, อัปเกรด public HTTP เดิมเป็น HTTPS และไม่ re-raise traceback ซ้อนใน Windows windowed build
- ทดสอบ: `python3 -m unittest discover -s apps/pos-python/tests -p 'test_*.py'` → **184 tests ผ่าน**; `php artisan test --compact` → **450 tests, 449 passed, 1 skipped, 6 incomplete**; PHP lint 4 ไฟล์ผ่าน; `git diff --check` ผ่าน
- Deploy: ยังไม่ deploy source Laravel; commit พร้อม push และรอ Windows UAT build/publish รุ่นถัดไป
- งานถัดไป: build/publish installer รุ่นใหม่, ตรวจลิงก์หน้าโหลดบน production และติดตั้งทดสอบบน Windows POS จริง

## Handoff - 2026-09-26 (Codex Python POS 0.6.22 publish)
- Source: `91f652d` และ handoff `e05aa28` บน branch `codex/simplify-pos-customer-flow`
- Build: GitHub Actions `36231997932` ผ่านครบทั้ง Python tests, executable self-check, Inno Setup และ artifact verification
- Publish: workflow publish สำเร็จ; `https://erp.popstarcenter.com/download/python-pos` และ `https://popstarcenter.com/download/python-pos` ตอบ HTTP 200 และส่งไฟล์ `PopCentral-POS-UAT-0.6.22-setup.exe` ขนาด 174,722,646 bytes
- Deploy: เผยแพร่ installer แล้ว; **ยังไม่ได้ deploy source Laravel** เพราะรอคำสั่ง deploy ของเจ้าของโปรเจกต์
- งานถัดไป: ติดตั้งรุ่น 0.6.22 บน Windows POS จริง; หลัง owner สั่ง deploy ให้ deployหน้า Workbench/Settings แล้วตรวจว่ามีปุ่มเดียวพร้อมเลขรุ่นบน production

## Handoff - 2026-09-26 (Codex Python POS 0.6.23 legacy URL repair)
- Commit: `cd833bb` บน branch `codex/simplify-pos-customer-flow`
- สาเหตุ: installer รุ่นก่อนหน้าพบ config ที่เก็บ public endpoint เป็น `https.erp.popstarcenter.com` หรือ hostname โดยไม่มี `://` ทำให้ตัวตรวจ HTTPS ปฏิเสธก่อนเริ่มเรียก `/api/pos/ping`
- ทำอะไร: normalize เฉพาะโดเมน public ของ PopCentral ให้ซ่อมรูปแบบ URL เก่ากลับเป็น `https://erp.popstarcenter.com` อัตโนมัติ และลบปุ่มดาวน์โหลดซ้ำจากรายการประวัติ Build
- ทดสอบ: Python POS **185 tests ผ่าน**; focused Laravel POS download tests **10 tests / 39 assertions ผ่าน**; `git diff --check` ผ่าน
- Build/Publish: GitHub Actions `36232801519` ผ่านครบ; `https://erp.popstarcenter.com/download/python-pos` ตอบ HTTP 200 และส่ง `PopCentral-POS-UAT-0.6.23-setup.exe`
- Deploy: เผยแพร่ installer แล้ว; source Laravel หน้า UI ยังรอคำสั่ง deploy ของเจ้าของโปรเจกต์
- งานถัดไป: ติดตั้ง 0.6.23 ทับบนเครื่อง Windows แล้วทดสอบ ping → ดึงสินค้า → เลือกแคชเชียร์ → เปิดกะ → ขาย/ซิงก์

## Handoff - 2026-09-26 (Codex แยกผล API health ออกจากคิว sync)
- Commit: `79e447d` บน branch `codex/simplify-pos-customer-flow`
- สาเหตุที่รายงานผ่านผิด: `SyncWorker` ตั้งสถานะออนไลน์ตั้งแต่เริ่มและใช้ `pending == 0` เป็นหลัก จึงดูเหมือน sync ผ่านทั้งที่ไม่มี request ยืนยัน Device Token
- ทำอะไร: ให้สถานะออนไลน์เป็นจริงได้หลัง `/api/pos/ping` ผ่านเท่านั้น, แสดง `ยืนยัน Device Token ผ่าน` แยกจากสถานะคิว, และให้ปุ่มทดสอบรายงานผล ping/API โดยตรงพร้อม error ที่อ่านได้
- ทดสอบ: Python POS **186 tests ผ่าน**; `git diff --check` ผ่าน
- Build/Publish: GitHub Actions `36233746539` ผ่านครบ; URL ดาวน์โหลดตอบ HTTP 200 และส่ง `PopCentral-POS-UAT-0.6.24-setup.exe`
- Deploy: เผยแพร่ installer แล้ว; source Laravel หน้าโหลดเดิมยังรอคำสั่ง deploy ของเจ้าของโปรเจกต์
- งานถัดไป: ติดตั้ง 0.6.24 แล้วเปิดเมนูตั้งค่า → การ Sync และ API → กด “ทดสอบการเชื่อมต่อและ sync แคชเชียร์”; ต้องเห็น `Device Token ยืนยันกับ ERP ผ่านแล้ว` ก่อนถือว่าออนไลน์

## Handoff - 2026-09-27 (Codex แก้ token binding และกติกาสินค้าชั่ง)

- Branch: `codex/simplify-pos-customer-flow`
- ทำอะไรฝั่ง ERP: เพิ่มการ์ดขั้นตอนบนหน้าเครื่องมือ POS ให้เห็นชัดว่าแอดมินต้องเลือกสาขา + ผู้ใช้ POS → สร้าง Device Token → วาง token ใน POS; ปุ่มพาไปหน้า `ตั้งค่า?tab=pos-download` โดยตรง และบัญชีที่ไม่มี `settings.manage` จะเห็นข้อความให้ผู้ดูแลระบบดำเนินการ
- ทำอะไรฝั่ง ERP: เปลี่ยนชื่อแท็บเป็น `ผูกเครื่อง / Device Token`, เปิดแท็บจาก query string ได้, และหลังสร้าง/หมุน/ลบ token จะกลับมาที่แท็บผูกเครื่อง ไม่หลุดไปหน้าตั้งค่าทั่วไป; token ยังคงถูกเก็บกับ `branch_id`, `user_id` และ `terminal_code` ของ `PosDevice`
- ทำอะไรฝั่ง Python POS: การเลือกการ์ดสินค้าปกติไม่ถามจำนวน/น้ำหนักแล้ว และเพิ่มเข้าบิล 1 หน่วยทันที; สินค้าชั่งเท่านั้นที่เปิด dialog น้ำหนัก; การยิงบาร์โค้ดปกติยังเพิ่ม 1 หน่วย และป้ายชั่ง 800/801 ยังคำนวณน้ำหนักจากฉลากตาม profile
- ทดสอบ: `python3 -m unittest discover -s apps/pos-python/tests -v` → **187 tests ผ่าน**; `php artisan test --compact` → **450 tests, 449 passed, 1 skipped, 6 incomplete, 3474 assertions**; `php artisan view:cache` และ `git diff --check` ผ่าน
- Build/Publish: GitHub Actions `36294124278` ผ่านครบทั้ง Python tests, executable self-check, Inno Setup และ publish; `https://erp.popstarcenter.com/download/python-pos` ตอบ HTTP 200 และส่งไฟล์ `PopCentral-POS-UAT-0.6.25-setup.exe` ขนาด 174,709,764 bytes
- Deploy: owner สั่ง `deploy` แล้ว; production workflow `36294643809` ผ่านทั้ง full test, frontend build, upload release และ `scripts/deploy.sh` จาก commit `0e53294`
- ตรวจหลัง deploy: `/bplus/pos-workbench` ตอบ `302` ไป login ตามสิทธิ์, `/api/pos/ping` ตอบ `401 Unauthorized` ตามปกติเมื่อไม่ส่ง Device Token (ไม่ใช่ 404), และ `/download/python-pos` ตอบ `200` พร้อม `PopCentral-POS-UAT-0.6.25-setup.exe`
- งานถัดไป: เปิดหน้าเครื่องมือ POS ด้วยบัญชีที่มี `settings.manage` เพื่อกด `ผูกสาขา / ออก Device Token`; จากนั้นติดตั้ง 0.6.25 บน Windows POS จริงและทดสอบ ping → sync → เลือกคนขาย → เปิดกะ → ยิงสินค้าปกติ/สินค้าชั่ง

## Handoff - 2026-10-16 (Claude: แก้สแกน QR/Barcode)
- Branch: `claude/fix-pos-scanner` (จาก `origin/main` 8eaf600)
- ทำอะไร:
  - แก้ bug สแกนกล้อง/รูปบน Web POS แล้วสินค้าไม่เข้าตะกร้า (dedup ของ `acceptScannerCode` ชนกับ `scanSearch`)
  - เลิกกันซ้ำ 1 วินาทีกับเครื่องสแกน keyboard (ยิงสินค้าเดิมติดกันได้); กล้องกันซ้ำ 1.5 วินาทีแยกเอง
  - Web POS และคลังมือถือบันทึก `product_scan_logs` ผ่าน `POST /pos/scan-logs`, `POST /wh/scan-logs` (`ProductScanLogController`)
  - ปุ่มไฟฉาย (ถ้ากล้องรองรับ), ปุ่ม "ถ่ายรูปบาร์โค้ด" (`capture=environment`) ถูกเน้นเมื่อเปิดกล้องสดไม่ได้
  - ป้ายราคา: เลือกบาร์โค้ด+QR / บาร์โค้ด / QR, EAN-13 ผิด check digit fallback เป็น Code128, แสดง error บนป้าย
- ทดสอบ: `php artisan test` (PHP 8.3, SQLite) 470 รายการ ผ่าน 469; ที่ไม่ผ่านคือ
  `FinanceSecurityControlTest::test_operations_page_stays_available_when_a_backup_checksum_is_unreadable` เพราะรันเป็น root (chmod 0000 ไม่มีผล) ไม่เกี่ยวกับงานนี้;
  `ProductScanLogTest` 8/8 ผ่าน; `node --check` สคริปต์ inline ของ `/pos` และ `/wh` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้รัน `pnpm run build`; UAT กล้อง Android/iPhone, ไฟฉาย, เครื่องสแกนจริง, พิมพ์ A4;
  library ยังโหลดจาก unpkg (ยังไม่ bundle ผ่าน Vite); Web POS ยังค้นสินค้าออนไลน์เท่านั้น
- Deploy: ยังไม่ deploy (ไม่มี migration ใหม่)
- งานถัดไป: bundle html5-qrcode/bwip-js/zxing ผ่าน Vite, UAT อุปกรณ์จริง

## Deploy - 2026-10-16 (claude/fix-pos-scanner → production)
- เจ้าของสั่ง deploy; ใช้ GitHub Actions `Deploy ERP` (production) run 38837350569 จาก commit `81e73fb`
- ผล: job test ผ่าน, job deploy ผ่าน (รวม 7 commit ของ main ที่ต่อจาก e535a05 ด้วย เช่น migration `2026_10_04_000201_assign_depreciation_account_roles`)
- Smoke หลัง deploy: `/login` 200, `/build/manifest.json` 200, `/pos` และ `/wh` redirect ไปหน้า login ตามปกติ
- ยังไม่ได้ดู log migration/erp:health ของ run (proxy บล็อกการดาวน์โหลด log) ให้ดูที่หน้า Actions
- ยังต้อง merge branch เข้า main และทำ UAT กล้อง/เครื่องสแกน/พิมพ์ A4 บนอุปกรณ์จริง

## Handoff - 2026-10-16 (Claude: Web POS ขายออฟไลน์)
- Branch: `claude/web-pos-offline` (ต่อจาก `claude/fix-pos-scanner`)
- ทำอะไร: Web POS ขายออฟไลน์แบบ PWA ตาม `docs/POS-WEB-OFFLINE.md`
  - `public/pos-offline.js` (IndexedDB), `public/pos-sw.js` v3, Alpine ใน `pos/index.blade.php`
  - migration `2026_10_16_000001_create_pos_offline_sales_table`, `PosOfflineSaleController`, หน้า `/pos/offline-sales`
  - `PosController::checkout` รับ `X-Offline-Uuid` (web เท่านั้น) กันบิลซ้ำ และใส่หมายเหตุเวลาขายจริงเฉพาะบิลจากคิว
  - `erp:reset-transactions` รวม `pos_offline_sales`
- ทดสอบ: `php artisan test` 480 รายการ ผ่าน 479 (ที่ไม่ผ่านคือ FinanceSecurityControlTest เพราะรันเป็น root เหมือนรอบก่อน);
  `PosOfflineSaleTest` 10/10 รวมเทสต์ที่ผ่าน checkout จริงไม่ mock; ทดลองถอดการค้นบิลเดิมออก → เทสต์แดงจริง;
  `pos-offline.js` ทดสอบใน Chromium (บันทึก/ค้นบาร์โค้ด/แพ็ค/SKU/คิว) ผ่าน; `node --check` สคริปต์ inline ของ `/pos` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ทดสอบ end-to-end บนเบราว์เซอร์กับ Host จริง (UAT 6 ข้อใน docs);
  `pnpm run build` ใน sandbox ไม่ได้ (fonts.bunny.net ถูกบล็อก) ให้ CI build; ไม่ได้แก้ TS
- Deploy: ยังไม่ deploy (มี migration ใหม่ 1 ไฟล์ — สร้างตารางใหม่อย่างเดียว)
- งานถัดไป: UAT ออฟไลน์บนเครื่องสาขา 1 เครื่องก่อนเปิดทุกสาขา

## Deploy - 2026-10-16 (claude/web-pos-offline → production)
- เจ้าของสั่ง deploy; GitHub Actions `Deploy ERP` (production) run 38841224684 จาก `b993c0c`: test ผ่าน, deploy ผ่าน
- Smoke: `/login` 200, `/build/manifest.json` 200, `/pos-offline.js` 200, `/pos-sw.js` 200 (cache `popstar-pos-v3`),
  `/pos`, `/pos/ping`, `/pos/offline-sales` redirect ไป login ตามปกติ
- ยังไม่ได้ดู log migration `pos_offline_sales` (proxy บล็อก log) และยังไม่ได้ทำ UAT ออฟไลน์ 6 ข้อใน `docs/POS-WEB-OFFLINE.md`

## Handoff - 2026-10-16 (Claude: POS Python บิลที่ ERP ปฏิเสธ → ต้องตรวจสอบ)
- Branch: `claude/pos-python-review` (ต่อจาก `claude/web-pos-offline`)
- ปัญหาเดิม: บิลที่ ERP ตอบ 422 ค้างในเครื่อง POS ลองใหม่ทุก ≤15 นาทีไม่รู้จบ ผู้จัดการไม่เห็นใน ERP (มีแค่ Log::warning)
- ทำอะไร:
  - ERP: `PosApiController::checkout` เก็บบิล 422 ที่ key เป็น UUID ลง `pos_offline_sales` (source desktop) ตอบ `needs_review: true`; ส่งใหม่สำเร็จปิดรายการเอง
  - migration `2026_10_16_000002_add_device_source_to_pos_offline_sales`; หน้า `/pos/offline-sales` แสดงเครื่อง POS
  - POS Python: `sync_service` สถานะ `needs_review` หยุดยิงซ้ำ, `review_sales()`, `requeue_review_sales()`; worker นับ `review`; หน้าสถานะมีรายการ + ปุ่มส่งใหม่
- ทดสอบ: `php artisan test` 485 รายการ ผ่าน 483 (FinanceSecurityControlTest ล้มเพราะรันเป็น root, อีก 1 ไม่ใช่ failure);
  `PosDesktopRejectedSaleReviewTest` 5/5; POS Python `unittest` 210 รายการ ผ่าน 208 — 2 error เดิมจาก sandbox ไม่มีโมดูล `qrcode`;
  ถอดการตรวจ needs_review ออก → เทสต์ใหม่แดงจริง; ui.py ตรวจแค่ compile (ไม่มี PySide6 ใน sandbox)
- ยังไม่ทดสอบ: หน้าจอ PySide6 จริง, installer Windows (ต้อง build ผ่าน GitHub Actions + ออกรุ่นใหม่ให้สาขา)
- Deploy: ยังไม่ deploy

## Deploy - 2026-10-16 (claude/pos-python-review → production + POS 0.6.28)
- ERP: GitHub Actions `Deploy ERP` run 38846628464 จาก `46962da` test/deploy ผ่าน (migration `2026_10_16_000002` รันในขั้น deploy — ยังไม่ได้เปิด log ดู)
- POS Python: run 38846794930 (version 0.6.28, publish) ผ่าน test-and-package + publish
- ตรวจ: `/download/python-pos` 200 `PopCentral-POS-UAT-0.6.28-setup.exe` 178,557,216 bytes, `/login` 200, `/api/pos/ping` 401 (ไม่มี token ตามปกติ)
- งานถัดไป: ติดตั้ง 0.6.28 ที่สาขา 1 เครื่อง ทดสอบบิลที่ ERP ปฏิเสธ → ขึ้น "ต้องตรวจสอบ" ทั้งในเครื่องและ `/pos/offline-sales` → แก้ต้นเหตุ → กดส่งใหม่

## Handoff - 2026-10-16 (Claude: เอาหน้าซ้ำซ้อนออก)
- Branch: `claude/remove-redundant-pages` (ต่อจาก `claude/pos-python-review`)
- เอาออก: `/pos/compare` + ปุ่ม "เทียบ UI" + `public/pos-desktop-preview` (เทียบกับ Vue/Tauri POS ที่เลิกใช้แล้ว),
  `/erp-mockup/*` (หน้าข้อมูลจำลอง ErpMockupController/ErpMockData), `/greenfield` (หน้า starter Tailwind v4 + `resources/css/app.css`)
- ไม่เอาออก (ต้องให้เจ้าของตัดสิน): Web POS สาธารณะที่ `pos.popstarcenter.com` (`pos/browser.blade.php`, ใช้ Device Token) ซ้อนกับ `/pos`;
  `dashboard-odoo` (ธีมให้ผู้ใช้เลือก), `/pos/preview` (ใช้ใน POS designer), `apps/pos-desktop` (เก็บไว้ rollback ตาม PROJECT_MEMORY), หน้า legacy (อ้างอิงตามนโยบาย)
- ทดสอบ: `php artisan test` 476 ผ่าน 474 (FinanceSecurityControlTest ล้มเพราะรันเป็น root เหมือนเดิม)
- หมายเหตุ deploy: rsync ไม่มี `--delete` ไฟล์เก่าบน server ยังอยู่แต่ไม่มี route เข้าถึง ยกเว้น `public/pos-desktop-preview/` ที่ยังเปิดได้ตรง ๆ ต้องลบบน server ด้วยมือ

## Handoff - 2026-10-16 (Claude: เลิก Web POS ที่ pos.popstarcenter.com + ล้างไฟล์ค้างบน server)
- เจ้าของยืนยันให้ลบ: `pos.popstarcenter.com/` redirect ไป `/download/python-pos`; ลบ `PosController::browser()` และ `pos/browser.blade.php`
- `scripts/deploy.sh` ลบไฟล์ที่เลิกใช้ตามรายชื่อ `RETIRED_PATHS` (rsync ไม่มี --delete) รวม `public/pos-desktop-preview`
- ทดสอบ: `php artisan test` 475 ผ่าน 473 (FinanceSecurityControlTest ล้มเพราะรันเป็น root)

## Hotfix - 2026-10-16 (Claude): POS checkout ล้มทุกบิลตั้งแต่ deploy web-pos-offline
- อาการ: `PosController::checkout` ใช้ `$clientBillUuid` ใน `DB::transaction` closure แต่ไม่ได้อยู่ใน `use (...)`
  → ErrorException ทุกบิล (ทั้ง Web POS และ `/api/pos/checkout` ของ POS Python) ตั้งแต่ deploy `b993c0c` (~09:40)
- พบจาก: `POS Python e2e` workflow แดงตั้งแต่ `claude/web-pos-offline` และรันซ้ำในเครื่องได้ (`Undefined variable $clientBillUuid`)
- ทำไมเทสต์ไม่จับ: `PosOfflineSaleTest` mock checkout ทั้งหมด และไม่มีเทสต์ checkout จริงฝั่ง web
- แก้: เพิ่ม `$clientBillUuid` ใน `use`; e2e script ยอมรับ key `review` ใหม่
- ตรวจ: e2e Python → Laravel ผ่าน + `uat:reconcile` ผ่านทุกเกณฑ์
- ผลกระทบ: POS Python เก็บบิลในคิวและส่งใหม่เองหลัง deploy; Web POS แสดง error ทุกบิลในช่วงนั้น

## UAT อัตโนมัติ - 2026-10-16 (Claude)
- `ErpJourneyUatTest`: ผ่าน route จริงด้วยข้อมูล UAT- (seed_uat_data.php)
  1) ซื้อเชื่อ 20×40 → สต๊อก +20 → เจ้าหนี้ 800 → จ่ายโอน 800 → เจ้าหนี้ 0 → GL ดุล → `uat:reconcile` ผ่าน
  2) ใบจอง (ไม่ตัดสต๊อก) → แปลงขายเชื่อ (ตัดสต๊อก, ลูกหนี้ 600) → วางบิล → รับโอน 600 → ลูกหนี้ 0 → นำเข้า Statement → กระทบยอดตรง → GL ดุล → reconcile ผ่าน
- `PosWebCheckoutRealTest`: checkout Web POS จริง + `X-Offline-Uuid` ส่งซ้ำได้บิลเดิม, คิวออฟไลน์ลงบิลจริง; ถอด fix ออกแล้วเทสต์แดงจริง
- CI บน main: PostgreSQL UAT ผ่าน, POS Python e2e ผ่านหลัง hotfix (รันในเครื่องพร้อม `uat:reconcile`)
- ยังทำไม่ได้จาก sandbox: restore drill บน server จริง, UAT อุปกรณ์จริง (กล้อง/เครื่องสแกน/POS 0.6.28/ขายออฟไลน์)

## UAT Web POS ในเบราว์เซอร์จริง - 2026-10-16 (Claude)
- `tools/uat/webpos/*` (Playwright + Chromium) บนเซิร์ฟเวอร์ local: ทุก CHECK ผ่าน
  keyboard wedge ยิงซ้ำเร็วได้ 2 ชิ้น, `acceptScannerCode` เพิ่มลงตะกร้า, Service Worker คุมหน้า, catalog 50 รายการใน IndexedDB,
  ตัดเน็ต → ขายในเครื่อง `OFF-…`, ปิดเปิดแอปตอนออฟไลน์คิวยังอยู่, ต่อเน็ต → sync เหลือ 0, เน็ตหลุดหลัง server บันทึก → ไม่เกิดบิลซ้ำ, `uat:reconcile` ผ่าน
- บั๊กที่เจอและแก้: ค้นสินค้าที่ตอบ 500 ทำให้ POS คิดว่า Host ล่ม แล้วบิลออนไลน์ถัดไปไปเข้าคิวออฟไลน์ทั้งที่ server ยังดี
  → นับ Host ล่มเฉพาะเน็ตหลุด/502/503/504 และถาม Host อีกครั้งก่อนสลับไปขายในเครื่อง
- `pnpm run build` ผ่านเมื่อปิดการโหลดฟอนต์ bunny (sandbox บล็อก fonts.bunny.net) — CI build ได้ตามปกติ
- Backup: server มี `erp:backup --keep-days=30` ทุกคืน 02:15 ผ่าน scheduler อยู่แล้ว; ยังขาดสำเนานอกเครื่อง (rclone ไม่ได้ติดตั้ง)

## Handoff - 2026-10-27 (Claude: P1 ข้อ 1–4 จากรายงาน E2E)
- Commits: `581440a` product picker กลาง, `6b415d6` ฟอร์มบันทึกเงียบ, `397ca11` รวมสาขาซ้ำ + กันสาขาไม่มีคลัง,
  `5658e2a` นโยบายสต๊อกติดลบรายสาขา, `f63f66f` ปิด picker จาก backdrop
- Deploy: แล้ว ผ่าน workflow `Deploy ERP` production run `40473812567` (test + deploy ผ่าน, migration
  `2026_10_26_000135_add_negative_stock_policy_to_branches` ผ่าน, `erp:health` ผ่านทุกข้อ) — รอบนี้พา `a35bd59`
  (backup แบบ streaming) ที่ค้าง deploy ขึ้นไปด้วย
- ใหม่: `erp:merge-branches --from --into --dry-run` (เช็คทุก unique index ที่มี branch_id ก่อนย้าย),
  `erp:stock-negative-report --branch --csv --fix-opening --as-of --dry-run` (ยกยอดผ่าน `OpeningBalanceService`
  ลง GL Dr สินค้าคงเหลือ / Cr 3030 และ run ชนิด `stock_negative`), หน้า `/settings/stock-policies`
- ข้อ 5 (approval ใบรับคืน) ไม่ได้ทำ: main มี `WorkflowDefinition` + `SaleReturnController::approve()` อยู่แล้ว
- ยังไม่ได้รันบนข้อมูลจริง: `erp:merge-branches --from=0001 --into=HQ` และ `erp:stock-negative-report --fix-opening`
  — รอเจ้าของสั่ง ให้รัน `--dry-run` ก่อนทุกครั้ง; นโยบายสต๊อกทุกสาขาเริ่มที่ "ยอมให้ติดลบ" (พฤติกรรมเดิม)
- ข้อควรระวังที่เจอ: ห้ามรัน `scripts/deploy-ssh.sh` จาก git worktree — `.git` ใน worktree เป็นไฟล์ ไม่ถูก
  `--exclude='.git/'` กันไว้ rsync `--delete` จะลบ `.git/` บน server ทิ้ง (dry-run เห็น `*deleting .git/...`)

## Handoff - 2026-10-27 (Codex: รับงาน session เดิมและข้อ 10 ใบวางบิล)
- Commit: `8680725` — เปลี่ยนสถานะใบวางบิลตามยอดลูกหนี้อัตโนมัติ
- รับไม้ต่อ: pull main จาก `8c4967a` เป็น `15f31df`; fetch จาก worktree เดิมและ fast-forward งานที่ยังไม่ push ทั้ง 5 commit (`21fd98a`, `02a9266`, `1a04e65`, `6c07f94`, `89eef43`) เข้ามา ไม่มี rebase เพราะฐานตรงกับ origin/main
- ทำอะไร: ลงทะเบียน CustomerOpenItemObserver ด้วย ObservedBy; เมื่อ balance_amount/status เปลี่ยน ตรวจทุกใบวางบิล open/collected ที่เกี่ยวข้อง เปลี่ยนเป็น collected เมื่อทุกยอดค้าง ≤ 0.01 หรือกลับเป็น open เมื่อหนี้กลับมา ไม่เปลี่ยนใบ cancelled และอยู่ใน transaction เดียวกับบริการรับชำระ/ปรับหนี้
- ตรวจเส้นทางเขียนลูกหนี้: CustomerPaymentService, SaleReturnService, CreditDebitNoteService ใช้ model update; query builder ใน OpeningBalanceService เป็น insert ยอดยกมาใหม่ (ยังไม่มีใบวางบิล) และ reset-transactions ล้างใบวางบิลด้วย ไม่พบ query-builder update ยอดลูกหนี้ที่ข้าม observer ใน app
- ทดสอบ: งานเดิมก่อนเพิ่มข้อ 10 `php artisan test` ผ่าน (540 tests, passed 539, skipped 1); หลังเพิ่มข้อ 10 ผ่าน (543 tests, passed 542, skipped 1; runner รายงาน incomplete 6 เหมือน baseline); รวมหลายใบขาย/หลายใบวางบิล, ยอด 0.01, หนี้กลับมา, ใบ cancelled, rollback และรับชำระเช็คจริง→เช็คเด้ง; `vendor/bin/pint --dirty` ผ่าน; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่รัน PostgreSQL หรือ UAT บน production; ไม่ backfill สถานะใบวางบิลเก่าจนกว่าจะมีการเปลี่ยนยอด/สถานะลูกหนี้; มี migration เดิมจากข้อ 8–9 ที่ยังต้อง deploy ตามขั้นตอน
- Deploy: ยังไม่ deploy และไม่ได้แก้ข้อมูล production
- งานถัดไปตามไฟล์ส่งต่อ: ข้อ 11 void พร้อมเหตุผล/กลับสต๊อก GL AR/AP และ audit, 12 เลือกบัญชีธนาคาร, 13 เปิดกะ POS, 14 ผลิต, 16 เลขใบจอง, 17 artisan แก้/รายงานข้อมูลหลักแบบ dry-run, 18 แจ้งเตือนตรวจนับค้าง; ข้อเหล่านี้ยังไม่ได้ทำในรอบนี้ ข้อ 15 อยู่ใน `02a9266` แล้ว
- การคลีน production: รอเจ้าของอนุมัติทุกขั้นและต้องแสดง dry-run ก่อน; ความหมายของ “ใบขายเก่าเอาออก” ยังไม่ได้ยืนยัน ห้ามรัน reset-transactions โดยตีความเอง
- ไฟล์ `docs/servers.md` เป็น untracked ที่มีอยู่ก่อนเริ่ม ไม่แก้และไม่ commit

## Handoff - 2026-10-27 (Codex: รับรายงาน UAT 14 ข้อ)
- Commits: `faf7258` ป้ายราคาแก้ไข/ลบ, `53b32ef` Pipeline AJAX ค้นลูกค้า, `6249c39` จำกัด Backup/schema เฉพาะ central admin, `84a2631` รายการสมาชิกก่อนฟอร์ม, `8d04c72` ซ่อนหมวดยกเลิกใน Web POS, `759548d` เตือน/กรองผู้ใช้ไม่มีสาขา, `cd94810` แนะนำตั้งบัญชีธนาคารและ validation, `4f53022` อธิบายราคา fallback, `b9ef413` เครื่องมือรายงาน read-only และลบป้ายทดสอบตรงตัว; commit ถัดมาเพิ่ม x-data ให้ validation ฟอร์ม Pipeline ทำงาน
- ทำอะไร: แก้โค้ดตามข้างต้น พร้อมเอกสารแยกผลตรวจทุกข้อและงานที่ยังต้องข้อมูลจริงใน `docs/uat/2026-10-27-menu-readiness.md`; บัญชีส่วนกลางยังให้ branch_id=null ตามหน้าที่ ไม่ตั้งสาขาเดาเอง
- ข้อข้อมูลจริง: เตรียม `erp:uat-readiness --dry-run` (อ่านอย่างเดียวเสมอ ไม่เชื่อม MSSQL) รายงานผู้ใช้/ธนาคาร/ลูกค้าที่ข้อมูลขาด/ผู้จำหน่าย 9,A00003/เอกสารที่ต้องตรวจ/วันที่ PO และรอบรับ/ราคาสินค้า/legacy import/ยอดวันนี้และ7วัน; `erp:remove-test-price-tag --dry-run` ตรวจเฉพาะ TEST01 + TEST-Claude ก่อนคำสั่งลบจริงที่เก็บ audit และปฏิเสธชื่อไม่ตรง ยังไม่ได้รันทั้งสองบน production
- ผลตรวจที่ควรรู้: dashboard ค่าเริ่มต้น 7 วัน ส่วน executive วันนี้ ต้องเทียบวัน/สาขาเดียวกันก่อนชี้ว่า GL ผิด; product_prices 0 แถวไม่ได้แปลว่าสินค้า sync 0 เพราะ POS fallback default_price; ห้าม import ประวัติ BPlus เพื่อแก้รายงาน 0 โดยขัดนโยบาย legacy
- ทดสอบ: `php artisan test` รอบสุดท้าย 556 tests, passed 555, skipped 1, ไม่มี failure/error, runner รายงาน incomplete 6 เหมือน baseline; 4023 assertions; รันทั้งชุดระหว่างแต่ละกลุ่มแก้ไขด้วย; `vendor/bin/pint --dirty` ผ่าน; `git diff --check` ผ่าน; `node --check` สคริปต์ Pipeline ผ่าน (แทน Blade route ด้วย URL ชั่วคราวเฉพาะตรวจ syntax)
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ UAT เบราว์เซอร์/อุปกรณ์จริง ไม่ทดสอบ PostgreSQL หรือ production flow; ไม่มี migration ใหม่; เปลี่ยนสิทธิ์ Backup/schema ให้ต้องมี global users.manage+settings.manage จึงต้องตรวจ admin จริงก่อน deploy; การซ่อนหมวดแก้เฉพาะ Web POS ไม่ใช่ Python POS
- Deploy: ยังไม่ deploy; ไม่ลบ TEST01 หรือธุรกรรม production ไม่แก้ master data จริง
- รอข้อมูลจากเจ้าของ: mapping ผู้ใช้→สาขา และบัญชีธนาคาร/ผังบัญชีจริง (ถามแล้วระหว่างทำงาน ยังไม่ตอบ); เกณฑ์ลูกค้า 291 ราย/รายการธุรกรรมทดสอบที่ยืนยันแล้ว/รายงาน BPlus และวันสาขาที่คาดหวัง
- งานถัดไป: รอคำสั่ง deploy ตาม OPERATIONS; รัน dry-run ให้เจ้าของดูก่อนแก้ข้อมูลจริง; งาน session ก่อนข้อ 11–14,16–18 ยังคงค้าง โดยเฉพาะ void กลับ stock/GL/AR/AP และการเลือกบัญชีธนาคารผูก GL ทุกหน้ารับจ่าย ห้ามใช้ reset-transactions แทนการล้างเฉพาะเอกสารทดสอบ
- ไม่แตะ `docs/servers.md` ที่ untracked อยู่ก่อนเริ่ม

## Deploy - 2026-10-27 (Codex: UAT fixes และงาน session เดิม → production)
- เจ้าของสั่ง `deploy`; ใช้ GitHub Actions `Deploy ERP` production run `40492657123` จาก commit `64ee96e76e6758be041477bd592d87b2492feeed`: test และ deploy สำเร็จทั้งคู่; frontend build ผ่าน; rsync ไม่มี --delete
- Scope: รวมโค้ดหลัง deploy เดิม `f63f66f` ทั้ง AP payments, quotation conversion, sale-return source, credit settlement, billing-note observer และ UAT menu fixes ที่ส่งมอบถึง `adf8d3b`
- Backup ก่อน deploy: `/var/www/jeterp/storage/app/backups/erp-db-20261027-175611.sql.gz`; erp:health ก่อน deploy ผ่านทุกข้อ; ตรวจอ่านอย่างเดียวพบ active central admin ที่มี global users.manage+settings.manage 1 บัญชี
- รอบแรก `40492365759` ถูก CI test บล็อกก่อน deploy เพราะ PosCategoryVisibilityTest พึ่ง Vite manifest ในเครื่อง dev; แก้ด้วย withoutVite() ใน `64ee96e` ตามขอบเขตเทสต์ (ไม่ข้าม assertions); รัน php artisan test ในเครื่องซ้ำผ่าน 556 tests (555 passed, 1 skipped, runner incomplete 6 เหมือน baseline) แล้ว push และ deploy รอบใหม่สำเร็จ
- Migration production: `2026_10_27_000001` supplier allocation, `000002` unreferenced-return permission, `000003` source_document_id, `000004` credit_settlement — DONE ทั้ง 4 ใน deploy log และตรวจ migrate:status บน server เป็น batch 130 Ran ทั้งหมด
- ตรวจหลัง deploy: erp:health ผ่าน DB/Migration/Backup/ขาย-GL/Storage/Queue (failed jobs 0); HTTP /login และ /build/manifest.json = 200; /pos, /price-tags, /crm/pipeline, /members, /operations, /database-structure = 302 ไป authentication ตามปกติ
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ UAT หลังล็อกอินหรือสร้างเอกสารธุรกิจบน production ไม่ยืนยัน flow อุปกรณ์จริงจาก HTTP smoke อย่างเดียว
- ข้อมูลจริง: ไม่ได้รัน erp:remove-test-price-tag, erp:prune-products, reset-transactions หรือแก้ master data; TEST01 และข้อมูลทดสอบยังรอตรวจ dry-run/ขั้นตอนเดิม การอนุมัติ deploy ไม่ได้ขยายเป็นการล้างข้อมูล
- งานถัดไป: UAT ป้ายราคา/Pipeline/สมาชิก/สิทธิ์ admin บน production และรับ mapping ผู้ใช้→สาขา/บัญชีธนาคารจริง; รายละเอียดคงค้างใน docs/uat/2026-10-27-menu-readiness.md

## Handoff - 2026-10-27/28 (Claude: ล้างข้อมูลเก่า + นำเข้าลูกค้า/สินค้าชุดใหม่ บน production)
- Commits: `7e9bf8a` erp:purge-products, `7f391ba`+`34a6fd7` erp:purge-legacy-masters, `60b1420`+`57e3a9f` erp:import-popstar-export, `ac9b8da` erp:apply-unit-export (ทุกตัวมี --dry-run, ต้องมี backup ≤2 ชม., transaction เดียว, มี Feature test)
- เจ้าของรันเองบน production ตามลำดับ (deploy ล่าสุด `57e3a9f` run 40525603394): backup `erp-db-20261027-214430` → reset-transactions (1,056 แถว) → purge-products (5,332) → สร้างประเภท 900 "ค่าขนส่ง/บริการ" → backup `erp-db-20261027-215806` → purge-legacy-masters (ลูกค้า 7,422, พนักงานขาย 45, legacy_table_mappings 311) → import-popstar-export
- ผลหลังนำเข้า (ตรวจแล้ว): customers 7,183 (ตัดซ้ำชื่อ+เบอร์ 19), contacts 7,563, products 4,057 (active 3,637; CC ปิดใช้ 420 = ต้นทุน 0/#ยกเลิก#), barcodes 7,658 (SCALE_PLU 801xxx 76; ไม่นำเข้า 801 ที่ยกเลิก 7 ตัว), salesmen 0; erp:health ผ่านทุกข้อ
- ลบ MSSQL_SOURCE_* ออกจาก .env production แล้ว (สำรองที่ `.env.bak-20261027-mssql` ยังมีรหัสผ่าน รอเจ้าของสั่งลบ); LEGACY_POS_SYNC_SECRET ยังอยู่
- ค้าง/ความเสี่ยงก่อน go-live 5 พ.ย. (B006 อำนาจเจริญ):
  1. **ยังไม่ deploy `ac9b8da`** แล้วรัน `erp:apply-unit-export storage/app/imports/legacy_price_units.tsv` (ข้อมูลจากหน้า p_product1.php ของเว็บระบบเดิม อ่านอย่างเดียว) — ตอนนี้ **is_vat=false ทุกสินค้า** และทุกบาร์โค้ด unit_factor=1 (หน่วย PCS) ลัง/แพ็กตัดสต๊อกผิด; 36 SKU หน่วยขัดกันต้องตั้งเอง
  2. ไม่มีพนักงานขาย/แคชเชียร์เลย ต้องตั้งแคชเชียร์ + PIN B006 ใหม่ (เจ้าของตั้งเอง)
  3. สต๊อกเป็น 0 ทุกตัว ต้องรับเข้า/นับตั้งต้น (เว็บเดิมไม่มีคลังอำนาจเจริญ)
  4. สินค้า ~2,400 SKU ไม่ปรากฏในเว็บระบบเดิมเลย (น่าจะเลิกขาย) — เสนอเจ้าของย้ายไป CC ปิดใช้ ยังไม่ได้คำตอบ
  5. บัญชีธนาคาร/QR บริษัท (ยังเป็นเบอร์ส่วนตัว)
- ไฟล์ที่มีข้อมูลลูกค้าบนเซิร์ฟเวอร์: `storage/app/imports/popstar_customers_products.txt` ควรลบหลังเจ้าของยืนยัน
- auto-mode ของ Claude ไม่อนุญาตให้ Claude รันคำสั่งลบ/deploy บน production เอง เจ้าของรันเอง

## Handoff - 2026-10-28 (Claude: ปิดรายการแก้ข้อ 11–18 + จัดสาขา/คนขายสำหรับ go-live B001)
- ข้อมูล production ที่เจ้าของรันแล้ว: unit/VAT จาก BPlus (`erp:apply-unit-export` 4,057 สินค้า, VAT 2,181), ปิดสินค้าที่ BPlus ปิด (เปิดใช้ 1,622), เติมบาร์โค้ด BPlus 1,329 + รหัส 6 หลักให้สินค้าเปิดใช้ครบ, แก้ราคาหลักเป็นหน่วยฐาน 676 + 6 ตัวตามเจ้าของ, `erp:reset-branches` เหลือ HQ + B001 อำนาจเจริญ (เดิม B006), `erp:setup-branch-pos-staff` amnat + B001 แคชเชียร์ + M001 หัวหน้า (เจ้าของตั้ง PIN เอง), ลบหน้า/API/ข้อมูลระบบเดิมทั้งหมด
- โค้ดรายการแก้: ข้อ 11 `f890652` DocumentVoidService (ขายเชื่อ/ขายสด/รับคืน/ซื้อ/ใบเสร็จ กลับสต๊อก GL AR/AP สมุดเงินสด audit, สิทธิ์ใหม่ `documents.void`), ข้อ 13 `1af0c3a`, ข้อ 12 `336de04` เลือกบัญชีธนาคาร, ข้อ 16 `a51a707` เลขใบจอง BK+สาขา+วันที่, ข้อ 14 `5d46e5b`, ข้อ 17 `ea0b0b1` (`erp:repair-master-names`, `erp:report-duplicate-product-names`; เปลี่ยนชื่อคลังวารินไม่ต้องทำแล้วเพราะลบสาขา), ข้อ 18 `372565e`
- ทดสอบ: phpunit 616 ผ่าน, POS e2e CI + PostgreSQL UAT ผ่านบน `372565e`
- ยังไม่ deploy `f890652..372565e` (มี migration `documents.void`)
- ค้าง: ชื่อผู้จำหน่ายเพี้ยน 10 ราย ต้องดึงจาก BPlus APFILE (สคริปต์ให้เจ้าของรัน) แล้วรัน `erp:repair-master-names --suppliers=...`; หน่วยเพี้ยนไม่มีใครใช้ 74 รายการ `--drop-unused-units`; QR/บัญชีธนาคารบริษัท; สต๊อกตั้งต้น; เครื่อง POS จริง; คู่มือเทส `docs/uat/2026-10-28-b001-golive-test.md`

## Handoff - 2026-10-29 (Codex: POS Python unit coverage production preflight)
- แก้ POS barcode cart ให้ใช้ราคาบาร์โค้ด/หน่วยขายที่ ERP ส่งมา, เก็บ unit ID/name ใน SQLite, ไม่รวมบรรทัดขายที่เป็นคนละบาร์โค้ด/หน่วย; ปรับ planner ให้เลือกสินค้าที่มีสต็อกโดยยังบังคับครอบคลุม unit/barcode universe ทั้งแค็ตตาล็อก และตรวจ exact barcode/ราคา live ก่อนเปิดกะ
- Production read-only preflight ผ่าน: เครื่อง `POS-B001-01`, branch 34, สินค้า active 1,622; plan ที่มีสต็อก 82 SKU ครอบคลุมหน่วยขาย 109 class และ barcode `CUSTOM`, `EAN13_STANDARD`, `SCALE_PLU`; exact lookup/ราคา ERP ตรงครบ 109 barcode
- ใบรับเข้าทดสอบที่บันทึกแล้ว: `POB00120261029001`, 82 SKU × 10 หน่วยฐาน, ฿48,086.80 ซื้อเชื่อกับ `UAT-POS-TEST`; เป็นสต็อก/เจ้าหนี้จริง ต้องให้เจ้าของจัดการก่อนเปิดขาย 5 พ.ย. ห้ามล้างเอง; ใบ `POB00120261028001` ถูกยกเลิกและกลับรายการครบ ยอดสุทธิเป็นศูนย์
- POS smoke: รอบแรกหยุดก่อนเปิดกะเพราะ plan เลือก `102397` ที่สต็อก 0; ไม่มี POS shift หรือบิลจากรอบนั้น หลังปรับ planner preflight ผ่านแล้ว แต่ยัง **ไม่ได้** ล็อกอิน/เปิดกะ/ขาย/นำเงินออก/ปิดกะ; เลขบิลและ server shift id จึงยังไม่มี
- ให้เจ้าของรันต่อใน Terminal เพื่อกรอก PIN เองแบบซ่อนตัวอักษร แล้วสคริปต์จะทำรายการขายจริง: `cd apps/pos-python && python3 -u e2e/pos_smoke_production.py --token-from-ssh --unit-coverage`; ห้ามใส่ PIN ในแชต/ไฟล์/log และห้ามล้างบิลหรือกะทดสอบเอง
- ทดสอบล่าสุด `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`: 244 tests ผ่าน; `--help`, AST parse และ `git diff --check` ผ่าน; ยังไม่ deploy

## Handoff - 2026-10-29 (Codex: ตรวจฟอร์ม/บันทึก และเร่ง toast)
- Commit: `f83c9d9`
- ทำอะไร: toast สำเร็จทั่วไปยังแสดงมุมขวาบน แต่ปิดใน 2.2 วินาที (เดิม 2.6–3 วินาที); ลดเวลา animation เข้า/ออกเหลือ 180 ms; error popup ยังคงแสดง 5.2 วินาทีเพื่อให้อ่านทัน
- ทดสอบ: `php -d memory_limit=512M vendor/bin/phpunit` ผ่าน 630 tests, 1 skipped, 6 incomplete, 4,376 assertions; `php artisan test --filter=RouteIntegrityTest` ผ่าน 3 tests / 932 assertions (หน้า GET และฟอร์ม literal Blade 139+ จุด); `DashboardLayoutTest` ผ่าน 12 tests / 44 assertions; `git diff --check` ผ่าน
- หมายเหตุ runner: `php artisan test` ใช้ subprocess ที่ยังจำกัด 128 MB และหยุดตอนสร้าง MIME ของ XLSX ใน `ReportExportTest`; รัน PHPUnit โดยตรงที่ 512 MB แล้วผ่านครบ
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้เดินคลิกทุกปุ่มใน browser ที่ล็อกอิน production; ขอเจ้าของล็อกอินใน Chrome ก่อนตรวจหน้าจอ งานบันทึกขาย/ซื้อ/รับชำระ/โอนที่มีผลต่อ stock หรือบัญชีจริงไม่ยิงซ้ำจาก browser; automated feature suite ครอบคลุม flow บันทึกบนฐานทดสอบ
- Deploy: ยังไม่ deploy
- งานถัดไป: ตรวจ production UI แบบอ่าน/validation เมื่อเจ้าของพร้อมล็อกอิน; หากต้องยิง save จริง ให้ใช้ staging/ฐานทดสอบ หรือกำหนดเอกสารทดสอบและการกลับรายการที่อนุมัติชัดเจน

## UAT - 2026-10-29 (Codex: production deployment และ POS preflight)
- Commit ที่ปล่อย: `11574f6`; GitHub Actions Deploy ERP production run `40869177182` ผ่านทั้ง test, build และ deploy
- `erp:health` หลังปล่อย: ฐานข้อมูล, migration, backup (16.7 ชั่วโมง), ขาย-GL, ตรวจนับค้าง, storage และ queue ผ่าน; failed queue 0
- POS read-only preflight: `POS-B001-01`, branch 34, catalog สินค้า 1,622; 109 หน่วยขาย/บาร์โค้ดทั้ง `CUSTOM`, `EAN13_STANDARD`, `SCALE_PLU` ตรงรหัสและราคากับ ERP; แผน 82 SKU ไม่เกิน 10 หน่วยฐานต่อ SKU
- `python3 -m unittest discover -s tests`: 244 ผ่าน
- สคริปต์ production POS หยุดที่ prompt PIN ของ B001 ตามข้อกำหนดให้เจ้าของกรอกเอง; ยังไม่เปิดกะ/สร้างบิล/นำเงินออก/ปิดกะ จึงไม่มีเลขกะหรือเลขบิลจากรอบนี้
- Browser UAT ยังรอเจ้าของล็อกอินในแท็บ ERP; ยังไม่ได้ตรวจคลิกปุ่มและฟอร์มบน production หลัง deploy
- ไม่ล้างข้อมูลหรือสต๊อก; เมื่อทำ POS UAT ต่อ ให้เก็บเลขบิล/กะทั้งหมดเพื่อกลับรายการและเคลียร์ภายหลังตามที่เจ้าของกำหนด

## Handoff - 2026-10-30
- Commit: `54cbed3`
- ทำอะไร: เพิ่มหน้าแก้ไขใบจองสำหรับรายการที่ยังไม่แปลง/ไม่เริ่มส่งของ โดยคงเลข BK เดิมและย้ายยอดจองสต๊อกแบบ transaction; เลือกลูกค้าแล้วดึงสายการขายตามข้อมูลลูกค้าได้และยังเลือก “ไม่ระบุ” ได้; แสดงเลขชุดใหม่ BK + สาขา + วันที่ + ลำดับให้ชัดเจน; เปลี่ยนคำเตือนตรวจฟอร์มรวมถึง “จำนวนจองเกินสินค้าพร้อมจอง” ให้เป็น toast มุมขวาบน
- ทดสอบ: `php -d memory_limit=512M vendor/bin/phpunit tests/Feature/BookingSalesAreaTest.php` ผ่าน 10 tests / 56 assertions; `php -d memory_limit=512M vendor/bin/phpunit` ผ่าน 635 tests (634 passed, 1 skipped), 4,407 assertions, incomplete 6; `vendor/bin/pint --dirty`, `git diff --check`, `node --check` สำหรับ JS ของฟอร์ม และตรวจ route แก้ไขผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ทดสอบคลิกบน production หลัง deploy; screenshot มีสินค้าคงเหลือพร้อมจอง 0.00 จึงบล็อกการจองอย่างถูกต้อง แม้ย้าย popup ไปมุมขวาบนแล้วก็ยังต้องมีสต๊อกพร้อมจองก่อนบันทึก; ไม่ได้สร้าง/แก้เอกสาร production
- Deploy: ยังไม่ deploy
- งานถัดไป: deploy ตามขั้นตอน `docs/OPERATIONS.md` เมื่อเจ้าของสั่ง แล้วตรวจหน้าใบจองจริงและตำแหน่ง toast บน production

## Handoff - 2026-10-30 (สิทธิ์ IT สำหรับทดสอบ POS)
- Commit: `dd0dd63`
- ทำอะไร: ตรวจหน้า “ผู้ใช้และสิทธิ์” บน production พบ role IT_MGR มี `pos.use`/`pos.void` แต่ไม่มี `pos.sell`/`pos.cash.manage`; เพิ่ม migration ให้ IT_MGR ใช้ POS flow ปกติได้: เปิดกะ/ขาย/ปิดกะและจัดการเงินลิ้นชัก โดยไม่เพิ่มสิทธิ์อนุมัติส่วนลดพิเศษหรือขายต่ำกว่าทุน
- ทดสอบ: `php -d memory_limit=512M vendor/bin/phpunit tests/Feature/ItPosUatAccessTest.php` ผ่าน 1 test / 10 assertions; `php -d memory_limit=512M vendor/bin/phpunit` ผ่าน 636 tests (635 passed, 1 skipped), 4,417 assertions, incomplete 6; `vendor/bin/pint --dirty` และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: migration ยังไม่รันบน production; หลัง deploy role IT_MGR จะขายได้บน POS ทุกสาขาที่อุปกรณ์/สต๊อก/กะพร้อม และจะต้องตั้ง PIN ด้วยตนเองก่อนล็อกอินแคชเชียร์; บิล POS ที่บันทึกจะลงยอดขาย/สต๊อก/บัญชีจริง
- Deploy: ยังไม่ deploy
- งานถัดไป: เจ้าของสั่ง deploy ก่อนจึงมีผลบน production; หลัง deploy ตรวจ role และให้เจ้าของตั้ง PIN เอง แล้วค่อยทดสอบด้วยเอกสารที่จดเลขไว้สำหรับกลับรายการ

## Handoff - 2026-10-30 (ตัวเลือกสินค้าแบบหน้าต่างค้นหากลาง)
- Commit implementation: `572929c`
- ทำอะไร: รวมการเลือกสินค้าลงเอกสารให้ใช้หน้าต่างค้นหากลางแบบหน้าใบขอซื้อ ค้นหารหัส/ชื่อ/บาร์โค้ด ดูหน่วยและราคา และเลือกด้วยเมาส์หรือปุ่มลูกศร/Enter; ใช้กับใบจอง ใบขาย ใบซื้อ ใบคืน ใบเสนอราคา งานโอน/เบิก/ปรับ/แปรรูป การผลิต OCR ตารางราคา Flash sale ป้ายราคา และแคมเปญโปรโมชั่น; เอารายการสินค้า preload 300/1000 รายการออกจากบางหน้าเพื่อให้ค้นหาได้ครบผ่าน endpoint เดิม
- ทดสอบ: `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 637 tests (636 passed, 1 skipped), 4,421 assertions, incomplete 6; regression tests ตัวเลือกแคมเปญ/การผลิตผ่าน; `php artisan view:clear`, `php artisan view:cache`, PHP lint, Pint และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้คลิกทดสอบ UI บน production และไม่ได้บันทึกเอกสารจริง; การค้นหาเรียก endpoint สินค้าเดิมและขึ้นกับสิทธิ์ที่หน้าเดิมกำหนด
- Deploy: ยังไม่ deploy
- งานถัดไป: push commit และรอเจ้าของสั่ง deploy ก่อนตรวจหน้าใช้งาน production

## Handoff - 2026-10-30 (แก้ปุ่มปิดหน้าต่างยกเลิกเอกสาร)
- Commit: `21a8078`
- ทำอะไร: แก้ backdrop โมดัลยกเลิกเอกสารให้ใช้ `d-flex` เฉพาะตอนเปิด เพื่อไม่ให้ Bootstrap บังคับแสดงทับคำสั่งซ่อนจาก Alpine; เพิ่ม regression test ตรวจคลาสและปุ่มปิด
- ทดสอบ: `php -d memory_limit=512M vendor/bin/phpunit tests/Feature/DocumentVoidTest.php` ผ่าน 9 tests / 52 assertions; `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 638 tests (637 passed, 1 skipped), 4,425 assertions, incomplete 6; `vendor/bin/pint --dirty` และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ไม่มีสำหรับการปิดโมดัล; ไม่ได้กดยกเลิกเอกสารและเอกสาร production ยังคงเดิม
- Deploy: GitHub Actions Deploy ERP run `40997413458` (#93) สำเร็จบน production ที่ commit `95a14f67f5765667f429ccb039593f395249d267`; test, asset build, deploy และ `php artisan erp:health` ผ่าน
- ตรวจหลัง deploy: เปิด `/sales/4` และทดสอบเปิดโมดัลแล้วกด “ปิด”; โมดัลหายไปและยังแสดงใบขาย `DSB00120261030001` ตามเดิม
- งานถัดไป: ไม่มี

## Handoff - 2026-10-30 (Codex: flow ใบจองส่งสินค้า → ใบขาย)
- Commit: `4efae2343e20561e05f448c9e3f5bd96a40c786b` (`Enforce booking delivery and sales flow`), push `main` สำเร็จ
- ทำอะไร: ใบส่งของชั่วคราวระบุชัดว่าเป็นเอกสารประกอบและไม่ลงขาย; ใบขึ้นของบันทึกจำนวนที่ตรวจจริงและบังคับให้ของครบตามใบจองก่อนยืนยันขึ้นรถ; หากของขาดยังแก้ใบจองได้ก่อนรถออก โดยล้างรายการขึ้นของเก่าและให้ตรวจใหม่; ลำดับบอร์ดเป็นขึ้นรถ → กำลังส่ง → ส่งครบ พร้อม audit log; ใบขายเชื่อของการส่งจะออกได้เมื่อใบขึ้นของครบและส่งจริงแล้วเท่านั้น ใช้วันที่ส่งจริงทั้งวันที่เอกสาร เลขที่ และวันครบกำหนดชำระ พร้อมปฏิเสธวันที่ในงวดบัญชีปิด
- ทดสอบ: `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 643 tests (642 ผ่าน, 1 skipped), 4,473 assertions, incomplete 6; ทดสอบเฉพาะ 3 ชุดใบจอง/ขนส่ง/ขายผ่าน 29 tests / 215 assertions; `CashTransferScreenTest` ผ่าน 5 tests / 26 assertions; `vendor/bin/pint --dirty`, `git diff --check`, `php artisan view:cache` ผ่าน
- ข้อจำกัด runner: `php -d memory_limit=1G artisan test` ในเครื่องหยุดที่ 128 MB ระหว่างตรวจ MIME ของ XLSX ใน `ReportExportTest`; รัน PHPUnit ตรงด้วย memory 1 GB แล้วผ่านครบ
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ทำ browser UAT บน production; ไม่มี migration และไม่มีการแก้ข้อมูลธุรกิจ production; สินค้าที่ขาดต้องปรับใบจองก่อนขึ้นรถ ส่วนการส่งบางส่วนยังไม่มี workflow แยกเที่ยวในระบบ
- Production preflight: GitHub Actions run `41000157976` ผ่าน; backup `erp-db-20261030-105715.sql.gz` (788K), PostgreSQL restore drill ผ่าน, `health=ok`, `migrations_pending=0`, counts ตรงกันหลัง restore
- Deploy: GitHub Actions `Deploy ERP` run `41000130298` สำเร็จบน production ที่ commit ข้างต้น; test, asset build, upload และ `scripts/deploy.sh` ผ่าน (รวม `php artisan erp:health`)
- งานถัดไป: ทำ browser UAT ตามขั้นตอนใบจอง/ขึ้นรถ/ส่งของบน production โดยไม่สร้างเอกสารจริง เว้นแต่เจ้าของสั่งทดสอบการบันทึก

## Handoff - 2026-10-30 (Codex: สคริปต์เติมสต๊อกสินค้าเพื่อ UAT POS)
- Commits: `2390013c444bbb76b71af2ac5154ddfb72cf82dd` (สคริปต์/เวิร์กโฟลว์) และ `a33c51e` (ปรับเพดานยอดให้เทียบความละเอียด 4 ตำแหน่งของเอกสาร); push แล้วที่ `origin/main`
- ทำอะไร: เพิ่ม Artisan command `erp:uat-receive-all-active-products` และ GitHub Actions `UAT receive all active products`; preview เป็นค่าเริ่มต้น เติมเฉพาะจำนวนที่ขาดให้สินค้าที่เปิดใช้ขายได้หนึ่งครั้งต่อหน่วยขายที่มี barcode โดยใช้ทุนรับเข้าล่าสุดหรือทุนเฉลี่ย และผู้ขาย UAT `UAT-POS-TEST`; บันทึกจริงผ่าน `PurchaseService` ปกติ จึงสร้างใบซื้อเชื่อ เพิ่มสต๊อก เปิด AP และลง GL
- การ์ดป้องกัน: โหมดจริงต้องระบุ admin ผู้บันทึก, เพดานยอดซื้อ, คำยืนยัน; ล็อกสาขาและตรวจ reference ซ้ำใน transaction; สินค้าไม่มีต้นทุนหรือขาด lot/วันหมดอายุหยุดทั้งชุด และปฏิเสธ lot หมดอายุ; ไม่มีการเพิ่มสิทธิ์ admin และไม่ได้ใช้ขั้นอนุมัติใบขอซื้อเพื่อเลี่ยงกฎ self-approval
- ทดสอบล่าสุด: `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 649 tests (648 ผ่าน, 1 skipped), 4,517 assertions, incomplete 6; test สคริปต์ 6 tests / 44 assertions; Pint, PHP lint, workflow YAML parse และ `git diff --check` ผ่าน
- Production preflight: run `41002024039` ผ่าน; backup `erp-db-20261030-111714.sql.gz` (792K), PostgreSQL restore drill ผ่าน, `health=ok`, `migrations_pending=0`; ก่อนรับเข้ามี products 4,057, documents 5, GL journals 11, stock balances 83, stock movements 85
- Deploy: command/workflow รุ่นเริ่มต้น deploy ผ่าน run `41001541659`; รุ่นแก้ precision deploy ผ่าน run `41002092081` (test, asset build, upload และ `scripts/deploy.sh` ผ่าน)
- Production preview: run `41002241005` ผ่านแบบ dry-run; B001 / `UAT-POS-TEST`, active products 1,623, ครบสต๊อกแล้ว 21, รับเพิ่ม 1,602 บรรทัด รวม 19,689 หน่วยฐาน, ประมาณใบซื้อเชื่อ/AP ฿818,160.88 (ยอดเอกสาร 818,160.8800); ไม่แจ้งต้นทุนหรือ lot metadata ขาด; preview ไม่เปลี่ยนข้อมูล
- รับจริง: ยังไม่ได้สร้างเอกสารและไม่มีเลขใบซื้อ เพราะ auto-review ปฏิเสธการสร้างใบซื้อเชื่อจริง ฿818,160.8800 สำหรับ 1,602 รายการ โดยให้ขออนุมัติจากเจ้าของสำหรับยอดและผลกระทบ stock/AP/GL ที่แน่นอนก่อน; ห้ามลองส่งซ้ำหรือเลี่ยง reviewer; reference ที่ตั้งใจใช้คือ `UAT-ALLSKU-B001-20261030`
- งานถัดไป: รอเจ้าของยืนยันยอดรับเข้าจริง; เมื่อได้รับอนุมัติแล้วให้ dispatch workflow `mode=receive` ด้วย reference และ cap ที่ยืนยัน แล้วบันทึกเลขใบซื้อ/ยอดรับจริงก่อนทำ UAT POS

## Handoff - 2026-10-30 (Codex: แก้หน้าต่างเลือกสินค้าถูกโมดัลบังและค้นหาหน่วง)
- Commit: `4046471` (`Fix shared product picker layering and search`)
- ทำอะไร: ย้ายหน้าต่างเลือกสินค้าแบบใช้ร่วมกันไปไว้ใต้ `body` ด้วย Alpine teleport และยกชั้นแสดงผลเหนือโมดัลเอกสาร; ลด debounce ค้นหาจาก 220 เป็น 100 ms และยกเลิกคำขอเก่า/ละทิ้งผลลัพธ์ที่มาช้า เพื่อไม่ให้ผลค้นหาล่าสุดถูกเขียนทับ
- ทดสอบ: `php artisan test --filter=ProductPickerSharedTest` ผ่าน 6 tests / 63 assertions; `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 650 tests (649 ผ่าน, 1 skipped), 4,532 assertions, incomplete 6; `vendor/bin/pint --dirty`, `php artisan view:clear`, `php artisan view:cache` และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ตรวจภาพใน browser หลังแก้; แท็บ Chrome ปัจจุบันอยู่ที่ใบปรับปรุงสต็อก production จึงไม่ได้คลิกหรือบันทึกข้อมูลจริง; ไม่มี migration และไม่ได้แก้ข้อมูล production
- Deploy: ยังไม่ deploy; การส่ง `Deploy ERP` ไป production ถูก auto-review ปฏิเสธเพราะเป็นการปล่อยโค้ดที่อาจกระทบระบบจริง และยังต้องการคำสั่งอนุมัติโดยตรงสำหรับการเปลี่ยนแปลงรอบนี้
- งานถัดไป: deploy เมื่อเจ้าของสั่ง แล้วตรวจเปิดตัวเลือกสินค้าจากใบจองและหน้าเอกสารอื่นว่าหน้าต่างอยู่ด้านหน้าและผลค้นหาตอบสนองทันที

## Handoff - 2026-10-30 (Codex: จัดหน้าใบส่งของให้เป็น A5 แนวนอนจริง)
- Commit: `ee5dbde` (`Fix delivery note A5 landscape layout`)
- ทำอะไร: แก้ CSS กลางที่บังคับหน้าตัวอย่างเป็น A4 แนวตั้ง ทั้งที่ `@page` กำหนด A5 landscape; แยกหน้าใบส่งของให้แสดงกรอบ 210×148 มม., ลดระยะ/ตัวอักษรให้ข้อมูลและยอดรวมพอดี และ override ขนาดจริงตอนพิมพ์
- ทดสอบ: `php artisan test --filter=PrintablePageSizeTest` ผ่าน 3 tests / 11 assertions; `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 650 tests (649 ผ่าน, 1 skipped), 4,540 assertions, incomplete 6; `vendor/bin/pint --dirty`, `php artisan view:clear`, `php artisan view:cache`, `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ไม่ได้ทดลองพิมพ์กับเครื่องพิมพ์จริง; ทดสอบขนาดจาก CSS และ regression test; ไม่ได้แก้หรือสร้างเอกสาร production
- Deploy: ยังไม่ deploy
- งานถัดไป: deploy เมื่อเจ้าของสั่ง แล้วตรวจตัวอย่างใบส่งของบน Chrome และในหน้าต่างพิมพ์ว่าเลือก A5 แนวนอนและยอดไม่ล้น

## Handoff - 2026-10-30 (Codex: รหัสผ่าน ERP ชั่วคราว 6 หลัก)
- Commit: `0ba7ff7` (`Use six-digit temporary ERP passwords`)
- ทำอะไร: เปลี่ยนรหัส ERP ชั่วคราวที่ออกตอนผู้ดูแลรีเซ็ตรหัส ให้สุ่มเลข 6 หลักด้วย `random_int`; รหัสยังเก็บเป็น hash, ไม่ลง audit log และบังคับผู้ใช้เปลี่ยนรหัสหลังเข้าใช้ครั้งแรก; PIN POS ไม่เปลี่ยน
- ทดสอบ: `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 650 tests (649 ผ่าน, 1 skipped), 4,538 assertions, incomplete 6; `vendor/bin/pint --dirty` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ไม่ได้รีเซ็ตรหัสบัญชี production; รหัส 6 หลักมีชุดค่าที่เป็นไปได้น้อยกว่ารหัสยาว แต่หน้า login จำกัดการลองผิด 5 ครั้งต่อนาทีต่อ username และ IP และบังคับเปลี่ยนเมื่อเข้าได้
- Deploy: GitHub Actions `Deploy ERP` production run `41004046336` สำเร็จบน `main` ที่ commit `fe7b6d35171f30f80c18916b1aac82dd33594f46`; test job และ deploy job ผ่าน รวม asset build, upload และ `scripts/deploy.sh`; health check หลัง deploy ผ่าน (migration up to date, backup 0.4 ชั่วโมง, storage ผ่าน, queue failed jobs 0)
- งานถัดไป: หากต้องการรหัสใหม่ ให้ผู้ดูแลกดรีเซ็ตรหัส ERP ของบัญชีเป้าหมายเองหลัง deploy; งานนี้ไม่ได้รีเซ็ตรหัสบัญชี production

## Handoff - 2026-10-30 (Codex: POS Central ยิงขายผ่าน ERP API)
- Commits: `fdafa60` (`Prove POS Central sales through ERP API`) และ `d8d4fcc` (`Add Windows UAT build for POS Central`)
- ทำอะไร: ตั้ง URL เริ่มต้นของ POS Central เป็น `https://erp.popstarcenter.com` และย้าย config เก่าที่ชี้ `http://localhost:8000` ไป URL บริษัทใน startup ปกติ; เพิ่ม E2E ที่ใช้ตัว UI checkout, local outbox และ SyncWorker ของ POS Central ยิงเข้า Laravel API พร้อม barcode UAT; เพิ่ม step นี้เข้า workflow POS E2E เดิม; เพิ่ม Windows UAT workflow ที่สร้าง ZIP artifact แยก ไม่ publish ทับ installer ใช้งานจริง
- ทดสอบ: POS Central `28 passed`; local Laravel + SQLite E2E ได้ใบเสร็จ `CSUAT20261030001`, สแกน `UAT-BC-0001`, แล้ว `uat:reconcile` ผ่าน GL/ต้นทุน/สต๊อก; POS Python E2E เดิมผ่าน 10/10 เงื่อนไขและได้ reconcile ผ่านหลัง candidate; PHPUnit `651 tests` (650 ผ่าน, 1 skipped), 4,543 assertions, incomplete 6; workflow YAML, PHP lint และ `git diff --check` ผ่าน
- ข้อมูล/ความเสี่ยง: การขายทดสอบทั้งหมดอยู่ใน SQLite ชั่วคราว ไม่มีบิลหรือกะทดสอบถูกสร้างใน production; ยังไม่ได้ deploy หรือเปลี่ยน installer/release ซึ่งยังชี้ `apps/pos-python`; candidate ยังไม่มี migration คิว/กะออฟไลน์จาก POS หลักและยัง sync event น้อยกว่า จึงใช้เป็นตัวทดสอบแยกก่อน
- งานถัดไป: ให้ Windows UAT workflow build ZIP artifact แล้วเจ้าของเปิด POS Central และกรอก Device Token/PIN เองเพื่อทดลองขายผ่าน ERP ตามแผน UAT; ยังไม่สลับ installer ใช้งานจริงจนกว่าจะทบทวนข้อมูลค้างและส่วนต่าง flow

## Handoff - 2026-10-30 (Codex: สิทธิ์ทุกสาขาใน POS Workbench)
- Commit: `479962e` (`Honor all-branch access in POS workbench`)
- ทำอะไร: หน้าเครื่องมือ POS ใช้ `reports.all_branches` ปลดล็อกตัวเลือกสาขาและเปิดดูทุกสาขาเป็นค่าเริ่มต้นสำหรับผู้มีสิทธิ์ (รวม IT/GM); ผู้ใช้สาขายังถูกล็อกสาขาเดิม และผู้ใช้ที่ไม่กำหนดสาขา/ไม่มีสิทธิ์จะไม่เห็นบิลข้ามสาขา
- ทดสอบ: `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 655 tests (654 passed, 1 skipped), 4,585 assertions, incomplete 6; `vendor/bin/pint --dirty`, PHP lint และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ตรวจหน้า production หลัง deploy; ทดสอบ role scope และการกรองสาขาบน SQLite tests เท่านั้น; ไม่ได้แก้ข้อมูล production
- Deploy: ยังไม่ deploy
- งานถัดไป: deploy ตาม `docs/OPERATIONS.md` เมื่อเจ้าของสั่ง แล้วเปิด POS Workbench ด้วยบัญชี IT เพื่อตรวจว่าตัวเลือก “ทุกสาขา” แสดงบิลจากสาขาต่าง ๆ

## Handoff - 2026-10-31 (Codex: Dashboard รวมยอดและจำกัดตามสิทธิ์สาขา)
- Commit: `bcbfea3` (`Fix dashboard branch visibility`)
- ทำอะไร: Dashboard ใช้ `reports.all_branches` แสดงยอดรวมบริษัทและยอดแยกสาขา; ผู้จัดการหลายสาขาเห็นยอดรวมเฉพาะสาขาที่เลือกใน `user_branch_roles`; ผู้ไม่มี `reports.view` เห็นเพียงโครงหน้า ไม่มีข้อมูลธุรกิจ; จำกัดยอดขาย POS ลูกหนี้ จัดซื้อ และคลังตามขอบเขตเดียวกัน; ปรับคำอธิบายขอบเขตบน Dashboard และช่องกำหนดสาขา
- ทดสอบ: `php -d memory_limit=512M vendor/bin/phpunit` ผ่าน 673 tests (672 passed, 1 skipped), 5,716 assertions, incomplete 6; `DashboardLayoutTest` ผ่าน 15 tests / 60 assertions; `vendor/bin/pint --dirty`, `php artisan view:cache` และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: `php artisan erp:health` ในเครื่อง dev รายงาน migration ค้าง 25 รายการและไม่พบไฟล์ backup; ไม่ได้รัน migration หรือแตะข้อมูล production; ยังไม่ได้ยืนยันภาพ Dashboard บน production หลังแก้
- Deploy: ยังไม่ deploy
- งานถัดไป: deploy ตาม `docs/OPERATIONS.md` เมื่อเจ้าของสั่ง แล้วตรวจด้วยบัญชี IT/GM, ผู้จัดการหลายสาขา และบัญชีที่ไม่มี `reports.view` ว่ายอดรวมและการจำกัดสาขาตรงตามสิทธิ์

## Handoff - 2026-10-31 (Claude: แก้ผลตรวจ Dashboard และขอบเขตสาขา)
- ทำอะไร: สต๊อกบน Dashboard ใช้เจ้าของคลังจาก `default_warehouse_location_id` เมื่อ `warehouses.branch_id` เป็น NULL; ทุกสาขาต้องมาจาก global `reports.all_branches` หรือ system admin (`canSeeAllReportBranches()`); รายงาน, Executive Dashboard และ POS Workbench ใช้สาขาที่มอบหมายจริงผ่าน `resolveReportBranch()` เลือกได้ทีละสาขาในขอบเขตสิทธิ์
- ทดสอบ: `php -d memory_limit=512M vendor/bin/phpunit` ผ่าน 678 tests (677 passed, 1 skipped), incomplete 6; ถอด scope สต๊อกแล้วเทสต์แดงจริง; `P0ReportFiguresTest` เลิกใช้ static user ข้ามเทสต์
- ยังไม่ทดสอบ: PostgreSQL จริงและหน้าจอ production; `addBranchRoles()` ยังไม่ได้แก้เรื่อง role เก่าในสาขาเสริม

## Handoff - 2026-10-31 (Claude: เปลี่ยนคนประจำเครื่องและย้ายสาขาจากหน้าเว็บ)
- ทำอะไร: `/pos-admin` เพิ่ม "เปลี่ยนคน" ต่อเครื่อง (ไม่ต้องออก Token ใหม่) และ "ย้ายสาขา" ต่อคนขาย ทั้งสองอย่างกันกะที่เปิดอยู่และบันทึก audit
- ทดสอบ: phpunit เต็มชุดผ่าน; `PosAdminReassignTest` 3 tests; ยังไม่ได้ทดสอบกับเครื่อง POS จริง
- Deploy: รอเจ้าของสั่ง

## Handoff - 2026-10-31 (Claude: คนขายเข้าเครื่องไหนในสาขาก็ได้)
- ทำอะไร: Device Token ระบุเครื่อง/สาขาเท่านั้น; `/api/pos/cashiers` ส่งทุกคนที่มี `pos.sell` ในสาขาของเครื่อง และ user ที่ผูกตอนออก Token ยังเข้าได้; `pull_cashiers` เลิกกรองตาม `device_user_id`
- ทดสอบ: phpunit ผ่าน 681 tests (680 passed, 1 skipped), incomplete 6; pos-python unit tests ผ่าน; ยังไม่ได้ทดสอบเครื่องจริง
- ความเสี่ยง: PIN ซ้ำในสาขาจะให้เลือกชื่อ; เครื่องต้องอัปเดตแอปถึงจะเห็นทุกคน
- Deploy: รอเจ้าของสั่ง พร้อมออกตัวติดตั้ง POS ใหม่

## Handoff - 2026-10-31 (Claude: POS ถาม PIN ตอนเลือกคนขาย)
- ปัญหา: แอปส่งเลือกชื่อโดยไม่มี PIN แต่ production ตั้ง `pos_passwordless_login=0` จึงได้ 422 "กรุณาระบุ PIN"
- แก้: หน้าเริ่มขายถาม PIN ตาม `cashier_login_mode` ทั้งออนไลน์และออฟไลน์
- ทดสอบ: pos-python unit tests ผ่าน; ยังไม่ได้ทดสอบหน้าจอจริง

## Handoff - 2026-10-31 (Claude: เครื่องไม่ผูกคนขายจากมุมผู้ดูแล)
- ทำอะไร: เพิ่มเครื่องได้โดยใช้ user ภายในซ้ำได้; เอาปุ่มเปลี่ยนคนออก; ย้ายสาขาแล้วเครื่องสาขาเดิมเปลี่ยน user ภายในอัตโนมัติ; POS 0.7.4 บังคับตั้ง PIN ใหม่เมื่อเป็น PIN ชั่วคราว
- ทดสอบ: phpunit ผ่าน 679 tests (678 passed, 1 skipped), incomplete 6; pos-python unit tests ผ่าน; ยังไม่ได้ทดสอบหน้าจอจริง
- งานถัดไป: รอรายชื่อพนักงานรายคน

## Handoff - 2026-10-31 (Claude: ค้นสินค้าด้วยบาร์โค้ด)
- ทำอะไร: เพิ่มบาร์โค้ดในค้นหา Flash Sale, ตารางราคา, ป้ายราคา และ grid POS Python; ต่อจาก `a110746` ของหน้า products
- ทดสอบ: phpunit และ pos-python unit tests ผ่าน; หน้า ERP ที่ใช้ `ilike` ไม่มีเทสต์ SQLite ครอบคลุม
- Deploy: รอเจ้าของสั่ง พร้อม POS รุ่นถัดไป

## Handoff - 2026-10-31 (Claude: ตั้งค่า POS ไม่ใช้รหัส, รายชื่อคนขาย, อนุมัติด้วย PIN หัวหน้า)
- ทำอะไร: เจ้าของสั่งเปิดตั้งค่า POS โดยไม่ใช้ PIN; หน้าเปิดกะแสดง `is_seller` (CASHIER/SALES/BRANCH_MGR); ส่วนลด/แก้ราคาให้หัวหน้าเลือกชื่อใส่ PIN ผ่าน `/api/pos/approver/verify` หรือ credential ออฟไลน์ แทน Local IT PIN
- ทดสอบ: phpunit ผ่าน 681 tests (680 passed, 1 skipped), incomplete 6; pos-python unit tests ผ่าน; ยังไม่ได้ทดสอบหน้าจอจริง
- ความเสี่ยง: ใครที่หน้าเครื่องแก้ Token/ตั้งค่าได้; ต้อง deploy ERP พร้อม POS รุ่นใหม่

## Handoff - 2026-10-31 (Claude: ตั้ง PIN หลังบ้าน และค้นสินค้าที่ POS)
- ทำอะไร: `/pos-admin` ให้ผู้ดูแลตั้ง PIN 4 หลักที่ใช้ได้ทันที; POS Enter แล้วค้นชื่อ/รหัส/บาร์โค้ด เจอรายการเดียวเพิ่มเข้าบิล; เลขอารบิกและถามน้ำหนักเฉพาะสินค้าที่ไม่มีป้ายชั่ง
- ทดสอบ: phpunit ผ่าน 682 tests (681 passed, 1 skipped), incomplete 6; pos-python unit tests ผ่าน; ยังไม่ได้ทดสอบเครื่องจริง

## Handoff - 2026-10-31 (Claude: POS เงินทอน, EAN-13, ส่วนลด)
- ทำอะไร: ย่อหน้าต่างเงินทอน; สแกน 12 หลักหา EAN-13 ที่มี 0 นำหน้าและส่งบาร์โค้ดจริงขึ้น ERP; เจ้าของสั่งให้คนขายใส่ส่วนลดเองโดยไม่ต้องให้หัวหน้าอนุมัติ
- ทดสอบ: pos-python unit tests ผ่าน; ยังไม่ได้ทดสอบเครื่องจริง
- Deploy: รอเจ้าของออกรุ่น 0.7.7

## Handoff - 2026-10-31 (Claude: ใบเสร็จ)
- ทำอะไร: พิมพ์ Windows queue ด้วย QPainter ตัวหนา Tahoma และวัดความกว้างจริง แทน Courier ที่ไม่มีอักษรไทย
- ทดสอบ: pos-python unit tests ผ่าน; ยังไม่ได้พิมพ์จริง
- Deploy: รอเจ้าของออกรุ่น POS ถัดไป

## Handoff - 2026-10-31 (Claude: เปิดกะด้วย PIN อย่างเดียว)
- ทำอะไร: POS โหมด PIN ถามแค่ PIN แล้วรู้ตัวคนขาย; PIN ซ้ำออนไลน์ให้เลือกชื่อ, ออฟไลน์ปฏิเสธ; `/pos-admin` กันตั้ง PIN ซ้ำในสาขา
- ทดสอบ: phpunit ผ่าน 682 tests (681 passed, 1 skipped), incomplete 6; pos-python unit tests ผ่าน; ยังไม่ได้ทดสอบเครื่องจริง

## Handoff - 2026-10-31 (Codex: รับสต๊อก UAT จำนวนคงที่ต่อสินค้า)
- Commit: `b77fac7` (`Allow fixed-quantity UAT stock receipts`)
- ทำอะไร: เพิ่ม `--qty-each` ในคำสั่งและ GitHub Actions UAT ให้ preview/รับเพิ่มจำนวนหน่วยฐานที่ระบุต่อสินค้า active แต่ละรายการ; ค่าเริ่มต้นเดิมยังเติมเฉพาะจำนวนขาด; โหมดบันทึกจริงยังคงต้องใช้ actor, เพดานยอด, คำยืนยัน และ lot/วันหมดอายุครบ
- ทดสอบ: `php artisan test --filter=UatReceiveAllActiveProductsTest` ผ่าน 9 tests / 61 assertions; PHPUnit เต็มผ่าน 685 tests, 5,788 assertions (1 skipped, 6 incomplete); POS Python 253 tests ผ่าน; Pint, YAML parse และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้บันทึกรับสินค้าจริง; preview เป็นใบซื้อเชื่อและจะเพิ่มเจ้าหนี้/GL ตามยอดทุนที่คำนวณได้ จึงยังต้องกำหนดเพดานยอดก่อน execute
- Deploy: GitHub Actions `Deploy ERP` run `41192385887` (#110) ผ่านบน production, commit `4a4494e638e4ba85ab7f31febf47ba331877cc48`; health ผ่านครบ (DB, migration, backup 3.3 ชม., sales-GL, stock count, storage, queue)
- Production preview: GitHub Actions `UAT receive all active products` run `41192596510` (#3) ผ่านแบบ dry-run; B001 / `UAT-POS-TEST`, เพิ่ม 10 หน่วยฐานให้ active SKU 1,623 รายการ รวม 16,230 หน่วย; ปัจจุบันมีของขายได้รวม 794 หน่วย; ประมาณยอดใบซื้อเชื่อ/AP ฿1,506,995.30; ไม่พบ warning ต้นทุนหรือ lot metadata ขาด; preview ไม่เปลี่ยนสต๊อก

## Handoff - 2026-10-31 (Codex: เตรียมปรับสินค้า 102204 เป็น 20 แพ็คที่ B001)
- Commit: โค้ดฐาน `bac7cca`; รอบนี้เปลี่ยนข้อมูลผ่าน production UI และบันทึกผลเท่านั้น ไม่มีการแก้โค้ดระบบ
- คำสั่งเจ้าของ: สาขา B001 อำนาจเจริญ, ยอดคงเหลือสุดท้าย 20 แพ็ค และอนุญาตให้เปิดใช้งานสินค้า 102204 เพื่อทดลองขาย
- ทำอะไร: เปิดใช้งานสินค้า `102204` (product ID `35441`, หมูเด้ง TKF แพ็ค 500กรัม (หิ้ว5กก.)); ยืนยันรหัส/บาร์โค้ด `102204`, `8859999010239` และราคาขายเริ่มต้น ฿70.00 คงเดิม; สร้างใบปรับสต๊อก `AJB00120261031003` (document ID `56`) ผ่านบัญชีเว็บที่เปิดอยู่ สถานะ `pending_approval`, คลัง MAIN พื้นที่หลัก - สาขาอำนาจเจริญ, ยอดระบบ 0 → ยอดนับ 20 แพ็ค, ผลต่าง +20
- ตรวจจริง: หน้าสินค้าหลัง reload แสดงใช้งาน 1 / ปิดใช้งาน 0; หน้าเอกสารแสดงสินค้า/สาขา/คลัง/จำนวนถูกต้องและข้อความส่งรออนุมัติสำเร็จ; ตรวจใบปรับก่อนหน้าแล้วเป็นสินค้าอื่น ไม่ใช่ 102204; `git diff --check` ผ่านสำหรับบันทึกนี้
- ยังไม่เสร็จ/งานถัดไป: สต๊อกจริงยังไม่เพิ่มจนกว่าผู้มีสิทธิ์อีกคนอนุมัติที่ `https://erp.popstarcenter.com/stock-adjustments/56`; บัญชีผู้สร้างไม่มีปุ่มอนุมัติเอกสารตนเองตาม maker-checker ใน `docs/OPERATIONS.md`; ไม่ได้สลับบัญชีหรือข้ามขั้นตอนอนุมัติ และไม่ได้รับสต๊อกทั้งแค็ตตาล็อกจริง
- Deploy: ไม่ต้อง deploy (ไม่มีโค้ดระบบเปลี่ยน)

## Handoff - 2026-10-31 (Codex: รายงานคลังค้นหาสินค้าครบทุกหน้า)
- Commit: `a07d9f6` (`Make inventory report searchable across the full product catalogue`)
- สาเหตุที่ยืนยัน: หน้ารายงานเดิมส่งมาแค่ 25 แถว ไม่มี pagination จริง, input ไม่มี auto-submit และสินค้าที่ไม่มี `stock_balances` ถูก inner join ตัดออก; production ส่งคำค้น 102204 แล้วได้ 0 รายการ แม้ทะเบียนสินค้าค้นพบ
- ทำอะไร: รายงานสินค้าคงเหลือใช้ทะเบียนสินค้าครบต่อที่เก็บ รวมยอด 0 โดยไม่เขียนแถวสต๊อก, total ก่อนแบ่งหน้า, ปุ่มเปลี่ยนหน้า, ค้นชื่อ/รหัส/บาร์โค้ดบน server ก่อนแบ่งหน้าและแสดงบาร์โค้ด/หน่วย; ค้นอัตโนมัติ 500 ms ผ่าน fetch คงเคอร์เซอร์และกันผลเก่าทับ; ยังคุมสิทธิ์สาขา; แสดงปริมาณ 8 ตำแหน่งตามระบบ และส่งออก XLSX เป็นตัวเลขโดยเก็บบาร์โค้ดเป็นข้อความ; ปุ่ม Excel ส่ง XLSX จริงและปุ่มพิมพ์ขอชุดสำหรับพิมพ์จาก server
- ทดสอบ: PHPUnit เต็ม 694 tests / 5,895 assertions ผ่านโดยไม่มี failure (1 skipped, 6 incomplete เดิม); ชุดเจาะจง Report/Export/Governance รอบสุดท้าย 22 tests / 180 assertions ผ่าน; StockBalanceReportTest 8 tests / 107 assertions; Node report-search 5 tests ผ่าน (debounce, cursor, stale response, IME, retry, pagination); Pint, PHP/JS syntax, workflow YAML, `git diff --check` ผ่าน; ถอด controller ที่แก้ออกแล้ว regression test รายการนอกหน้าแรกล้มเหลวจริง จากนั้นคืนโค้ดแก้กลับ
- Deploy: กำลังเตรียม deploy ตามคำสั่งเจ้าของเดิม "ถ้าผ่านก็ deploy เลย"; รอ PostgreSQL CI, backup/restore check และตรวจหน้าจอจริงหลัง deploy
- ขอบเขต/ความเสี่ยง: ไม่มี migration และไม่มีการแก้รหัส/บาร์โค้ด/ราคา/ต้นทุน/สต๊อก/GL; ใบปรับ 102204 `AJB00120261031003` ยังรออนุมัติอยู่ ณ การสร้างเอกสารรอบก่อน รายงานนี้ไม่ทำให้ยอดเพิ่มเอง; รายงานคงเหลือยังอ่านยอดปัจจุบันตามเดิม

## Handoff - 2026-10-31 (Claude: IT สิทธิ์เต็ม)
- ทำอะไร: เจ้าของสั่งให้ผู้ถือ users.manage + settings.manage แบบ global ผ่านทุกสิทธิ์ รวมสิทธิ์ควบคุมภายในเดิม; กติกาผู้สร้างอนุมัติเอกสารตัวเองไม่ได้ยังอยู่
- ความเสี่ยง: GM และ IT_MGR ได้ผลเหมือนกัน; deploy รอเจ้าของ

## Handoff - 2026-10-31 (Claude: IT อนุมัติเอกสารตัวเองได้)
- ทำอะไร: เจ้าของสั่งให้ `system.admin` ข้ามกฎผู้สร้าง/ผู้ส่งอนุมัติเองและข้ามสาขาในการอนุมัติ
- ทดสอบ: phpunit ผ่าน; ยังไม่มีเทสต์เฉพาะแต่ละหน้าอนุมัติ
- Deploy: รอเจ้าของ
# Handoff — 2026-11-01 (ลด query ที่ทำให้ Dashboard และสินค้าโหลดช้า)

## Commit
ยังไม่ commit — เครื่องมือถูกจำกัดสิทธิ์เขียนใน `.git`

## ทำอะไรไป
- กรองล็อตแจ้งเตือนหมดอายุใน SQL และจำกัดผลลัพธ์ 20 รายการ แทนการดึงล็อตทั้งหมดมากรองใน PHP
- เปลี่ยนการหา PLU สูงสุดของสินค้าเป็น query เรียงลำดับและอ่านเพียงค่าเดียว แทนการดึง barcode ทั้งชุดขึ้นหน่วยความจำ

## ทดสอบไปแล้วแค่ไหน
- ชุดเฉพาะ Dashboard/สินค้า/รายงานสต๊อก: 41 tests, 272 assertions ผ่าน
- PHPUnit ทั้งชุด: 694 tests, 693 ผ่าน, 1 skipped, 6 incomplete, 5,895 assertions
- `git diff --check` และ PHP syntax check ผ่าน

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้ deploy และยังไม่ได้วัดเวลาบน PostgreSQL production
- ควรเก็บ URL ที่ผู้ใช้ยังรู้สึกช้าเพื่อวัด query plan ต่อเป็นรายหน้า

# Handoff — 2026-11-01 (นโยบายขายติดลบทุกสินค้าและรายหมวด)
- Commit: ยังไม่ commit
- ทำอะไร: เพิ่มค่ากลางอนุญาต/ห้ามขายติดลบ, ข้อยกเว้นรายประเภทสินค้า และคงนโยบายรายสาขา/รายสินค้าเดิม; ต่อ resolver เข้าขายสดและแปลงใบจองเป็นใบขายเชื่อ; หน้าตั้งค่าเดิมแสดงปุ่มบันทึกเฉพาะผู้ถือบทบาท `IT_MGR` และ backend ปฏิเสธผู้ใช้อื่นด้วย 403
- ทดสอบ: `php artisan test --filter='NegativeStockPolicyTest|CreditSale'` ผ่าน 10 tests / 48 assertions; PHP syntax ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้รัน PHPUnit ทั้งชุด และยังไม่ได้ deploy; ควรทดสอบกับ PostgreSQL/ข้อมูลจริงก่อนเปิดใช้
- Deploy: ยังไม่ deploy
- งานถัดไป: ตรวจหน้า settings ด้วยบัญชี IT และบัญชีทั่วไป แล้วค่อย commit/push/deploy เมื่อเจ้าของสั่ง

# Handoff — 2026-11-01 (แก้ PostgreSQL UAT ชน memory limit)
- Commit: ยังไม่ commit
- ทำอะไร: ปรับ PostgreSQL UAT ให้รัน PHPUnit ด้วย `memory_limit=1G`; log เดิมจบด้วย `Premature end of PHP process` ระหว่าง `BookingDeliveryDueTest` ก่อนถึง assertion failure
- ทดสอบ: ยังรอ GitHub Actions PostgreSQL UAT รอบใหม่
- Deploy: รอบก่อนยังไม่ deploy เพราะ UAT run `41282634443` ล้มเหลว
- งานถัดไป: push workflow fix แล้วรอ UAT และ Deploy ERP ใหม่
# Handoff — 2026-11-01 (แก้เส้นทางใบรวมจองซ้ำ)

## Commit
- รอ commit หลัง push งานรอบนี้

## ทำอะไรไป
- ลบ route `GET /bookings/summary` ที่ประกาศซ้ำ ทำให้หน้ารายงานใบรวมจองมี route เดียวและไม่เกิดความกำกวมตอน resolve route
- ตรวจระบบ B Plus ผ่าน AnyDesk แบบอ่านอย่างเดียว ยืนยันโครงสร้างใบจอง → ใบส่งของชั่วคราว → DS/DSN และพบว่าระบบ ERP มีเล่ม DS/DSN กับ `no_vat` อยู่แล้ว จึงไม่บล็อกข้อมูลเก่าที่สินค้ายังไม่มีการกำหนดภาษีรายสินค้า

## ทดสอบไปแล้วแค่ไหน
- `php artisan test --filter='Booking|QuotationConversion|NoVatBook'`: 42 tests / 213 assertions ผ่าน
- `git diff --check` ผ่าน
- Full `php artisan test` ในเครื่อง dev ยังชน memory limit 128MB ที่ `ReportExportTest` ระหว่างตรวจ MIME ของ XLSX; ไม่ใช่ failure จากการแก้รอบนี้

## ความเสี่ยง/งานถัดไป
- งานนี้ยังไม่เพิ่มการแยกรายการ DS/DSN อัตโนมัติในใบเดียวกัน; ปัจจุบันเลือกเล่ม DS/DSN ตอนแปลงใบจองได้ และ migration `no_vat` มีอยู่แล้ว
- ต้องรอ workflow PostgreSQL UAT และ production check ก่อนถือว่า deploy สำเร็จ
# Handoff — 2026-11-01 (มาตรฐานรหัส POS และแบรนด์เหมียวฟู้ด)

## Commit
ยังไม่ commit

## ทำอะไรไป
- เพิ่ม migration มาตรฐานเล่มขายสดของสาขาเดียวจาก `PS07` เป็น `PS01` เฉพาะเมื่อไม่มี `PS01` อยู่แล้ว และไม่แตะเอกสารย้อนหลัง
- เปลี่ยนค่า fallback ชื่อบริษัทไทย/อังกฤษเป็น `เหมียวฟู๊ด` / `Meaw Foods`
- ยังไม่ได้ลบข้อมูลบริษัทหรือธุรกรรมเก่า เพราะเสี่ยงทำลายประวัติเอกสารและบัญชี

## ทดสอบไปแล้วแค่ไหน
- `php -d memory_limit=1G vendor/bin/phpunit` — 698 tests, 697 passed, 1 skipped, 6 incomplete, 5903 assertions
- `git diff --check` และ `php -l` migration — ผ่าน

## ความเสี่ยง/งานถัดไป
- หาก production มีทั้ง `PS01` และ `PS07` migration จะไม่ merge ให้อัตโนมัติ ต้องตรวจเอกสาร/เครื่อง POS ก่อน
- งานตั้งค่าให้ครบทุกโมดูล, alert ทุกเมนู และมาตรฐาน auto-code ต้องแตกเป็น backlog รายโมดูล ไม่ควรแก้แบบลบข้อมูลทั้งระบบในครั้งเดียว
- Deploy รอเจ้าของยืนยันผลตรวจ migration บน production

# Handoff — 2026-11-01 (เช็กราคาในหน้า POS Preview)

## Commit
รอ commit หลังทดสอบ

## ทำอะไรไป
- เพิ่มปุ่ม `เช็กราคา` ในหน้า `/pos/preview`
- เพิ่ม modal ค้นหาด้วยชื่อ/SKU หรือยิง barcode จากเครื่องสแกนแล้วกด Enter
- เรียก catalog endpoint แบบ GET เพื่อใช้ราคาปัจจุบัน/ราคาตามช่วงเวลา/โปรโมชั่นที่ backend คำนวณอยู่แล้ว
- โหมดนี้อ่านอย่างเดียว ไม่เปิดกะ ไม่สร้างบิล และไม่ตัดสต๊อก

## ทดสอบไปแล้วแค่ไหน
- `php artisan test tests/Feature/PosWebModeTest.php --compact` — 6 tests, 33 assertions ผ่าน
- `git diff --check` — ผ่าน

## ความเสี่ยง/งานถัดไป
- หน้า Preview ยังเป็นหน้าตัวอย่าง ไม่ใช่หน้าขายจริง; ปุ่มเช็กราคาจึงไม่เพิ่มสินค้าเข้าตะกร้า
- ราคาสาขาจะถูกบังคับตาม branch ของผู้ใช้ที่ล็อกอิน หากไม่มี branch จะใช้ราคากลาง/ราคาสินค้า
- ยังไม่ได้ deploy เพราะคำขอล่าสุดไม่ได้สั่ง deploy
# Handoff — 2026-11-01 (แสดงเวลาใบขายสด)

## Commit
- `08ca0fb` — Add MPM Food Group logo preset

## ทำอะไรไป
- เพิ่มคอลัมน์เวลาในรายการใบขายสด โดยใช้ `created_at` และแสดงรูปแบบ `HH:mm:ss`
- ปรับ colspan ของสถานะไม่มีข้อมูลให้ตรงกับจำนวนคอลัมน์ใหม่

## ทดสอบไปแล้วแค่ไหน
- `php -d memory_limit=1G artisan test tests/Feature/SalesDocumentEndToEndTest.php --compact` — 7 tests, 86 assertions ผ่าน
- `php -l app/Http/Controllers/CashSaleController.php` และ `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้ลบข้อมูล เพราะ `CASH_SALE` หลังบ้านผูกกับสต๊อก/บัญชี และยังไม่มีตัวบ่งชี้ว่าเอกสารมาจาก Python หรือ Vue โดยตรง
- ต้อง backup และทำ dry-run ระบุช่วงเลขที่/เวลา/เครื่องก่อนลบจริง
- ยังไม่ได้ deploy การเปลี่ยนแปลงนี้

# Handoff — 2026-11-01 (เพิ่มโลโก้ MPM Food Group)

## Commit
- รอ commit หลังตรวจงาน

## ทำอะไรไป
- เพิ่มไฟล์โลโก้จริง `public/images/logos/mpm-food-group.jpg` เป็น preset ในหน้าตั้งค่าโลโก้ระบบ
- ระบบจะค้นหาไฟล์ในโฟลเดอร์ preset อัตโนมัติ จึงเลือกใช้ได้จากหน้าตั้งค่าโดยไม่ต้องแก้โค้ดเพิ่ม
- ยังไม่เปลี่ยนชื่อบริษัท เลขภาษี หรือที่อยู่ เพราะโลโก้เพียงอย่างเดียวไม่ยืนยันข้อมูลนิติบุคคล

## ทดสอบไปแล้วแค่ไหน
- ตรวจไฟล์ JPEG สำเร็จ ขนาด 1254x1254
- `git diff --check` ผ่าน
- Deploy workflow `41320929936` ผ่านทั้ง test และ production deploy

## ความเสี่ยง/งานถัดไป
- ต้องเลือกโลโก้นี้ใน Settings หรือกำหนดค่า `logo_path` หลัง deploy จึงจะแสดงทั่วระบบ
- หากต้องเปลี่ยนชื่อบริษัทบนเอกสาร ต้องยืนยันชื่อไทย/อังกฤษ เลขภาษี และที่อยู่ก่อนแก้ข้อมูลกิจการ

# Handoff — 2026-11-01 (วาง installer Vue/Tauri ในหน้า POS Admin)

## Commit
- `7e378bc` — Align POS installer fallback and hidden web menu

## ทำอะไรไป
- เพิ่มลิงก์ดาวน์โหลด Vue/Tauri installer รุ่นล่าสุดไว้ข้าง Python installer ในหน้า `/pos-admin`
- เปลี่ยน `/download/pos` ให้ดาวน์โหลดไฟล์ Vue/Tauri จาก manifest ล่าสุดจริง
- ซ่อนเมนู `เปิด POS ขาย` ของ Web POS จาก navigation โดยไม่ลบ route/โค้ดเดิม
- คง Python installer ไว้สำหรับเครื่องเดิมและการ rollback

## ทดสอบไปแล้วแค่ไหน
- GitHub Actions Vue/Tauri release `41319998812`: checks, Windows native build และ publish ผ่านทั้งหมด
- PHP lint ผ่าน
- `AppLauncherTest` และ `PosWorkbenchTest`: 14 tests, 80 assertions ผ่าน
- Deploy workflow `41321568368` ผ่านทั้ง test และ production deploy

## ความเสี่ยง/งานถัดไป
- Web POS ยังเปิดได้จาก URL โดยตรง แต่ไม่แสดงในเมนู
- ต้องทดสอบดาวน์โหลดจากบัญชี IT หลัง deploy และติดตั้งบน Windows จริง

# Handoff — 2026-11-01 (แก้การอัปโหลดโลโก้)

## Commit
- รอ commit หลังทดสอบ

## ทำอะไรไป
- ทำให้ฟอร์มอัปโหลดโลโก้คงแท็บโลโก้ไว้เมื่อ validation ไม่ผ่าน เพื่อเห็นข้อความผิดพลาดทันที
- เปลี่ยน validation ให้รองรับไฟล์ `png`, `jpg`, `jpeg`, `webp` และ `svg` ตามตัวเลือกหน้าเว็บ
- ตรวจไฟล์อัปโหลดที่เสียหายก่อนบันทึก และสร้างโฟลเดอร์ปลายทางอัตโนมัติ
- ใช้ชื่อไฟล์แบบไม่ซ้ำ เพื่อไม่ให้การอัปโหลดซ้ำทับไฟล์เดิม

## ทดสอบไปแล้วแค่ไหน
- `PosInstallPageTest.php` และ `PosBuildCenterTest.php`: 13 tests, 56 assertions ผ่าน
- PHP lint และ `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- ต้อง deploy production และทดสอบเลือกไฟล์โลโก้จริงจากหน้า Settings

# Handoff — 2026-11-01 (แก้ Vue/Tauri ERP URL scope)

## Commit
- รอ commit หลังทดสอบ

## ทำอะไรไป
- เพิ่ม `erp.popstarcenter.com` ใน Tauri HTTP allowlist ทั้ง HTTP/HTTPS
- เพิ่มโดเมนจริงใน CSP `connect-src` และ `img-src`
- แก้สาเหตุที่ installer รุ่นเดิมปฏิเสธการเชื่อมต่อด้วยข้อความ `url not allowed on the configured scope`

## ทดสอบไปแล้วแค่ไหน
- Vue/Tauri unit tests: 31 tests ผ่าน
- Vue typecheck และ production web build ผ่าน

## ความเสี่ยง/งานถัดไป
- ต้องสร้าง Windows native installer รุ่นใหม่ แล้วเผยแพร่แทนรุ่นเดิม
- หลังติดตั้งรุ่นใหม่ ให้เชื่อมต่อด้วย `https://erp.popstarcenter.com` และทดสอบ ping/catalog/sync

# Handoff — 2026-11-01 (ปรับหน้าเชื่อมต่อ POS)

## Commit
- รอ commit หลังทดสอบ

## ทำอะไรไป
- เปลี่ยนค่าเริ่มต้นและข้อความแนะนำให้ใช้ `https://erp.popstarcenter.com`
- เพิ่มปุ่ม `ปิด` และปุ่ม `X` ให้ modal ตั้งค่าเครื่องปิดได้ แม้ยังเชื่อมต่อไม่สำเร็จ
- เพิ่ม layout ปุ่มใน modal ให้ใช้งานได้บนจอ Windows
- ตั้ง source version เป็น `1.4.4` เพื่อไม่ให้ build ใหม่แสดงค่าเก่า

## ทดสอบไปแล้วแค่ไหน
- Vue/Tauri unit tests: 31 tests ผ่าน
- Vue typecheck และ production web build ผ่าน

## ความเสี่ยง/งานถัดไป
- ต้องเผยแพร่ installer รุ่นถัดไปแทน binary เดิมที่ยังอยู่บนเครื่องร้าน

# Handoff — 2026-11-01 (บังคับ HTTPS ใน POS release)

## Commit
- รอ commit หลังทดสอบ

## ทำอะไรไป
- เปลี่ยน workflow สร้าง manifest ให้สร้างลิงก์ installer เป็น `https://erp.popstarcenter.com`
- เปลี่ยน Tauri updater endpoint เป็น HTTPS โดเมนจริง
- ปรับเอกสาร UAT ไม่ให้ชี้ไป IP/HTTP เดิม

## ทดสอบไปแล้วแค่ไหน
- ตรวจทุกจุดที่สร้างลิงก์ release แล้ว ไม่พบ workflow ที่ยังสร้าง URL IP เดิม

## ความเสี่ยง/งานถัดไป
- ต้อง build/release รุ่นใหม่จึงจะเขียน `latest.json` ชุดใหม่บนเซิร์ฟเวอร์

# Handoff — 2026-11-01 (ตรวจ version installer ให้ตรงป้ายดาวน์โหลด)

## Commit
- รอ commit หลังทดสอบ

## ทำอะไรไป
- ทำให้ `package.json`, `Cargo.toml` และ `tauri.conf.json` ใช้ version ฐานเดียวกัน
- เพิ่มขั้นตอน CI ตรวจ Windows installer metadata ว่าตรงกับ version ที่สั่ง build ก่อน publish

## ทดสอบไปแล้วแค่ไหน
- `git diff --check` ผ่าน
- ต้องยืนยันด้วย native Windows build รุ่นถัดไป

## ความเสี่ยง/งานถัดไป
- รุ่นที่มีอยู่บนเครื่องอาจยังเป็น binary เก่า ต้องติดตั้ง installer รุ่นใหม่ทับ
## Handoff - 2026-11-01
- Commit: `pending`
- ทำอะไร: เพิ่มปุ่มอัปโหลดโลโก้ที่มองเห็นและกดได้จริง พร้อมแสดงชื่อไฟล์ที่เลือกในหน้าตั้งค่า; ตรวจศูนย์ควบคุมโมดูลให้รองรับการเข้าหน้าจัดการข้อมูลตั้งต้นและวงจรเอกสารตามสถานะ โดยไม่เปิดให้ลบเอกสารที่มีผลบัญชี/สต๊อก
- ทดสอบ: `php artisan test --filter='SystemSetting|ModuleControl|Settings'` ผ่าน 8 tests, 37 assertions; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ทดสอบอัปโหลดไฟล์จริงบน production และยังไม่ได้ตรวจทุก workflow ของเอกสารแต่ละประเภทแบบ end-to-end
- Deploy: ยังไม่ deploy
- งานถัดไป: ให้เจ้าของตรวจหน้า Settings และสั่ง deploy เมื่อพร้อม

# Handoff - 2026-11-01 (POS fallback เมื่อ junction ใช้งานไม่ได้)
- Commit: `pending`
- ทำอะไร: แก้ `prepare_local_storage` ให้สร้าง junction ไปไดรฟ์ D แบบไม่บล็อกการขาย; หาก Windows สร้าง junction ไม่ได้ จะคืนกลับโฟลเดอร์เดิมและใช้ SQLite บนเครื่องต่อ ทำให้ปุ่มคิดเงินไม่ค้างที่ “ตรวจฐานข้อมูล”
- ทดสอบ: `git diff --check` ผ่าน; เครื่อง dev ไม่มี `cargo` จึงยังไม่ได้รัน Rust build แบบ native
- Deploy: ยังไม่ deploy
- งานถัดไป: ให้ GitHub Actions สร้าง Windows installer รุ่นใหม่ แล้วทดสอบเปิดกะ/คิดเงินจริงบนเครื่อง Windows

## Handoff - 2026-11-02 (Claude: เวลาเริ่ม-สิ้นสุดโปรตามจำนวน)
- ทำอะไร: เพิ่ม `qty_promotions.starts_at/ends_at`; ERP และ POS Tauri เช็กตามเวลาจริง; POS รุ่นใหม่ดึงโปรล่วงหน้าไว้ใช้ออฟไลน์ด้วย `include_upcoming=1`; pos-python ยังอ่านแค่วันที่
- ทดสอบ: phpunit ผ่าน; Vue test รอ CI; ต้อง migrate

# Handoff - 2026-11-02 (ป้องกันหน้า Settings ล้มจาก VAT table)
- Commit: `pending`
- ทำอะไร: ป้องกัน `SystemSettingController` เรียก `vat_rates` โดยตรงเมื่อ migration ยังไม่อยู่บน production ทำให้ `/settings` ล้ม 500; หน้าใช้ VAT 7% เป็นค่าเริ่มต้น และการบันทึกจะไม่เขียน VAT จนกว่าตารางพร้อม
- ทดสอบ: `php -l app/Http/Controllers/SystemSettingController.php`; `PosInstallPageTest.php` และ `PosBuildCenterTest.php` ผ่าน 13 tests / 56 assertions
- Deploy: ยังไม่ deploy
- งานถัดไป: commit/push แล้ว deploy production จาก workflow ที่เจ้าของอนุมัติ จากนั้นเปิด `/settings` และทดสอบอัปโหลดโลโก้จริง

# Handoff - 2026-11-02 (เพิ่มปุ่มนำเข้าโลโก้โดยตรง)
- Commit: `pending`
- ทำอะไร: ยกเลิกการ submit อัตโนมัติทันทีที่เลือกไฟล์ และเพิ่มปุ่ม `นำเข้าและบันทึกโลโก้` ให้เลือกไฟล์ก่อนแล้วค่อยส่งฟอร์มอย่างชัดเจน
- ทดสอบ: `git diff --check` และ PHP lint ผ่าน
- Deploy: ยังไม่ deploy
- งานถัดไป: deploy แล้วทดสอบเลือกไฟล์โลโก้และกดปุ่มนำเข้าจากหน้า Settings จริง

# Handoff - 2026-11-02 (กัน upload logo เป็น 500)
- Commit: `pending`
- ทำอะไร: ครอบการสร้างโฟลเดอร์/ย้ายไฟล์/บันทึกค่าโลโก้ด้วย error handling เพื่อไม่ให้ permission หรือ filesystem error กลายเป็นหน้า 500; ส่งกลับหน้า Settings พร้อมข้อความแก้ไขได้
- ทดสอบ: PHP lint และ feature tests ที่เกี่ยวข้องต้องรันก่อน deploy
- Deploy: รอ deploy
- งานถัดไป: deploy แล้วทดลองอัปโหลดไฟล์จริงบน production

# Handoff - 2026-11-02 (ย้ายโลโก้ custom ไป Laravel public storage)
- Commit: `pending`
- ทำอะไร: แก้สิทธิ์อัปโหลดถาวรโดยเก็บโลโก้ custom ใน `storage/app/public/images/logos`, สร้าง storage link ตอน deploy และปรับ `AppSetting::logoUrl()` ให้สร้าง URL/ตรวจเวลาไฟล์จาก storage ได้
- ทดสอบ: PHP lint, `git diff --check`, PosInstallPageTest และ PosBuildCenterTest ผ่าน 13 tests / 56 assertions
- Deploy: รอ deploy production
- งานถัดไป: ทดสอบเลือกไฟล์และกดนำเข้าโลโก้จริงหลัง deploy

# Handoff - 2026-11-02 (แก้รายงานติดลบและมูลค่าสินค้าคงเหลือ)
- Commit: `pending`
- ทำอะไร: รายงาน `สต็อกต่ำ / ติดลบ` แสดงเฉพาะยอดติดลบจริง และเพิ่มราคาต่อหน่วยกับมูลค่าคงเหลือ; รายงาน `สินค้าคงเหลือ` เพิ่มสองคอลัมน์เดียวกันโดยคำนวณจาก `default_price`
- ทดสอบ: PHP lint, `git diff --check`, `P0ReportFiguresTest` ผ่าน 6 tests / 32 assertions
- Deploy: ยังไม่ deploy
- งานถัดไป: ตรวจรายงานจริงและ deploy เมื่อเจ้าของอนุมัติ

# Handoff - 2026-11-02 (เพิ่มมูลค่ารายงานสต็อกตามสาขา)
- Commit: `pending`
- ทำอะไร: เพิ่มคอลัมน์ `มูลค่าคงเหลือ` ในรายงานสต็อกตามสาขา โดยรวมจำนวนคงเหลือคูณราคาสินค้า
- ทดสอบ: รัน PHP lint, `git diff --check` และชุดรายงานก่อน deploy
- Deploy: รอ deploy
- งานถัดไป: ตรวจผลรายงานตามสาขาหลัง deploy
# Handoff — 2026-11-02 (เพิ่ม Stock Card รายละเอียด)

## ทำอะไรไป
- เพิ่มรายงานใหม่ `inventory.stock_card_detail` แยกจากรายงานเคลื่อนไหวสินค้าเดิม
- แสดงวันที่/เวลา, สินค้า, คลัง, Lot, เอกสาร, ประเภท, ยอดก่อน, รับเข้า, จ่ายออก, ยอดหลัง, ทุนต่อหน่วย และผู้ทำรายการ
- คำนวณยอดก่อน/หลังจาก movement ย้อนหลังจริง ไม่เริ่มนับใหม่เฉพาะช่วงวันที่ที่เลือก
- เพิ่ม migration ให้รายงานโผล่ในเมนูสินค้าและสต็อก พร้อมใช้ตัวกรองสาขาและค้นหาเดิม

## ทดสอบไปแล้วแค่ไหน
- `php artisan test --filter='ReportGovernanceTest|StockBalanceReportTest' --no-coverage`: 16 tests / 165 assertions ผ่าน
- PHP syntax check และ `git diff --check` ผ่าน
- `git pull origin main` ทำไม่ได้ในสภาพแวดล้อมนี้เพราะสิทธิ์เปิด `.git/FETCH_HEAD` ถูกปฏิเสธ

## งานถัดไป
- รัน migration และเปิดตรวจรายงานจริงบน production หลัง deploy ตามคำสั่งเจ้าของ
- ทดสอบรายการรับเข้า/ขาย/โอน/คืน/ปรับ และตรวจยอดก่อน-หลังกับ Stock Balance
# Handoff — 2026-11-02 (แสดงตัวคูณหน่วยแบบอ่านง่าย)

## ทำอะไรไป
- ปรับตัวคูณหน่วยในแฟ้มสินค้าให้ตัดศูนย์ท้าย เช่น `1.0000` เป็น `1`, `12.0000` เป็น `12`, และยังรองรับทศนิยมจริง เช่น `1.25`
- คงการเก็บข้อมูลและค่าความละเอียดในฐานข้อมูลเดิม ไม่กระทบการคำนวณตัดสต๊อก

## ทดสอบ
- `php artisan view:cache` ผ่าน
- Product catalog tests: 3 tests / 34 assertions ผ่าน
- `git diff --check` ผ่าน

## งานถัดไป
- Deploy production เมื่อเจ้าของสั่ง

# Handoff — 2026-11-02 (แก้ราคาหน่วยฐานในรายงานสต็อก)

## ทำอะไรไป
- ให้รายงานสินค้าคงเหลือใช้ราคาบาร์โค้ดหน่วยฐานที่ใช้งานอยู่ก่อนราคาหลักของสินค้า
- ป้องกันกรณีราคาหลักเป็นราคาแพ็ก แต่ราคาขายหน่วยฐานในแฟ้มสินค้าเป็นราคาที่ถูกต้องกว่า
- เพิ่ม test ยืนยันสินค้า 301261 ราคา 10 บาท คงเหลือ 20 ชิ้น มูลค่า 200 บาท

## ทดสอบ
- `php artisan test --filter=StockBalanceReportTest --no-coverage`: 9 tests / 111 assertions ผ่าน
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

## Deploy
- รอ deploy production เมื่อเจ้าของสั่ง


# Handoff — 2026-11-02 (ปรับ popup แฟ้มสินค้าแบบ minimal)

## ทำอะไรไป
- ปรับ popup แฟ้มสินค้าให้เป็นโทน minimal อ่านง่ายขึ้น และเพิ่มขนาดตัวอักษร/ช่องกรอก
- จัดปุ่มเมนู แท็บ เพิ่มรหัส และบันทึกให้ขนาดสม่ำเสมอ
- ตัดการพึ่งพาหัวระบบเดิมในหน้า popup โดยคงเฉพาะชื่อสินค้าและเครื่องมือที่จำเป็น

## ทดสอบ
- `php artisan view:cache` ผ่าน
- Product catalog tests: 3 tests / 34 assertions ผ่าน
- `git diff --check` ผ่าน

## งานถัดไป
- Deploy production เมื่อเจ้าของสั่ง

# Handoff — 2026-11-02 (เพิ่มตัวกรองสถานะสินค้า)

## ทำอะไรไป
- เพิ่ม dropdown กรองสินค้า `ทุกสถานะ`, `ใช้งาน`, และ `ไม่ใช้งาน / พักไว้` ในหน้าทะเบียนสินค้า
- เพิ่มป้ายสถานะสินค้าให้เห็นชัดใน popup แก้ไข และคงการบันทึก checkbox เดิม
- ไม่มีการเปลี่ยนแปลงข้อมูลสินค้าอัตโนมัติ

## ทดสอบ
- `php artisan view:cache` ผ่าน
- Product catalog tests: 3 tests / 34 assertions ผ่าน
- `git diff --check` ผ่าน

## งานถัดไป
- Deploy production เมื่อเจ้าของสั่ง

# Handoff — 2026-11-02 (ปรับ popup แก้ไขสินค้าให้ทันสมัย)

## ทำอะไรไป
- ไม่ render แถบระบบ `JET ERP` เมื่อเปิดหน้าแก้ไขสินค้าแบบ popup
- เปลี่ยนฟอร์มแก้ไขสินค้าเป็นการ์ด 2 คอลัมน์ ช่องกรอกใหญ่ และระยะห่างอ่านง่าย
- คงการทำงานเดิมของฟอร์มและการบันทึกข้อมูล

## ทดสอบ
- `php artisan view:cache` ผ่าน
- Product catalog tests: 3 tests / 34 assertions ผ่าน
- `git diff --check` ผ่าน

## งานถัดไป
- Deploy production เมื่อเจ้าของสั่ง

# Handoff — 2026-11-02 (จัดรูปแบบรายงานสต็อกต่ำสำหรับพิมพ์)

## ทำอะไรไป
- เอาคอลัมน์คลัง/ที่เก็บออกจากรายงานสต็อกต่ำ เพื่อไม่ให้ข้อความล้นหน้ากระดาษ
- คงชื่อสินค้าและข้อมูลจำนวน/ราคา/มูลค่าไว้ในตาราง
- คงชื่อสาขาไว้เฉพาะหัวเอกสารด้านบน

## ทดสอบ
- `php artisan test --filter='StockBalanceReportTest|ReportSmokeTest' --no-coverage`: 10 tests ผ่าน, 1 skipped
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

# Handoff — 2026-11-02 (พิมพ์เฉพาะหน้าปัจจุบัน)

## ทำอะไรไป
- แก้โหมดพิมพ์ไม่ให้เปลี่ยน `per_page` เป็น 2,000 แถว
- พิมพ์ตาม `page` และ `per_page` เดียวกับหน้าจอทุกเอกสาร
- คง export CSV/XLSX ให้ดึงข้อมูลครบทั้งรายงานเหมือนเดิม

## ทดสอบ
- `php artisan test --filter='StockBalanceReportTest|ReportSmokeTest' --no-coverage`: 10 tests ผ่าน, 1 skipped
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

# Handoff — 2026-11-03 (มาตรฐานงานพิมพ์รายงานและเอกสาร)

## ทำอะไรไป
- ตรวจเส้นทางงานพิมพ์ของรายงาน เอกสาร A4/A5 ใบขึ้นของ และสลิปเงินเดือน โดยคงใบเสร็จความร้อน/ฉลากตามขนาดเฉพาะของเดิม
- แก้สาเหตุหน้าว่างท้ายเอกสาร: shared print theme เคยบังคับความสูง A4 เต็ม 297mm ทั้งที่ `@page` มีขอบกระดาษ
- กำหนดมาตรฐาน A4, หัวตารางซ้ำทุกหน้า และห้ามแยกแถวลายเซ็น/ยอดรวมกลางหน้าให้เอกสารมาตรฐาน
- โหมดพิมพ์รายงานซ่อนหัว panel ที่ซ้ำกับหัวเอกสาร และยกเลิก scroll/max-height ของตารางเพื่อไม่ให้ข้อมูลถูกตัด
- ใบขึ้นของพิมพ์ค่าจริงแทน select/input และสลิปเงินเดือนใช้ระยะขอบ/ตารางที่ปลอดภัยกับ A4

## ทดสอบ
- `php artisan view:cache` ผ่าน
- `php -d memory_limit=1G vendor/bin/phpunit tests/Feature/PrintablePageSizeTest.php`: 3 tests / 12 assertions ผ่าน
- `php -d memory_limit=1G vendor/bin/phpunit --filter='ReportSmokeTest|StockBalanceReportTest'`: 10 passed, 1 skipped / 113 assertions
- `git diff --check` ผ่าน
- หมายเหตุ: `artisan test` spawn child process ที่กลับไปใช้ memory 128MB; full PHPUnit runner ถูกเริ่มด้วย 1GB แต่ CLI session นี้ตัดการรอผลก่อนมี output จึงไม่ใช้เป็นผลยืนยัน

## งานถัดไป
- Push commit แล้วรอเจ้าของสั่ง deploy เพื่อเปิด Chrome print preview บน production ตรวจฉบับจริงอีกครั้ง

# Handoff — 2026-11-03 (ตรวจรับสินค้าและตรวจนับสต๊อก)

## ทำอะไรไป
- ตรวจ flow รับสินค้าอิสระ, รับ PO แบบบางส่วน, ตรวจรับโอน, ตรวจนับสต๊อก และการอนุมัติใบปรับ
- ยืนยันว่า PO ถูก lock, กันรับเกินยอดค้าง และรับแต่ละครั้งสร้างใบซื้อ/ล็อต/GL ผ่าน service กลาง; ตรวจรับโอนเป็นหลักฐานแยก ไม่ทำให้สต๊อกซ้ำ
- แก้ service กลางให้ตำแหน่งเก็บต้องเป็นของสาขาเดียวกับใบตรวจนับและใบปรับสต๊อก
- กันการเปิดใบตรวจนับซ้อนในตำแหน่งเดียวกันขณะที่ใบเดิมยังนับ/รอตรวจ/รอใบปรับ และ lock ใบตอน Post เพื่อกันสร้างใบปรับซ้ำจากการกดพร้อมกัน

## ทดสอบ
- `php artisan test --filter='InventoryApprovalAndCloseTest|PurchaseOrderPartialReceiptTest|InventoryFlowEndToEndTest|StaleStockCountAlertTest' --no-coverage`: 16 tests / 67 assertions ผ่าน
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- ยังไม่ deploy; หลัง deploy ควร UAT รับ PO บางส่วน, สแกนตรวจรับ และตรวจนับ 1 ตำแหน่งแบบจบถึงอนุมัติ โดยใช้ข้อมูลทดสอบเท่านั้น

# Handoff — 2026-11-03 (Rollback shared document print regression)

## ทำอะไรไป
- ถอน CSS ส่วนกลางที่เพิ่มใน `documents.partials.print-theme` รอบมาตรฐานงานพิมพ์ เพราะกระทบใบเสนอราคา/ใบจองหลายหน้าและทำให้ Chrome พิมพ์ต่อหน้าแรกไม่ได้
- คงการแก้เฉพาะหน้า reports, ใบขึ้นของ และสลิปเงินเดือนไว้ เพราะไม่ใช้ shared document theme นี้

## ทดสอบ
- `php artisan test --filter='PrintablePageSizeTest' --no-coverage`: 3 tests / 12 assertions ผ่าน
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- ยังไม่ deploy; ต้องเปิด print preview ของใบเสนอราคา/ใบจองที่มีหลายรายการบน production หลัง deploy เพื่อยืนยันจำนวนหน้าจริง

# Handoff — 2026-11-03 (จำนวนใบจองตามหน่วยขาย)

## ทำอะไรไป
- แก้ข้อความสต๊อกพร้อมจองไม่พอให้แสดงรหัสสินค้า จำนวน และหน่วยขายที่อ่านได้ โดยไม่ปล่อยเลขทศนิยม 8 ตำแหน่งจากฐานข้อมูล
- สินค้าชั่งแสดงและปรับจำนวนทีละ `0.01`; สินค้านับเป็นแพ็ก/ชิ้นปรับทีละ `1`.
- เพิ่มปุ่ม `−` / `+` ที่ช่องจำนวน และปรับ hint คงเหลือ/จองแล้ว/พร้อมจองให้แสดงหน่วยทุกค่า.
- คงกฎธุรกิจเดิม: หลังล้างระบบยอดคงเหลือเป็นศูนย์ จึงกันการสร้างใบจองจนกว่าจะรับเข้าหรือลงยอดยกมา.

## ทดสอบ
- `php artisan test --filter=BookingSalesAreaTest --no-coverage`: 11 tests / 73 assertions ผ่าน
- `php artisan test --filter='BookingDeliveryAndCashTransferTest|SalesDocumentEndToEndTest' --no-coverage`: 19 tests / 139 assertions ผ่าน
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

## งานถัดไป
- ยังไม่ deploy; หลัง deploy ให้ UAT สินค้าแพ็ก 1 รายการและสินค้าชั่ง 1 รายการบนหน้าใบจอง โดยต้องมีสต๊อกเริ่มต้นก่อนจอง.

## Handoff - 2026-11-04
- Commit: `1fbd74b`
- ทำอะไร: ยกระดับ popup สำหรับกรอก/แก้ไขข้อมูลที่ใช้ร่วมกันเป็น workspace เกือบเต็มจอทั้ง desktop และ mobile ครอบคลุมใบจอง เอกสารขาย/ซื้อ/เสนอราคา/วางบิล/เพิ่มลดหนี้ บัญชี ผู้ใช้ ผังองค์กร และ BOM; dialog ยืนยันสั้นยังคงขนาดกระชับ
- ทำอะไร: แก้ปุ่ม “แก้ไข” ในแฟ้มพนักงานให้เปิดโหมดแก้ไขจริง เติมข้อมูลเดิมครบ ใช้ `PUT` ไป route update และเปลี่ยนหัว/ปุ่มบันทึกตามโหมด แทนการเปิดเป็นเพิ่มพนักงานใหม่
- ทดสอบ: `php artisan test --filter=EmployeeCreationTest --no-coverage` ผ่าน 3 tests / 14 assertions; `php artisan view:cache` ผ่าน; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ต้องตรวจด้วย browser หลัง deploy ว่าแต่ละ popup มีการเลื่อนและปุ่ม footer ตามหน้าจอจริง; งานนี้ไม่แตะ print CSS หรือข้อมูล production
- Deploy: ยังไม่ deploy
- งานถัดไป: รอเจ้าของสั่ง deploy แล้ว UAT popup หลักบน production

## Handoff - 2026-11-05 — หน้าตั้งค่า PLU เครื่องชั่ง
- Commit: `41b6126` (หน้าจอ/API/diagnostics/migration/เทสต์), `a3665a5` (ขอบเขตราคา CSV และเทสต์กรณีพิเศษ); branch `claude/scale-plu-page`
- ทำอะไร: หนึ่งแถวต่อ PLU 800xxx/801xxx ที่ลงทะเบียน รวม barcode/SKU ปิดใช้งาน; เพิ่มสินค้าชั่ง/ซั่งที่ไม่มี PLU; ตรวจ SKU เป็นเลข PLU, SKU ปิด, SKU หลาย PLU, PLU ซ้ำ, ราคาไม่ตรง, ราคายังไม่ตั้ง พร้อม badge ไทยและวิธีแก้; มีการ์ดจำนวนกดกรอง, ค้นหา, แท็บมีปัญหา/ทั้งหมด/ปกติ (default มีปัญหา), และคงคำเตือนราคา override เดิม
- ทำอะไร: แก้ราคา ERP ต่อแถวและราคาเครื่องชั่ง; เก็บราคาเครื่องชั่งแยกใน `scale_plu_settings` ไม่เพิ่ม/เปลี่ยนคอลัมน์ ETL/BPlus; CSV วางข้อความ/อัปโหลด → preview → ยืนยันบันทึก ตรวจ PLU เดิม/รหัสซ้ำ/ช่วงราคา และล้าง preview เก่าเมื่อไฟล์ใหม่ผิด; export เดิมเพิ่มราคาเครื่องชั่งและปัญหา พร้อมกันสูตร CSV
- ทำอะไร: ย้าย barcode เดิมด้วย shared product picker, ยืนยันก่อนย้าย, กัน SKU ปิด/เลข PLU เป็น SKU เป้าหมาย/คำขอจากเจ้าของเดิมที่ล้าสมัย; ตั้งชนิด SCALE_PLU และหน่วยฐานของสินค้าใหม่ (ตัวคูณ 1, ล้างราคา override จากสินค้าเก่า), ไม่สร้างเลข PLU, ไม่เปลี่ยน SKU/บาร์โค้ดอื่นของสินค้าเดิม; บันทึก before/after audit ใน transaction; ทุก route ใช้ `masterdata.manage` จาก route map เดิม
- ทำอะไร: ทดสอบป้าย 13 หลักใช้ `ScaleBarcodeService` และ catalog/ราคา `PosController::products` เดียวกับ POS ตามสาขา รวม fallback SKU; แสดง profile, ผลตรวจตามกติกา check digit, PLU, ราคารวม, สินค้า, น้ำหนัก และคำเตือนราคาไม่ตรง/ยังไม่ตรวจ; ไม่สร้างบิลหรือ scan log
- ทดสอบ: `php -d memory_limit=2G vendor/bin/phpunit` ผ่าน 759, skipped 2 จาก 761 tests, 6 incomplete / 6,308 assertions; `php artisan test --filter 'ScalePlu|ScaleBarcodeProfile' --no-coverage` ผ่าน 21 tests / 151 assertions; `php artisan view:cache`, Pint ของ PHP ที่แก้ และ `git diff --check` ผ่าน
- ทดสอบ: ป้ายจริง `8010030059406` → PLU 801003 / 59.40 และ `8010040132007` → PLU 801004 / 132.00; ตรวจน้ำหนักตามราคา POS และ check digit ที่ผิด/ปิด profile/สินค้าไม่ active; fixture PLU ซ้ำจำลอง schema legacy ที่ไม่มี unique เฉพาะในเทสต์ ไม่ถอด constraint ของแอปจริง
- ทดสอบ: Mutation checks 4 จุด: ปิดผล diagnostics, ถอดการ save ย้าย barcode, ปิด save ราคาเครื่องชั่ง, ปิด decoder — เทสต์แดงครบ จากนั้นคืนโค้ดเดิมและรัน full suite ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: migration ใช้ Schema Builder/decimal/nullable FK/unique ที่รองรับ SQLite และ PostgreSQL; รันจริงด้วย SQLite ในเทสต์ ยังไม่มี PostgreSQL local สำหรับยืนยัน migration จริง; ยังต้อง UAT เครื่องชั่ง/ฉลากจริง และหน้าจอเล็กใน browser (พยายามเปิด local fixture แล้ว แต่ CUA แจ้ง `The browser access host is unavailable` จึงไม่มี screenshot)
- Deploy: ยังไม่ deploy และไม่ติดต่อ production; อ่านเฉพาะ snapshot `docs/ai/scale-plu-prod.txt` ในเครื่อง ซึ่งคงเป็น untracked และไม่อยู่ใน commit
- Git environment: metadata worktree ต้นฉบับอยู่ภายนอก writable roots (`.../jeterp/.git/worktrees/plu`) ทำให้ `git pull origin main` ถูก OS ปฏิเสธ; ใช้ Git metadata ชั่วคราว `/private/tmp/plu-git-work/.git` กับ work-tree เดิมและชื่อ branch เดิมแทน จากนั้น pull origin main สำเร็จ (Already up to date). Commit/push ใช้ metadata ชั่วคราวนี้เท่านั้น; metadata ต้นฉบับยังอยู่ที่ HEAD เก่า จึงอาจแสดงไฟล์งานเหมือนยังไม่ commit ทั้งที่ branch บน remote มี commit แล้ว
- งานถัดไป: ตรวจรับ branch บน remote; ก่อนใช้ git metadata ต้นฉบับต่อ ให้ผู้ดูแล reconcile metadata กับ remote หลังตรวจว่าไม่มีงานอื่นเพิ่ม (ไฟล์งานใน workspace เป็นฉบับใหม่แล้ว; ห้าม checkout/reset --hard ทับไฟล์). รอคำสั่งเจ้าของก่อน deploy/migrate ตาม OPERATIONS; หลังได้รับอนุญาตจึง UAT และซิงก์ catalog POS ใหม่หลังย้ายรหัส

## Handoff - 2026-11-05 — แผนรัน PLU รอบ 2
- Commit: `577bf0e` (แผน/หน้าจอ/CSV/ป้าย/rollback และ brief), `79e2c5e` (กัน SKU ชน, ราคาปลายทาง, regression tests, ความจำทีม); branch ปัจจุบัน `claude/scale-plu-page`; commit เอกสาร handoff นี้ตามหลังสอง commit ดังกล่าว
- ทำอะไร: อ่านและ commit `docs/ai/codex-scale-plu-renumber.md`; ทำต่อจากงาน PLU รอบแรกโดยไม่ทับงานอื่น. หน้าเดียวมีตรวจสินค้าชั่ง/แผนรันเลขใหม่/PLU ปัจจุบัน; รวม SKU เลข PLU ที่ไม่มี barcode, แยกสินค้า inactive, ตรวจชื่อซ้ำหลังตัดข้อความและช่องว่าง, ราคา ≤1 และ picker ผูก SKU ตัวแทนกับ SKU จริง active.
- ทำอะไร: เลือกรายการ → เก็บ preview ในฐานข้อมูล → เรียงหมวดและ SKU เริ่ม 801001; แก้เลขรายแถว, ล็อกและเรียงใหม่ข้ามเลขล็อก; กันเลขซ้ำ/นอกช่วง 801000–801999/หลายรายการต่อ SKU; คำเตือนต้องยอมรับ และ apply ต้องยืนยันพร้อมสิทธิ์ masterdata.manage. Revision กันใช้แผนคนละตัวอย่างกับที่เห็น, fingerprint กัน catalog/ราคา/ตารางราคาหลัก/profile เปลี่ยนหลัง preview.
- ทำอะไร: transaction ปิดเลขเก่าทั้ง active/inactive โดยไม่ลบแถว, ตั้ง SCALE_PLU/หน่วยฐาน/ตัวคูณ 1 ใต้ SKU จริง, เก็บราคาเครื่องชั่งตามแผน, snapshot และ audit ผู้ทำ/เวลา/เลขเดิม→ใหม่. Guard row serialize แผน. SKU ตัวแทนที่ย้ายถูกปิดเพื่อไม่ให้ POS fallback SKU เดิม; คืนสถานะเมื่อ rollback. ตรวจไม่ชน barcode หรือ SKU active นอกแผน.
- ทำอะไร: เก็บประวัติชุดแผน, rollback คืนเจ้าของ/สถานะเลขเดิมและราคาเครื่องชั่งเดิม ปิดแถวใหม่แทนลบ; ถ้ามีการแก้บาร์โค้ด/สินค้าแทน/ราคาเครื่องชั่งหลัง apply ให้ปฏิเสธเพื่อไม่ทับงานใหม่. CSV มี PLU 6 หลัก/ท้าย 3 หลัก/รหัสป้าย 5 หลัก/ชื่อสั้น/ราคา/flag 8 พร้อมกันสูตร CSV; HTML ป้ายทดสอบ 1.000 กก. มี EAN-13 และหน้าพิมพ์ A4. ราคาจากตอน preview และต้องเปิด POPSTAR-801 แบบราคาให้ถอดตรงก่อน apply.
- ทำอะไร: แก้ราคา ERP/เครื่องชั่ง inline แล้วบันทึกทั้งหมด, แถวแก้เป็นสีเหลือง, ค้นหา/กรองและ table-responsive; เปลี่ยน attachPlu ให้แนะนำสร้างเลขผ่านแผนที่ยืนยันเท่านั้น ไม่สร้างจาก attach โดยตรง.
- ทดสอบ: `php -d memory_limit=2G vendor/bin/phpunit` ผ่าน 774, skipped 2 จากทั้งหมด 776 tests, 6 incomplete / 6,502 assertions; หลังเพิ่ม assertions ท้ายสุด รัน `php artisan test --filter='ScalePlu|ScaleBarcodeProfile' --no-coverage` ผ่าน 36 tests / 331 assertions. `php artisan view:cache`, Pint ของ PHP ที่แก้, `git diff --check` ผ่าน.
- ทดสอบ: API จริง `/api/pos/products` ผ่าน device middleware ด้วย fixture เฉพาะใน SQLite in-memory คืน scale_plu ใหม่, เลขเก่าที่ไม่ reuse หาไม่พบหลัง apply, rollback คืนเลขเก่าและเลขใหม่หาไม่พบ. ตรวจ reference EAN `8010010089003`, profile POPSTAR-801, ราคา 89 บาท = 1.000 กก., check digit ผิดถูกปฏิเสธ; ไม่สร้างบิลหรือออก credential จริง.
- ทดสอบ: Mutation checks 5 จุด (จัดกลุ่ม SKU ตัวแทน, กันเลขซ้ำ, ปิดเลขเก่า, save เลขใหม่, rollback เลขเดิม) ถอดทีละจุดแล้วเทสต์แดงครบ จากนั้นคืนโค้ดและทดสอบผ่าน. Artisan full suite หยุดเพราะ subprocess ใช้ memory 128 MB จึงใช้ PHPUnit โดยตรงด้วย 2 GB; full suite รอบแรกพบหน้าป้ายขาด @page และแก้ A4 แล้ว full suite ผ่าน.
- ยังไม่ทดสอบ/ความเสี่ยง: ไม่มี PostgreSQL local จึงยังไม่ได้รัน migration กับ PostgreSQL จริง; ทบทวน migration ใช้ Schema Builder, JSON, nullable และ row locks ที่รองรับทั้งสองฐานข้อมูล และรัน migration จริงผ่าน SQLite test suite. Browser host ไม่พร้อม (`The browser access host is unavailable`) จึงยังไม่มี visual/UAT ที่จอ 1024 หรือเครื่องชั่ง/สแกนเนอร์จริง; โครงตารางเลื่อนแนวนอนได้ แต่ต้องยืนยันภาพและ picker ใน browser ก่อนใช้งานจริง.
- ยังไม่ทดสอบ/ความเสี่ยง: EAN ไม่บอกว่าเป็นป้ายรุ่นเก่าหรือใหม่ หากเลขถูก reuse ป้ายเก่ายังยิงติด/ชี้ SKU ใหม่ได้ จึงแจ้งเตือนรายแถวและก่อน apply พร้อมบังคับยอมรับ; ต้องเก็บป้ายเก่าออกทั้งหมด ตั้งเครื่องชั่ง และซิงก์ POS ก่อนขาย. Unique barcode ทำให้เลขที่มีอยู่ในชุดแผนต้องใช้แถวเดิม (before/after เก็บครบ) ไม่สร้างแถวซ้ำ. ป้ายทดสอบ/CSV ใช้ราคาตอนสร้างแผน; โปรโมชันหรือราคาเปลี่ยนต้องตรวจใหม่. สินค้า/เลขที่ไม่ได้เลือกไม่ถูก renumber.
- Deploy: ยังไม่ deploy, ไม่ติดต่อ production, ไม่รัน migration กับฐานใช้งานจริง; ไม่อ่าน/ไม่ stage/ไม่ commit `docs/ai/scale-plu-prod.txt` ซึ่งยังเป็น untracked.
- Git environment: metadata worktree ต้นฉบับยังอยู่นอก writable roots และ pull ถูก OS ปฏิเสธเช่นรอบแรก. ใช้ `--git-dir=/private/tmp/plu-git-work/.git --work-tree=<workspace>` ที่มี branch รอบแรกครบ; pull origin main สำเร็จ Already up to date. Commit/push branch เดิมผ่าน metadata นี้เท่านั้น. Metadata ต้นฉบับยังแสดง HEAD เก่า จึงห้าม checkout/reset ทับไฟล์; ให้ผู้ดูแล reconcile กับ remote หลังตรวจงานค้าง.
- งานถัดไป: ตรวจรับ branch บน remote; UAT PostgreSQL แยก, browser 1024/picker/บันทึกรวม, CSV ตั้งเครื่องชั่งและสแกนฉลากจริง. รอคำสั่งเจ้าของก่อน deploy ตาม OPERATIONS.

# Handoff — 2026-11-06 — ERP UAT bugs 1–9

## Commit
- Branch ปัจจุบัน: `claude/erp-uat-bugs`; base/HEAD `dbc2706`.
- **ยังไม่มี commit หรือ push ใหม่**: `git pull origin main` เขียน `FETCH_HEAD` ไม่ได้ และ `git add` เขียน `index.lock` ไม่ได้ (`Operation not permitted`). Git metadata อยู่ที่ `/Users/jetsadapolsan/Documents/Codex/2026-07-18/sites-plugin-sites-openai-bundled/outputs/jeterp/.git/worktrees/bugs` นอก writable workspace. คง branch เดิมและเก็บไฟล์ทั้งหมดไว้ใน workspace ตามคำสั่งเจ้าของ; ไม่ย้าย metadata และไม่ force/reset.
- เมื่อรับ workspace ในสภาพแวดล้อมที่เขียน Git ได้ ให้ review diff และแยก commit ทีละบั๊กตามตาราง ทดสอบแล้วจึง push branch นี้. `layout.blade.php` มีงานร่วมข้อ 1/5/6 และ views บางไฟล์มีงานร่วมข้อ 1/3 จึงต้อง stage hunks แยกข้อ.

## ทำอะไรไป

| บั๊ก | ไฟล์หลักที่แก้ | เทสต์/หลักฐาน |
|---|---|---|
| 1. native confirm | `resources/views/components/confirm-action.blade.php`, `layout.blade.php` และ 26 views ที่มี native confirm เดิม (42 จุด) | `UatConfirmationTest`; DOM test ยืนยัน cancel ไม่ส่งฟอร์ม, ยืนยันส่งครั้งเดียว, รักษา submitter/reset และไม่เรียก native confirm |
| 2. คืนเงินเกินหลังลดหนี้ | `SaleCreditLimit`, `SaleReturnService`, `CreditDebitNoteService`, controllers ที่เกี่ยว, `documents/partials/entry-assets.blade.php` | `SaleReturnSourceTest`, `CreditNoteOnPaidSaleTest`: บิล 20 ลดหนี้ 5 เสนอ 15; ส่ง 15.01 ตอบ 422; pending reserve, rejected/cancelled release; คืนก่อนลดหนี้ก็นับวงเงินร่วม; เกินตอนอนุมัติไม่เขียนสต๊อก/GL |
| 3. status ดิบ | `app/Support/DocumentStatus.php`, `partials/doc-status.blade.php`, views ที่แสดงค่า status ดิบ/ใช้ raw fallback | `UatDocumentStatusTest`; ป้ายไทยกลาง โดยไม่เปลี่ยนค่า status ในฐานข้อมูล, CSS classes หรือค่า form |
| 4. AP อ้างอิงเป็น - | `PaymentAllocation::referenceNumber()`, `PaymentController`, `payments/show.blade.php`, `payments/print.blade.php` | `ApPaymentTest`: ใช้ `supplier_open_items.document_no` จริง ทั้งดู/พิมพ์และ imported AP ไม่มี source; ใบพิมพ์ใช้ `allocated_amount` และยอดค้าง AP ที่ถูกฝั่ง |
| 5. preview สต๊อก/ทุน | `SearchController::stockBalance`, `public/stock-preview.js`, `layout.blade.php`, views `stock-adjustments`, `stock-issues`, `stock-transforms` | `UatStockPreviewTest`, `PermissionMatrixTest`, Node stock-preview test: คลังเลือก/คลังหลัก, ต้นทุนจริง, ไม่สร้าง balance, ไม่อ่านข้ามสาขา, ผลเก่าไม่ทับผลใหม่, error ไม่กลายเป็น 0/ไม่ให้ submit |
| 6. header ทับชื่อหน้า | `layout.blade.php` ให้หัวข้อและเครื่องมือแบ่งพื้นที่และห่อบรรทัดได้ | `UatResponsiveLayoutTest`, `UatLocalVisualFixtureTest` render หน้าใบเสนอราคา/วางบิลทั้ง classic/odoo; ยังไม่ผ่าน visual browser QA ตามข้อจำกัดด้านล่าง |
| 7. supplier note source หาย/สาขา | `SupplierNoteController`, `SupplierNoteService`, `FinanceBranches`, `ApprovalPolicyService`, `supplier-notes/index.blade.php` | `UatSupplierBranchTest`: home B001 + สิทธิ์ทุกสาขาเห็น HQ, กรองสาขาได้, branch-only ถูกปฏิเสธข้ามสาขา, active หลายสาขาและ revoked assignment, approval scope |
| 8. โอนเงินสดล็อก B001 | `CashTransferController`, `FinanceBranches` (view เดิมปลดล็อกเมื่อมีหลายตัวเลือก) | `CashTransferScreenTest`: หลายสาขาเลือกสาขาจริงได้, สาขาเดียวคงล็อก, ส่งสาขาที่ไม่มีสิทธิ์ตอบ 403 และไม่สร้างเอกสาร |
| 9. PLU ล้น ≤1024 | `scale-prices/index.blade.php`: แถวเป็นการ์ดติดป้ายคอลัมน์บนจอแคบและห่อข้อความ | `UatResponsiveLayoutTest` ตรวจครบ 6 คอลัมน์รวมปัญหา; fixture render ทั้งสอง layout; ยังไม่ผ่าน visual browser QA |

- ไม่มี migration และไม่เปลี่ยนข้อมูล production/บัญชีธนาคาร/PIN/token.
- การคำนวณเพดานใช้ decimal รวมจากแต่ละเอกสาร ไม่ใช้ SQLite floating SUM; lock ใบขายต้นทางเป็นจุดร่วมเพื่อ serialize การสร้าง/อนุมัติใบลดหนี้และใบรับคืน. ราคาที่เสนอปัดลงเพื่อไม่เสนอเงินเกินเพดาน; server ตรวจเพดานอีกครั้งเสมอ.
- ทุนใน preview คือทุนเฉลี่ยระบบ ไม่ใช่ยอด FIFO สุดท้าย; service เดิมยังคำนวณต้นทุนจริงตอนตัด Lot. ต้นทุนส่งเฉพาะผู้มี `stock.manage`; ผู้ใช้ `stock.request` เห็นยอดสต๊อกได้แต่ไม่ได้ต้นทุนเพิ่ม.

## ทดสอบไปแล้วแค่ไหน
- Baseline ก่อนแก้: `php -d memory_limit=2G vendor/bin/phpunit` — 791 tests, ไม่พบ failure/error, skipped 2 / incomplete 6 ที่มีอยู่เดิม.
- หลังแก้: ดูผลรอบสุดท้ายด้านล่าง.
- ถอดตัวแก้ชั่วคราวโดยอ่านไฟล์เดิมจาก `git show HEAD:<path>` แล้วรัน regression เฉพาะข้อ: **แดงครบ 9/9 ข้อ**; restore ตัวแก้ด้วย `finally` แล้ว. ไม่ใช้ checkout/reset และไม่แตะไฟล์ผู้อื่น.
- `node tests/browser/erp-uat-stock-preview.cjs` — ผ่าน: ค่าจริง, เปลี่ยน branch/location, stale response, lookup failure และบล็อกส่งเมื่อข้อมูลไม่พร้อม.
- `JSDOM_MODULE=/tmp/erp-uat-tools/node_modules/jsdom node tests/browser/erp-uat-confirmation-dom.cjs` — ผ่าน: cancel/confirm, ส่งครั้งเดียว, รักษา submitter และไม่เรียก native confirm. jsdom ติดตั้งเฉพาะ `/tmp` ไม่เพิ่ม dependency ของโปรเจกต์.
- `git diff --check` — ผ่าน.

## ความเสี่ยง/งานถัดไป
- Browser QA จริง **ยังรันไม่ได้**: Chromium ใน sandbox จบด้วย SIGABRT/EPERM และ CUA แจ้ง browser access host unavailable. จึงยังไม่ได้ตรวจภาพ/วัด geometry จริงของข้อ 6/9; ไม่อ้างว่าผ่าน screenshot QA.
- เตรียม `tests/browser/erp-uat-layout.cjs` ตรวจ 375/768/1024/1440 ทั้ง classic/odoo (24 combinations) และ `erp-uat-confirmation.cjs` ไว้สำหรับเครื่องที่เปิด Chromium ได้. Export fixtures ด้วย `ERP_UAT_SNAPSHOT_DIR=/tmp/erp-uat-preview php -d memory_limit=2G vendor/bin/phpunit --filter UatLocalVisualFixtureTest`, serve snapshots บน localhost:8876 พร้อม assets `public/vendor` และ `public/stock-preview.js`, แล้วรัน Node script โดยตั้ง `PLAYWRIGHT_MODULE`/`CHROMIUM_PATH` ตามเครื่อง. Script บล็อก request ที่ไม่ใช่ localhost จึงไม่ยิง production.
- PHPUnit ใช้ SQLite in-memory; ไม่ได้รัน PostgreSQL หรือทดสอบ concurrent transactions บน PostgreSQL จริง. การ lock ใช้ Eloquent `lockForUpdate` ภายใน transaction ไม่มี SQL เฉพาะ SQLite/ไม่มี migration.
- Deploy: **ยังไม่ deploy และไม่แตะ production**. ห้าม deploy จนเจ้าของสั่งตาม `docs/OPERATIONS.md`.

## ผลตรวจรอบส่งมอบ
- `php -d memory_limit=2G vendor/bin/phpunit` — **ผ่าน**: 810 tests, 808 passed, 6,909 assertions, ไม่มี failure/error; skipped 2 / incomplete 6 เป็นเงื่อนไขเดิมของชุดทดสอบ.
- รัน Node stock-preview และ jsdom confirmation หลังแก้ล่าสุดแล้วผ่านทั้งคู่; browser scripts ผ่าน syntax check แต่ยังรัน Chromium จริงไม่ได้.
- `git diff --check` ผ่าน; คง branch `claude/erp-uat-bugs`, ไม่มี migration/credentials/agent state ในชุดแก้.
- ไฟล์ใน workspace ยังไม่ commit/push ตามข้อจำกัด Git ที่ระบุข้างต้น; ห้ามตีความว่า remote หรือ production มีตัวแก้แล้ว.

---
## (merged from codex/jet-pos-python)

# Handoff — 2026-11-02 (แก้สีหน้า Executive Dashboard)

## Handoff - 2026-11-05
- Commit: pending — complete temporary POS PIN change before opening a shift
- ทำอะไร: แก้ JET POS Python ที่ login ด้วย PIN ชั่วคราวสำเร็จ แต่พยายามเปิดกะต่อทั้งที่ ERP บังคับเปลี่ยน PIN และยังไม่ยืนยันตัวตนเครื่อง ทำให้เปิดกะไม่สำเร็จ; ตอนนี้แอปจะเด้งแป้นใหญ่ให้ตั้ง PIN ใหม่และกรอกยืนยันซ้ำ, ส่งเปลี่ยน PIN ไป ERP, login ใหม่ แล้วจึงเปิดกะ
- ทดสอบ: `php artisan test --filter=PosCashierIdentityTest` ผ่าน 15 tests / 48 assertions (รวม regression test PIN ชั่วคราว → เปลี่ยน PIN → device verified → login ใหม่); `PYTHONPATH=apps/jet-pos-python python3 -m unittest discover -s apps/jet-pos-python/tests -v` ผ่าน 25 tests; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: `php artisan test` ทั้งชุดหยุดที่ `PrintablePageSizeTest` เพราะ PHPUnit บังคับ memory limit 128MB ในเครื่อง dev; ไม่เกี่ยวกับ POS patch นี้. ต้อง build/install Python POS รุ่นใหม่และให้ผู้ใช้กรอก PIN เองเพื่อทดสอบเปิดกะจริง
- Deploy: ยังไม่ deploy; การแก้มีผลเมื่อสร้าง/ติดตั้ง JET POS Python UAT รุ่นใหม่เท่านั้น ไม่ต้อง deploy ERP

## Handoff - 2026-11-05
- Commit: pending — compact POS touch keypad
- ทำอะไร: ลด pop-up แป้นตัวเลขของ JET POS Python จากขั้นต่ำ 560×620 เป็น 480×540, ลดปุ่มจาก 72px เป็น 58px, ลด font/margin/spacing เพื่อไม่บังหน้าขาย แต่ยังใหญ่พอสำหรับจอสัมผัส
- ทดสอบ: `PYTHONPATH=apps/jet-pos-python python3 -m unittest discover -s apps/jet-pos-python/tests -v` ผ่าน 25 tests; `QT_QPA_PLATFORM=offscreen` สร้าง `TouchKeypadDialog` และตรวจขนาดใหม่ผ่าน; `git diff --check` ผ่าน
- Deploy: ยังไม่ deploy; ต้อง build installer รุ่นใหม่หลัง push ก่อนเห็นผลบนเครื่อง POS

## Handoff - 2026-11-05
- Commit: pending — one-step POS cashier enablement
- ทำอะไร: เพิ่มปุ่ม `เปิดใช้ POS` ใน จัดการเครื่อง POS → คนขาย & PIN สำหรับคนขายที่มีบัญชี ERP แล้วแต่ยังไม่มีสิทธิ์ขาย; ปุ่มเดียวเพิ่ม role `CASHIER` แบบจำกัดเฉพาะสาขาของคนขาย, เปิดสิทธิ์ `pos.sell`, ถอนการยืนยันเครื่องเดิม และบันทึก audit จากนั้นตั้ง PIN ได้ทันที โดยไม่ให้สิทธิ์ข้ามสาขา
- ทดสอบ: `php artisan test --filter='PosAdminReassignTest|PosInstallPageTest|PosCashierIdentityTest|PosPinChangeTest'` ผ่าน 34 tests / 128 assertions; `php artisan route:list --name=pos-admin.cashiers.enable`, `php artisan view:cache`, และ `git diff --check` ผ่าน
- วิธีใช้หลัง deploy: หน้า จัดการเครื่อง POS → คนขาย & PIN → แถวป้ายแดง → `เปิดใช้ POS` → `ตั้ง PIN` → POS กดเข้ากะและกรอก PIN; หากขึ้น `ผูกบัญชี ERP ก่อน` ต้องผูก user ให้พนักงานครั้งเดียวก่อน
- Deploy: ยังไม่ deploy ERP

## Handoff - 2026-11-05
- Commit: pending — prevent unusable POS cashier PINs
- ทำอะไร: พบว่า ERP สามารถออก/ตั้ง PIN ให้รหัสคนขายที่ไม่ผูกบัญชี ERP หรือไม่มีสิทธิ์ `pos.sell` ในสาขาเครื่อง ทำให้ Python POS ได้ข้อความรวมว่า `PIN ไม่ถูกต้อง` แม้ PIN เพิ่งออก; เพิ่มการตรวจสิทธิ์ก่อนออก/ตั้ง PIN, หน้า จัดการเครื่อง POS แสดง `ไม่มีสิทธิ์ POS/สาขา`, ปิดช่องตั้ง PIN ของรหัสนั้น และนับความพร้อมเฉพาะคนขายที่เข้าเครื่องได้จริง
- ทดสอบ: `php artisan test --filter='PosInstallPageTest|PosCashierIdentityTest|PosPinChangeTest'` ผ่าน 31 tests / 112 assertions; `PYTHONPATH=apps/jet-pos-python python3 -m unittest discover -s apps/jet-pos-python/tests -v` ผ่าน 25 tests; `git diff --check` ผ่าน
- วิธีแก้เครื่องที่ใช้งานอยู่: เปิด ERP → จัดการเครื่อง POS → คนขาย & PIN; ถ้าเห็นป้ายแดง ให้ผูกบัญชี ERP ของคนขาย, เปิดบัญชี และให้สิทธิ์ `pos.sell` ในสาขาเดียวกับเครื่อง (`B001` สำหรับ `POS-B001-01`) ก่อนตั้ง PIN ใหม่ แล้วเปิดกะ
- Deploy: ยังไม่ deploy ERP หรือทดสอบขายจริง

## Handoff - 2026-11-05
- Commit: pending — simplify Python POS checkout panel
- ทำอะไร: ตามการตรวจหน้าจอ BK Server เอาปุ่มซ้ำ 6 ปุ่มออกจากฝั่งบิลทั้งหมด โดยใช้คำสั่งบน header เพียงชุดเดียว; ฝั่งสินค้าเปลี่ยนเป็นกริด 3 คอลัมน์ การ์ดสูงพอดีสำหรับจอสัมผัส และจัดรหัส/ชื่อ/คงเหลือ/ราคาให้เหมือน Vue POS
- ทดสอบ: `PYTHONPATH=apps/jet-pos-python python3 -m unittest discover -s apps/jet-pos-python/tests -v` ผ่าน 25 tests; `QT_QPA_PLATFORM=offscreen` UI smoke ตรวจจำนวน 3 คอลัมน์/ปุ่มรับชำระ/สถานะกะ ผ่าน; `git diff --check` ผ่าน
- ยังไม่ทดสอบ: เปิดกะบนเครื่อง BK Server ปัจจุบัน ERP ตอบ `PIN ไม่ถูกต้อง`; ต้องออก PIN คนขายที่ถูกต้องใน ERP ก่อนจึงทดสอบ shift/checkout จริงได้
- Deploy: ไม่ deploy ERP; push branch เพื่อ build/publish UAT installer แยก

## Handoff - 2026-11-05
- Commit: pending — make Python POS touch state truthful
- ทำอะไร: ทำหัวสาขา/เครื่องและแถบกะแสดงข้อมูลจริงแทนตัวเลขตัวอย่าง, ปุ่มรับชำระเปิดเฉพาะเมื่อมีทั้งกะที่เปิดจริงและรายการสินค้า, และกำหนด size policy ของการ์ดสินค้าให้ย่อเข้ากริดได้โดยไม่เกิด horizontal overflow บนจอ POS
- ทดสอบ: `PYTHONPATH=apps/jet-pos-python python3 -m unittest discover -s apps/jet-pos-python/tests -v` ผ่าน 25 tests; `QT_QPA_PLATFORM=offscreen` smoke สร้าง `PosWindow`, ตรวจ state ปิดกะ/เปิดกะและปุ่มรับชำระ ผ่าน; `git diff --check` ผ่าน
- UAT เครื่อง BK Server: ดาวน์โหลด `JET-POS-Python-UAT-0.1.7.exe` แล้ว แต่ Windows SmartScreen บล็อกการเริ่มติดตั้ง; ต้องให้เจ้าของกด More info → Run anyway เอง ห้าม agent ข้ามหน้าคำเตือน
- Deploy: ไม่ deploy ERP/ไม่สร้างบิลจริง; รอ push branch เพื่อ build installer UAT รุ่นใหม่
- งานถัดไป: ติดตั้งรุ่นใหม่บน BK Server, ให้เจ้าของกรอก PIN เองเพื่อทดสอบเปิดกะ, แล้วเก็บข้อความ ERP จริงหากเปิดกะไม่สำเร็จ ก่อนยิงบิลทดสอบ

## Handoff - 2026-11-05
- Commit: pending — compact Python POS product grid
- ทำอะไร: จากการตรวจบน BK Server พบการ์ดสินค้าสูง/กว้างเกินและชื่อยาวบังคับให้กริดล้นจอ; ปรับเป็นกริด 4 คอลัมน์, การ์ดสูง 96px, ตัดชื่อที่ยาวด้วย `…`, ซ่อน horizontal scroll ของ catalog และลด spacing ให้ใกล้ Vue POS
- ทดสอบ: `PYTHONPATH=apps/jet-pos-python python3 -m unittest discover -s apps/jet-pos-python/tests -v` ผ่าน 25 tests; `QT_QPA_PLATFORM=offscreen` UI smoke ผ่าน; `git diff --check` ผ่าน
- Deploy: ไม่ deploy ERP; push branch เพื่อ build/publish installer UAT แยก
- งานถัดไป: ติดตั้ง UAT ใหม่บน BK Server แล้วตรวจ card density/search/cart; การทดสอบ checkout จริงต้องให้เจ้าของกรอก Token/PIN เองและยืนยันก่อนสร้างบิล

## Handoff - 2026-11-04
- Commit: pending — fix Python POS UAT product-card rendering
- ทำอะไร: แก้หน้าจอที่ตรวจจากเครื่อง BK Server แล้วพบแท็ก HTML (`<div>`, `<b>`, `<span>`) หลุดเป็นข้อความในปุ่มสินค้าและหัว/รายการตะกร้า โดยเปลี่ยนเป็นข้อความ Qt ปกติและกำหนด style ของวิดเจ็ตโดยตรง; ลด toolbar ที่กว้างเกินจอเป็นคำสั่งหลัก 6 ปุ่ม และเมนู `เพิ่มเติม` สำหรับคำสั่งรอง เพื่อให้ catalog กับตะกร้าอยู่ใน viewport เดียวบนจอ 1366px
- ทดสอบ: `PYTHONPATH=apps/jet-pos-python python3 -m unittest discover -s apps/jet-pos-python/tests -v` ผ่าน 25 tests; `QT_QPA_PLATFORM=offscreen` เปิด `PosWindow` ผ่าน; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ต้อง build Windows installer และติดตั้งทับบน BK Server เพื่อตรวจหน้าจอจริงก่อนทำรายการขาย; ห้ามถือว่า feature parity กับ Vue POS ครบจากการทดสอบนี้
- Deploy: ไม่ deploy ERP; workflow UAT จะ publish เฉพาะ installer แยกเมื่อ push branch
- งานถัดไป: ดาวน์โหลด installer รุ่นใหม่, ตรวจหน้า setup/product/cart/payment บน Windows และขอผู้ใช้กรอก Device Token/PIN เองก่อนทดสอบกับ ERP

## Handoff - 2026-11-04
- Commit: pending — Python POS UAT follow-up
- ทำอะไร: เพิ่ม Activation Code pairing, cache credential สำหรับยืนยัน PIN แบบออฟไลน์โดยไม่เก็บ PIN ดิบ, บังคับใช้ออฟไลน์เฉพาะแคชเชียร์/กะเดิมที่ ERP เคยยืนยัน, ประวัติขายและ backup SQLite, พร้อม flow UI สำหรับสินค้า/โปรโมชัน/พักบิล/ชำระ/ใบเสร็จ/ปิดกะ/คืน/ยกเลิก
- ทดสอบ: `QT_QPA_PLATFORM=offscreen` UI smoke ผ่าน และ `python3 -m unittest discover -s tests -v` ผ่าน 25 tests
- สถานะ: รอ push เพื่อให้ workflow `jet-pos-python-uat.yml` build/publish installer UAT รุ่นใหม่
- ความเสี่ยง: ยังไม่ผ่าน parity UAT 50 บิลและ offline 20 บิล; installer นี้ใช้เพื่อทดสอบเท่านั้น ไม่ใช่ตัวแทน Vue POS ในการใช้งานจริง

## Handoff - 2026-11-04
- Commit: `e738e0c` — `Add separate JET Python POS download channel`
- ทำอะไร: เพิ่มช่องทาง installer แยกของ `apps/jet-pos-python` ที่ `/download/jet-pos-python` และปุ่ม `JET POS Python UAT` วางข้าง Vue/Tauri กับ Python เดิมใน `/pos-admin` โดยแยกโฟลเดอร์ release เป็น `storage/app/jet-pos-python-releases` จึงไม่ปะปนกับ POS เดิม
- สถานะ: หากยังไม่มีไฟล์ `JET-POS-Python-UAT-<version>.exe` บนเซิร์ฟเวอร์ จะแสดงปุ่ม disabled `รอทดสอบ`; เมื่อวางไฟล์ที่ผ่าน UAT แล้วจะเปลี่ยนเป็นปุ่มดาวน์โหลดอัตโนมัติ
- ทดสอบ: `php artisan test tests/Feature/PosReleaseTest.php tests/Feature/PosInstallPageTest.php` ผ่าน 12 tests / 43 assertions, `php -l` ไฟล์ PHP ที่แก้ และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: workflow build อยู่ใน branch `codex/jet-pos-python`; GitHub จะกด `workflow_dispatch` ได้เมื่อ workflow อยู่ default branch เท่านั้น จึงยังไม่มี installer ให้ดาวน์โหลด และห้ามใช้ Python UAT ขายจริง
- Deploy: ยังไม่ deploy ตามขอบเขต UAT
- งานถัดไป: ทำ Python POS ให้ครบ API/event, printer, shift, payment และ offline parity ตาม `docs/ai/python-pos-brief.md`; รัน 50 บิล parity + 20 บิล offline ก่อนอนุมัติ installer
- หมายเหตุ deploy: workflow production `41804987520` ถูกหยุดที่ test ก่อนขึ้น production เพราะ `PermissionMatrixTest` ยังไม่ได้ลงทะเบียน route download ใหม่; แก้ matrix แล้วและ full suite ผ่านในเครื่องก่อน retry
- Deploy: production สำเร็จผ่าน GitHub Actions run `41805639194` ที่ commit `d134d4c`; full test, frontend build, upload และ `scripts/deploy.sh` ผ่านแล้ว
- Installer UAT: GitHub Actions run `41806471427` build/test/publish สำเร็จ; ดาวน์โหลดได้จาก `https://erp.popstarcenter.com/download/jet-pos-python` เป็น `JET-POS-Python-UAT-0.1.1.exe` (49,179,131 bytes) ในช่อง release แยก

## ทำอะไรไป
- แก้หน้า `/executive` ที่จางเพราะอ้าง CSS variable `--erp-info` ซึ่งไม่มีการประกาศ
- เปลี่ยนการ์ด KPI, เส้นกราฟ, จุดกราฟ, แถบยอดขาย และข้อความเน้น ไปใช้สีหลักของธีมที่มีอยู่จริง

## ทดสอบไปแล้วแค่ไหน
- `php artisan view:cache` ผ่าน
- Executive, layout และ POS install tests: 21 tests / 100 assertions ผ่าน
- `git diff --check` ผ่าน

# Handoff — 2026-11-03 (ย่อคอลัมน์รายงานสินค้าคงเหลือ)

## ทำอะไรไป
- ปรับรายงานสินค้าคงเหลือให้แสดงเฉพาะ รหัส, ชื่อ, จำนวน
- ใช้ชุดคอลัมน์เดียวกันกับหน้าจอ, พิมพ์, CSV และ XLSX
- คงข้อมูลสาขาไว้ที่หัวเอกสาร ไม่แสดงซ้ำในแต่ละแถว

## ทดสอบ
- `php artisan test --filter='StockBalanceReportTest|ReportSmokeTest' --no-coverage`: 10 tests ผ่าน, 1 skipped
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

# Handoff — 2026-11-03 (แสดงหน่วยใหญ่และหน่วยย่อยในจำนวนคงเหลือ)

## ทำอะไรไป
- คงรายงานไว้ 3 คอลัมน์: รหัส, ชื่อ, จำนวน
- แปลงจำนวนหน่วยฐานเป็นรูปแบบหน่วยใหญ่และหน่วยย่อย เช่น `2 ลัง 3 ชิ้น`
- ใช้ตัวคูณหน่วยใหญ่ที่มากที่สุดของสินค้า โดยไม่แก้ยอดสต็อกจริง

## ทดสอบ
- `php artisan test --filter='StockBalanceReportTest|ReportSmokeTest' --no-coverage`: 10 tests ผ่าน, 1 skipped
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

## งานถัดไป
- Deploy production และตรวจหน้า Executive หลัง cache clear

# Handoff — 2026-11-03 (มาตรฐานพิมพ์เอกสารและหน่วยคงเหลือ)

## ทำอะไรไป
- ปรับธีมพิมพ์ร่วมของเอกสาร A4 ให้ตารางไม่ถูก `overflow` ตัดหลังหน้าแรก, หัวตารางซ้ำทุกหน้า และแถว/ลายเซ็นไม่แตกกลางหน้า
- เอาความสูงหน้ากระดาษที่บังคับไว้และมุมตกแต่งออกเฉพาะตอนพิมพ์ เพื่อไม่สร้างหน้าว่างและไม่กินพื้นที่หัวเอกสาร
- ไม่ประกาศ `@page` ในธีมร่วม จึงคง A5 ใบส่งของและกระดาษความร้อน 80mm ของ Z Report ตามแม่แบบของแต่ละเอกสาร
- ย้ายการแสดงยอดสต๊อกเป็น `StockQuantityFormatter` กลาง: รายงานสินค้าคงเหลือและสต๊อกต่ำ/ติดลบแสดง `หน่วยหลัก + หน่วยย่อย` จาก pack ใหญ่ที่สุด เช่น `2 ลัง 3 ชิ้น`

## ทดสอบ
- `php artisan view:cache` ผ่าน
- `php artisan test --filter='QuotationConversionTest|BookingDeliveryAndCashTransferTest|SalesDocumentEndToEndTest|PrintablePageSizeTest|StockBalanceReportTest' --no-coverage`: 40 tests / 303 assertions ผ่าน
- `git diff --check` ผ่าน

## งานถัดไป
- ยังไม่ได้ deploy; ต้องเปิด Chrome print preview เอกสารหลายหน้าอย่างน้อยใบเสนอราคา, ใบจอง/ขาย, ใบส่งของ A5 และรายงานสต๊อก ก่อนสั่งพิมพ์จริง
- ระบบหลักเป็น Laravel multi-page; Vue ใช้เฉพาะ POS/launcher จึงไม่สามารถปิดวงกลมของ Chrome ได้ ต้อง profile response/query และค่อยวาง navigation layer แบบ Turbo/Inertia หากต้องการเปลี่ยนประสบการณ์ทั้งระบบ

# Handoff — 2026-11-02 (ใช้โลโก้ MPM และชื่อระบบ JET ERP)

## ทำอะไรไป
- ให้โลโก้มุมซ้ายกลับมาใช้โลโก้บริษัท MPM จากการตั้งค่าปัจจุบัน
- แสดงชื่อระบบ `JET ERP` แยกจากชื่อบริษัทบน navigation และแผงเมนู
- บังคับฟอนต์ของปุ่มและช่องกรอก รวมถึงหัวข้อ ให้สืบทอดฟอนต์กลางของระบบเพื่อให้ทุกหน้าสมดุล

## ทดสอบไปแล้วแค่ไหน
- ตรวจ Blade cache และทดสอบ layout ที่เกี่ยวข้องหลังแก้ไข

## งานถัดไป
- Deploy เมื่อเจ้าของสั่ง และตรวจหน้าองค์กร/แดชบอร์ดทั้ง classic กับ Odoo

# Handoff — 2026-11-02 (แยกโลโก้ระบบ JET ERP จากโลโก้บริษัท)

## ทำอะไรไป
- ปรับ layout ให้เมนูระบบใช้ตรา `logo-jet-erp-mark.svg` ที่พอดีกับพื้นที่ แทนโลโก้บริษัทที่อัปโหลด
- แสดงชื่อระบบ `JET ERP` บนแถบระบบและข้างโลโก้เมนูย่อย
- คง `$companyLogo` และชื่อบริษัทไว้สำหรับส่วนเอกสาร/การตั้งค่าที่เกี่ยวข้อง ไม่เปลี่ยนข้อมูลโลโก้บริษัท

## ทดสอบไปแล้วแค่ไหน
- `git diff --check` ผ่าน
- ยังไม่ได้รัน full test suite; เป็นการเปลี่ยน Blade/CSS เฉพาะ layout

## งานถัดไป
- ตรวจหน้า dashboard ทั้ง layout แบบ classic และ Odoo หลัง deploy/cache clear

# Handoff — 2026-11-01 (ลบเล่มใบจอง TMP ที่ว่างและเตรียม deploy)

## Commit
- `cd2f8f8` — `Remove empty legacy booking books`

## ทำอะไรไป
- ลบเล่มใบจอง legacy `BOOKING-TMP-*` เฉพาะรายการที่ไม่มีเอกสารผูกอยู่; รายการที่มีประวัติจะคงไว้แต่ปิดใช้งาน
- เพิ่มเมนูตรง `นโยบายขายติดลบ` ในหมวดตั้งค่าระบบ; ยังคุมการแก้ไขเฉพาะบทบาท `IT_MGR`
- ปิดการแก้ไขตัวเลือกสาขาสำหรับผู้ใช้ที่ไม่มีสิทธิ์ IT และขยายโลโก้บน rail ให้แสดงผลอ่านง่ายขึ้น

## ทดสอบไปแล้วแค่ไหน
- `php -d memory_limit=1G vendor/bin/phpunit --filter='NegativeStockPolicy|DocumentBook'`: 10 tests / 48 assertions ผ่าน
- `php -d memory_limit=1G vendor/bin/phpunit`: 698 tests, 697 ผ่าน, 1 skipped, 6 incomplete, 5,903 assertions
- `git diff --check` และ PHP syntax check ผ่าน

## ความเสี่ยง/งานถัดไป
- Deploy Production สำเร็จผ่าน GitHub Actions run `41315819875`; tests, build, upload และ deploy script ผ่าน
- migration ลบเฉพาะเล่ม `BOOKING-TMP-*` ที่ไม่มีเอกสารผูก และปิดใช้งานตัวที่มีประวัติ ไม่ลบเอกสารย้อนหลัง
- ตรวจหน้า `/document-books`, `/settings/stock-policies`, dashboard และใบพิมพ์หลัง deploy

# Handoff — 2026-11-01 (เปิดใช้แบรนด์ Meaw Foods)

## Commit
- `09e7bfb` — `Activate Meaw Foods branding`

## ทำอะไรไป
- เปิดใช้ชื่อแบรนด์ `เหมียวฟู๊ด / Meaw Foods` และโลโก้ที่ติดตั้งไว้ ผ่าน migration แบบ key-value โดยไม่ลบหรือแก้ธุรกรรมเดิม
- ปรับ login, ERP header/sidebar, favicon และจุดแสดงเอกสารให้ใช้โลโก้/ชื่อแบรนด์ปัจจุบันแทนค่าที่ hardcode
- คงโครงสร้าง single-brand เดิมไว้ตามคำสั่ง เพื่อขยาย multi-brand ภายหลัง

## ทดสอบไปแล้วแค่ไหน
- `php -d memory_limit=1G vendor/bin/phpunit --filter='SystemSetting|ReceiptTemplate|MemberPortal|PrintablePageSize'`: 9 tests / 34 assertions ผ่าน
- `php -d memory_limit=1G vendor/bin/phpunit`: 698 tests, 697 ผ่าน, 1 skipped, 6 incomplete, 5,903 assertions
- `git diff --check` และ PHP syntax check ผ่าน

## ความเสี่ยง/งานถัดไป
- Deploy Production สำเร็จผ่าน GitHub Actions run `41312221640`; เทสต์, frontend build, upload และ deploy script ผ่าน
- migration จะเปลี่ยนเฉพาะค่า branding และไม่แตะ tax/address/ยอดขาย
- ควรตรวจหน้า login, sidebar, ใบส่งของ และ POS receipt บน browser หลัง cache หมดอายุ

# Handoff — 2026-10-31 (แสดงบาร์โค้ดและค้นหาสินค้าอัตโนมัติ)

## Commit
- `a58769d` — `Show product barcodes and auto-search catalog`

## ทำอะไรไป
- ตารางสินค้าแสดงบาร์โค้ดทุกชุดของสินค้า; บาร์โค้ดที่ปิดใช้งานแสดงสีจางและขีดฆ่า โดยไม่มีการแก้รหัสหรือบาร์โค้ดในข้อมูล
- ค้นหาได้จาก SKU, ชื่อไทย, ชื่ออังกฤษ และบาร์โค้ด; ค้นหาอัตโนมัติหลังหยุดพิมพ์ 0.5 วินาที และยังกด Enter/ปุ่มค้นหาได้
- โหลดบาร์โค้ดของสินค้าในหน้าเดียวกันแบบ eager load เพื่อไม่ยิง query แยกต่อแถว

## ทดสอบไปแล้วแค่ไหน
- `php -d memory_limit=1G vendor/bin/phpunit --filter ProductCatalogFilterTest`: 3 tests / 34 assertions ผ่าน
- `php -d memory_limit=1G vendor/bin/phpunit`: 683 tests (682 ผ่าน, 1 skipped), 5,771 assertions; incomplete 6
- `vendor/bin/pint --test app/Http/Controllers/ProductController.php tests/Feature/ProductCatalogFilterTest.php` และ `git diff --check` ผ่าน
- `php artisan erp:health` ในเครื่อง dev: ฐานข้อมูล, ขาย-GL, ตรวจนับ, storage และ queue ผ่าน; migration ค้าง 25 รายการและไม่พบไฟล์ backup ใน local environment

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้ deploy; ไม่มี migration หรือการแก้ข้อมูล production ในงานนี้
- ส่งขึ้น `main` แล้ว; deploy เมื่อเจ้าของสั่งตาม `docs/OPERATIONS.md` จากนั้นตรวจค้นหา SKU/ชื่อ/บาร์โค้ดและการแสดงบาร์โค้ดบนหน้า production

# Handoff — 2026-10-31 (เขียนทุนซื้อล่าสุดกลับ ERP และตรวจส่วนลด POS)

## Commit
- Deploy production จาก `58069af` ผ่าน GitHub Actions run `#109` (`41187776749`)
- งานนี้แก้ handoff เท่านั้น ไม่มีการแก้ source code

## ทำอะไรไป
- เขียน `last_purchase_cost` และ `last_purchase_cost_at` จากคิว BPlus ให้ ERP 1,380 SKU ใน transaction เดียว
- ข้าม SKU `208010`: ERP มีต้นทุนลงวันที่ 29 ต.ค. ใหม่กว่า BPlus วันที่ 28 ต.ค.; เทียบหน่วยครบ 1,381 SKU รวมรูปแบบ `กิโลกรัม*1` ที่เท่ากับหน่วยฐานคูณ 1
- ตรวจหลังเขียนครบ 1,380 แถว; `average_cost`, ราคาขาย, รหัสสินค้า, บาร์โค้ด, สต๊อก, บิลขายและบัญชีไม่ถูกแก้
- เก็บค่าก่อนเขียนเพื่อ rollback ไว้ที่ `outputs/01a17cae-92e2-7d10-8969-5e71afd637de/erp-latest-cost-writeback-before-20261031.csv`; ไฟล์มีข้อมูลต้นทุนและไม่ได้ commit
- ตรวจบิล POS วันที่ 31 ต.ค. แบบอ่านอย่างเดียว: 16 บิล มี 5 บิลระบุส่วนลดรวม 165 บาท แต่ยอดสุทธิ/ใบขาย/รับเงินจริงเท่ากับยอดก่อนลด บิลเหล่านี้เกิดก่อนโค้ดแก้สรุปส่วนลดถูก deploy; ไม่แก้ประวัติการขายเพื่อไม่ให้ยอดรับเงินจริงและ GL คลาดเคลื่อน
- ตรวจ source ที่ production ใช้อยู่ พบการส่งสรุปยอดสุทธิจาก `PosPricingGuard`; ยังไม่มีบิลส่วนลดหลังแก้ไขให้ยืนยันใน live โดยไม่สร้างยอดทดสอบจริง

## ทดสอบ
- `PosWebCheckoutRealTest` และ `PosWorkbenchTest`: 9 tests / 61 assertions ผ่าน
- `apps/pos-python/tests/test_sync_service.py`: 12 tests ผ่าน
- GitHub Actions: `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 682 tests (681 passed, 1 skipped, 6 incomplete); pnpm install/build ผ่าน
- Production `php artisan erp:health` ก่อนและหลัง deploy ผ่าน: DB, migrations, backup, ขาย-GL, ตรวจนับ, storage และ queue
- `php artisan test` บนเครื่อง dev ใช้หน่วยความจำ subprocess 128MB จนล้มใน XLSX export; คำสั่งเดียวกับ workflow ที่กำหนด 1GB ผ่านครบ
- Writeback เป็น transaction และตรวจยืนยันทุกค่า; ไม่มี SKU/บาร์โค้ด/ราคา/ทุนเฉลี่ยเปลี่ยน

## ความเสี่ยง/งานถัดไป
- ให้บัญชี/เจ้าของตรวจหลักฐานของ 5 บิลเก่าก่อนตัดสินใจแก้เอกสารหรือคืนเงิน; ห้ามปรับยอดย้อนหลังจากค่า discount อย่างเดียว เพราะยอดรับเงินจริงยังเต็มราคา
- ยังต้องยืนยันส่วนลดด้วยบิลขายหลังแก้ไข; รอบนี้ไม่สร้างบิลทดสอบ Production
- deploy production สำเร็จ; run `41187776749` จบ `success`

---

# Handoff — 2026-10-31 (ต้นทุนซื้อล่าสุด BPlus พร้อมรหัสสินค้าและบาร์โค้ดเดิม)

## Commit
`9e3dfe6` — ฐานโค้ดล่าสุด; งานนี้ไม่มีการแก้ source code, SKU, barcode, ราคาขาย หรือฐานข้อมูล ERP

## ทำอะไรไป
- สร้างรายงานในเครื่อง `outputs/01a17cae-92e2-7d10-8969-5e71afd637de/bplus-latest-purchase-costs-sku-barcodes.xlsx`; ไม่ commit ไฟล์เพราะมีข้อมูลต้นทุน
- รวม BPlus 4,201 SKU และบาร์โค้ด 10,685 แถว พร้อมเทียบ ERP; ยืนยันค่ารหัสสินค้า, บาร์โค้ด และราคาขายตรงกับ snapshot เดิมทุกแถว
- เลือกใบซื้อไม่ถูกลบ/ยกเลิก (IB, IB-N, CB) ล่าสุดตามวันที่/DI_KEY; ใช้ `TRD_B_UPRC` เทียบ `SKU_LAST_UCCOST` และจับคู่หน่วยสต๊อก `SKU_K` กับหน่วยฐาน ERP
- ผ่านเกณฑ์ 1,440 SKU: 1,381 แถวเป็นคิวปรับเฉพาะ `last_purchase_cost`; 59 แถวต้นทุน ERP ตรงอยู่แล้ว; 77 แถวต้องตรวจ; 47 SKU ที่มีใบซื้อยังไม่มีใน ERP; 2,637 SKU ไม่มีใบซื้อที่เข้าเงื่อนไข
- สรุป barcode: 8,998 exact matches, 1,687 ไม่พบ exact match, ราคาขายต่าง 7 คู่; ใช้ตรวจสอบเท่านั้น ไม่มีการแก้ราคา

## ทดสอบไปแล้วแค่ไหน
- BPlus ใช้ SELECT อย่างเดียว; ไม่มีการเขียนฐานข้อมูลต้นทาง
- สร้าง/เปิดไฟล์ XLSX กลับและ render ตรวจครบ 5 แผ่น; ตรวจจำนวนแถวและยืนยันว่า SKU, บาร์โค้ด และราคาขายทุกแถวตรงกับข้อมูลอ้างอิงเดิม
- ไม่มีการรันชุดทดสอบโค้ด เพราะไม่มีการเปลี่ยน source code

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้เขียนต้นทุนกลับ ERP; ไม่แตะ `average_cost`, SKU, barcode หรือราคาขาย
- ก่อนนำเข้า ให้ทบทวน 77 รายการที่ต้นทุน/หน่วย/หลายบรรทัดไม่ผ่าน และ 47 SKU ที่ยังไม่มีสินค้าใน ERP; ใช้แผ่น “คิวอัปเดตต้นทุน” สำหรับ 1,381 ค่าเฉพาะ `last_purchase_cost` ที่ผ่านเกณฑ์
- ยังไม่ deploy

---

# Handoff — 2026-10-31 (ค้นหาสินค้าด้วยบาร์โค้ดและเทียบทะเบียน BPlus)

## Commit
- `a110746` — `Search products by barcode without auto-refresh`

## ทำอะไรไป
- หน้า `/products` ค้นหาได้ด้วย SKU, ชื่อ และบาร์โค้ด; กด Enter หรือปุ่มค้นหาเพื่อส่งคำค้น ไม่มี full-page refresh อัตโนมัติระหว่างพิมพ์
- เพิ่ม regression test สำหรับค้นหาด้วยบาร์โค้ด
- เทียบแค็ตตาล็อก BPlus กับ ERP แบบอ่านอย่างเดียวและทำรายงาน `outputs/01a17cae-92e2-7d10-8969-5e71afd637de/product-reconciliation.xlsx` ในเครื่อง รายงานไม่ได้ commit เพราะมีข้อมูลต้นทุน
- พบ SKU BPlus 4,201 รายการ, ERP 4,057, ขาดใน ERP 144 (ในนั้น BPlus เปิดใช้ 91); บาร์โค้ดเดิม 10,685, จับคู่ SKU+barcode ได้ 8,998, ไม่พบ exact match 1,687 (103 รายการเป็นบาร์โค้ดและ SKU ที่เปิดใช้ทั้งคู่)
- ราคาขายที่เทียบได้ 7,656 คู่ ต่าง 7 คู่; ไม่มีการแก้ SKU, barcode หรือราคาขาย
- ต้นทุน BPlus (`SKU_STD_COST`, `SKU_LAST_UCCOST`) และ ERP (`average_cost`, `last_purchase_cost`) แสดงในรายงานพร้อมหน่วยและตัวคูณ: เทียบฐานหน่วยตรง 1,605 SKU; standard-vs-average มีค่าทั้งคู่และหน่วยตรง 1,317 คู่ โดยต่างเกิน 0.01 จำนวน 27 คู่; last-cost เทียบตรงได้ 8 คู่และต่างเกิน 0.01 จำนวน 1 คู่ จึงยังไม่เขียน/นำเข้าต้นทุนอัตโนมัติ
- อ่าน BPlus ด้วย SELECT เท่านั้น; อ่าน ERP ใน read-only transaction แล้ว rollback; ไม่มีการเขียนข้อมูล production และไม่ได้ deploy

## ทดสอบ
- `ProductCatalogFilterTest`: 2 tests / 16 assertions ผ่าน
- PHP suite after rebase on latest `origin/main`: 680 tests, 679 passed, 1 skipped, 6 incomplete, 5,739 assertions
- Pint และ `git diff --check` ผ่าน

## งานถัดไป
- หากจะนำต้นทุนเข้า ERP ให้กำหนดนโยบายว่าจะใช้ standard cost หรือ last cost และตรวจการแปลงหน่วย/ต้นทุน 28 รายการต่างเกิน 0.01 ก่อน; ห้ามเปลี่ยนบาร์โค้ดหรือราคาขายตามขอบเขตรอบนี้

# Handoff — 2026-10-31 (แก้สิทธิ์เครื่อง POS และยอดส่วนลด ERP)

## Commit
`9a2f8a9c677577731a1a41f44f9f62c1d3a99ea0` — `Correct POS device access and discount reporting`

## ทำอะไรไป
- `/api/pos/ping` ใช้สาขาจากเครื่องก่อน และ fallback ไปสาขาบัญชีเมื่อ token ยังไม่ได้ผูกสาขา ให้ตรงกับข้อมูลที่ ping ส่งคืน
- ยืนยันขอบเขตสิทธิ์เดิม: `pos.use` เปิดดู POS, `pos.sell` เปิดกะ/ขาย; `IT_MGR` ใช้เครื่องข้ามสาขาได้โดยไม่ต้องเพิ่มบทบาท GM ส่วนผู้จัดการสาขาที่มีเพียงสิทธิ์ดูยังขายไม่ได้ ต้องใช้บัญชีผู้ขายที่มี `pos.sell`
- ให้ `PosPricingGuard` ส่งสรุปยอดที่คำนวณจากราคาฝั่ง ERP และส่วนลดที่ตรวจสอบแล้ว; ใบรับ POS เก็บยอดก่อนลด/ส่วนลด/สุทธิ และหน้าเครื่องมือ POS แสดงทั้งสามยอด
- ข้อความแจ้งสิทธิ์บนหน้า POS ระบุ `CASHIER` หรือ `IT_MGR` ตามหน้าที่ แทนการแนะนำให้เพิ่มผู้จัดการทั่วไป

## ทดสอบไปแล้วแค่ไหน
- `php -d memory_limit=1G vendor/bin/phpunit`: 670 tests, 669 passed, 1 skipped, 6 incomplete, 5,700 assertions
- ชุดเฉพาะสิทธิ์/checkout/report: 40 tests, 1,197 assertions ผ่าน
- Pint และ `git diff --check` ผ่าน
- `php artisan test` ใช้ memory limit เริ่มต้น 128MB แล้วล้มที่ `ReportExportTest` ขณะตรวจ MIME ของไฟล์ XLSX; รัน PHPUnit โดยตรงพร้อม 1GB แล้วผ่านครบ

## Deploy รอบนี้
- เจ้าของสั่ง `deploy`; ก่อน deploy รัน Production check #9 บน commit `d7ec7bf` ผ่าน: backup `erp-db-20261031-102916.sql.gz` (804 KB), restore drill ผ่านและลบทิ้ง, health `ok`, migrations pending `0`
- Snapshot อ่านอย่างเดียว: POS วันนี้ 6 บิล, offline needs review `0`, desktop rejects วันนี้ `0`; ไม่มีการสร้างหรือแก้บิลจาก check
- ปรับ `.github/workflows/deploy.yml` ให้รัน `php -d memory_limit=1G vendor/bin/phpunit` โดยตรง เพราะ `artisan test` spawn PHPUnit ใหม่และชน memory limit 128MB แม้ parent process ใช้ 1GB; คำสั่งตรงรันครบ 670 tests ผ่าน
- Deploy ERP [run #101](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41164725214) บน commit `f760f989a27d7f81cd003c5d14ecfc24a62dea5b` สำเร็จ: เทสต์ 670 รายการ (669 ผ่าน, 1 skipped, 6 incomplete; 5,700 assertions), build frontend และ deploy script ผ่าน
- Production check หลัง deploy [run #10](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41164972015) ผ่าน: backup `erp-db-20261031-103452.sql.gz` (804 KB), restore drill PostgreSQL ผ่านและลบฐานทดสอบแล้ว, counts ตรงกัน, `health=ok`, migrations pending `0`, failed queue `0`
- Snapshot หลัง deploy แบบอ่านอย่างเดียว: POS วันนี้ 6 บิล, offline needs review `0`, desktop rejects วันนี้ `0`; ไม่มีการสร้างหรือแก้บิลจาก check

## ความเสี่ยง/งานถัดไป
- เครื่อง POS ใช้งานได้ตามรายงานของทีม; ยังต้องทดสอบบัญชีจริงตามบทบาท โดย `IT_MGR` เข้าเครื่องข้ามสาขาได้ ส่วนการเปิดกะ/ขายต้องใช้ผู้ขายที่มี `pos.sell` (ไม่จำเป็นต้องเพิ่ม GM ให้ IT)
- GitHub แจ้งเตือนว่า actions/checkout@v4 และ webfactory/ssh-agent@v0.9.0 จะถูกบังคับใช้ Node.js 24 แทน Node.js 20; ไม่กระทบผล deploy รอบนี้ แต่ควรอัปเดต actions ก่อนการเปลี่ยน runtime รอบหน้า
- `docs/servers.md` เป็นไฟล์ untracked เดิมและไม่ได้แก้หรือรวมใน commit

# Handoff — 2026-10-30 (Codex: ตรวจ matrix สิทธิ์ทุก role และ route)

## Commit
- `dd8fce3` — `Audit role permissions and branch scopes`

## ทำอะไรและผลตรวจ
- เพิ่มชุดทดสอบเทียบ permission grants ของทั้ง 13 role กับสิทธิ์ทั้ง 35 รายการ รวมสิทธิ์ system.admin และตรวจ route เว็บที่ตั้งชื่อ 431 เส้นว่า map permission หรือเป็น public exception ที่ระบุชัด
- ตรวจ middleware allow/deny สำหรับ permission ที่ map อยู่, route อนุมัติสำคัญ และ API POS 24 เส้น, member 6 เส้น, OCR 9 เส้น; OCR API บังคับ `purchasing.manage` ที่ controller อยู่แล้วและมี regression test ครบทุก endpoint
- ปิดช่องอ่านยอดสต็อก/lot ข้ามสาขาจาก search endpoint, ไม่ส่ง `average_cost` ผ่าน product picker และแก้กรณี assignment สาขาที่ inactive/future/expired แล้วสิทธิ์ global เปิดทางกลับมาทุกสาขา
- `PermissionMatrixTest`: 9 tests / 1,091 assertions ผ่าน
- PHP suite ทั้งชุด: 665 tests, 664 ผ่าน, 1 skipped, 6 incomplete, 5,680 assertions
- Pint และ `git diff --check` ผ่าน

## Deploy และงานถัดไป
- `docs/servers.md` เป็นไฟล์ untracked เดิมและไม่ได้รวมใน commit; production check ใช้ฐาน restore drill แยกและลบทิ้งหลังตรวจเสร็จ
- PostgreSQL UAT [run 41076076617](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41076076617) ผ่านครบ: PHP suite, ยิงพร้อมกัน 30 process สร้างเลขเอกสาร, ขายพร้อมกัน 30 process และ reconcile stock/COGS/GL/sales_postings
- ยังไม่ได้ทดสอบอุปกรณ์หน้าร้านจริง

## Deploy production — 2026-10-30
- Production check [run 41078569501](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41078569501): backup `erp-db-20261030-221252.sql.gz` ขนาด 800 KB, restore drill ผ่านและจำนวนแถว 8 ตารางตรงกัน, ฐาน drill ถูกลบ, health ผ่าน, migrations pending 0, failed queue 0
- Deploy ERP [run 41078964196](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41078964196) บน release commit `72dc05f52cd79a60d29f26ed8f23a590b726fdbf`: test และ frontend build ผ่าน, deploy สำเร็จ, `Nothing to migrate`, `erp:health` ผ่าน และแอปกลับมา live
- ยังไม่มี `rclone` และไฟล์ offsite backup config บน production; backup ปัจจุบันเป็น local-only และควรตั้งค่า/ทดสอบ DR แยกต่างหาก

# Handoff — 2026-10-30 (Codex: regression audit ERP และ POS ทั้งระบบ)

## Commit
- `8971126` — `Use valid branch codes in PostgreSQL tests` (push แล้ว)

## ทำอะไรและผลตรวจ
- รัน ERP suite บน SQLite: 656 tests, 655 ผ่าน, 1 skipped, incomplete 6, 4,589 assertions
- `RouteIntegrityTest`: 3 tests / 928 assertions ผ่าน; ตรวจ 476 routes, GET pages, route references และ method ของฟอร์มโดยไม่ยิง mutation ไป production
- PostgreSQL UAT [run 41071605247](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41071605247): full suite ผ่าน 656 tests / 4,590 assertions (incomplete 6); migration และ workflow concurrency ผ่าน
- UAT concurrency: 30 process สร้างเลขเอกสารและ 30 process ขายจริง (รวม 150 sales documents) พบ error/deadlock/เลขซ้ำ 0; reconcile ผ่านทุกเกณฑ์ — GL ดุล, GL ต้นทุน 7,125.00 ตรงกับบรรทัดขาย, ยอดขาย 15,000.00 ตรงกับรายได้ 14,509.50 + VAT 490.50 และสต๊อกตัด 150 ตรงรายการขาย 150
- POS Python รุ่นใช้งาน [Windows UAT run 41069707946](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41069707946): 244 tests ผ่าน, Windows build, packaged smoke test และ installer verification ผ่าน; upload เป็น UAT artifact และ publish ถูกข้ามตาม `publish=false`
- POS Central candidate [Windows UAT run 41066981240](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41066981240): 52 tests, Windows build และ ZIP artifact ผ่าน
- Legacy POS desktop CI [run 41070454333](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41070454333): Vue typecheck, unit tests, web build และ Rust build ผ่าน

## สิ่งที่พบและแก้
- PostgreSQL ครั้งแรกจับ fixture ใน `BookingSalesAreaTest` และ `SalesDocumentEndToEndTest` ใช้รหัสสาขายาวเกิน schema `branches.code` ที่กำหนด 10 ตัว (SQLite ไม่บังคับความยาว); ย่อเฉพาะรหัสทดสอบแล้วรัน SQLite และ PostgreSQL suite ผ่าน

## ขอบเขตที่ยังต้องทดสอบหน้างาน
- ไม่ได้คลิกทุกปุ่มที่สร้าง/อนุมัติ/ลบข้อมูลบน production และไม่มี production data ถูกสร้างหรือแก้ไขในรอบนี้; route/form contract และ end-to-end ใช้ test DB แทน
- ยังไม่ได้ต่อเครื่องจริงเพื่อทดสอบ scanner, เครื่องชั่ง, ลิ้นชักเงิน และเครื่องพิมพ์ใบเสร็จ; ควรทำ UAT ด้วยอุปกรณ์และสินค้าเดโมก่อนเปิดขาย
- ไม่มีการ deploy ในงานนี้; production deploy workflow เป็น manual-only

# Handoff — 2026-10-30 (คำนวณยอดขาย POS Central ให้ตรง ERP)

## Commits
- `aa4686a` — `Fix POS Central transaction calculations`
- `9a1873b` — `Align POS Central regression tests with precise values`
- `ef082eb` — `Correct POS receipt test totals`

## ทำอะไรไป
- ใช้ Decimal และกติกาปัดครึ่งขึ้นแบบ ERP: จำนวน/ราคาหน่วยเก็บ 8 ตำแหน่ง, รวมบรรทัดก่อนปัดยอดบิล, ส่วนลด/เงินทอน/VAT ปัดเป็นสตางค์; กระจายเศษส่วนลดและยอดแสดงรายบรรทัดให้รวมตรงกับยอดบิล
- คำนวณโปรซื้อครบ/ชุดราคา/แถมจากแคช ERP ระหว่าง offline และส่งจำนวน/ราคาความละเอียดเต็มกลับ API; ราคาลดต้องจัดสรรได้ตรงยอดก่อนอนุญาตให้รับเงิน
- เก็บข้อมูลหน่วยบาร์โค้ด น้ำหนัก และราคาให้ครบตอนพัก/เรียกบิล; ใบเสร็จแสดงน้ำหนักที่ขายจริง; บิลยกเลิกเก็บยอดก่อนลด ส่วนลดโปร และยอดที่ต้องชำระแยกกัน
- รองรับการตรวจยอดเงินสด, QR, เงินสด+โอน, บัตรเครดิต และเช็ค รวมถึงยอดแยกแต่ละช่องทางในรายงานกะ

## ทดสอบ
- Windows UAT run [41066981240](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41066981240) ผ่านครบ: 52 pytest, PyInstaller build, ZIP package และ upload artifact
- Artifact `PopCentral-POS-Central-UAT-0.1.0-dev`, ID `12984470046`, ขนาด 285,957,118 bytes; ดาวน์โหลดจากหน้า [GitHub Actions run](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41066981240)
- AST parse ทุกไฟล์ Python ใน `apps/pos-central` ผ่าน; สุ่มตรวจสูตรส่วนลด/ปัดยอดรายบรรทัด 10,000 กรณีผ่าน; ทดสอบ VAT และตัวอย่างโปรซื้อครบผ่าน
- `php -d memory_limit=512M artisan test --filter='PosWebCheckoutRealTest|PosPricingGuardTest'` ผ่าน 16 tests / 41 assertions; `git diff --check` ผ่าน
- รัน pytest/PySide UI tests บน Mac นี้ไม่ได้ เพราะไม่มี `pytest`, PySide6 และ SQLAlchemy; ใช้ Windows UAT runner ยืนยันชุด UI tests แทน

## Deploy production
- Deploy ERP workflow [41068609157](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41068609157) สำเร็จจาก commit `40175f6a41852701813bd1ff0613f3c80d57140f` หลัง full PHP tests และ frontend build ผ่าน
- Production deploy อัปโหลด release, รัน deployment script, migration (คง current), clear/cache routes/views และ `erp:health`; database, migrations, backup freshness, sales-to-GL, pending stock count, storage และ queue ผ่าน
- ก่อน deploy รัน Production check [41068504714](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41068504714): backup `erp-db-20261030-210355.sql.gz` ขนาด 800 KB; restore drill ผ่านและจำนวนแถว 8 ตารางตรงกัน; health ผ่าน, migrations pending 0
- Production check พบ `pos_receipts_today=22`, `offline_needs_review=0`, `desktop_rejects_logged_today=0`; deployment ไม่ได้สร้างบิลขายใหม่

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้ตรวจเครื่องชั่ง/เครื่องสแกน/เครื่องพิมพ์จริง; ทดสอบอุปกรณ์จริงและเทียบยอดก่อนใช้ demo
- `apps/pos-central` ยังเป็น candidate; installer หลักยังชี้ `apps/pos-python`; deploy รอบนี้อัปเดต ERP/API ไม่ได้เปลี่ยนช่องทาง installer POS
- ส่วนลดที่ต้องลดเฉพาะรายการชั่ง/โปรที่ลงกับฉลากชั่งยังไม่รองรับ; ระบบบล็อกกรณีที่กระจายส่วนลดให้ ERP ตรวจราคาได้ไม่ตรง ต้องทดสอบป้ายชั่งจริงร่วมกับโปรก่อนเปิดใช้กรณีนั้น
- Production inspect พบไม่มี `rclone` และ `scripts/backup/production.env`; local backup กับ restore drill ผ่าน แต่การตั้งค่า offsite backup ยังเป็นงานค้าง

# Handoff — 2026-10-30 (ปรับ UI ทุก flow ของ POS Central)

## Commit
`cb4f0a8` — `Polish POS Central screens with shared theme`

## ทำอะไรไป
- เพิ่มธีมร่วมให้ทุกหน้าต่างหลักและ dialog ของ POS Central: หน้าขาย, เข้าระบบ/ผูกเครื่อง, เปิด-ปิดกะ, สแกน/ชั่งน้ำหนัก, ส่วนลด, พักบิล, ชำระเงิน, ใบเสร็จ, ซิงก์, คู่มือ, จอแสดงลูกค้า และรายงานกะ
- ปรับโทนสีหลักให้สอดคล้องกัน เพิ่มรูปแบบช่องกรอก ตาราง ปุ่ม โฟกัส และแถบเลื่อน พร้อมคงสีเขียว/แดงสำหรับสถานะสำเร็จและข้อผิดพลาดตามความหมาย
- ไม่เปลี่ยนกติกาขาย การคำนวณ หน่วยสินค้า การตัดสต็อก การชำระ หรือการส่ง API; เพิ่มการทดสอบสัญญาธีมส่วนกลาง

## ทดสอบ
- `git diff --check` ผ่าน
- `PYTHONPYCACHEPREFIX=/private/tmp/poscentral-theme-pycache python3 -m compileall -q apps/pos-central/ui apps/pos-central/tests` ผ่าน
- ตรวจ AST ครบ 17 window/dialog constructors และยืนยันว่าเรียกธีมส่วนกลางครบ
- รัน `python3 -m pytest -q apps/pos-central/tests` ในเครื่อง dev ไม่ได้ เพราะไม่มี `pytest`/PySide6/SQLAlchemy ติดตั้ง; หลัง push, workflow `POS Central Desktop UAT for Windows` run `41058958611` ผ่านครบทั้ง tests, Windows build, ZIP และ upload artifact
- Artifact `PopCentral-POS-Central-UAT-0.1.0-dev` (SHA-256 `b79e8e17afa816176cd22b1be68201a30deb37b63569ef005667a9f18ffce1f0`), ใช้ดาวน์โหลดจาก [GitHub Actions run](https://github.com/jetsada-polsan/ERPPOP/actions/runs/41058958611)

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้ตรวจภาพจริงบนเครื่อง Windows POS; ให้ติดตั้ง artifact UAT แล้วลองขนาดตัวอักษร/หน้าจอและอุปกรณ์สัมผัสก่อน demo
- เป็น UI ของ candidate `apps/pos-central`; POS หลัก `apps/pos-python` และ ERP Web ไม่ได้เปลี่ยน
- ไม่ deploy production และไม่สร้าง/แก้บิล production จากงาน UI รอบนี้

# Handoff — 2026-10-30 (ผ่อนเงื่อนไขตั้งรหัสผ่าน ERP)

## Commit
91f92e6 — Simplify ERP password requirements

## ทำอะไรไป
- เปลี่ยนการสร้าง/แก้ผู้ใช้และหน้าเปลี่ยนรหัสให้ใช้รหัสอย่างน้อย 8 ตัว มีตัวอักษรและตัวเลข
- เอาข้อบังคับตัวพิมพ์ใหญ่และเล็กออก; ไม่ได้บังคับอักขระพิเศษอยู่แล้ว และปรับข้อความช่วยให้ระบุชัด
- ไม่ตั้งหรือส่งรหัสผ่านให้ผู้ใช้; ไม่ deploy

## ทดสอบ
- php -d memory_limit=1G vendor/bin/phpunit ผ่าน: 655 passed, 1 skipped, 6 incomplete (656 tests)
- vendor/bin/pint --test สำหรับไฟล์ PHP ที่แก้ผ่าน
- git diff --check ผ่าน

## งานถัดไป
- deploy เมื่อเจ้าของสั่ง และแจ้งผู้ใช้ให้ตั้งรหัสใหม่ที่มีตัวอักษรกับตัวเลขอย่างน้อย 8 ตัว

# Handoff — 2026-10-30 (Codex: แก้สแกนฉลากชั่งใน POS Central)

## Commit
`9b8361cbcf5c45e0dbdefe288fbcfe817c7eb490` — `Fix scale-label scanning in POS weight dialog`

## ทำอะไรไป
- หน้าต่าง “ใส่ กก.” ใช้ `/api/pos/scan` เหมือนช่องสแกนหลัก; ฉลากเครื่องชั่งใส่น้ำหนักจาก ERP ให้อัตโนมัติและล็อกค่าตามฉลาก ส่วนบาร์โค้ด/SKU สินค้าปกติเลือกสินค้าแล้วให้กรอกน้ำหนักเอง
- เมื่อ ERP ใช้งานไม่ได้ ใช้ parser และ ScaleProfile ที่ซิงก์ไว้ในเครื่อง; เปิดหน้าต่างมาไม่เลือกสินค้าตัวแรกเองแล้ว
- เพิ่ม UI regression tests สำหรับฉลากชั่งและบาร์โค้ดสินค้าปกติ

## ทดสอบไปแล้วแค่ไหน
- `git diff --check` ผ่าน
- `ast.parse` ผ่านสำหรับ dialog, main window และ regression tests; `compileall` ผ่านเมื่อกำหนด `PYTHONPYCACHEPREFIX=/private/tmp/poscentral-pycache`
- ยังรัน pytest/PySide UI tests ในเครื่องนี้ไม่ได้ เพราะไม่มี `pytest`, `PySide6` และ SQLAlchemy ติดตั้งไว้; push แล้วให้ `POS Central Windows UAT` workflow รัน tests และ build

## ความเสี่ยง/งานถัดไป
- ต้องทดสอบฉลากจริงจากเครื่องชั่งและทดสอบสแกนผ่านอุปกรณ์ POS; ยังไม่ได้สแกน/ขายเข้าฐาน Production จากรอบนี้
- `apps/pos-python` ยังเป็นแอปหลัก; การเปลี่ยนนี้ใช้กับ candidate `apps/pos-central` เท่านั้น

## Handoff - 2026-10-30 (Codex: รีเซ็ตล็อกอิน ERP+POS และ UAT ผ่าน API)
- Commit implementation: `991a497`
- ทำอะไร: รวมปุ่มผู้ดูแลให้รีเซ็ตรหัส ERP และ PIN POS ในครั้งเดียวสำหรับผู้ขาย; รหัสใหม่ใช้ได้ทันที ไม่บังคับเปลี่ยนซ้ำ, ถอนการยืนยันคนขายเดิมจากอุปกรณ์ทุกเครื่อง, แสดงข้อมูลให้คัดลอกครั้งเดียว; ผู้ใช้ที่ไม่ขาย POS รีเซ็ตเฉพาะ ERP. การเพิ่ม/แก้รหัสผ่านโดยแอดมินก็เข้าใช้ได้ทันที. อัปเดต POS Central README ตามคำสั่งเจ้าของให้ใช้ Production ERP API ในช่วง UAT และจดเลขเอกสารเพื่อเคลียร์ผ่าน ERP ก่อนวันขาย.
- ทดสอบ: `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 652 tests (651 passed, 1 skipped, 6 incomplete; 4,567 assertions); Pint, PHP lint และ `git diff --check` ผ่าน. ทดสอบ reset ครอบคลุม ERP login, PIN POS login, ถอน verified cashier และ audit. Windows workflow run `41026951380` ผ่าน POS Central tests, PyInstaller build, ZIP packaging และ upload artifact `PopCentral-POS-Central-UAT-0.1.0-dev` (`sha256:a6e123dcee3607fa4310af36e2678a66d8ed1e89d3c07a251632fc4568bb5b83`).
- ยังไม่ทดสอบ/ความเสี่ยง: `php artisan test` ติดข้อจำกัด child process 128 MB ใน `ReportExportTest` (full PHPUnit ตรงผ่าน); ยังไม่ได้ทดลองแพ็กเกจกับเครื่อง POS/เครื่องพิมพ์/เครื่องชั่งจริง และยังไม่มีรายการทดสอบส่งเข้า API production. ไม่มี migration และไม่ได้สร้าง/รีเซ็ตรหัสหรือบิล production.
- Deploy: Production preflight ผ่านแบบ read-only — health ทุกหัวข้อผ่าน, backup อายุ 4.3 ชั่วโมง, migrations current, `migrate --pretend` ไม่มีงานค้าง. ยังไม่ได้เรียก Deploy ERP production เพราะ GitHub Actions ใน Chrome ออกจากระบบและ GitHub CLI token ใช้ไม่ได้; รอให้เจ้าของลงชื่อเข้าใช้เพื่อ dispatch workflow ตาม `docs/OPERATIONS.md`.

## Handoff - 2026-10-30 (Codex: นำ POS Central มาเตรียมเป็น candidate)
- Commit: `12750a085f1ae223cf62f33fc2c66fa7e2024176`
- ทำอะไร: นำ upstream `nongpee321/posCentral` commit `000a924b` มาไว้ที่ `apps/pos-central` โดยคง `apps/pos-python` เป็นตัวหลัก; ปรับเชื่อม Laravel API ให้ไม่สร้างสินค้า/ไม่เดาสาขา แก้การยืนยัน QR/โอน การสแกนหน่วยบรรจุ และ worker ปิดสะอาด; แก้ฝั่ง ERP ให้ป้ายชั่งแบบกรัมแปลงเป็นกิโลกรัมก่อนคำนวณราคาและตรวจซ้ำก่อน checkout.
- ทดสอบ: candidate `pytest -q` ผ่าน 27 tests; `compileall` ผ่าน; POS หลักผ่าน 244 tests; `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 651 tests (650 passed, 1 skipped, 6 incomplete; 4,543 assertions); Pint และ `git diff --check` ผ่าน.
- ข้อจำกัดการตรวจ: `php -d memory_limit=1G artisan test` ยังล้มใน child process ที่จำกัด memory 128 MB ระหว่าง `ReportExportTest`; รัน PHPUnit ตรงด้วย memory 1 GB ผ่าน. `php artisan erp:health` รายงานฐานข้อมูล local มี migration ค้าง 25 รายการและยังไม่พบ backup; ไม่ได้รัน migration หรือเปลี่ยนข้อมูล.
- ความเสี่ยง/งานถัดไป: ยังไม่ใช่ตัวแทนพร้อมตัดสลับ — POS หลักมีคิว shift open, sale void, cash movement, shift close และ auth events ซึ่ง candidate ยังไม่ซิงก์ครบ; SQLite path/schema ต่างกันและยังไม่มี migration ของคิว/ตัวตนออฟไลน์; candidate ยังใช้ Float. ต้องทำ parity + migration และทดสอบ installer/เครื่อง Windows/เครื่องชั่งจริงก่อนเปลี่ยน release path.
- Deploy: ยังไม่ deploy.

# Handoff - 2026-10-28 (Codex: เจ้าของให้สคริปต์อ่าน Token เดิมเอง)
- Commit implementation: `ccb9873`; ต่อจาก smoke guards `0fff401`
- คำสั่งล่าสุดของเจ้าของเปลี่ยนเฉพาะขั้น Token: อนุญาตให้อ่าน Token ที่มีอยู่แล้วมาใช้แทนการให้เจ้าของกรอก; PIN ยังให้เจ้าของกรอกเองแบบซ่อนตัวอักษร ห้ามตั้ง/เดา PIN หรือออก/หมุน Token ใหม่
- เพิ่ม `--token-from-ssh` ใน `apps/pos-python/e2e/pos_smoke_production.py`: อ่าน Token เดิมที่เข้ารหัสผ่าน SSH alias `jeterp` จากเครื่อง `POS-B001-01` ที่ยังไม่ revoked เพียงเครื่องเดียว ตรวจ hash ตรงก่อนใช้; เก็บผล subprocess เฉพาะในหน่วยความจำ ไม่พิมพ์/ใส่ command arguments/env/file/log และไม่ส่ง stdout/stderr ของ SSH ออกเมื่อ error
- Token ที่อ่านอัตโนมัติส่งได้เฉพาะ `https://erp.popstarcenter.com`; หาก POS_SMOKE_URL ชี้ที่อื่นให้หยุดก่อนอ่าน credentials; SSH ใช้ BatchMode และการตรวจ host key ตาม config เดิม ไม่เปลี่ยนสิทธิ์หรือการเชื่อมต่อ
- ทดสอบ: Python unit tests ผ่าน **230 tests**, `--help` และ `git diff --check` ผ่าน; ตรวจ production แบบอ่านอย่างเดียวพบ device ตรง 1 เครื่องและมี Token เดิมอ่านคืนได้ จากนั้นลอง helper จริงสำเร็จ พิมพ์เฉพาะผล boolean ไม่แสดง Token; ไม่ได้แก้ backend จึงใช้ผล ERP suite ที่บันทึกใน handoff ก่อนหน้า
- Production smoke: **ยังไม่รันการขาย**, เลขบิล ERP และ server shift id **ยังไม่มีจากรอบนี้**; ทุกขั้น ping/catalog/login/open/sell/sync/payout/close ยังรอการรันเต็มจาก Terminal ของเจ้าของ
- คำสั่งใหม่สำหรับเจ้าของบน Mac เครื่องนี้ (แทนคำสั่งที่ต้องกรอก Token ด้วยมือด้านล่าง):
  ```bash
  cd '/Users/jetsadapolsan/Documents/ChatGPT/ERP POPCenter/apps/pos-python'
  set -o pipefail
  python3 -u e2e/pos_smoke_production.py --token-from-ssh | tee /private/tmp/popstar-pos-smoke-20261028.log
  ```
  จะถามเฉพาะ PIN ของ B001 (เปลี่ยนคนขายด้วย POS_SMOKE_CASHIER ได้) เครื่องมือควบคุมหน้าจอยังปฏิเสธ Terminal จึงต้องให้เจ้าของรันเองและกรอก PIN; ห้ามส่ง PIN กลับแชต
- งานถัดไป: เจ้าของรันแล้วแจ้ง จากนั้นอ่านผล log เฉพาะผลขั้น/เลขบิล/เลขกะและเติมผลจริง; ไม่ deploy หรือแก้ข้อมูล production ด้วยมือ และยังไม่ล้างบิลเอง ต้องแจ้งเจ้าของจัดการก่อน 5 พ.ย. 2569

# Handoff - 2026-10-28 (Codex: เตรียม POS production smoke — รอเจ้าของกรอก credentials)
- Commit implementation: `0fff401` (ต่อจาก `acdcd93`; สคริปต์ต้นฉบับ `1d09b21`)
- ทำอะไร: อ่านสคริปต์ `apps/pos-python/e2e/pos_smoke_production.py` และ flow API; แก้ให้ยืนยันเครื่อง `POS-B001-01`, ไม่เลือกคนขายคนแรกแทนรหัสที่ระบุ, หยุดหากต้องเปลี่ยน PIN หรือมีกะเดิมเปิดอยู่ และพิมพ์ server id ทันทีที่เปิดกะสำเร็จ เพื่อไม่ให้รอบทดสอบไปขาย/ปิดกะเดิมโดยไม่ตั้งใจ
- ทดสอบ: ก่อนแก้ Python `python3 -m unittest discover -s tests` ผ่าน 215 tests; หลังเพิ่ม regression tests ผ่าน 224 tests; `git diff --check` ผ่าน
- ERP tests: `php artisan test` หยุดที่ memory_limit 128 MB ใน ReportExportTest; รัน suite เดิมด้วย `php -d memory_limit=512M vendor/bin/phpunit` สำเร็จ (runner: tests 630, passed 629, skipped 1, incomplete 6, assertions 4,371)
- สถานะ production: **ยังไม่ได้รัน** เพราะเจ้าของต้องกรอก Device Token/PIN เอง และเครื่องมือควบคุมหน้าจอปฏิเสธการเปิดแอป Terminal จึงไม่ได้พยายามเปิด Terminal ด้วยช่องทางอื่น ไม่ได้ขอหรือรับ credentials ผ่านแชต/ไฟล์/log
- เลขบิล ERP: **ยังไม่มีจากรอบนี้**
- เลขกะ server id: **ยังไม่มีจากรอบนี้**
- ขั้น production ที่ยังรอ: ping/catalog, login PIN, เปิดกะ 1,000, ขายเงินสดหลายรายการ, ขายเงินสดรายการเดียว, ขายโอน, sync 3 บิล, นำเงินออก 20, ปิดกะ, sync เงินออก/ปิดกะ — ทุกขั้นยังไม่เริ่ม ไม่ใช่ผลทดสอบผ่าน
- ให้เจ้าของรันใน Terminal บน Mac จาก checkout นี้ (กรอก Token และ PIN เฉพาะ prompt ซ่อนตัวอักษร):
  ```bash
  cd '/Users/jetsadapolsan/Documents/ChatGPT/ERP POPCenter/apps/pos-python'
  set -o pipefail
  python3 -u e2e/pos_smoke_production.py | tee /private/tmp/popstar-pos-smoke-20261028.log
  ```
  `tee` เก็บเฉพาะ stdout ผลขั้นทดสอบ; getpass อ่านจาก terminal แบบไม่ echo และไม่พิมพ์ค่าลง stdout ห้ามใส่ Token/PIN ใน command/env หรือส่งกลับแชต หากเปลี่ยนคนขายใช้ `POS_SMOKE_CASHIER` ตามคำสั่งเจ้าของ
- งานถัดไป: เมื่อเจ้าของรันแล้ว อ่านเฉพาะผลขั้นทดสอบ/เลขบิล/เลขกะจาก log ด้านบน; หากมี ✘ ตรวจสาเหตุโดยไม่สร้างบิลซ้ำหรือแก้ production ด้วยมือ แล้วเติมผลจริงใน handoff นี้
- Deploy/ข้อมูลจริง: ไม่ deploy, ไม่แก้ฐาน production ด้วยมือ, ไม่ล้างบิลทดสอบ; หลังรันจริงต้องแจ้งเจ้าของให้จัดการชุดทดสอบก่อนเปิดขาย **5 พ.ย. 2569** ตามขอบเขตที่เจ้าของอนุมัติ
- ไม่แตะ `docs/servers.md` ซึ่งเป็นไฟล์ untracked เดิม

# Handoff - 2026-10-27 (นำประวัติและรายงาน BPlus ออกจาก ERP)
- Commit: `942befc` (implementation)
- ทำอะไร: เอาส่วนเอกสารเก่า BPlus ออกจากหน้าเอกสารย้อนหลัง ปิด URL รายละเอียดเก่า และถอดเมนู/หน้า/เส้นทางรายงาน BPlus เดิม
- ทดสอบ: `php artisan test` ผ่าน 569 tests, skipped 1, incomplete 6; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ไม่ได้ลบข้อมูลในฐาน/ไฟล์ต้นฉบับ BPlus ตามนโยบาย read-only; ไม่ deploy production
- Deploy: ยังไม่ deploy
- งานถัดไป: deploy ตามคำสั่งเจ้าของหากต้องการให้เมนูและหน้า production หายไป

# Handoff — 2026-08-23 รอบที่ 4 (Claude) — **Deploy แล้ว**

## Handoff - 2026-10-03 (QR/Barcode คู่มือและตรวจระบบ)

- ทำอะไร: เพิ่มคู่มือใช้งาน/ติดตั้ง/ความปลอดภัย/UAT/แก้ปัญหาสำหรับ QR และ Barcode ครบทั้งสินค้า,
  POS, รับเข้า/นับสต็อก, กล้องมือถือ, keyboard-wedge และการพิมพ์ฉลาก A4 ที่ `docs/QR-BARCODE-POS-GUIDE.md`
- ทดสอบ: `npm run build` ผ่าน, PHP syntax ของไฟล์ที่แก้ผ่าน, `git diff --check` ผ่าน
- ทดสอบที่ยังทำไม่ได้: `php artisan test` และ migration integration เพราะ Composer download จาก Packagist/GitHub
  ใช้งานไม่ได้ในสภาพแวดล้อมนี้; Android/iPhone/กล้อง/เครื่องสแกน/เครื่องพิมพ์ต้องทำ UAT จริง
- Deploy: ยังไม่ deploy
- งานถัดไป: ติดตั้ง `vendor` บนเครื่องที่มี network หรือ production staging แล้วรัน full test, migrate แบบ backup ก่อน,
  จากนั้นทำ UAT ตามตารางในคู่มือ

## Handoff - 2026-10-03 (Production Deploy QR/Barcode)

- Commit ที่ deploy: `e535a05` (รวม `600ca96`, `e2ad911` และ lockfile dependency)
- ทำอะไร: สำรองฐานข้อมูล production, อัปโหลดโค้ดและ compiled assets โดยไม่ลบไฟล์ปลายทาง,
  รัน Composer production install, migration, Laravel cache และเปิดระบบกลับ
- ผล production: migration `2026_10_02_000001_create_product_scan_logs_table` ผ่านเป็น batch `[125]`
- Health: ฐานข้อมูล, migration, backup, ขาย-GL, storage และ queue ผ่านทั้งหมด
- Smoke test: `https://erp.popstarcenter.com/` ตอบ HTTP 200 และ `build/manifest.json` ตอบ HTTP 200
- Deploy: deploy แล้ว; ยังเหลือ UAT กล้อง Android/iPhone, เครื่องสแกนจริง และเครื่องพิมพ์ A4

## Handoff - 2026-10-03 (Post-deploy smoke check)

- ตรวจ `https://erp.popstarcenter.com/login`, `/pos` และ `/wh`: ทุก URL ตอบ HTTP 200 และ flow ที่ยังไม่ login
  กลับไปหน้าเข้าสู่ระบบตามปกติ
- ตรวจ production migration status: `product_scan_logs` เป็น `[125] Ran`
- ตรวจ asset manifest: `/build/manifest.json` ตอบ HTTP 200
- หมายเหตุ: browser automation timeout ก่อนเข้าหน้า authenticated จึงยังไม่อ้างผลกล้อง/เครื่องสแกนจริงผ่าน browser

## Handoff - 2026-10-02 (QR/Barcode Web POS)

- ทำอะไร: เพิ่มเครื่องสแกน html5-qrcode ในหน้า POS รองรับกล้อง, เปลี่ยนกล้อง, หยุด/ปิด, สแกนจากรูป,
  manual input และ keyboard-wedge จาก USB/Bluetooth พร้อม debounce 1 วินาที, สั่น/เสียงเมื่อพบสินค้า
  และปิดกล้องเมื่อออกจากหน้า; เพิ่ม `ProductScanLog` และ migration สำหรับ audit ที่ไม่ขวางการขาย
- เพิ่ม BarcodePolicy สำหรับ Code128, Code39 และ QR Code โดยคงข้อมูล barcode เดิมและ SKU เป็น fallback
- ปรับฉลาก A4 ให้สร้าง Code128/Code39/EAN-13 และ QR จาก barcode หรือ SKU ด้วย bwip-js พร้อมชื่อสินค้า,
  SKU, ราคา และข้อมูลหน่วยเดิม
- ทดสอบ: `git diff --check` ผ่าน, `npm run build` ผ่าน, PHP syntax ผ่าน; `php artisan test` ยังรันไม่ได้
  เพราะ checkout นี้ยังไม่มี `vendor/autoload.php` (ยังไม่ได้ติดตั้ง Composer dependencies)
- Deploy: ยังไม่ deploy; ต้องติดตั้ง dependency ตาม `package.json`, รัน migration และทดสอบกล้องจริงบน Android/iPhone
- งานถัดไป: UAT กล้อง/เครื่องสแกนจริง, ตรวจฉลากกับเครื่องพิมพ์ A4, และ deploy หลังเจ้าของอนุมัติ

## Handoff - 2026-09-23 (CRM Phase 0)

- ทำอะไร: ตรวจสถาปัตยกรรม CRM, Customer, Member, Point, POS และ LINE integration บน `main` และจัดทำ
  `docs/crm/EXISTING_SYSTEM_ANALYSIS.md`
- ผลวิเคราะห์: ระบบมี `customers` สำหรับลูกค้าธุรกิจ, `members` สำหรับสมาชิก POS, แต้มมี ledger เดิมแต่ยัง
  พึ่ง `members.points` และขาด idempotency; LINE ที่มีอยู่เป็น notification integration ยังไม่ใช่ customer linking
- ความเสี่ยงที่บันทึก: migration/model ของ `line_integrations` ไม่ตรงกันเรื่อง `target_id`, token ถูกจัดการผ่าน
  fillable/controller, point settlement ยังกัน replay ซ้ำไม่ได้
- ทดสอบ: `git diff --check`; ยังไม่รัน test suite เพราะรอบนี้เพิ่มเฉพาะเอกสารวิเคราะห์
- Deploy: ยังไม่ deploy และไม่มีการแก้ production
- งานถัดไป: ขอใช้ผลวิเคราะห์เป็นฐานออกแบบ Phase 1 โดยเริ่มจาก point ledger/idempotency และ reconciliation

## Handoff - 2026-09-23 (CRM Phase 1 foundation)

- ทำอะไร: เพิ่ม migration `2026_09_23_000001_harden_member_point_ledger.php` ให้ ledger มี `source`,
  `source_id`, `reversal_of_id`, index และ unique idempotency key ต่อสมาชิก/เหตุการณ์/ทิศทาง
- ปรับ `MemberPointService::settle()` ให้ replay เอกสารเดิมไม่สร้างรายการ earn/redeem ซ้ำ โดยยังใช้ row lock
- ปรับ `MemberController` ไม่รับ `points` จากฟอร์มอีกต่อไป เพื่อไม่ให้แก้ยอดแต้มข้าม ledger
- ปรับ `MemberPointTransaction` ให้รองรับข้อมูล source และ reversal
- ทดสอบ: `git diff --check`; `php artisan test --filter='Pos|Sales|Crm'` ผ่าน 152 tests / 683 assertions / incomplete 2
- Deploy: ยังไม่ deploy; migration ต้องตรวจข้อมูลซ้ำและ reconciliation บน production ก่อนรัน
- งานถัดไป: เพิ่ม reconciliation command/report, reversal service สำหรับ void/return และทดสอบ migration บน PostgreSQL

## Handoff - 2026-09-23 (CRM Phase 1 reconciliation)

- เพิ่มคำสั่ง `loyalty:reconcile-points` ตรวจ `members.points` เทียบผลรวม ledger แบบ read-only
- รองรับตรวจทั้งระบบหรือเฉพาะ `--member=<id>` และคืน exit code 1 เมื่อพบส่วนต่าง
- เพิ่ม feature tests กรณียอดตรง/ไม่ตรง โดยยืนยันว่า command ไม่แก้ข้อมูลเอง
- ทดสอบ: `php artisan test --filter='ReconcileMemberPoints|Pos|Sales|Crm'`
- Deploy: ยังไม่ deploy; ใช้คำสั่งนี้ตรวจ production หลัง backup และก่อน migration
- งานถัดไป: เพิ่ม reversal service ให้ void/return สร้าง ledger กลับรายการอย่าง idempotent

## Handoff - 2026-09-23 (CRM Phase 1 void reversal)

- เพิ่ม `MemberPointService::reverseDocument()` สำหรับย้อน earn/redeem ของเอกสารโดยเขียน `adjust` ledger
  และอ้าง `reversal_of_id`; ไม่ลบรายการเดิม และ retry ซ้ำได้
- เชื่อม reversal เข้ากับ `PosController::voidReceipt()` หลังเอกสารถูกยกเลิกและ reverse GL สำเร็จ
- ทดสอบ: `php artisan test --filter='Pos|Sales|ReconcileMemberPoints|Crm'` ผ่าน 154 tests / 686 assertions / incomplete 2
- Deploy: พร้อมเรียก workflow `Deploy ERP` production หลัง commit; workflow จะรัน full test, build, backup/migrate/cache/health ผ่าน `scripts/deploy.sh`
- หมายเหตุ: ใบรับคืนสินค้าหลังปิดกะยังเป็นงานต่อเนื่อง ต้องเชื่อม reversal กับ return service แยกจาก void

## Handoff - 2026-09-23 (Member registration API)

- เพิ่ม `MemberRegistrationService` สำหรับ normalize เบอร์ไทยและป้องกันสมาชิก active ใช้เบอร์ซ้ำ
- เพิ่ม POS device API สำหรับค้นหา/สร้าง/ดูสมาชิกที่ `/api/pos/members*`
- เพิ่ม `phone_normalized` พร้อม index โดยไม่ทำลายข้อมูลเบอร์เดิม
- เพิ่ม tests สำหรับเบอร์รูปแบบ `+66`, duplicate และเบอร์ไม่ถูกต้อง
- ยังไม่ deploy รอบนี้จนกว่า full test และ review flow POS registration จะผ่าน

## Handoff - 2026-09-23 (LINE points webhook)

- เพิ่ม `member_line_accounts` สำหรับความสัมพันธ์ member ↔ LINE user แบบแยกตาราง
- เพิ่ม `/api/line/webhook` ตรวจ `x-line-signature` ด้วย HMAC-SHA256 จาก raw body ก่อน parse/process
- เมื่อบัญชีถูกผูกแล้วและสมาชิกส่งข้อความที่มีคำว่า `แต้ม` ระบบตอบยอดแต้มผ่าน LINE Reply API
- เพิ่ม config ผ่าน `LINE_CHANNEL_ID`, `LINE_CHANNEL_SECRET`, `LINE_CHANNEL_ACCESS_TOKEN` ใน environment เท่านั้น
- เพิ่ม tests signature invalid/valid; test suite ที่เกี่ยวข้องผ่าน 158 tests / 692 assertions / incomplete 2
- ข้อจำกัด: ยังไม่มี LINE Login/LIFF + OTP linking จริง จึงยังไม่ควรเปิด webhook กับผู้ใช้ทั่วไปจนกว่าจะทำ flow ผูกบัญชี

## Commit

```
bf0bec5 Keep imported POS receipts out of the new sales figures
af47dbe Post stock adjustments and write-offs to the ledger
92dfcd1 Make erp:health notice sales that never reached the ledger
```

## Deploy: ขึ้น production แล้ว 2 รอบ

| รอบ | migration | ผล |
|---|---|---|
| 1 | `143`-`147` (ทะเบียนรายงาน, ใบจอง, เจ้าหนี้, สมุดเงินสด, นโยบายสิทธิ์) | batch [89] ผ่าน |
| 2 | `148`-`149` (flag บิลนำเข้าเก่า, บัญชีผลต่างสต๊อก) | batch [90]-[91] ผ่าน |

ขั้นตอนที่ใช้ทุกรอบ: `erp:backup` + ตรวจ sha256 → `rsync --dry-run --itemize-changes` ตรวจรายการ →
rsync จริง (**ไม่ใช้ `--delete`** ตามกติกา) → `scripts/deploy.sh` → `erp:health`

backup ที่ถ่ายไว้: `erp-db-20260823-062945.sql.gz` (ก่อนรอบ 1) และ `erp-db-20260823-063836.sql.gz` (ก่อนรอบ 2)

**ตรวจก่อน deploy ตามแผน**: `cash_books` = 0 แถวจริง migration จึงสร้างตารางใหม่ได้ปลอดภัย

## ผลที่ได้

### ยอด sales_postings เทียบ GL: 4.58 ล้าน → 2,383 บาท

| ก่อน | หลัง |
|---|---|
| sales_postings 4,599,908.50 · GL 23,479.77 · **ต่าง ~4.58 ล้าน** | sales_postings 22,183.50 · GL รายได้ 18,505.15 + ภาษีขาย 1,295.35 · **ต่าง 2,383.00** |

บิลนำเข้าเก่า 16,537 ใบถูก flag และกันออกจากยอด — **ข้อมูลยังอยู่ครบ 16,557 แถว ไม่ได้ลบ**
rollback migration `148` แล้วยอดกลับมาเหมือนเดิมทันที

### ปรับสต๊อก/ตัดชำรุด ลง GL แล้ว

เพิ่มบัญชี `5030 ผลต่างจากการปรับปรุงสินค้าคงเหลือ` แล้วต่อเข้า
`StockAdjustmentService::approve` และ `StockIssueService::approveDamage`
ของเกิน Dr สินค้าคงเหลือ ของขาด Cr — **มูลค่าคิดจาก Lot ที่ FIFO ตัดจริง** ไม่ใช่ต้นทุนเฉลี่ยปัจจุบัน

ยังไม่ลง GL: แปรรูป, รับผลิต, ค่าเสื่อมราคา (ค่าเสื่อมต้องมีบัญชีค่าเสื่อมสะสมก่อน ผังบัญชียังไม่มี)

## ผลต่าง 2,383 บาทที่เหลือ — หา root cause เจอแล้ว ยังไม่แก้ข้อมูล

**สาเหตุ**: เอกสารขาย 5 ใบแรก (`CS000720260706001` ถึง `CS000720260712001`, 6-12 ก.ค. 2026)
**ไม่มีรายการ GL เลย** เพราะขายก่อนที่ระบบจะต่อ GL — `gl_journals` แถวแรกคือ document 6
สร้าง 12 ก.ค. 09:52 ส่วน 5 ใบนั้นสร้างก่อนหน้านั้นทั้งหมด

| doc | เลขที่ | วันที่ | ยอด | cost_amount |
|---|---|---|---|---|
| 1 | CS000720260706001 | 2026-07-06 | 102.00 | 0 |
| 2 | CS000720260706002 | 2026-07-06 | 464.00 | 0 |
| 3 | CS000720260707001 | 2026-07-07 | 1,038.00 | 0 |
| 4 | CS000720260709001 | 2026-07-09 | 20.00 | 0 |
| 5 | CS000720260712001 | 2026-07-12 | 759.00 | 0 |

**ทำไมผมไม่แก้ให้เอง**

`GlPostingService::postCashSale()` เรียกซ้ำได้ (ลบของเดิมก่อนลงใหม่) และงวด ก.ค. ยัง `open`
ทางเทคนิคจึงกด repost ได้ทันที **แต่ทั้ง 5 ใบมี `cost_amount = 0`**
แปลว่าต้นทุนขายของบิลชุดนั้นไม่เคยถูกบันทึก และสร้างย้อนหลังไม่ได้เพราะไม่รู้ว่าตัด Lot ไหนไป

ถ้า repost ตรง ๆ จะได้เฉพาะขา เงินสด/รายได้/ภาษีขาย ส่วนต้นทุนขายกับสินค้าคงเหลือจะยังขาด
= แก้ตัวเลขหนึ่งให้ตรงแล้วทำอีกตัวเพี้ยนแทน ถ้าจะเดาต้นทุนจากราคาเฉลี่ยปัจจุบันก็คือ
**เขียนตัวเลขที่เดาเอาลงสมุดบัญชีจริง** ซึ่งเป็นการตัดสินใจของนักบัญชี ไม่ใช่ของผม

คำสั่งที่พร้อมรันเมื่อได้ข้อสรุปแล้ว (ทำใน tinker บน production):

```php
foreach (App\Models\Document::whereIn('id', [1,2,3,4,5])->get() as $d) {
    app(App\Services\Accounting\GlPostingService::class)->postCashSale($d);
}
```

## กันไม่ให้เกิดซ้ำ

`erp:health` ตรวจเพิ่มแล้วว่า **เอกสารขายที่ยืนยันแล้วต้องมีรายการ GL เสมอ**
ตอนนี้บน production ขึ้น `ไม่ผ่าน — เอกสารขาย 5 ใบไม่มีรายการ GL รวม 2,383.00 บาท`
ซึ่งจะเขียวเองทันทีที่แก้ข้อมูลเสร็จ

เดือน ก.ค. ไม่มีอะไรจับเรื่องนี้ได้เลย กว่าจะรู้ก็ตอนกระทบยอดสองเดือนถัดมา

## ทดสอบไปแล้วแค่ไหน

`php artisan test` → **178 passed / 2,110 assertions / incomplete 6** (เดิม 171)

เพิ่ม: `InventoryLedgerPostingTest` 4 เคส (ของขาด/ของเกิน/ตัดชำรุด/นับตรงไม่สร้างเอกสาร),
`ErpHealthSalesLedgerTest` 2 เคส, และเคสบิลนำเข้าเก่าใน `SalesReportChannelOverlapTest`

ระหว่างทางเจอว่า `StockAdjustmentService` ปฏิเสธการสร้างเอกสารตั้งแต่ต้นถ้านับตรงกับระบบ
(ดีกว่าที่ผมเดาไว้ เลยเขียนเทสต์ยืนยันพฤติกรรมนั้นแทน)

## ยังไม่ทดสอบ / ความเสี่ยง

- **ยังไม่ได้ทดสอบ migration `148`-`149` บน PostgreSQL แยกก่อน deploy** — รอบนี้ deploy ตรง
  (รันผ่านจริงบน production แล้วและ verify ผลถูกต้อง แต่ไม่ได้ dry-run บนฐานทดสอบเหมือนรอบก่อน)
- ปรับสต๊อก/ตัดชำรุดที่ลง GL ใหม่ **ยังไม่มีใครใช้จริงบน production** (`documents` มีใบปรับสต๊อก 1 ใบ
  ที่สร้างก่อนหน้านี้ ไม่ได้ลง GL ย้อนหลังให้)
- ผู้ใช้ MARKETING ยังเห็นรายงานว่างเปล่าตามนโยบายที่ตกลง ยังไม่ได้กำหนดสาขาให้
- รายงาน P1/P2 29 ตัวยังปิดอยู่ รวม VAT ซื้อ/ขาย — ถ้าบัญชีต้องใช้ปิดเดือนต้องเปิดกลับ

## งานถัดไป

1. **นักบัญชีตัดสินเรื่องต้นทุนของ 5 ใบนั้น** แล้วผมรัน repost ให้ — `erp:health` จะเขียวเอง
2. กำหนดสาขาให้ MARKETING หรือให้สิทธิ์ `reports.all_branches`
3. เปิดรายงาน VAT กลับถ้าบัญชีต้องใช้ปิดเดือน
4. เตรียม parallel run: เปิดบัญชีธนาคาร + ยอดยกมาต้นงวด + เลือกสาขา
5. เครื่อง SQL Server สำหรับวิเคราะห์ BPlus (ยังติดอยู่)

## Handoff - 2026-08-26 (Codex)
- ทำอะไร: แก้ Odoo navigation ให้กดหมวดบนแถบบนแล้วเปิด sidebar กลุ่มตรงกัน และเชื่อมกับตัวกรองหมวด Vue บนหน้า App Launcher
- ทดสอบ: `npm run build`, `php artisan test` (380 tests, 379 passed, 1 skipped, 6 incomplete), `php artisan view:cache`, `git diff --check`
- Deploy: deploy ขึ้น production แล้วหลัง `erp:backup`; rsync แบบ dry-run และจริงโดยไม่ใช้ `--delete`; production `erp:health` ผ่านครบ; manifest และ Launcher JS ตอบ HTTP 200
- หมายเหตุ: deploy เฉพาะ `layout.blade.php`, `AppLauncher.vue`, `manifest.json` และ asset App Launcher ไม่รวมงาน POS/คลังมือถือที่ยังไม่ commit

## Handoff - 2026-08-26 (Codex runtime fix)
- เปลี่ยนจากการจำลอง `.click()` ของปุ่ม Vue เป็น custom event `erp:select-section` ให้ AppLauncher รับคำสั่งโดยตรง; รอบนั้นยังไม่ได้พิสูจน์ root cause ด้วย Browser จึงไม่ควรสรุปว่า `.click()` เป็นเหตุหน้าว่าง
- ทดสอบ: `npm run build`, `php artisan test` (380 tests, 379 passed, 1 skipped, 6 incomplete), `php artisan view:cache`, `git diff --check`
- Deploy: backup `erp-db-20260826-212725.sql.gz`, rsync แบบ dry-run/จริงโดยไม่ใช้ `--delete`, ล้าง cache และ `erp:health` production ผ่านครบ; ตรวจ asset/manifest HTTP 200 และตรวจ source/asset บน Host แล้ว

## Handoff - 2026-10-20 (Codex — Backup memory fix)
- Commit: `a35bd59`
- ทำอะไร: แก้ `erp:backup` จากการอ่าน dump ทั้งไฟล์ด้วย `File::get()` เป็นการบีบอัดแบบ streaming ทีละ 1 MB และส่งสำเนา offsite ผ่าน stream เพื่อลดการใช้ RAM; เพิ่ม `ErpBackupTest`
- ทดสอบ: `php artisan test` ผ่าน 480 tests / 3,615 assertions (ผ่าน 479, skipped 1, incomplete 6); `php -l` และ `git diff --check` ผ่าน
- Production ที่ตรวจ: migration ครบถึง `2026_10_16_000002`, ดิสก์เหลือประมาณ 9.2 GB; 500 เกิดจาก PHP memory limit 128 MB ระหว่าง `erp:backup` และมีไฟล์ `.sql` ดิบค้าง 3 ไฟล์
- Deploy: ยังไม่ deploy; push ขึ้น `origin/main` แล้ว รอเจ้าของสั่ง Deploy ผ่าน GitHub Actions
- ความเสี่ยง: Production มี local modifications/untracked files จำนวนมากและ branch ต่างจาก origin จึงห้าม `git pull`, `reset` หรือ cleanup ทับโดยไม่ได้ทบทวน
- งานถัดไป: รัน workflow `Deploy ERP` environment `production`, ตรวจ backup ใหม่, `php artisan erp:health`, และค่อยพิจารณาลบไฟล์ `.sql` ดิบค้างหลังยืนยันว่าไม่ต้องเก็บ

## Handoff - 2026-10-22 (Codex — System overview for developer)
- Commit: `2c9399a`
- ทำอะไร: เพิ่ม `docs/POPSTAR_SYSTEM_HANDOFF.md` สรุป architecture, technology stack, ERP/POS/warehouse modules, API contract, normal/scale product flow, offline sync, database ownership, security rules และ developer checklist สำหรับส่งต่อให้นักพัฒนา
- ทดสอบ: `git diff --check` ผ่าน และตรวจเอกสารไม่พบ credential หรือ token จริง
- Deploy: ไม่เกี่ยวกับ runtime และยังไม่ deploy
- งานถัดไป: ให้นักพัฒนาอ่านเอกสารนี้ร่วมกับ `docs/POS_DEVELOPER_HANDOFF.md` ก่อนแก้ POS/API

## Handoff - 2026-08-26 (Codex verified navigation and warehouse)
- Commit โค้ด: `7db1cbf` บนฐาน `7b143e9` ของ Claude
- Launcher: เมนูบนส่งหมวดให้ Vue โดยตรง, การเลือกหมวดด้านในส่งสถานะกลับเมนูบน, "ทั้งหมด" ล้างสถานะหมวดบน, ตัวเลขนับเฉพาะการ์ดที่แสดง และเก็บการเลือกหมวดระหว่างรอโหลด module
- คลังมือถือ: ยืนยันว่า Blade render `tab: &#039;receive&#039;` ทำให้ JavaScript parse ไม่ผ่านและทุก panel ถูก x-cloak ซ่อน; เปลี่ยนเป็น `@js`, เพิ่ม regression tests ทั้งผู้รับสินค้าและผู้เช็คสต๊อกอย่างเดียว
- Stock endpoint: กรองตามสาขาที่เลือก และบังคับสาขาของผู้ใช้ที่ถูกผูกสาขาเสมอ; เพิ่ม tests ป้องกันขอดูข้ามสาขา
- ทดสอบ: `php artisan test --compact` ไม่มี failure (runner รายงาน 384 tests / 383 passed / 1 skipped / 6 incomplete / 2914 assertions); `npm run build`, `php artisan view:cache`, `git diff --check` ผ่าน
- Browser: ใช้ HTML ที่ Laravel render ด้วยบัญชี fixture ใน SQLite in-memory พร้อม asset build จริง บน local server; ทดสอบ Launcher เลือกหมวดทั้งสองทาง/ทั้งหมด/ค้นหาข้ามหมวด, sidebar ปกติและ Escape ล้างคำค้น, คลังมือถือสลับรับเข้า/รับตาม PO/เช็คสต๊อก; ตรวจ screenshot ที่ 1366x900 และ 390x844 ไม่พบหน้าว่างหรือ overflow แนวนอน; ไม่พบ JS error ใน flow เหล่านี้
- ขอบเขต Browser: PO endpoint เป็น fixture คืนรายการว่าง ไม่ใช่การรับสินค้าจริง; ยังไม่ทดสอบเขียนเอกสาร, กล้องมือถือจริง หรือ Windows POS จริง; production Browser ยังติดหน้า login จึงไม่ได้ยืนยันการคลิกบน production
- Assets: ตรวจ manifest 13 entries / 15 files รวม shared chunks ครบใน local build; รอบ deploy ต้องส่ง asset ทั้งชุดก่อนเปลี่ยน manifest ไม่ใช่เฉพาะ launcher JS/CSS; HTTP 200 ของ manifest อย่างเดียวไม่พอ
- Deploy: **รอบแก้ล่าสุดนี้ยังไม่ deploy**; production มีเพียง hotfix รอบก่อนข้างบน ห้ามถือว่า source บน main กับ host ตรงกันแล้ว
- POS: ไม่ได้เรียก `pos:web-mode` หรือเปลี่ยนค่า production; โค้ดปัจจุบันเป็น **global AppSetting** ไม่มี `--branch` จึงยัง cutover รายสาขาไม่ได้ ต้องเพิ่ม branch-scoped flag ก่อนหากต้องการ rollout ทีละสาขา; รอทดสอบ 0.4.0 บน Windows จริงก่อนตัด Web POS
- Deployment warning: `scripts/deploy-ssh.sh` ปัจจุบันยังมี `--delete` ซึ่งขัดกติกา WORKFLOW/PROJECT_MEMORY; ห้ามรันตามเดิม ให้ทำ backup + explicit dry-run/rsync ที่ไม่มี `--delete` ตาม OPERATIONS
- ไฟล์ `package-lock.json` ที่ไม่ tracked ไม่รวมใน commit; ไม่แตะงาน Python POS, DB migration, tokens หรือ PIN

## Handoff - 2026-08-26 (Codex production deploy)
- Commit deployed: `f4ca475`
- Deploy: ขึ้น production `/var/www/jeterp` แล้วด้วย rsync แบบ explicit และ **ไม่ใช้ `--delete`**; exclude `.env`, `storage`, `vendor`, `node_modules`, `.claude`, `.codex`, `package-lock.json` และไฟล์ runtime
- Backup: รันบน host ก่อน deploy สำเร็จที่ `storage/app/backups/erp-db-20260826-223203.sql.gz` พร้อม checksum ตาม `erp:backup`
- Build/assets: รัน `npm run build` ในเครื่อง dev ก่อน deploy; ส่ง `public/build` ทั้งชุดขึ้น host; ตรวจ production manifest ผ่าน `manifest ok 13` และ `/build/manifest.json` ตอบ HTTP 200
- Production commands: `php artisan optimize:clear`, `config:clear`, `route:clear`, `view:clear`, `chown -R www-data:www-data storage bootstrap/cache`, `php artisan migrate --force`
- Health: production `php artisan erp:health` ผ่านครบหลัง deploy: database, migrations, backup, sales-GL, storage, queue
- Routes checked: `/apps`, `/wh/*`, `/pos` และ POS API routes อยู่ครบบน production; `pos_web_mode` ยังเป็น `sell` จึงยังไม่ได้ตัด Web POS ไป redirect
- Browser: In-app Browser production redirect ไปหน้า login และ Chrome connector unavailable จึงยังไม่ได้คลิกยืนยัน `/apps` และ `/wh` ด้วย session จริงบน production; ตรวจได้เฉพาะ HTTP/route/asset/server health
- Local verification before deploy: `php artisan test --compact` ไม่มี failure (384 tests / 383 passed / 1 skipped / 6 incomplete / 2914 assertions), `npm run build` ผ่าน, manifest local ครบ 13 entries

## Handoff - 2026-08-26 (Codex POS menu split)
- Commit: `3ad2144`
- ทำอะไร: แยกหมวดเมนูใหม่ `POS / หน้าร้าน` ออกจาก `ขาย / เอกสาร`; ย้าย `เปิด POS ขาย`, `ศูนย์ควบคุม POS`, `เครื่องมือ POS`, `ส่งข้อมูลไป POS`, `QR รับเงิน / จอแสดงราคา` ไปหมวดใหม่
- รายละเอียด: `ขาย / เอกสาร` เหลือเอกสารขาย/CRM; `SystemSettingController::defaultMenuOrder()` รู้จักหมวดใหม่; `ErpMenu::forUser()` แทรกหมวดใหม่หลัง `งานประจำวัน` แม้ production จะมี `menu_section_order` เก่าที่ยังไม่มี label นี้
- ทดสอบ: `php artisan test tests/Feature/AppLauncherTest.php tests/Feature/ErpMenuIconTest.php` ผ่าน 10 tests / 48 assertions; `php artisan test --compact` ไม่มี failure (386 tests / 385 passed / 1 skipped / 6 incomplete / 2927 assertions); `npm run build` ผ่าน; `git diff --check` ผ่าน
- Deploy: deploy ขึ้น production แล้ว; backup `erp-db-20260826-224714.sql.gz`; rsync dry-run/จริงแบบไม่ใช้ `--delete`; `php artisan migrate --force` ไม่มี migration ค้าง; production `erp:health` ผ่านครบ; ตรวจ production menu order ได้ `ภาพรวม | งานประจำวัน | POS / หน้าร้าน | ...`; manifest production ผ่าน `manifest ok 13`
- หมายเหตุ: ไม่เปลี่ยนสิทธิ์ route เดิม; `QR รับเงิน / จอแสดงราคา` ยังใช้ `settings.manage` ตามเดิมเพราะเป็นงานตั้งค่าอุปกรณ์/PromptPay

## Handoff - 2026-08-26 (Codex Python POS workbench copy)
- Commit: `f81f828`
- ทำอะไร: แก้หน้า `เครื่องมือ POS` ไม่ให้โปรโมต Vue/Tauri รุ่น 0.1.7 แล้ว; ปุ่มหลักและปุ่มอัปเดตเปลี่ยนไป `python-pos.download`; copy ระบุ `PopCentral Python POS`, `Python + PySide6`, `Local SQLite`, และ sync เข้า PopCentral
- ทดสอบ: `php artisan test tests/Feature/PosWorkbenchTest.php` ผ่าน 1 test / 8 assertions; `php artisan test --compact` ไม่มี failure (387 tests / 386 passed / 1 skipped / 6 incomplete / 2934 assertions); `npm run build` ผ่าน; `git diff --check` ผ่าน
- Deploy: deploy ขึ้น production แล้ว; backup `erp-db-20260826-225337.sql.gz`; rsync dry-run/จริงแบบไม่ใช้ `--delete`; ล้าง Laravel cache; production `erp:health` ผ่านครบ; ตรวจ source บน host แล้วมี `Python + PySide6` และ `python-pos.download` โดยไม่มี `Vue + Tauri` หรือ `0.1.7`
- หมายเหตุ: ยังไม่เปลี่ยน `Web POS` route หรือ flag `pos_web_mode`; รอบนี้แก้เฉพาะหน้าเครื่องมือ POS ที่แสดงข้อความผิด

## Handoff - 2026-08-27 (Codex Python POS direction cleanup)
- Commit: `5c09e05`
- ทำอะไร: ให้ Python/PySide6 เป็น POS หลักในข้อความและเอกสารกลาง; เปลี่ยน `/download/pos` เดิมให้ redirect ไป `/download/python-pos`; ปรับหน้า Settings และคำอธิบายแอปไม่ให้ชี้ว่า Vue/Tauri เป็นช่องทางใช้งาน
- ทดสอบ: focused POS tests ผ่าน 7 tests / 25 assertions; `php artisan view:cache`; `git diff --check`
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ทดสอบ installer บน Windows จริง และยังไม่ได้เปิด `pos:web-mode redirect`; การเปิดขายจริงต้องผ่าน Windows/hardware UAT ก่อน
- Deploy: ยังไม่ deployรอบนี้ เพราะต้อง commit/push และตรวจการเชื่อมต่อ GitHub ก่อน
- งานถัดไป: push แล้ว deploy source + clear cache + `erp:health`; จากนั้นทดสอบดาวน์โหลดบน host และติดตั้ง Python POS บน Windows จริง

## Handoff - 2026-08-27 (Codex POS web visual parity)
- Commit: pending
- ทำอะไร: ปรับ `/pos` ให้เรียงและใช้โทนตาม Python/PySide6 build: บิล/ตะกร้าซ้าย, สินค้าขวา, แถบค้นหาและหมวดอยู่ด้านบน, แผงสีขาวบนพื้นเทาอ่อน, header และปุ่มใช้ชุดสีเดียวกับ build; มือถือยังเรียงสินค้าไว้ด้านบนเพื่อให้เลือกสินค้าได้สะดวก
- ทดสอบ: ยังรันทดสอบหลัง patch ไม่เสร็จ
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ตรวจ screenshot บน production เพราะ source รอบนี้ยังไม่ push/deploy
- Deploy: ยังไม่ deploy
- งานถัดไป: รันทดสอบ, push และ deploy เมื่อ GitHub เชื่อมต่อได้ แล้วตรวจ `/pos` ด้วย browser

## Handoff - 2026-08-27 (Codex enterprise login skin)
- Commit: pending
- ทำอะไร: ปรับ `resources/views/auth/login.blade.php` เป็น enterprise login แบบ SAP-inspired: พื้นหลัง neutral, split panel คม, สีหลักเดียว, ฟอร์มด้านขวา, ข้อความ UI ภาษาอังกฤษแบบสากล และ responsive สำหรับมือถือ โดยไม่แตะ authentication flow
- ทดสอบ: `php artisan test tests/Feature/ExampleTest.php tests/Feature/DashboardLayoutTest.php --compact` ผ่าน 12 tests / 41 assertions; `php artisan view:cache`; `git diff --check`
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ screenshot บน production เพราะ commit นี้ยังไม่ push/deploy
- Deploy: ยังไม่ deploy
- งานถัดไป: push และ deploy แล้วตรวจ `/login` บน host ที่ความกว้าง desktop/mobile

## Handoff - 2026-08-28 (Codex POS permission access)
- Commit: `5a7e362`
- ทำอะไร: ให้สิทธิ์ `pos.sell` ซึ่งเป็นสิทธิ์ขาย POS ที่สูงกว่า รวมสิทธิ์เปิดหน้า `pos.use` อัตโนมัติ แก้กรณีแคชเชียร์มีสิทธิ์ขายแต่เมนู POS ถูกซ่อนหรือเข้า `/pos` แล้วได้ 403; ผู้ใช้ที่มี `pos.use` อย่างเดียวยังดูได้แต่เปิดกะ/คิดเงินไม่ได้
- ทดสอบ: `php artisan test tests/Feature/PosWebModeTest.php tests/Feature/PosDeviceConnectionTest.php tests/Feature/UserManagementTest.php --compact` ผ่าน 14 tests / 63 assertions; `php artisan view:cache`; `git diff --check`
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ deploy; ต้องตรวจผู้ใช้จริงที่ติด `must_change_password` ให้เปลี่ยนรหัสชั่วคราวก่อนเข้าเมนูตามนโยบายความปลอดภัย
- Deploy: ยังไม่ deploy
- งานถัดไป: push แล้ว deploy พร้อมล้าง cache และตรวจ `/pos` ด้วยบัญชีแคชเชียร์จริง

## Handoff - 2026-08-28 (Codex POS sync production test)
- Commit: `8d6d9cb` (source ที่ push แล้ว; deploy ส่งไฟล์โดยไม่ใช้ `--delete`)
- ทำอะไร: นำ source ล่าสุดของ POS Python, Laravel POS API และ permission fix ขึ้น production เพื่อเตรียมทดสอบ sync จริง; ไม่เปลี่ยน `pos_web_mode` และไม่แตะข้อมูลขายเดิม
- ทดสอบ: Python POS unittest ผ่าน 128 tests; production backup สำเร็จที่ `storage/app/backups/erp-db-20260828-220108.sql.gz`; `php artisan migrate --force` ไม่มี migration ค้าง; `php artisan erp:health` ผ่าน database, migration, backup, sales-GL, storage และ queue
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ยิง checkout จริงจากเครื่อง POS เพราะต้องใช้ device token/PIN/terminal ที่ผูกสาขาจริง; production ยังเป็น HTTP จึงต้องตั้ง `allow_insecure=true` ในไฟล์ pair ของเครื่องตามที่ระบบบังคับให้ผู้ใช้ยืนยันเอง
- Deploy: deploy แล้ว พร้อมล้าง Laravel cache และตรวจ health ผ่าน
- งานถัดไป: บน Windows เปิดแอป → pair เครื่อง → ping → sync catalog/cashier → login PIN → เปิดกะ → ขาย 1 บิล → ตรวจเลข receipt และรายการบน `/bplus/pos-workbench`

## Handoff - 2026-08-28 (Codex web POS designer)
- ทำอะไร: เพิ่มหน้า `settings/pos-designer` แบบลากวาง, component whitelist, บันทึก draft และ Build & Publish พร้อม version; เพิ่ม `pos_layout` ใน POS ping เพื่อให้ Python POS แคช layout ใช้งานออฟไลน์ได้
- ทดสอบ: Blade cache, PHP syntax, route list และ Python provisioning 10 tests ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: การจัดวางยังเป็น schema สำหรับ renderer; ต้องทดสอบการแสดงผลบนเครื่อง Windows จริงก่อนเปิดใช้เป็น layout หลัก

## Handoff - 2026-08-28 (Codex profit, CRM and replenishment insights)
- Commit: `4255ca9`
- ทำอะไร: เพิ่ม Profit Intelligence เตือนสินค้าที่ margin ต่ำกว่า 10% ย้อนหลัง 30 วัน; CRM สรุป Pipeline ที่เปิดอยู่และงานติดตามเกินกำหนด; Replenishment แสดงวันคงเหลือและระดับเร่งด่วนพร้อมจำนวนที่ต้องสั่งด่วน
- ทดสอบ: Executive 4 tests / 22 assertions และ CRM + Replenishment 7 tests / 39 assertions ผ่าน; `view:cache`; `git diff --check`; production `erp:health` และ `erp:readiness` ผ่านครบ
- ยังไม่ทดสอบ/ความเสี่ยง: ตัวเลขกำไรขึ้นกับ cost_amount ที่ลงในเอกสารขาย; คำแนะนำเติมเต็มยังควรเทียบกับผู้จัดซื้อและฤดูกาลจริงก่อนอนุมัติ; CRM ยังไม่แทนการยืนยันเครดิตโดยฝ่ายบัญชี
- Deploy: deploy เฉพาะ 6 ไฟล์ที่แก้ขึ้น `/var/www/jeterp` หลัง backup `erp-db-20260828-222527.sql.gz`; clear cache สำเร็จ
- งานถัดไป: ทดลองเปิดหน้า Executive/CRM/Purchase Planning กับสิทธิ์ผู้ใช้จริง และทำ UAT 1 รอบโดยใช้ข้อมูลสาขาจริง

## Handoff - 2026-08-28 (Codex production-host isolated POS UAT)
- Commit: `79de91a`
- ทำอะไร: เพิ่มคำสั่ง `pos:uat-seed` ที่บังคับ `APP_ENV=staging/local/testing` และฐานข้อมูลลงท้าย `_uat`; ใช้เตรียม UAT database แยกบน production host โดยไม่แตะฐาน `jeterp`
- ทดสอบ: สร้าง `jeterp_uat` บน host, migrate 165 migrations, seed 50 สินค้า/50 lots/20 ลูกค้า, pair device, sync catalog 50 รายการและ cashier 19 ราย, login PIN, เปิดกะ, ยิงขายจาก Python ผ่าน Laravel server จริง ได้ receipt `CSUAT20260828001`; `uat:reconcile` ผ่าน 7/7 (GL, เลขซ้ำ, posting, COGS, revenue+VAT, stock)
- ยังไม่ทดสอบ/ความเสี่ยง: void ถูกปฏิเสธ 401 เพราะ fixture ไม่มีสิทธิ์ `pos.void` ซึ่งเป็น policy ที่ถูกต้อง; ยังไม่ได้ทดสอบเครื่องพิมพ์/ลิ้นชักเงินจริง
- Deploy: UAT server หยุดแล้วและ drop ฐาน `jeterp_uat` หลังทดสอบ; ฐาน production `jeterp` ไม่ถูกแก้โดยชุดทดสอบนี้
- งานถัดไป: ทดสอบ void ด้วยบัญชีที่ได้รับ `pos.void` บนฐาน UAT ใหม่เมื่อจำเป็น และทำ Windows hardware UAT

## Handoff - 2026-08-28 (Codex production readiness gate)
- Commit: `6bc534b`
- ทำอะไร: เพิ่มคำสั่งอ่านอย่างเดียว `php artisan erp:readiness` ตรวจฐานข้อมูล, migration, backup+checksum, เอกสารขายลง GL, POS device binding, idempotency ที่ค้าง และคำเตือน queue/E-Tax ก่อนเปิดใช้งานจริง
- ทดสอบ: focused Laravel 15 tests / 67 assertions ผ่าน; Python POS 128 tests ผ่าน; full Laravel 395 tests, 393 passed, 1 skipped, 6 incomplete, 1 unrelated quarantine failure; production `erp:health` และ `erp:readiness` ผ่านครบ
- ยังไม่ทดสอบ/ความเสี่ยง: คำสั่งนี้ตรวจโครงสร้างและความสมบูรณ์ ไม่แทนการขายจริงบน Windows, การตรวจโดยนักบัญชี หรือการตอบรับ E-Tax provider
- Deploy: deploy แล้วที่ `/var/www/jeterp`; backup ก่อน deploy สำเร็จที่ `storage/app/backups/erp-db-20260828-220843.sql.gz`; clear cache และ migrate สำเร็จ
- งานถัดไป: บน Windows เปิดแอป → pair เครื่อง → ping → sync catalog/cashier → login PIN → เปิดกะ → ขาย 1 บิล → ตรวจเลข receipt และรายการบน `/bplus/pos-workbench`

## Handoff - 2026-08-31 (Claude ต่อจาก Codex — User เป็นตัวตน POS/ERP)

- Commit: pending (ยังไม่ commit/push ตามคำสั่ง — รอทดสอบและรับอนุญาตก่อน)
- สถานะที่รับต่อ: Codex แก้ค้างอยู่ตอนย้าย identity POS จาก `salesmen` ไปเป็น `User` (ใช้ครบโควตาเมื่อ 2026-08-31)
  ไฟล์ที่แก้ไว้แล้วตอนรับงาน: migration `2026_08_31_000157_make_users_the_pos_identity.php`,
  `UserPosCredential.php` (ใหม่), `User.php`, `PosApiController.php`, `UserController.php`,
  `BookingController.php`, `BookingService.php`, `users/index.blade.php`, `bookings/index.blade.php`,
  `entry-modal.blade.php`, `entry-assets.blade.php`

### ตรวจแล้วและแก้เพิ่ม
1. **`resources/views/users/index.blade.php`** มีโค้ดตายที่ยังอ้าง `$posCashier` ที่ไม่มีตัวแปรแล้ว
   (ซ่อนอยู่ใต้ `@if(false)` เก่า) — ลบบล็อกนั้นออกแล้ว ไม่กระทบ runtime (เพราะเป็น false branch)
   แต่เป็นโค้ดค้างที่ไม่ควรทิ้งไว้ตามที่สั่ง
2. **`BookingController::index()`** รายการผู้รับผิดชอบใบจอง (`$salesUsers`) เดิมกรองเฉพาะคนที่มีสิทธิ์
   `sales.manage/sales.assign` แบบ role ระดับบริษัทเท่านั้น ไม่รวมคนที่ได้สิทธิ์ผ่าน `branchRoles`
   (สิทธิ์รายสาขา) และไม่รับประกันว่าจะมี current user อยู่ในลิสต์เสมอ (ตรงกับความเสี่ยงที่ระบุไว้) —
   แก้ให้รวมทั้งสอง scope และ `orWhere('id', $currentUser->id)` เสมอ
3. **`app/Console/Commands/SetPosPin.php`** (คำสั่ง `pos:pin` ที่เจ้าของโปรเจกต์รันเองเพื่อออก PIN) —
   พบว่าเขียน PIN ลงเฉพาะ `salesmen.pos_pin_hash` เท่านั้น แต่การล็อกอินตอนนี้อ่าน
   `user_pos_credentials` ก่อนเสมอ (`PosApiController::pinHash()`) ถ้า user มี credential แถวนี้อยู่แล้ว
   คำสั่งนี้จะรันสำเร็จแต่ PIN ที่ตั้งใหม่ใช้ล็อกอินจริงไม่ได้ — แก้ให้ dual-write เข้า
   `user_pos_credentials` ด้วยเมื่อ salesman ผูก user_id พร้อมเช็คชนกับ credential เดิมด้วย
4. **`tests/Feature/UserManagementTest.php`** เทสต์ reset PIN เดิมตรวจแค่ตาราง `salesmen` และ
   audit log ที่ `table_name = salesmen` — เพิ่มให้ตรวจ `user_pos_credentials` (pin_hash,
   force_pin_change, credential_version) และแก้ audit assertion เป็น `table_name = users`,
   `record_id = $user->id` ให้ตรงกับโค้ดใหม่
5. **`tests/Feature/BookingSalesAreaTest.php`** มี 2 เคสที่ยังคาดหวังพฤติกรรมเดิม (ตามที่สั่งให้แก้):
   - เคสที่เคย assert ว่าลูกค้าไม่มีเจ้าของจะถูก "claim" เป็นของผู้สร้างใบจอง — พฤติกรรมนี้ถูกถอดออกแล้ว
     ตามกติกาใหม่ (ไม่ผูก user กับลูกค้าทีละราย) เปลี่ยนเป็นยืนยันว่าลูกค้า**ไม่ถูก claim**
   - เคสที่เคย reject การจองเพราะ "ลูกค้ามีเจ้าของเป็นคนอื่น" — เปลี่ยนเป็นยืนยันว่าตอนนี้จองได้ปกติ
     (เพราะไม่เช็คเจ้าของลูกค้าอีกต่อไป) และเพิ่มเทสต์ใหม่แทนที่คุมกติกาจริงคือ
     "มอบใบจองให้คนอื่นโดยไม่มีสิทธิ์ sales.assign ต้องถูกปฏิเสธ"

### ยังไม่ได้ทำ / ยังไม่ตรวจ (สำคัญ)
- **ยังไม่ได้รัน `php artisan test`, `npm run build`, หรือเทสต์ Python POS เลย** — เครื่องมือที่ผมมีในรอบนี้
  เป็น sandbox แยกที่ไม่มี PHP/Composer/Node ติดตั้ง และไม่มีสิทธิ์ apt/root เพื่อติดตั้งเอง
  (Codex เดิมรันบนเครื่อง Mac จริงโดยตรงจึงมีเครื่องมือครบ) **ต้องรันชุดทดสอบก่อน commit/push จริง**
  ตามกติกา `docs/ai/WORKFLOW.md`
- Python POS (`apps/pos-python`) ยังไม่ถูกแตะเลยในรอบนี้ (ยังอิง flow เดิม) — ตามแผนเดิมต้อง sync ด้วย
  `user_id` แต่ backward-compat ใน API (ส่ง `code`/`legacy_cashier_id` คู่กับ `user_id`/`user_name`)
  ทำให้ POS รุ่นที่ติดตั้งอยู่ยังใช้งานต่อได้ระหว่างนี้
- ยังมี `cashier_code` (ค่า legacy) หลงเหลือใน audit log payload อีก 2 จุด
  (`UserController::alignPosBranch`, `PosApiController::changeCashierPin`) — เป็นแค่ metadata ใน
  audit_logs ไม่ใช่ UI ที่ผู้ใช้เห็น จึงไม่ได้แก้ในรอบนี้ (ไม่กระทบฟังก์ชัน)
- ยังไม่ได้ตรวจ migration `148`-อื่นๆ บน PostgreSQL แยกก่อน — เช็คเฉพาะไวยากรณ์ (Schema builder,
  insertOrIgnore/updateOrInsert) ที่ใช้เป็นแบบเดียวกับ migration เก่าที่ผ่าน production มาแล้ว

### งานถัดไป (ก่อน commit/push)
1. รัน `php artisan test` ให้ผ่านทั้งหมด (โดยเฉพาะ `UserManagementTest`, `BookingSalesAreaTest`,
   `PosPinChangeTest`, และเทสต์ POS อื่นๆ ที่แตะ `PosApiController`)
2. รัน `git diff --check` และ `npm run build` ถ้าแตะ asset
3. ถ้าเทสต์ผ่านครบค่อย commit เป็นชุดเล็กที่มีความหมาย แล้วอัปเดต handoff นี้ด้วย commit hash + ผลทดสอบจริง
4. ห้าม deploy จนกว่าเจ้าของโปรเจกต์สั่ง

## Handoff - 2026-09-06 (Codex ตรวจและแก้ HTTP 500 production)
- Commit: `6dfbfdc` (source ตรงกับ `origin/main`; ไม่มีโค้ดใหม่ในรอบตรวจนี้)
- ทำอะไร: ตรวจ PHP syntax ทั้งโปรเจกต์, route/view cache, Laravel tests, production health และ HTTP smoke test; พบว่า production ยังใช้ source เก่ากว่า `main` จึง deploy source/assets ปัจจุบันแบบ explicit โดยไม่ใช้ `rsync --delete`
- จุดที่แก้หายจาก production source เก่า: product detail ใช้ตัวแปรผิด, sale/print รองรับ stock document หรือ product ที่หายไป, price-table รองรับ orphaned product price และ Vite manifest ของ POS shared CSS
- ทดสอบ: `php artisan test --compact` ผ่าน 420 tests / 419 passed / 1 skipped / 6 incomplete / 3165 assertions; `php artisan view:cache` ผ่าน; `npm run build` ผ่าน; regression route/POS/users ผ่าน 122 tests / 1276 assertions; production `erp:health` ผ่านครบ; production HTTP smoke ทุกหน้าหลัก 200/302 และไม่มี 500; error count หลัง deploy window = 0
- Deploy: สำรองก่อน deploy ที่ `storage/app/backups/erp-db-20260906-110031.sql.gz`; production migration เป็นปัจจุบัน, route/view/config cache ผ่าน, health ผ่าน
- ยังไม่ทดสอบ: POST workflow ที่ต้องใช้ session/สิทธิ์จริงและเครื่อง POS Windows/Printer จริง; รอบนี้ตรวจเฉพาะเส้นทาง GET/HEAD และชุด test ที่ไม่ทำลายข้อมูล

## Handoff - 2026-09-06 (POS transfer identity and reconciliation)
- Commit: pending (ยังไม่ได้ commit/push/deploy รอบนี้)
- ทำอะไร: ให้ข้อมูลการรับชำระแบบโอน/QR เก็บเลขท้ายบัญชีผู้โอน 4 หลักใน ERP และ SQLite โดยไม่เก็บเลขบัญชีเต็ม; เพิ่มช่องกรอกและ validation ใน POS Web/Python; ส่งต่อข้อมูลใน sync payload และพิมพ์ลงใบเสร็จ
- ERP: หน้า POS Control, Monthly Accounting, รายงานใบเสร็จ POS และหน้าเอกสารขาย/ขายสดแสดงวันที่เวลาเต็มและเลขท้ายบัญชีผู้โอนเพื่อเทียบ Statement; เพิ่ม migration `2026_09_06_000158_add_transfer_account_last4_to_pos_payments.php`
- การผูกเครื่อง: ใช้ `pos_devices.user_id` เป็นผู้ใช้ประจำเครื่องอยู่แล้ว; API จะดึง cashier ที่ผูกกับ device user เท่านั้น ขณะที่สิทธิ์สาขา/โมดูลยังคุมการทำงานแต่ละส่วนตามเดิม จึงไม่ต้องสร้าง user POS แยกซ้ำ
- UI: คงหน้าขายเดิม แต่ขยายพื้นที่บิล/รายการทางขวาและบีบพื้นที่สินค้าให้เหมาะกับจอ POS; ปรับ placeholder ให้แยกเลขอ้างอิงการโอนออกจากเลขท้ายบัญชีอย่างชัดเจน
- ทดสอบ: Laravel `php artisan test --compact` ผ่าน 420 tests / 419 passed / 1 skipped / 6 incomplete / 3167 assertions; Python POS unittest ผ่าน 174 tests; POS control regression ผ่าน 7 tests / 33 assertions; `php artisan view:cache` ผ่าน; `git diff --check` ผ่าน
- ยังไม่ทดสอบ: migration และการขายจริงบน production, statement matching จริง, เครื่องพิมพ์ Windows/XPrinter จริง; ต้องทำ backup และขออนุมัติก่อน deploy
- งานถัดไป: review diff แล้ว commit; เมื่อต้องการขึ้น production ให้ migrate แบบมี backup ก่อน แล้วทดสอบบิลโอน 1 ใบและเปิดรายงานเทียบ Statement

## Handoff - 2026-09-06 (Booking stock availability before reservation)
- Commit: pending (ยังไม่ได้ commit/push/deploy รอบนี้)
- ทำอะไร: หน้าใบจองส่ง `branch_id` ไปค้นหาสต๊อกและแสดง `มีอยู่ / จองแล้ว / พร้อมจอง` ต่อสินค้า; เมื่อเปลี่ยนสาขาจะ refresh ยอดให้ตรงคลังสาขานั้น และเตือนก่อน submit หากจำนวนที่กรอกเกินยอดพร้อมจอง
- Server guard: `BookingService` รวมรายการซ้ำเป็นยอดต่อสินค้า, lock `stock_balances` ใน transaction กันการจองชนกัน, ปฏิเสธเมื่อยอดพร้อมจองไม่พอ และไม่สร้างเอกสาร/ไม่เพิ่ม `reserved_qty` เมื่อปฏิเสธ; ไม่ลบหรือแก้ข้อมูลเดิม
- Compatibility: product search ใช้ `LOWER(...) LIKE` แทน `ILIKE` ในส่วนค้นหาสินค้า เพื่อให้ endpoint ที่เพิ่มการแสดงสต๊อกทำงานได้ทั้ง PostgreSQL และ SQLite tests; หากสาขายังไม่มี balance จะแสดงพร้อมจองเป็น 0 และ server จะไม่อนุญาตให้จองเกินจริง
- ทดสอบ: `BookingSalesAreaTest` + `BookingDeliveryDueTest` ผ่าน 10 tests / 38 assertions; `BookingDeliveryAndCashTransferTest` + `CashTransferScreenTest` ผ่าน 13 tests / 50 assertions; PHP lint และ Blade view cache ผ่าน; `git diff --check` ผ่าน
- Full suite: 421 tests, 417 passed, 3 failures อยู่ใน `ErpResetTransactionsTest` เดิม (คำสั่ง reset/UAT ไม่เกี่ยวกับงานนี้), 1 skipped, 6 incomplete; ไม่มี failure จาก booking stock guard
- ยังไม่ได้ทำ: ยังไม่ได้ commit/push/deploy รอบนี้

## Handoff - 2026-09-06 (Claude — เติมสต๊อกข้ามสาขา + ตรวจรับสแกน + แก้ 500 เพิ่มเติม)
- Commit: `a6fafa6`, `92ccf73`, `51d6e6e` (ผู้ใช้ push ขึ้น `origin/main` แล้วตามที่แจ้ง — sandbox นี้ไม่มีเน็ต ตรวจ push จริงที่ origin ไม่ได้ด้วยตัวเอง)
- ทำอะไร:
  1. `a6fafa6` เพิ่มเครื่องมือ "แนะนำเติมสินค้าระหว่างสาขา" — ตาราง `branch_stock_policies` (Min/Max/จุดสั่งเติมแยกต่อสาขา ต่างจาก `products.minimum_stock/maximum_stock` ที่เป็นค่ากลางของ `ReplenishmentService` เดิมซึ่งใช้สั่งซื้อจาก supplier เท่านั้น), `BranchReplenishmentService` คำนวณจากสต๊อกปลายทาง/ยอดขายย้อนหลัง(รวม POS)/ใบขอโอนที่รออยู่แล้ว/เพดานของจริงต้นทาง, หน้าจอเลือกรายการแล้วสร้างเป็น "ใบขอโอน" ผ่าน `StockTransferService::createRequest()` เดิม (ไม่ตัดสต๊อกเอง รออนุมัติปกติ)
  2. `92ccf73` เพิ่ม "ตรวจรับสินค้าโอนย้ายด้วยสแกนบาร์โค้ด" — ตาราง `stock_transfer_receipts`/`stock_transfer_receipt_items` ใหม่ทั้งหมด (แยกจาก stock_documents เดิม), หน้าจอสแกนสไตล์เดียวกับใบตรวจนับสต๊อก, ปิดใบต้องสแกนครบทุกรายการ พบยอดไม่ตรงจะบันทึกไว้เป็นหลักฐานเท่านั้น **ไม่แก้ stock_balances เอง** (ต้องไปสร้างใบปรับสต๊อกแยกถ้ายืนยันว่าจริง)
  3. `51d6e6e` ไล่หา service methods ที่ throw RuntimeException แล้วเช็คว่า controller ที่เรียกครอบ try/catch หรือยัง (สืบเนื่องจากอีก session ที่ทำ security/error-handling audit ค้างไว้ก่อนหมดโควต้า) แก้ 4 จุดที่เงื่อนไขทางธุรกิจปกติหลุดไปเป็น 500: `ProductController::store()`, `MasterDataSetupController::apply()`, `TaxComplianceController::prepare()/prepareEtax()`, `Api\OcrDocumentController` (process/review/approve/reject/postToGoodsReceipt) — แพทเทิร์นเดียวกับที่แก้ `SystemSettingController::issuePosToken()` ไปก่อนหน้านี้ (try/catch RuntimeException → `back()->withErrors()` หรือ JSON 422 แทน 500)
- ทดสอบ: **ยังไม่ได้รัน `php artisan test`/`migrate`/`npm run build` เลย** — เครื่องมือรอบนี้เป็น sandbox ที่ไม่มี PHP/Composer ติดตั้ง (เหมือนที่เคยบันทึกไว้ในรอบ 2026-08-31) ตรวจได้แค่ static analysis: อ่านโค้ดจริงทุกจุดที่แก้, เช็ค brace/paren สมดุลด้วย python, เช็ค `git status --short` ก่อนแตะทุกไฟล์กันชนกับที่ Codex แก้ค้างอยู่ (ไม่มีจุดชนกันเลยในรอบนี้)
- ยังไม่ทดสอบ/ความเสี่ยง:
  - Migration ใหม่ 2 ตัว (`2026_09_06_000200_create_branch_stock_policies_table`, `2026_09_06_000300_create_stock_transfer_receipts_table`) ยังไม่เคยรัน `php artisan migrate` เลยแม้แต่ครั้งเดียว — ต้อง migrate ก่อนถึงจะเปิดหน้าใหม่ทั้งสองได้จริง
  - พบช่องโหว่สิทธิ์เพิ่มเติมที่**ยังไม่ได้แก้**: route `search.customers`/`search.products`/`search.stock-balance` ไม่ผูกสิทธิ์โมดูลใน `RoutePermissions.php` เลย ผู้ใช้ที่ login แล้วทุกคนเรียกตรงได้ เห็น `credit_limit` ลูกค้า/`average_cost` สินค้า/สต๊อกข้ามสาขาได้หมด — ตั้งใจไม่แก้เองเพราะ endpoint ถูกใช้ร่วมหลายหน้าคนละสิทธิ์ (ขาย/จัดซื้อ/คลัง/POS) เสี่ยงตัดสิทธิ์คนอื่นถ้าใส่ผิด ต้องไล่เช็คทีละหน้าก่อน
  - ไม่มี account lockout ถาวรหลังเดารหัสผ่านผิดครบจำนวนครั้ง (มีแค่ rate limit 5 ครั้ง/นาทีต่อ username+IP ใน `AuthController` ซึ่งดูเพียงพอ) — เป็นทางเลือกเชิงออกแบบที่รอเจ้าของโปรเจกต์ตัดสินใจ ไม่ใช่บั๊ก
  - GitHub Actions workflow "Deploy ERP" ยัง fail 100% ค้างจาก session ก่อนหน้า (secrets/vars ระดับ Environment ว่างอยู่) — ยังไม่มีคำตอบว่า production deploy จริงทำผ่านช่องทางไหน
- Deploy: **ยังไม่ deploy ขึ้น production** ต้อง `php artisan migrate` (2 ตารางใหม่) ก่อน แล้วค่อย deploy ตามขั้นตอนปกติของโปรเจกต์ (backup ก่อนเสมอ)
- งานถัดไป: รัน `php artisan test` ยืนยันว่าของเดิมไม่พัง (โดยเฉพาะ 4 controller ที่แก้ 500) และ `php artisan migrate` บนเครื่องที่มี toolchain จริง; ทดสอบ UI ฟีเจอร์เติมสต๊อก/ตรวจรับสแกนกับผู้ใช้จริงก่อนพึ่งพา; ตัดสินใจเรื่อง `search.*` permission gap และ account lockout ก่อนดำเนินการต่อ; ฟีเจอร์ที่ 3-4 ตามแผน (ปิดต้นทุนผลิต+รายงานประสิทธิภาพ, ปรับต้นทุนซื้อย้อนหลัง) ยังไม่เริ่ม

## Handoff - 2026-09-06 (Claude — ปิดช่องโหว่สิทธิ์ search.* + ปิดต้นทุนผลิต/รายงานประสิทธิภาพ)
- Commit: `016f265`, `9587d7c`, `22eeff2` (ยังไม่ได้ push — sandbox นี้ไม่มีเน็ต ผู้ใช้ต้อง `git push origin main` เอง)
- ทำอะไร:
  1. `016f265` เอา `credit_limit` ลูกค้าออกจากผลลัพธ์ `/search/customers` — ตรวจแล้วว่าไม่มีหน้าไหนใช้ค่านี้จาก endpoint นี้เลย (ทุกหน้าที่ต้องใช้ credit_limit จริงดึงจาก `Customer` model ตรงๆ) ตัดออกได้โดยไม่กระทบของเดิม
  2. `9587d7c` ผูกสิทธิ์ให้ `SearchController::customers()/products()/stockBalance()` ที่เดิมเปิดให้ผู้ใช้ login แล้วทุกคนเรียกได้โดยไม่เช็คสิทธิ์เลย (ต้นเหตุจาก audit ค้างของอีก session ก่อนหน้า) — ใช้ `authorizeAny()` (OR permission ในตัว controller เอง) เพราะ endpoint พวกนี้ถูกเรียกร่วมจากหลายหน้าคนละสิทธิ์ (ขาย/จัดซื้อ/คลัง/POS) ระบบ `RoutePermissions` เดิมรองรับได้แค่ 1 permission ต่อ 1 route เท่านั้น ไล่เช็ค consumer ทุกจุด (grep ทั้ง view/controller/route('search.xxx')) ก่อนกำหนด permission set ให้แต่ละ endpoint กันตัดสิทธิ์คนที่ใช้งานจริงอยู่โดยไม่ตั้งใจ; `suppliers()/salesmen()/branches()` ปล่อยเปิดต่อ (โค้ด+ชื่อเท่านั้น ความเสี่ยงต่ำ)
  3. `22eeff2` เพิ่ม "ปิดใบสั่งผลิตด้วยมือ" (`ProductionOrder.closed_at/closed_by/close_note` + `ProductionController::closeOrder()`) แก้ปัญหาที่ใบสั่งผลิตค้างสถานะ `in_progress` ถาวรถ้าผลิตได้น้อยกว่าแผน (เดิมมีแค่ปิดอัตโนมัติตอนผลิตครบ/เกินแผนใน `ProductionReceiptService::receive()` เท่านั้น ไม่เคยมีทางปิดงานที่ขาดแผนมาก่อน) และเพิ่มหน้า "รายงานประสิทธิภาพการผลิต" (`production.efficiency`) เทียบแผน vs จริงของระบบผลิต 2 ระบบที่แยกกันและไม่เคยมีรายงานมาก่อนทั้งคู่: (ก) ใบสั่งผลิตตามสูตร - ต้นทุนตามแผนคำนวณจากสูตร x ต้นทุนเฉลี่ยวัตถุดิบปัจจุบัน (ไม่ใช่ต้นทุน ณ วันผลิตจริงเพราะระบบไม่ snapshot ต้นทุนไว้ในสูตร) เทียบต้นทุนจริงจากเอกสาร `PRODUCTION_RECEIPT` ที่ตัด FIFO จริงอยู่แล้ว (ข) งานแปรรูปชั่งน้ำหนัก - แค่รวมยอด yield/margin/ต้นทุน/มูลค่าสูญเสียที่ `StockTransformService` บันทึกไว้ต่อรอบอยู่แล้ว ไม่ได้คำนวณใหม่; ใช้สิทธิ์ `stock.manage` เดิมของ prefix `production.` ผ่าน `RoutePermissions` (ไม่ต้องเพิ่ม mapping ใหม่)
- ทดสอบ: **ยังไม่ได้รัน `php artisan test`/`migrate`/`npm run build`** — sandbox นี้ไม่มี PHP/Composer เหมือนทุกรอบก่อนหน้า ตรวจได้แค่ static analysis: อ่านโค้ด/relation/field ทุกจุดที่อ้างอิงเทียบกับ model จริงด้วย grep, เช็ค brace ทุกไฟล์ PHP สมดุลด้วย python, เช็คคู่ `@if/@endif`/`@foreach/@endforeach`/`@forelse/@endforelse` ในไฟล์ blade ใหม่/ที่แก้สมดุลครบ, เช็ค `git status --short` ก่อนแตะทุกไฟล์กันชนกับที่ Codex แก้ค้างอยู่ (ไม่มีจุดชนกันเลยในรอบนี้)
- ยังไม่ทดสอบ/ความเสี่ยง:
  - Migration ใหม่ `2026_09_06_000400_add_closure_to_production_orders_table` ยังไม่เคยรัน `php artisan migrate` เลย — ต้อง migrate ก่อนถึงจะปิดใบสั่งผลิตด้วยมือหรือเปิดหน้ารายงานประสิทธิภาพได้จริง (หน้ารายงานอ้างคอลัมน์/relation `closed_at`/`closedBy` ที่ยังไม่มีจริงในฐานข้อมูลจนกว่าจะ migrate)
  - ยังไม่เคยทดสอบกับข้อมูลจริงว่าปุ่ม "ปิดงาน" ทำงานถูกต้องกับใบสั่งผลิตที่มีอยู่จริง หรือรายงานประสิทธิภาพคำนวณตัวเลขตรงกับที่คาดไว้หรือไม่ (โดยเฉพาะเคสสูตรผลิตถูกลบ/ไม่ผูกไว้ ที่ควรขึ้น "ไม่มีสูตร" แทนต้นทุนผิด)
  - ผลกระทบจากการผูกสิทธิ์ `search.products`/`search.stock-balance`/`search.customers` ใหม่ยังไม่ได้ทดสอบกับผู้ใช้จริงทุก role — ถ้ามีหน้าจอที่ไม่อยู่ใน permission set ที่กำหนดไว้ (`sales.manage`/`purchasing.manage`/`pos.use`/`stock.manage`/`stock.request`/`masterdata.manage`) จะเจอ 403 ทันที ต้องให้ผู้ใช้ทดสอบทุกบทบาทก่อนเชื่อมั่น 100%
  - GitHub Actions "Deploy ERP" ยัง fail 100% ค้างจาก session ก่อนหน้า (secrets/vars ระดับ Environment ว่างอยู่) — ยังไม่มีคำตอบว่า production deploy จริงทำผ่านช่องทางไหน
  - Feature 4 ตามแผนเดิม (ปรับต้นทุนซื้อย้อนหลัง) ยังไม่เริ่ม
- Deploy: **ยังไม่ push/deploy ขึ้น production** ผู้ใช้ต้อง `git push origin main` เอง แล้ว `php artisan migrate` (คอลัมน์ใหม่ 3 คอลัมน์ใน `production_orders`) ก่อน ค่อย deploy ตามขั้นตอนปกติของโปรเจกต์ (backup ก่อนเสมอ)
- งานถัดไป: `git push origin main`; รัน `php artisan test` + `php artisan migrate` บนเครื่องที่มี toolchain จริง; ทดสอบปุ่มปิดงาน/หน้ารายงานประสิทธิภาพ/สิทธิ์ search.* ใหม่กับผู้ใช้จริงทุกบทบาทก่อนพึ่งพา; ตัดสินใจเรื่อง GitHub Actions deploy pipeline; Feature 4 (ปรับต้นทุนซื้อย้อนหลัง) ยังไม่เริ่ม รอคำสั่งต่อไป


## Handoff - 2026-09-06 (Claude — ปรับต้นทุนซื้อย้อนหลัง Feature 4)
- Commit: `8da5cae` (ยังไม่ได้ push — sandbox นี้ไม่มีเน็ต/SSH key เข้า GitHub ผู้ใช้ต้อง `git push origin main` เอง)
- ทำอะไร: เพิ่มฟีเจอร์ที่ 4 ตามแผนเดิม "ปรับต้นทุนซื้อย้อนหลัง" — หน้าจอเข้าจากปุ่มในใบซื้อ (purchases.show) ให้แก้ต้นทุนต่อหน่วยของ Lot ที่มาจากใบซื้อนั้น (เช่น กรอกราคาผิดตอนรับของ/ใบแจ้งหนี้จริงราคาต่างจากที่บันทึกไว้)
  - จับคู่รายการในใบซื้อกับ Lot แบบตำแหน่งต่อตำแหน่ง (seq/id ตามลำดับที่สร้างตอนบันทึกใบซื้อ) เพราะ `stock_document_items` ไม่ได้เก็บ `stock_lot_id` ย้อนกลับไว้
  - แก้เฉพาะ `stock_lots.unit_cost` (ผลกับ FIFO ตัดสต๊อกครั้งถัดไป) และ nudge `products.average_cost` ตามสัดส่วนจำนวนคงเหลือของ Lot ต่อยอดคงเหลือทั้งหมด — เป็นค่าประมาณสอดคล้องวิธี moving average เดิมของระบบ ไม่ใช่การคำนวณใหม่ทั้งหมดจาก Lot ทุกใบ (ระบบไม่มีโครงสร้างรองรับการ replay ธุรกรรมทั้งหมด)
  - **ตั้งใจไม่แตะ** `documents.total_amount`/`stock_document_items.unit_cost`/`supplier_ledger`/GL ที่โพสต์ไปแล้วของใบซื้อเดิมเลย และ**ไม่ย้อนแก้ต้นทุนขาย/COGS**ของจำนวนที่ตัดสต๊อกออกไปแล้ว (ตามกฎห้ามแก้ยอดขายย้อนหลัง) — เก็บมูลค่าผลต่างส่วนที่ตัดไปแล้วไว้ในตารางใหม่ `purchase_cost_adjustments` (audit trail แบบ immutable ไม่มี updated_at) ให้บัญชีพิจารณาปรับผ่าน journal แยกเอง
  - เคารพงวดที่ปิดต้นทุนแล้วผ่าน `InventoryCostCloseGuard::assertOpen()` (เดิมมีแค่ observer ผูกอัตโนมัติกับการสร้าง `StockMovement` เท่านั้น ฟีเจอร์นี้ไม่สร้าง movement เพราะไม่มีการเคลื่อนไหวจำนวน จึงต้องเรียก guard เองตรงๆ ในเซอร์วิส)
  - จำกัดสิทธิ์ด้วย `inventory.cost.close` (อยู่ใน `NON_BYPASS_PERMISSIONS` อยู่แล้ว บล็อกแม้ admin ต้องได้รับมอบสิทธิ์ชัดเจนก่อน) เพิ่ม route permission mapping `purchases.cost-adjustments.` แยกจาก `purchases.` เดิมที่ใช้แค่ `purchasing.manage`
- ทดสอบ: **ยังไม่ได้รัน `php artisan test`/`migrate`** — sandbox นี้ไม่มี PHP/Composer เหมือนทุกรอบก่อนหน้า ตรวจได้แค่ static analysis: grep เทียบ field/relation ทุกจุดกับ model จริง (`StockLot`, `Product`, `StockBalance`, `Document`, `DecimalMath`), เช็ค brace ทุกไฟล์ PHP สมดุลด้วย python, เช็คคู่ `@if/@endif`/`@foreach/@endforeach` ในไฟล์ blade สมดุลครบ, เช็ค `git status --short` ก่อนแตะทุกไฟล์กันชนกับที่ Codex แก้ค้างอยู่ (ไม่มีจุดชนกันเลยในรอบนี้)
- ยังไม่ทดสอบ/ความเสี่ยง (สำคัญมาก เพราะฟีเจอร์นี้กระทบมูลค่าสต๊อกโดยตรง):
  - Migration ใหม่ `2026_09_06_000500_create_purchase_cost_adjustments_table` ยังไม่เคยรัน `php artisan migrate` เลย
  - สูตร nudge `average_cost` เป็น**ค่าประมาณ**ไม่ใช่การคำนวณที่แม่นยำ 100% สำหรับระบบ moving average (อธิบายเหตุผล/ข้อจำกัดไว้ละเอียดในคอมเมนต์ `PurchaseCostAdjustmentService`) — ควรให้ผู้มีความรู้บัญชี/ต้นทุนตรวจทานตรรกะนี้กับเคสจริงก่อนใช้งานจริงกับใบซื้อที่มีมูลค่าสูง โดยเฉพาะเคสที่มีการซื้อ/ขายสินค้าตัวเดียวกันหลายครั้งหลังใบซื้อที่จะปรับ
  - ยังไม่เคยทดสอบเคสที่จำนวนรายการในใบซื้อกับจำนวน Lot ไม่ตรงกัน (โค้ดโยน RuntimeException บล็อกไว้ แต่ยังไม่เคยเจอเคสจริงว่าเกิดขึ้นได้ในระบบหรือไม่)
  - ยังไม่ได้ทดสอบร่วมกับ `InventoryCostCloseGuard` จริง (ต้องมีข้อมูล `inventory_cost_close_periods` ที่ปิดจริงถึงจะยืนยันว่าบล็อกได้ถูกต้อง)
  - GitHub Actions "Deploy ERP" ยัง fail 100% ค้างจาก session ก่อนหน้า — ยังไม่มีคำตอบว่า production deploy จริงทำผ่านช่องทางไหน
- Deploy: **ยังไม่ push/deploy ขึ้น production** ผู้ใช้ต้อง `git push origin main` เอง แล้ว `php artisan migrate` ก่อน ค่อย deploy ตามขั้นตอนปกติ (backup ก่อนเสมอ) — แนะนำให้ทดสอบฟีเจอร์นี้กับใบซื้อทดสอบในสภาพแวดล้อม staging ก่อนใช้กับข้อมูลจริงเป็นพิเศษ เพราะกระทบมูลค่าสต๊อก
- งานถัดไป: `git push origin main`; รัน `php artisan migrate` + `php artisan test` บนเครื่องที่มี toolchain จริง; ให้ผู้มีความรู้บัญชีตรวจทานตรรกะ nudge average_cost กับเคสจริงก่อนเปิดใช้งานกับผู้ใช้ทั่วไป; Feature 1-4 ตามแผนเดิมครบแล้วทั้งหมด รอผู้ใช้ตรวจสอบและทดสอบก่อนใช้งานจริง

## Handoff - 2026-09-06 (Claude — คู่มือใช้งานแต่ละหน้าจอ ทำหน้าที่อะไร กดอะไรได้บ้าง)
- Commit: `8ca7772` (ยังไม่ได้ push — sandbox นี้ไม่มีเน็ต/SSH key เข้า GitHub ผู้ใช้ต้อง `git push origin main` เอง)
- ทำอะไร: ผู้ใช้ขอ "คู่มือแต่ละ module ทำหน้าที่อะไร กดอะไรบ้าง" — พบว่าระบบมีหน้าคู่มือ "คู่มือ PopStar 4M" (`core-modules.index` ผ่าน `ManualController`) อยู่แล้ว แต่เนื้อหาเดิม (`pillars()`) เน้นสายข้อมูลเข้า-ออกระหว่างโปรแกรม ไม่ใช่ระดับปุ่ม/การกระทำ จึงเพิ่มเมธอดใหม่ `moduleGuide()` เสริมเข้าไปแทนที่จะสร้างหน้าคู่มือแยกใหม่ (ตามหลักใช้ของเดิมที่มีอยู่แล้ว)
  - ไล่อ่าน `routes/web.php` ทุก route group + Controller ที่เกี่ยวข้องจริง (เขียนสคริปต์ python แกะ `Route::prefix()->name()->group()` ทั้งไฟล์เพื่อให้ได้ mapping เมนู → controller → action ที่แม่นยำ ไม่เดาเอาจากชื่อเมนู)
  - จัดกลุ่มตามเมนูจริงใน `App\Support\ErpMenu` ทั้ง 9 หมวด ครบทุกเมนู (~65 รายการ) — แต่ละเมนูมี "ทำหน้าที่อะไร" (1 ประโยคสั้น) และ "กดอะไรได้บ้าง" (bullet list อ้างอิงจากชื่อ method จริงในคอนโทรลเลอร์ เช่น store=เพิ่ม, approve/reject=อนุมัติ/ไม่อนุมัติ)
  - รวมฟีเจอร์ใหม่ที่เพิ่งเพิ่มเข้าระบบในรอบนี้ไว้ในคู่มือด้วย: แนะนำเติมสินค้าสาขา, ตรวจรับสินค้าโอนย้ายด้วยสแกน, ปิดใบสั่งผลิตด้วยมือ, รายงานประสิทธิภาพผลิต, ปรับต้นทุนซื้อย้อนหลัง
  - เพิ่ม accordion ใหม่ในหน้า `core-modules/index.blade.php` (ใช้ pattern เดียวกับ "คู่มือควบคุมระบบ" เดิมที่มีอยู่แล้วในหน้านี้ - CSS class เดิมทั้งหมด ไม่เพิ่มไลบรารีใหม่) แต่ละเมนูมีปุ่ม "เปิด" ที่ซ่อน/แสดงตามสิทธิ์จริงของผู้ใช้ (ใช้ `$routeAccess` closure เดิมของหน้านี้ที่มีอยู่แล้ว)
- ทดสอบ: **ยังไม่ได้เปิดดูจริงในเบราว์เซอร์** เพราะ sandbox นี้ไม่มี PHP ให้รัน server ทดสอบเหมือนทุกรอบก่อนหน้า ตรวจได้แค่ static analysis: เช็ค brace/bracket/paren สมดุลทั้งไฟล์ PHP ด้วย python, เช็คคู่ `@if/@endif`/`@foreach/@endforeach`/`<div>/</div>` ในไฟล์ blade สมดุลครบ, ตรวจว่าทุก route name ที่ใช้ใน `moduleGuide()` เป็น route ที่ไม่ต้องมี parameter (ตรงกับที่ `ErpMenu.php` ใช้อยู่แล้วทุกตัว จึงไม่น่าเกิด `route()` error เวลาสร้างลิงก์)
- ยังไม่ทดสอบ/ความเสี่ยง:
  - ยังไม่เคยเห็นหน้าตาจริงว่า accordion ใหม่ render สวยงามถูกต้องหรือไม่ (โดยเฉพาะบนมือถือ/จอเล็ก) ก่อนใช้งานจริงควรเปิดหน้า "คู่มือ PopStar 4M" ดูด้วยตาเปล่าก่อน
  - เนื้อหา "ทำหน้าที่อะไร/กดอะไรได้บ้าง" เขียนจากการอ่านโค้ด (route/controller method names) ไม่ใช่จากการนั่งดูหน้าจอจริงทีละหน้า อาจมีบางจุดที่ปุ่มจริงบนหน้าเว็บใช้คำเรียกไม่ตรงกับที่เขียนในคู่มือเป๊ะๆ ควรให้ผู้ใช้งานจริงช่วยตรวจทานเทียบกับหน้าจอจริงอย่างน้อยรอบแรก
  - เมนูบางตัว (เช่น settings.index ที่รวมหลาย sub-controller) เขียนสรุปรวมเป็นก้อนเดียว อาจไม่ละเอียดเท่าที่ผู้ใช้บางคนต้องการ
- Deploy: **ยังไม่ push/deploy** ผู้ใช้ต้อง `git push origin main` เอง (ไม่ต้อง migrate เพิ่มเพราะรอบนี้ไม่มีการแก้ฐานข้อมูล เป็นแค่เนื้อหาคู่มือ)
- งานถัดไป: `git push origin main`; เปิดหน้า "คู่มือ PopStar 4M" ดูจริงแล้วให้ feedback ว่าอยากได้ระดับความละเอียดเพิ่ม/ลดตรงไหน; ยังค้างจากรอบก่อนหน้าเหมือนเดิม: `php artisan migrate` (migration สะสม 5 ตัวจาก Feature 1-4), `php artisan test`, ตัดสินใจเรื่อง GitHub Actions deploy pipeline และ account lockout

## Handoff - 2026-09-06 (Claude — แก้ 2 บั๊กที่ผลเทสจริงจับได้หลัง push+migrate)
- Commit: `763070f` (ยังไม่ได้ push — ผู้ใช้รัน push-migrate-test.sh ไปแล้วรอบหนึ่งก่อนหน้านี้ commit นี้เป็นของใหม่ที่ commit ทีหลัง ต้อง `git push origin main` เพิ่มอีกครั้ง)
- บริบท: ผู้ใช้รัน `push-migrate-test.sh` บนเครื่องจริงสำเร็จ (push ขึ้น origin/main แล้ว, migrate 5 migration ผ่านแล้ว) แล้วส่งผล `php artisan test` จริงมาให้ดู: **4 failed, 6 incomplete, 1 skipped, 410 passed** — นี่คือรอบแรกที่ได้เห็นผลเทสจริงของงาน Feature 1-4 ทั้งหมดในรอบนี้ (ก่อนหน้านี้ตรวจได้แค่ static analysis เพราะ sandbox ไม่มี PHP)
- ทำอะไร: ไล่ดู 3 ใน 4 เคสที่ fail (ผู้ใช้ส่งภาพมาไม่ครบทั้ง 4) พบว่าเป็นบั๊กจริงที่เกิดจากงานของ session นี้เอง 2 จุด:
  1. `ErpResetTransactionsTest` fail ทั้ง 3 เคส (clears transactions / dry run / rollback message) — สาเหตุ: ตาราง `purchase_cost_adjustments` ใหม่จาก Feature 4 มี FK ไปที่ `documents`/`stock_lots` (อยู่ใน whitelist ของ `ErpResetTransactions::TRANSACTIONAL`) แต่ตัวมันเองไม่ได้อยู่ใน whitelist ทำให้ `foreignKeysFromOutsideWhitelist()` มองว่าเป็น "ตารางนอก whitelist ที่อ้างถึงตารางที่จะล้าง" แล้วบล็อกคำสั่งทั้งหมด (exit 1) ทุกโหมดรวม `--dry-run` ด้วย — แก้โดยเพิ่ม `purchase_cost_adjustments` เข้า `TRANSACTIONAL` (เป็นข้อมูลธุรกรรมที่ควรล้างตอน reset UAT เหมือนตารางอื่น)
  2. `BookingSalesAreaTest::test_booking_shows_and_enforces_available_stock_after_reservations` — สาเหตุ: สร้าง user ทดสอบโดยไม่มีสิทธิ์เลยแล้วเรียก `search.products` ตรง ๆ, `withoutMiddleware(ErpAuthorize::class)` ปิดแค่ route middleware แต่ `authorizeAny()` ที่ผูกเข้า `SearchController::products()` ใน commit `9587d7c` ของรอบก่อนหน้าเช็คสิทธิ์เองในตัว controller แยกต่างหาก จึงได้ 403 — แก้เทสให้สร้าง Role+Permission `sales.manage` ให้ user ก่อนเรียก (จำลองสิทธิ์จริงที่ผู้ใช้หน้าจองต้องมีอยู่แล้วตาม `RoutePermissions: 'bookings.' => 'sales.manage'`) แทนที่จะลดสิทธิ์การเช็คหรือเปิดกว้างขึ้น
- ทดสอบ: เช็ค brace/paren/bracket สมดุลด้วย python (sandbox นี้ไม่มี PHP เหมือนเดิม) และ `git status --short` ก่อนแตะไฟล์ (ไม่มีจุดชนกับ Codex) — **ยังไม่ได้รัน `php artisan test` ซ้ำเพื่อยืนยันว่าแก้ผ่านจริง** ต้องรอผู้ใช้รันอีกรอบ
- ยังไม่ทดสอบ/ความเสี่ยง:
  - เคสที่ 4 ใน "4 failed" (ภาพแรกที่ผู้ใช้ส่งมา ตัดที่ `BookingSalesAreaTest.php:220` แต่ไม่เห็นหัว `FAILED` เพราะภาพตัดตอนบน) ยังไม่ยืนยันว่าเป็นเคสเดียวกับข้อ 2 ที่แก้ไปแล้วหรือเป็นคนละเคส — ต้องรอผลเทสรอบใหม่
  - ยังไม่ได้ดู 6 เคส incomplete และ 1 เคส skipped ว่าเกี่ยวข้องกับงานรอบนี้หรือเป็นของเดิมอยู่แล้ว (ผู้ใช้ไม่ได้ส่งรายละเอียดมาให้)
  - ยังไม่ได้ตรวจว่ามีจุดอื่นที่ใช้ pattern เดียวกับ `ErpResetTransactions::TRANSACTIONAL` (เช่น สคริปต์ backup/restore อื่น ๆ) ที่อาจลืมเพิ่ม `purchase_cost_adjustments` เหมือนกัน
- Deploy: ต้อง `git push origin main` เพิ่มอีกครั้ง (commit `763070f` ใหม่กว่ารอบที่ push ไปแล้ว) ไม่ต้อง migrate เพิ่ม (ไม่มี migration ใหม่ในรอบนี้)
- งานถัดไป: `git push origin main`; รัน `php artisan test` ซ้ำอีกรอบแล้วส่งผลมาดูว่าเหลือ fail กี่เคสและเป็นเคสไหนบ้าง (โดยเฉพาะเคสที่ 4 ที่ยังไม่ชัดเจน + 6 incomplete + 1 skipped); ที่เหลือค้างเหมือนเดิม: ตัดสินใจเรื่อง GitHub Actions deploy pipeline และ account lockout

## Handoff - 2026-09-06 (Claude — ปิดรอบ Feature 1-4: test ผ่านครบหลังแก้ 3 บั๊ก whitelist)
- Commit: `6f7a8d9` (push แล้ว — ผู้ใช้ยืนยันผลเทสหลัง push+migrate+test บนเครื่องจริงครบ 3 รอบ)
- ผลเทสสุดท้ายจากผู้ใช้: **0 failed, 414 passed (3196 assertions), 6 incomplete, 1 skipped** — ผ่านครบ ไม่มี fail เหลือ
  - incomplete 6 เคสเป็นของ `ErpStructuralGapsTest` (ตั้งใจเขียนไว้บันทึกช่องว่างที่ยังไม่แก้ ไม่ใช่บั๊ก) และ skipped 1 เคสเป็นของ `ReportSmokeTest` (รันได้เฉพาะ PostgreSQL เครื่องผู้ใช้ทดสอบด้วย SQLite) — ทั้งสองกลุ่มไม่เกี่ยวกับงานรอบนี้เลย ตรวจแล้วว่าเป็นของเดิม
- สรุปที่แก้เพิ่มจากผลเทสจริงรอบนี้ (ต่อจาก `763070f`): พบว่า `stock_transfer_receipts`/`stock_transfer_receipt_items` (จาก migration `2026_09_06_000300` ของรอบก่อนหน้า Feature 3-4) ก็ไม่ได้อยู่ใน `ErpResetTransactions::TRANSACTIONAL` เหมือนกัน (มี FK ไปที่ `documents`) ทำให้เทส "a failure midway rolls everything back" fail ด้วยสาเหตุเดียวกับ `purchase_cost_adjustments` ก่อนหน้า — เพิ่มเข้า whitelist แล้ว (`6f7a8d9`) พร้อมไล่ตรวจ FK ทุกจุดในทุก migration ของทั้งโปรเจกต์ด้วยสคริปต์ python ยืนยันว่าไม่มีตารางไหนหลุด whitelist แบบนี้อีก
- สถานะ Feature 1-4 ทั้งหมด: **เสร็จ + push + migrate + test ผ่านครบแล้ว** พร้อมใช้งาน แต่ยังต้องการการตรวจทานเพิ่มก่อนใช้งานจริงเต็มรูปแบบ (ดูหัวข้อถัดไป)
- ยังไม่ทดสอบ/ความเสี่ยง (ของเดิมที่ยังค้างอยู่ ไม่เกี่ยวกับบั๊กที่เพิ่งแก้):
  - ยังไม่เคยทดสอบ UI จริงของปุ่ม "ปิดงาน", หน้ารายงานประสิทธิภาพผลิต, หน้าปรับต้นทุนซื้อย้อนหลัง, หน้าคู่มือ PopStar 4M (accordion ใหม่) กับข้อมูลจริงในเบราว์เซอร์
  - สูตร nudge `average_cost` ใน Feature 4 เป็นค่าประมาณ ควรให้ผู้มีความรู้บัญชีตรวจทานก่อนใช้กับใบซื้อมูลค่าสูง
  - สิทธิ์ `search.*` ใหม่ (`authorizeAny` ใน `SearchController`) ผ่านเทสแล้วแต่ยังไม่ได้ทดสอบกับผู้ใช้จริงทุก role ในระบบ (เทสอัตโนมัติครอบคลุมแค่เคสที่เขียนไว้)
  - GitHub Actions "Deploy ERP" ยัง fail ค้างจาก session ก่อนหน้า (secrets/vars ว่าง) — ยังไม่มีคำตอบเรื่อง production deploy
  - ยังไม่มี account lockout ถาวร (ทางเลือกเชิงออกแบบ รอเจ้าของโปรเจกต์ตัดสินใจ)
- งานถัดไป: `git push origin main` (commit เอกสารนี้), ทดสอบ UI ฟีเจอร์ใหม่ทั้งหมดกับผู้ใช้จริงก่อนพึ่งพา 100%, ให้ผู้มีความรู้บัญชีตรวจทาน Feature 4, ทดสอบสิทธิ์ search.* กับผู้ใช้ทุก role, ตัดสินใจเรื่อง deploy pipeline และ account lockout — ไม่มีงานเขียนโค้ดใหม่ค้างจากแผนเดิมแล้ว รอคำสั่งต่อไป
## Handoff - 2026-09-09
- Commit: `497f213` และงานเปลี่ยนตัวสแกนรอ commit
- ทำอะไร: เพิ่ม flow คลังมือถือสำหรับนับสต๊อกแบบ draft: เปิดรอบนับ partial, สแกน QR/บาร์โค้ด, แสดงยอดระบบ, กรอกยอดจริงและบันทึกทีละรายการ; เพิ่ม endpoint ที่ใช้ StockCountService เดิม และเปลี่ยนกล้องเป็น ZXing Browser (`@zxing/browser`, MIT) รองรับ QR/EAN และ 1D/2D หลายแบบ
- ทดสอบ: `php artisan route:list --name=wh.stock-counts --no-ansi` ผ่าน; `php artisan test --compact` ผ่าน 419/422 โดยมี 2 เคสเดิมใน `PosPaymentValidatorTest` ล้มเหลวเพราะข้อความ error ถูกเปลี่ยนจากงานก่อนหน้า
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ทดสอบกล้องจริงบนมือถือและยังใช้ CDN ของ html5-qrcode; ยังไม่ได้ deploy production
- Deploy: ยังไม่ deploy
- งานถัดไป: ติดตั้ง bundle ของ html5-qrcode ภายในโปรเจกต์แทน CDN หากต้องรองรับ offline/PWA และทดสอบ flow ด้วยข้อมูลสาขาจริง
## Handoff - 2026-09-10
- Commit: `a70aaf5`
- ทำอะไร: เพิ่มโมดูลบอร์ดขนส่ง `/fleet/board` ผูกใบจอง delivery กับรถและสถานะใบจอง/ขึ้นรถ/กำลังขนส่ง/ส่งแล้ว/รับเงินแล้ว/ยกเลิก พร้อมบันทึกเงินสดหรือโอน จำนวนเงิน และเลขบัญชีท้าย 4 หลัก; เก็บ `transport_jobs` เป็นประวัติถาวรและไม่รวมใน reset transactions
- ทดสอบ: `php artisan test --compact` ผ่าน 421/422, `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ deploy production; งานขนส่งเก่าที่ไม่มี job จะถูกสร้างเมื่อเปิดบอร์ดครั้งแรก
- Deploy: ยังไม่ deploy
- งานถัดไป: deploy migration และทดสอบบอร์ดกับใบจองจริง
# Handoff — 2026-09-10 (Codex Fleet report)

## Commit
`d4e9a31`

## ทำอะไรไป
- เพิ่ม route และหน้า `fleet/report` สำหรับกรองช่วงวันที่/รถ และสรุประยะทาง น้ำมัน ค่าน้ำมัน ค่าซ่อม และค่าใช้จ่ายต่อกิโลเมตรแยกรถ
- ปรับการบันทึกการวิ่งและซ่อมให้ปฏิเสธเลขไมล์ที่น้อยกว่าเลขไมล์ปัจจุบันของรถ
- เพิ่มลิงก์เข้ารายงานจากหน้าจัดการรถ

## ทดสอบไปแล้วแค่ไหน
- `php artisan test --compact` ผ่าน 421 tests, 1 skipped, 6 incomplete, 3,217 assertions
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- deploy production แล้วผ่าน GitHub Actions run `34447570421`
- รายงานคำนวณจากข้อมูลการวิ่ง/ซ่อมที่มีอยู่ ยังไม่ลงบัญชีค่าใช้จ่ายอัตโนมัติ
# Handoff — 2026-09-10 (Codex Transport driver flow)

## Commit
`2ca6ec7`

## ทำอะไรไป
- เพิ่มหน้าคนขับมือถือที่ `/fleet/driver` สำหรับเลือกงานและเปลี่ยนสถานะ ขึ้นรถแล้ว → เริ่มส่งของ → ส่งสำเร็จ
- เพิ่มลิงก์จากบอร์ดขนส่งไปหน้าคนขับ
- ป้องกันปุ่มสถานะที่ไม่ถูกลำดับและปิดการแก้ไขเมื่อส่งสำเร็จ

## ทดสอบไปแล้วแค่ไหน
- `php artisan test --compact` ผ่าน 421 tests, 1 skipped, 6 incomplete, 3,221 assertions
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- deploy production แล้วผ่าน GitHub Actions run `34450358978`
- ใบขึ้นของแบบตรวจมี/ไม่มีและแก้จำนวนยังเป็นงานถัดไป
# Handoff — 2026-09-10 (Codex transport load sheet)

## Commit
pending

## ทำอะไรไป
- เพิ่ม `transport_load_items` สำหรับใบขึ้นของ ผูกกับรายการสินค้าในใบจอง พร้อมสถานะมีครบ/มีบางส่วน/ไม่มี และจำนวนขึ้นรถจริง
- เพิ่มหน้า `/fleet/load-sheet/{booking}` สำหรับตรวจ แก้จำนวน และพิมพ์ใบส่งของ
- เพิ่ม endpoint บันทึกใบขึ้นของและป้องกันจำนวนส่งเกินจำนวนในใบจอง
- เพิ่ม migration table ใบขึ้นของในรายการ reset transactions

## ทดสอบไปแล้วแค่ไหน
- `php artisan test --compact` ผ่าน 421 tests, 1 skipped, 6 incomplete, 3,226 assertions
- `php artisan test tests/Feature/ErpResetTransactionsTest.php --compact` ผ่าน 8 tests / 40 assertions
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้ deploy production รอบนี้
- ยังไม่ได้บังคับให้สถานะขึ้นรถต้องผ่านการบันทึกใบขึ้นของครบทุกบรรทัด; ควรเพิ่มเป็น policy ก่อนเปิดใช้งานจริง
# Handoff — 2026-09-10 (Codex transport flow guard)

## Commit
pending

## ทำอะไรไป
- เพิ่มการตรวจลำดับสถานะขนส่ง ไม่ให้ข้ามจากใบจองไปส่งสำเร็จโดยตรง
- บังคับให้บันทึกใบขึ้นของครบก่อนเปลี่ยนเป็นขึ้นรถ
- บังคับสินค้าที่ระบุว่าไม่มีต้องมีจำนวนขึ้นรถเป็นศูนย์
- ป้องกันจำนวนขึ้นรถเกินจำนวนในใบจอง

## ทดสอบไปแล้วแค่ไหน
- `php artisan test --compact` ผ่าน 421 tests, 1 skipped, 6 incomplete, 3,226 assertions

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้ deploy production รอบนี้
- การตัดสต๊อกเกิดตอนแปลงใบจองเป็นใบขายตาม flow เดิม จึงไม่ตัดซ้ำตอนใบขึ้นของ
# Handoff — 2026-09-10 (Codex access revocation)

## Commit
pending

## ทำอะไรไป
- แก้การแก้ไขผู้ใช้ให้ถอนสิทธิ์สาขาที่เอาออกจากฟอร์มจริง โดยปิด `user_branch_roles` และกำหนดวันสิ้นสุด
- ปรับคำอธิบายหน้า Users ให้ชัดว่าสาขาที่เอาออกจะถูกปิดสิทธิ์
- เพิ่มเทสต์ยืนยันการถอนสิทธิ์สาขาเสริม

## ทดสอบไปแล้วแค่ไหน
- `php artisan test --compact` ผ่าน 422 tests, 1 skipped, 6 incomplete, 3,230 assertions
- UserManagementTest ผ่าน 9 tests / 59 assertions
- `php artisan view:cache` และ `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้ deploy production รอบนี้
- สิทธิ์ระดับ role และ branch access มีอยู่แล้ว; ควรทำ UAT ด้วยบัญชีจริงของแต่ละแผนกก่อนเปิดใช้งานเต็มรูปแบบ
# Handoff — 2026-09-10 (Codex reset transport dependency)

## Commit
pending

## ทำอะไรไป
- แก้คำสั่ง reset ให้ลบ `transport_jobs` พร้อมเอกสารที่อ้างถึง ไม่ทิ้ง foreign key ข้าม whitelist
- ยืนยันว่าคำสั่ง production รอบแรก rollback และไม่มีข้อมูลถูกลบ

## ทดสอบไปแล้วแค่ไหน
- `ErpResetTransactionsTest` ผ่าน 8 tests / 40 assertions
- `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- ต้อง deploy commit นี้ก่อนจึงจะรันล้าง production จริงได้
- backup production เดิม `erp-db-20260910-152534.sql.gz` ยังพร้อมกู้คืน
# Handoff — 2026-09-10 (Production transaction reset)

## Commit
`2704379`

## ทำอะไรไป
- แก้และ deploy คำสั่ง reset ให้ลบ `transport_jobs` พร้อมเอกสารที่อ้างถึง
- สำรอง production ก่อนล้าง: `erp-db-20260910-152534.sql.gz` checksum ผ่าน
- ล้างธุรกรรม production ตามที่ยืนยัน: 977 แถวจาก 74 ตาราง และตั้ง `stock_balances` 2,527 แถวเป็นศูนย์

## ทดสอบไปแล้วแค่ไหน
- Production `erp:health` ผ่าน database, migration, backup, sales-GL, storage และ queue
- หลังล้าง: products 5,280, users 114, employees 107, documents 0, receipts 0, transport_jobs 0

## ความเสี่ยง/งานถัดไป
- ข้อมูลธุรกรรมเดิมกู้ได้จาก backup ที่ระบุเท่านั้น
- ลูกค้า สาขา สิทธิ์ และข้อมูลระบบยังคงอยู่เพื่อให้ระบบทำงานได้
# Handoff - 2026-09-19 (document approval lifecycle foundation)
- Commit: `038118d`
- ทำอะไร: เพิ่มคอลัมน์และ model relations สำหรับส่งตรวจ/อนุมัติเอกสาร, เพิ่ม `DocumentLifecycleService` และ endpoint submit/approve/reject พร้อมกันผู้ส่งอนุมัติเอกสารตัวเองไม่ได้; migration รองรับ SQLite view `sales_postings` และ PostgreSQL
- ทดสอบ: `php artisan test tests/Feature/ErpStructuralGapsTest.php` ผ่าน 7 tests / 26 assertions (ยังมี incomplete 6 รายการตามช่องว่างที่ประกาศไว้); `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่มี UI ปุ่มในแต่ละหน้าเอกสาร และ service การสร้างใบขายเดิมยังสร้างเป็น `active` ทันที จึงยังไม่ถือว่า approval flow เสร็จสมบูรณ์; ยังไม่ deploy production
- งานถัดไป: ผูกปุ่ม/หน้าจอเอกสารกับ lifecycle และกำหนดกติกาการตัด stock/ลง GL ก่อนเปิดใช้จริง
# Handoff - 2026-09-19 (document lifecycle UI)
- Commit: `82df0a4`
- ทำอะไร: เพิ่มปุ่มส่งตรวจ/อนุมัติ/ตีกลับในหน้ารายละเอียดใบขายและใบขายสด เชื่อม endpoint lifecycle และแสดงสถานะ/เหตุผลการอนุมัติ
- ทดสอบ: `php artisan view:cache` ผ่าน; `php artisan test tests/Feature/ErpStructuralGapsTest.php` ผ่าน 7 tests / 26 assertions; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่เปิดให้ service สร้างใบขายเป็น draft เพราะต้องกำหนดกติกาตัดสต๊อก/GL และทดสอบกับ flow POS ก่อน; ยังไม่ deploy รอบนี้
- งานถัดไป: เพิ่ม feature tests ของ lifecycle และกำหนด transition สำหรับเอกสารแต่ละประเภทก่อนเปิดใช้งานจริง

# Handoff - 2026-09-19 (POS seller selection without PIN)
- Commit: `9e2a511`
- ทำอะไร: เปลี่ยน POS Python จากหน้าล็อกอิน/PIN เป็นเลือกชื่อคนขายอย่างเดียว แล้วเปิดกะ → ขาย → ปิดกะได้ตาม flow เดิม; online ผูกชื่อกับ Device Token และ offline ใช้รายชื่อที่ sync ไว้; ตั้ง audit passwordless เป็น `cashier_selected`; คง Local IT PIN ไว้เฉพาะการตั้งค่าเครื่อง
- ทดสอบ: Python POS `python3 -m unittest discover -s tests` ผ่าน 174 tests; Laravel `php artisan test --compact` ผ่าน 422 tests, 1 skipped, 6 incomplete, 3,241 assertions; focused POS identity/device 19 tests / 51 assertions; Python AST syntax check และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: Mac เครื่องนี้ไม่มี PySide6/PyInstaller จึงสร้าง Windows `.exe` ในเครื่องไม่ได้; GitHub Actions run `35429997668` ผ่านครบและสร้าง artifact `PopCentral-POS-UAT-0.1.0-dev` แล้ว; production ต้องเปิดโหมดด้วย `php artisan pos:passwordless enable` ก่อน และต้องทำ Windows/hardware UAT จริง
- Deploy: ยังไม่ deploy ERP และยังไม่เปลี่ยนค่า production
- งานถัดไป: push commit นี้และ commit handoff, รอ/ตรวจ GitHub Actions Windows installer, จากนั้นติดตั้ง UAT แล้วทดสอบเลือกชื่อคนขาย เปิดกะ ขายเงินสด 1 ใบ ปิดกะ และตรวจ receipt/ยอด ERP

# Handoff - 2026-09-19 (POS passwordless production deploy)
- Commit: `63d37eb`
- ทำอะไร: deploy POS รุ่นเลือกชื่อคนขายโดยไม่ใช้ login/PIN ไป production ผ่าน GitHub Actions run `35430375079`; อัปโหลด release, ติดตั้ง dependencies, migrate, clear/cache Laravel และนำระบบกลับ live
- ผลตรวจ production: `erp:health` ผ่าน database, migration, backup, sales-GL, storage และ queue; migration เป็นปัจจุบัน และ workflow test/build ผ่าน
- ยังไม่เปลี่ยนค่า production setting `pos_passwordless_login`; ต้องรัน `php artisan pos:passwordless enable` บน production ก่อนใช้งาน flow เลือกชื่อแบบไม่ใช้ PIN
- งานถัดไป: เปิด setting ตามคำสั่งเจ้าของระบบ แล้วทำ Windows/hardware UAT: เลือกชื่อคนขาย → เปิดกะ → ขายเงินสด 1 ใบ → ปิดกะ → ตรวจ receipt/ยอด ERP

# Handoff - 2026-09-19 (POS installer published on web)
- Commit/source: `main` หลัง `ab439c7`
- ทำอะไร: สร้างและอัปโหลด Windows POS รุ่นใหม่ผ่าน GitHub Actions run `35431977569`; เว็บเลือกไฟล์ `PopCentral-POS-UAT-0.6.17-setup.exe` รุ่นใหม่แล้ว ขนาด 174,653,534 ไบต์
- ตรวจจริง: controller production เลือกไฟล์ `0.6.17`; `https://popstarcenter.com/download/python-pos` ตอบ HTTP 200 และ Content-Type เป็น Windows executable
- หมายเหตุ: เดิม publish job รายงานล้มเหลวเฉพาะ health-check เพราะใช้ HTTP raw IP ซึ่ง Nginx ปฏิเสธ; ปรับ workflow ให้ตรวจโดเมน HTTPS จริงแล้ว
- งานถัดไป: ทดสอบดาวน์โหลด/ติดตั้งบน Windows และเปิด `pos_passwordless_login` ด้วย `php artisan pos:passwordless enable` ก่อน UAT flow เลือกชื่อคนขาย

# Handoff - 2026-09-19 (portal and POS entry-point)
- Commit: pending
- ทำอะไร: ปรับหน้า `popstarcenter.com` ให้เป็นศูนย์รวมระบบมาตรฐาน และเปลี่ยนการ์ด POS เป็นลิงก์ดาวน์โหลด PopCentral POS Python สำหรับเครื่องแคชเชียร์ แทนการอ้างถึง Web POS ที่ไม่มีใช้งานจริง; เมื่อเข้า root ผ่าน `pos.popstarcenter.com` ให้ redirect ไปหน้าดาวน์โหลด POS
- ทดสอบ: `php artisan view:cache` ผ่าน; route list ยืนยัน root route; `php artisan test tests/Feature/AppLauncherTest.php --compact` ผ่าน 8 tests / 38 assertions; `git diff --check` ผ่าน
- Deploy: ยังไม่ deploy production รอบนี้ รอคำสั่ง deploy โดยตรง
- งานถัดไป: หลังเจ้าของยืนยัน deploy ให้ backup production แล้ว deployเฉพาะ `routes/web.php` และ `resources/views/portal.blade.php`, clear/cache และรัน `erp:health`; ตรวจลิงก์ดาวน์โหลดบนโดเมนจริง

# Handoff - 2026-09-20 (public portal and passwordless POS live)
- Commit: `af876fc`
- ทำอะไร: deploy public portal/POS download entry และแก้ smoke test ให้ root public portal ไม่คาดหวัง redirect ไป login; หน้าเว็บแยก POS download ออกจากการ์ดและลบ JetTime HR แล้ว
- Deploy: GitHub Actions run `35434385619` ผ่านครบ; production migration/cache/health ผ่าน
- Production setting: รัน `php artisan pos:passwordless enable` แล้ว ตรวจค่า `pos_passwordless_login` ได้ `1`; การเลือกชื่อคนขายไม่ต้องใช้ PIN และยังจำกัดตาม Device Token กับสาขา
- ทดสอบ: Laravel `php artisan test --compact` ผ่าน 422 tests, 1 skipped, 6 incomplete, 3,241 assertions; ตรวจ live `popstarcenter.com` พบ POS download bar และไม่พบ JetTime HR; download endpoint ตอบ HTTP 200
- ความเสี่ยง/งานถัดไป: ต้องทำ Windows/hardware UAT จริง: เลือกชื่อคนขาย → เปิดกะ → ขายเงินสด 1 ใบ → พิมพ์ใบเสร็จ 80 มม. → ปิดกะ → ตรวจ receipt/ยอด ERP

# Handoff - 2026-09-20 (browser POS prototype)
- Commit: `6e25698`
- ทำอะไร: เปลี่ยน `pos.popstarcenter.com` จากหน้าดาวน์โหลดเป็นหน้า Web POS สาธารณะสำหรับเครื่องที่มี Device Token; ใช้ API POS เดิมสำหรับ ping, เลือกคนขายแบบไม่ใช้ login/PIN, เปิดกะ, โหลดสินค้า, ขายเงินสดหรือโอน, ออกใบเสร็จ และปิดกะ; เพิ่มปุ่มตั้งค่า Token และพิมพ์ใบเสร็จ thermal 80 มม.
- ทดสอบ: `php artisan test --compact` ผ่าน 423 tests, 1 skipped, 6 incomplete, 3,248 assertions; `php artisan view:cache`; `php artisan test tests/Feature/PosBrowserTest.php tests/Feature/PrintablePageSizeTest.php`; `git diff --check`; `php artisan erp:health` เชื่อมฐานข้อมูล/ขาย-GL/storage/queue ผ่าน แต่รายงาน migration ค้าง 6 รายการและยังไม่พบ backup ตามสถานะเดิมของเครื่องพัฒนา
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ยิงขายจริงจากเบราว์เซอร์ด้วย Device Token จริง; ต้องใช้ Token ที่ผูกเครื่อง/สาขาและมีสิทธิ์ POS, หน้าเว็บเป็น online-only ไม่มี offline queue; ยังไม่ได้ deploy production
- Deploy: ยังไม่ deploy รอคำสั่งเจ้าของโดยตรง
- งานถัดไป: push commit แล้ว หากสั่ง deploy ให้ backup production, ส่ง `routes/web.php`, `resources/views/pos/browser.blade.php`, test และ handoff, clear/cache, รัน health และตรวจ `pos.popstarcenter.com`

# Handoff - 2026-09-20 (browser POS production deploy)
- Commit/source: `bc2c5fb`
- Deploy: สำรอง production ที่ `storage/app/backups/erp-db-20260920-144250.sql.gz`; ส่ง `routes/web.php` และ `resources/views/pos/browser.blade.php` ขึ้น `/var/www/jeterp` แบบ dry-run ก่อนและไม่ใช้ `--delete`; clear/cache Laravel และตรวจ `erp:health` ผ่านครบ
- ตรวจ live: `https://pos.popstarcenter.com/` ตอบ HTTP 200 และแสดง `PopCentral Web POS`; `/api/pos/ping` เมื่อไม่ส่ง Device Token ตอบ HTTP 401 ตามที่ควรเป็น
- หมายเหตุ: Web POS พร้อมใช้งานแบบ online-only; ต้องใส่ Device Token ที่ผูกเครื่อง/สาขาเพื่อเลือกคนขายและทำรายการจริง; ยังไม่ได้ยิงขายจริงด้วย token ของสาขา

# Handoff - 2026-09-20 (activate Warin web POS user)
- ทำอะไร: สำรอง production ที่ `storage/app/backups/erp-db-20260920-145810.sql.gz`; เปิดใช้งาน User POS เดิมของสาขาวาริน (user id 4) และเปลี่ยน username จาก `pos0002` เป็น `warin`; คง role `CASHIER`, สิทธิ์ `pos.sell`, โปรไฟล์คนขาย และ Device Token/อุปกรณ์เดิมไว้ ไม่ตั้งรหัสผ่าน/PIN และไม่ออก Token ใหม่
- ตรวจผล: อุปกรณ์ POS id 3 และ 9 ยัง active และผูกกับ `warin`; `erp:health` production ผ่านครบ
- งานถัดไป: refresh `https://pos.popstarcenter.com`, ใช้ Device Token เดิมของเครื่องวาริน แล้วเลือกชื่อคนขายเพื่อเปิดกะ; ยังต้องทดสอบขายจริง 1 บิลก่อนใช้งานเต็มรูปแบบ

# Handoff - 2026-09-20 (compact Web POS context bar)
- ทำอะไร: ลดพื้นที่แถบสาขา/เครื่อง/กะ/คนขายและทำรายชื่อคนขายเป็นแถบสั้น; ขยายพื้นที่ catalog และรายการขายให้เน้นข้อมูลการขายมากขึ้น; คงปุ่มตั้งค่าไว้เล็กที่มุมขวาและคงใบเสร็จ 80 มม.
- ทดสอบ: `php artisan view:cache`; `php artisan test --compact tests/Feature/PosBrowserTest.php tests/Feature/PrintablePageSizeTest.php` ผ่าน 4 tests / 10 assertions; `git diff --check`
- Deploy: ยังไม่ deploy รอบนี้
- งานถัดไป: หากสั่ง deploy ให้ส่ง `resources/views/pos/browser.blade.php`, clear/cache และตรวจภาพจริงบน `pos.popstarcenter.com`

# Handoff - 2026-09-20 (SeniorSoft-inspired selling UI)
- ทำอะไร: ปรับ Web POS และ Python POS ให้ใช้ภาษาหน้าขายเดียวกันแบบเครื่องแคชเชียร์: แถบหัวสีน้ำเงินเข้ม, พื้นที่สินค้า/ปุ่มสัมผัสเด่น, บิลแยกด้านขวา, ยอดรวมและปุ่มรับชำระเด่น, ข้อมูลคนขาย/ตั้งค่าเป็นข้อมูลรองขนาดเล็ก; เพิ่มหัวข้อสินค้าและคำแนะนำการแตะสินค้าใน Python POS โดยไม่เปลี่ยน business logic
- ทดสอบ: `PYTHONPATH=apps/pos-python python3 -m unittest discover -s apps/pos-python/tests` ผ่าน 174 tests; `php artisan test --compact` ผ่าน 423 tests, 1 skipped, 6 incomplete, 3,248 assertions; `php artisan view:cache`; `git diff --check`
- ขอบเขต: ใช้แบรนด์ PopCentral และโค้ดของโครงการเอง โดยนำแนวทาง workflow/การจัดวางของ POS เครื่องแคชเชียร์มาเป็นแรงบันดาลใจ ไม่ได้นำโลโก้หรือ asset ของ SeniorSoft มาใช้
- Deploy: ยังไม่ deploy รอบนี้ รอคำสั่ง `deploy` โดยตรง
- งานถัดไป: push commit นี้; หากสั่ง deploy ให้ส่ง view Web POS และ source/build Python POS ตาม workflow แล้วตรวจภาพจริงบน `pos.popstarcenter.com` และเครื่อง POS

# Handoff - 2026-09-20 (SeniorSoft-inspired POS UI production deploy)
- Commit/source: `6056832`
- Deploy: GitHub Actions run `35501050060` production ผ่านครบทั้ง Laravel test, frontend build, upload release และ `scripts/deploy.sh`
- ตรวจ live: `https://pos.popstarcenter.com/` ตอบ HTTP 200 และมี Web POS รุ่นใหม่; `/api/pos/ping` เมื่อไม่ส่ง Device Token ตอบ HTTP 401 ตามที่ควรเป็น
- Python build: GitHub Actions run `35500582391` สร้าง Windows executable/installer และ upload artifact สำเร็จ; ยังไม่ publish installer ทับลิงก์ดาวน์โหลด production
- งานถัดไป: ใช้ Device Token ของเครื่องจริงเพื่อทดสอบเลือกคนขาย → เปิดกะ → ขาย → พิมพ์ใบเสร็จ 80 มม. → ปิดกะ; ตรวจภาพบนจอ POS จริง

# Handoff - 2026-09-20 (bounded Web POS product loading)
- ทำอะไร: เอา `all=1` ออกจาก Web POS; หน้าแรกโหลดสินค้าไม่เกิน 100 รายการตาม API limit และช่องค้นหาจะเรียกค้น server-side ตามชื่อ/SKU/บาร์โค้ด พร้อม debounce และกันผลลัพธ์จาก request เก่าทับผลใหม่
- ทดสอบ: `php artisan view:cache`; `php artisan test --compact tests/Feature/PosBrowserTest.php tests/Feature/PrintablePageSizeTest.php` ผ่าน 4 tests / 13 assertions; `git diff --check`
- Deploy: ยังไม่ deploy รอบนี้ รอคำสั่งเจ้าของระบบ
- งานถัดไป: push commit นี้แล้ว deploy view Web POS เมื่อได้รับคำสั่ง; ตรวจว่าหน้า live โหลดไม่เกิน 100 รายการแรกและค้นหาสินค้ารหัสที่อยู่นอกชุดแรกได้

# Handoff - 2026-09-20 (bounded Web POS product loading production deploy)
- Commit/source: `1f064bd`
- Deploy: GitHub Actions run `35502019720` production ผ่านครบทั้ง Laravel test, frontend build, upload release และ `scripts/deploy.sh`
- ตรวจ live: `https://pos.popstarcenter.com/` มีข้อความ `โหลดทีละ 100 รายการ · ค้นหาเพิ่มได้`, มี `URLSearchParams` สำหรับค้นหา server-side และไม่พบ `all=1`; `/api/pos/ping` ไม่ส่ง token ตอบ HTTP 401
- งานถัดไป: ทดสอบด้วย Device Token จริง โดยค้นหาสินค้าที่อยู่นอก 100 รายการแรก แล้วเลือกขาย 1 รายการเพื่อยืนยันผลลัพธ์จาก API และ flow ขายจริง

# Handoff - 2026-09-20 (single-screen POS selling layout)
- ทำอะไร: ปรับ Web POS ให้หน้าขายอยู่ใน viewport เดียวบน desktop; ย่อ summary สาขา/เครื่อง/คนขาย/กะและ seller bar, ล็อกความสูง workspace, ให้ scroll เฉพาะ product grid/cart list และตรึงยอดรวมกับปุ่มรับชำระไว้ด้านล่างของบิล; ปรับ Python POS ให้ header/ยอดรวม/numpad/ปุ่มตั้งค่าใช้พื้นที่กะทัดรัดแบบเดียวกัน
- ทดสอบ: Python UI style 23 tests; Python ทั้งชุด 174 tests; `php artisan view:cache`; `php artisan test --compact tests/Feature/PosBrowserTest.php tests/Feature/PrintablePageSizeTest.php` ผ่าน 4 tests / 13 assertions; `git diff --check`
- Deploy: ยังไม่ deploy รอบนี้ รอคำสั่งเจ้าของระบบ
- งานถัดไป: push และ build Python installer; เมื่อสั่ง deploy ให้ตรวจภาพ live บนจอ 1366x768/1440x900 ว่าปุ่มรับชำระอยู่ในจอโดยไม่ต้องเลื่อนหน้า

# Handoff - 2026-09-20 (single-screen POS selling layout production deploy)
- Commit/source: `9bec2d3`
- Deploy: GitHub Actions run `35511324665` production ผ่านครบทั้ง Laravel test, frontend build, upload release และ `scripts/deploy.sh`
- ตรวจภาพ live: เปิด Web POS ใน Chrome viewport 1440x810 หลังเลือกคนขายแล้ว เห็นแถบข้อมูลย่อ, grid สินค้า, รายการขาย, ยอดรวม และปุ่ม `รับชำระ`/`ปิดกะ` ครบในจอเดียว; scroll อยู่เฉพาะรายการด้านใน
- หมายเหตุ: ภาพแคปจากหน้า live อยู่ในผลการตรวจของงานนี้; Python source อยู่ใน commit ก่อนหน้าและ Windows installer build ผ่านแล้ว แต่ยังไม่ได้ publish installer ใหม่ทับลิงก์ดาวน์โหลด production
- งานถัดไป: UAT ด้วย Device Token/เครื่อง POS จริง โดยเพิ่มสินค้า 1 รายการ ตรวจปุ่มรับชำระและพิมพ์ใบเสร็จ 80 มม.; ตรวจ Python installer บน Windows จริง

# Handoff - 2026-09-20 (POS QR, discount scan, and touch layout)
- Commit/source: `97b9874`
- ทำอะไร: เพิ่ม API ตรวจสอบบัตรส่วนลดสำหรับ Web POS ผ่าน Device Token; เพิ่มช่องสแกน/พิมพ์รหัสบัตรส่วนลดในตะกร้าและส่งส่วนลดไป checkout อย่างปลอดภัย; เพิ่ม QR PromptPay แบบยอดตามบิลในหน้ารับชำระ; ขยายฝั่งสินค้าและทำการ์ด/ปุ่มสินค้าและปุ่มปรับจำนวนให้เหมาะกับการแตะ; ปรับ Python POS ให้ฝั่งสินค้าใหญ่ขึ้น การ์ดสูง/กดง่ายขึ้น และคง QR ในหน้าชำระเงินเดิม
- ทดสอบ: `php artisan test` ผ่าน 424 tests (423 passed, 1 skipped, 6 incomplete); `PYTHONPATH=apps/pos-python python3 -m unittest discover -s apps/pos-python/tests -p 'test_*.py'` ผ่าน 174 tests; `php artisan view:cache`; ตรวจ syntax JavaScript และ `git diff --check` ผ่าน
- Deploy: ยังไม่ deploy production; push `main` แล้ว รอคำสั่ง `deploy` โดยตรง
- ความเสี่ยง/งานถัดไป: ต้องตรวจ QR กับบัญชี PromptPay ที่ตั้งค่าไว้จริง และยิงบัตรส่วนลด/ขาย 1 บิลบน Web POS ด้วย Device Token จริง; Python installer ยังต้อง build/publish รุ่นที่มี layout นี้ก่อนใช้งานบน Windows

# Handoff - 2026-09-20 (POS QR, discount scan, and touch layout production deploy)
- Commit/source: `a1d21af` (รวมโค้ด POS จาก `97b9874`)
- Deploy: GitHub Actions run `35520214673` ผ่านครบใน production; test 56 วินาที, deploy 29 วินาที, รวม 1 นาที 32 วินาที; workflow แสดงสถานะ `Success`
- ตรวจ live: `https://pos.popstarcenter.com/` โหลดได้หลังเลือกคนขายสาขาวาริน; พบช่อง `ส่วนลดบัตร / สแกนบาร์โค้ด` และปุ่ม `ใช้บัตร`; เปิดหน้ารับชำระและเลือก `โอนเงิน / QR` พบ QR PromptPay พร้อมยอด ฿15.00 และชื่อบัญชี `เจษฎา พลแสน`
- ความปลอดภัยการตรวจ: ไม่ได้กดออกใบเสร็จและไม่เกิดการขายจริง; ปิดหน้าทดสอบและล้างรายการกลับเป็นว่างแล้ว
- งานถัดไป: UAT ด้วยบัตรส่วนลดจริงและขายจริง 1 บิลบนเครื่องสาขาวาริน; Python installer รุ่น layout นี้ยังต้อง build/publish ทับลิงก์ดาวน์โหลด production หากต้องการแจกเวอร์ชันใหม่

# Handoff - 2026-09-20 (three-row product catalog and wider sale list)
- ทำอะไร: ปรับ Web POS desktop ให้ catalog แสดงสินค้าเป็น 3 แถวใหญ่ในพื้นที่ที่เห็นทันที และให้สินค้านอก 3 แถวเลื่อนภายในกรอบเดิม; ขยายฝั่ง `รายการขาย` เป็นสัดส่วนประมาณ 40% ของพื้นที่ พร้อมเพิ่มขนาดการ์ดสินค้า/ตัวอักษรราคา; responsive mobile ยังคงไหลตามหน้าเดิม
- ทดสอบ: `php artisan test` ผ่าน 424 tests (423 passed, 1 skipped, 6 incomplete); `php artisan view:cache`; `git diff --check`
- Deploy: ยังไม่ deploy production; ต้องรอคำสั่ง `deploy` โดยตรง
- งานถัดไป: ตรวจภาพจริงที่ viewport POS 1366x768/1440x900 แล้ว deploy เมื่อเจ้าของยืนยัน

# Handoff - 2026-09-20 (three-row product catalog and wider sale list production deploy)
- Commit/source: `e67f320`
- Deploy: GitHub Actions run `35522011991` production ผ่านครบ; test 55 วินาที, deploy 29 วินาที, รวม 1 นาที 30 วินาที; สถานะ `Success`
- ตรวจ live: รีโหลด `https://pos.popstarcenter.com/` และเลือกคนขายสาขาวารินแล้ว พบ catalog ใช้กรอบ 3 แถวพร้อม scroll ภายใน และฝั่ง `รายการขาย` กว้างขึ้นประมาณ 40% ของพื้นที่ขาย; ช่องส่วนลดและปุ่มรับชำระยังอยู่ครบ
- หมายเหตุ: ใน viewport ความสูงต่ำมาก แถวที่สามอาจถูกตัดบางส่วนตามพื้นที่จริง แต่จะเลื่อนต่อได้ภายในกรอบสินค้า; layout desktop เป้าหมายคือ 3 แถวในจอ POS มาตรฐาน
- งานถัดไป: ตรวจบนจอเครื่อง POS จริงที่ความละเอียดใช้งานประจำ และพิจารณาปรับ breakpoint หากมีเครื่องจอเตี้ยกว่ามาตรฐาน

# Handoff - 2026-09-20 (compact POS context and settings)
- ทำอะไร: ย้ายข้อมูลสาขา/หมายเลขเครื่อง/คนขาย/กะไปไว้ในแถบด้านบนแบบกะทัดรัด; ย้ายการเลือกคนขายและปุ่มเปิด/ปิดกะเข้าเมนูฟันเฟือง; ปรับพื้นที่ขายเป็น 55% สินค้า / 45% รายการขาย; บีบการ์ดสินค้าและจำกัดชื่อสินค้า 2 บรรทัดเพื่อป้องกันการทับซ้อน โดยยังคง 3 แถวบน desktop
- ทดสอบ: `php artisan test` ผ่าน 424 tests (423 passed, 1 skipped, 6 incomplete); `php artisan view:cache`; `git diff --check`
- Deploy: ยังไม่ deploy production; push source แล้ว รอคำสั่ง `deploy` โดยตรง
- งานถัดไป: ตรวจภาพ live หลัง deploy ที่ viewport POS จริง และยืนยันว่าการเลือกคนขาย/เปิด-ปิดกะจากเมนูฟันเฟืองทำงานครบ

# Handoff - 2026-09-20 (compact POS context and settings production deploy)
- Commit/source: `56f401f`
- Deploy: GitHub Actions run `35522602336` production ผ่านครบทั้ง Laravel test, frontend build, upload release และ `scripts/deploy.sh`; สถานะ `Success`
- ตรวจ live: `https://pos.popstarcenter.com/` ตอบ HTTP 200 และ HTML production มี `topContext`, `settingsShiftButton`, สัดส่วน `55fr`/`45fr` และ product grid 3 แถวตาม release ใหม่; ไม่พบ `sellerPanel` เดิม
- งานถัดไป: ทดสอบด้วย Device Token จริงบนจอ POS โดยเลือกคนขาย/เปิดกะจากเมนูฟันเฟือง และตรวจภาพว่าการ์ดสินค้าไม่ทับซ้อน

# Handoff - 2026-09-21 (fix collapsed Web POS product cards)
- ทำอะไร: แก้ CSS product grid ที่ทำให้แถวสินค้าจำนวนมากถูกย่อจนข้อความซ้อน/อ่านไม่ได้; ล็อก 3 แถวแรกให้มีความสูงขั้นต่ำ 124px, แถวถัดไปไม่น้อยกว่า 124px และให้เลื่อนภายในกรอบสินค้าแทนการบีบการ์ด
- ทดสอบ: `php artisan test` ผ่าน 424 tests (423 passed, 1 skipped, 6 incomplete); `php artisan view:cache`; `git diff --check`
- Deploy: ยังไม่ deploy production; push source แล้ว รอคำสั่ง `deploy`
- งานถัดไป: ตรวจภาพ live หลัง deploy ที่จอ POS จริงว่าชื่อสินค้า/ราคา/สต๊อกแสดงครบโดยไม่ซ้อนกัน

# Handoff - 2026-09-21 (fix collapsed Web POS product cards production deploy)
- Commit/source: `6e8dffa`
- Deploy: GitHub Actions run `35555496230` production ผ่านครบทั้ง Laravel test, frontend build, upload release และ `scripts/deploy.sh`; สถานะ `Success`
- ตรวจ live: `https://pos.popstarcenter.com/` ตอบ HTTP 200 และ HTML production มี `repeat(3, minmax(124px, 1fr))` กับ `grid-auto-rows: minmax(124px, auto)`; ไม่พบ CSS เดิมที่ทำให้แถวสินค้ายุบเป็นแถบบาง
- งานถัดไป: รีเฟรชหน้า POS แล้วเลือกคนขายเพื่อยืนยันภาพการ์ดสินค้า 3 แถวบนเครื่องจริง

# Handoff - 2026-09-21 (manual weight entry for Web POS)
- ทำอะไร: เพิ่มหน้ากรอกน้ำหนักสำหรับสินค้าที่ API ระบุ `is_scale`; กดการ์ดสินค้าชั่งจะกรอกน้ำหนักเป็นกิโลกรัมและเห็นยอดคำนวณทันที, เพิ่มน้ำหนักเข้าบิลได้, แก้ไขน้ำหนักจากรายการขายได้ และสินค้าปกติยังใช้ปุ่มจำนวนเดิม
- ความถูกต้อง: checkout เดิมรองรับ `qty` แบบทศนิยมและ server pricing guard คำนวณยอดจากราคาต่อหน่วยฐาน; เพิ่มเทสต์ยืนยันน้ำหนัก `0.25` ที่ราคา 100 บาทคำนวณเป็น 25 บาท
- ทดสอบ: `php artisan test` ผ่าน 425 tests (424 passed, 1 skipped, 6 incomplete); `php artisan view:cache`; `node --check` inline Web POS JavaScript; `git diff --check`
- Deploy: ยังไม่ deploy production; push source แล้ว รอคำสั่ง `deploy`
- งานถัดไป: ตรวจบนหน้า live ด้วยสินค้าชั่งจริง เช่นค้นหา SKU/PLU แล้วกรอก 0.250 กก. ก่อนขายจริง

# Handoff - 2026-09-21 (manual weight entry for Web POS production deploy)
- Commit/source: `c616a7c`
- Deploy: GitHub Actions run `35558291161` production ผ่านครบทั้ง Laravel test, frontend build, upload release และ `scripts/deploy.sh`; สถานะ `Success`
- ตรวจ live: `https://pos.popstarcenter.com/` ตอบ HTTP 200 และ HTML production มี `weightModal`, `weightInput`, `confirmWeight`, `แก้น้ำหนัก` และ `is_scale`
- งานถัดไป: ค้นหาสินค้าชั่งจริงบนหน้า POS กดการ์ด กรอก `0.250` กก. ตรวจยอด แล้วทดสอบขายจริงตามขั้นตอน UAT

# Handoff - 2026-09-21 (scan versus manual quantity/weight flow)
- ทำอะไร: แยก Web POS เป็น 2 โฟลว์ชัดเจน — สแกนบาร์โค้ดแล้วเพิ่มเข้าบิลอัตโนมัติ, ฉลากเครื่องชั่งคำนวณน้ำหนักจากยอดที่ฝังในฉลาก, ส่วนการกดการ์ดสินค้าเองเปิดกรอกจำนวนหรือกรอกน้ำหนักตามชนิดสินค้า; เพิ่ม endpoint `POST /api/pos/scan` และปรับ Python POS ให้แตะการ์ดแล้วถามจำนวน/น้ำหนักเหมือนกัน
- ทดสอบ: `php artisan test --compact` ผ่าน 427 tests (426 passed, 1 skipped, 6 incomplete); `php artisan view:cache`; `node --check` inline Web POS JavaScript; Python POS `python3 -m unittest discover -s tests` ผ่าน 174 tests; ตรวจ AST Python และ `git diff --check`
- Deploy: ยังไม่ deploy production; รอคำสั่ง `deploy` โดยตรง
- ความเสี่ยง/งานถัดไป: ต้องทดสอบสแกนบาร์โค้ดมาตรฐานและฉลากเครื่องชั่งจริงด้วย Device Token/เครื่อง POS จริงก่อนเปิดขายจริง

# Handoff - 2026-09-21 (scan versus manual quantity/weight flow production deploy)
- Commit/source: `4658660`
- Deploy: GitHub Actions run `35561210225` production ผ่านครบทั้ง Laravel test, frontend build, upload release และ `scripts/deploy.sh`; สถานะ `Success`
- ตรวจ live: `https://pos.popstarcenter.com/` ตอบ HTTP 200 และ HTML production มี `quantityModal`, `weightModal`, `scanProduct`, `/scan`, `กรอกจำนวน` และ `กรอกน้ำหนัก`; เรียก `POST /api/pos/scan` โดยไม่มี Device Token ได้ HTTP 401 ตามการป้องกันที่คาดไว้
- งานถัดไป: ทดสอบสแกนบาร์โค้ดมาตรฐาน/ฉลากเครื่องชั่งจริงด้วย Device Token และตรวจขาย 1 บิลบนเครื่อง POS จริง

# Handoff - 2026-09-21 (harden Python POS installer build)
- ทำอะไร: เพิ่ม `--self-check` ให้ executable เปิดตรวจ import และ build metadata โดยไม่เปิดหน้าต่าง, เพิ่ม CI smoke test หลัง PyInstaller, ตรวจว่า Inno Setup สร้าง installer เพียง 1 ไฟล์ที่เป็น Windows executable ขนาดสมเหตุผล และเขียน `build_info.py` เป็น UTF-8 แบบไม่มี BOM อย่างแน่นอน
- แก้สาเหตุ publish ที่ทำให้ดูเหมือน build พัง: ค่าเริ่มต้นของ `scripts/publish-pos-python.sh` เปลี่ยนจาก raw IP/HTTP เป็น `https://popstarcenter.com`; log เดิมพบว่าไฟล์ถูกอัปโหลดแล้ว แต่ health-check ไปโฮสต์ผิดจึงได้ 404
- ทดสอบ: Python POS `python3 -m unittest discover -s apps/pos-python/tests` ผ่าน 175 tests; packaged-entrypoint self-check ผ่านในเครื่อง dev; `git diff --check`
- Deploy: ยังไม่ publish installer รุ่นใหม่และยังไม่ deploy production; เปลี่ยนเฉพาะ pipeline/สคริปต์ build รอคำสั่งเจ้าของระบบ
- งานถัดไป: สั่ง workflow `Build PopCentral POS UAT for Windows` แบบ `workflow_dispatch` ด้วย version ใหม่เพื่อสร้าง artifact และค่อยเลือก `publish=true` เมื่อต้องการเปลี่ยนลิงก์ดาวน์โหลดจริง

# Handoff - 2026-09-21 (POS Layout Designer ใช้งานจริง — Claude, branch `claude/pos-layout-ui`)

> **ไม่ได้แตะ `main` และไม่ได้ push** งานอยู่บน branch `claude/pos-layout-ui` รอ Codex review/merge
> ไม่ได้ deploy อะไรทั้งสิ้น

## ทำอะไร

- เพิ่ม `app/Support/PosLayout.php` เป็นแหล่งความจริงเดียวของ POS layout
  เดิมค่า default ถูกคัดลอกไว้ 3 ที่ (`SystemSettingController`, `PosController`, `Api\PosApiController`)
  แล้ว clamp ไม่เหมือนกัน — `savePosLayout` clamp `w` เป็น 1-12 แต่ `preview()` clamp เป็น `13 - x`
  หน้า Designer จึงบันทึกค่าหนึ่งแต่หน้าพรีวิวแสดงอีกค่าหนึ่งได้ ตอนนี้ normalize ที่เดียว
- เพิ่มชุดค่า `runtime` ที่ปลอดภัยต่อการรันจริง: `product_width`, `cart_width`, `product_rows`,
  `product_columns`, `density`, `button_size` และ `show_branch/terminal/seller/shift`
  รายละเอียดสัญญาอยู่ที่ `docs/pos-layout-contract.md`
- หน้า POS Designer ใช้งานได้จริง ไม่ใช่แค่พรีวิว: มีแผงตั้งค่า runtime, preview สัดส่วน/จำนวนช่อง/
  ขนาดปุ่มแบบสด, validation ทั้งฝั่งเบราว์เซอร์และเซิร์ฟเวอร์, ปุ่ม **คืนค่าเริ่มต้น** และบอกรุ่นที่ publish อยู่
- Web POS (`pos/browser.blade.php`) เลิก hard-code `55fr/45fr` และ `repeat(3, minmax(124px,1fr))`
  เปลี่ยนเป็นตัวแปร CSS ที่ server render มาจาก layout ที่ publish และทับอีกรอบด้วย
  `config.pos_layout.css` หลัง `/api/pos/ping` สำเร็จ (ฟังก์ชัน `applyPosLayout`)
  ชิปสาขา/เครื่อง/คนขาย/กะ ถูกซ่อนตั้งแต่ HTML ก้อนแรกเมื่อปิดไว้ ไม่ต้องรอ JavaScript
- `/pos/preview` ใช้ตัวแปรชุดเดียวกัน ทำให้ "ดูหน้าที่ Build แล้ว" ตรงกับของจริง
- `/api/pos/ping` ส่ง `runtime`, `layout_version` และ `css` เพิ่มเข้ามา โดย `schema/version/canvas/components`
  เหมือนเดิมทุกประการ — POS Python รุ่นที่ติดตั้งไปแล้วจะข้ามคีย์ใหม่ไปเอง ไม่พัง
- `PosLayout::published()` ถอยไปใช้ค่าเริ่มต้นเมื่ออ่าน AppSetting ไม่ได้ เพื่อไม่ให้หน้าขาย
  บนโดเมน `pos.*` กลายเป็น 500 ตอนฐานข้อมูลมีปัญหา

## ไฟล์ที่แก้

| ไฟล์ | สถานะ |
|---|---|
| `app/Support/PosLayout.php` | ใหม่ |
| `app/Http/Controllers/SystemSettingController.php` | แก้ (validation + reset, เลิกถือ default เอง) |
| `app/Http/Controllers/PosController.php` | แก้ (`preview()` ใช้ PosLayout, เพิ่ม `browser()`) |
| `app/Http/Controllers/Api/PosApiController.php` | แก้ (`publishedPosLayout()` ใช้ PosLayout + css) |
| `routes/web.php` | แก้ (โดเมน `pos.*` เรียก `PosController::browser()`) |
| `resources/views/settings/pos-designer.blade.php` | แก้ (แผง runtime + preview + reset) |
| `resources/views/pos/browser.blade.php` | แก้ (CSS variables + `applyPosLayout`) |
| `resources/views/pos/preview.blade.php` | แก้ (ใช้ตัวแปรเดียวกัน) |
| `tests/Feature/PosBrowserTest.php` | แก้ (assert ตัวแปรแทนค่าที่ฝังไว้) |
| `tests/Feature/PosLayoutDesignerTest.php` | ใหม่ (9 เทสต์) |
| `docs/pos-layout-contract.md` | ใหม่ |

## ทดสอบไปแล้วแค่ไหน

- `php artisan test` → **438 tests, 436 passed, 1 failed, 3357 assertions**
  ตัวที่แดงคือ `FinanceSecurityControlTest::test_operations_page_stays_available_when_a_backup_checksum_is_unreadable`
  ซึ่ง **แดงอยู่ก่อนแล้วตั้งแต่ commit ฐาน `6ab2775`** (รัน baseline ก่อนแก้: 427 tests, 425 passed, 1 failed ตัวเดียวกัน)
  สาเหตุคือสภาพแวดล้อมที่รันเทสต์เป็น root จึงอ่านไฟล์ที่ `chmod 0000` ได้ ข้อความ "อ่าน checksum ไม่ได้" เลยไม่ขึ้น
  ไม่เกี่ยวกับงานรอบนี้ และบนเครื่อง dev ปกติ (ไม่ใช่ root) ควรผ่าน
- `php artisan view:cache` → `Blade templates cached successfully.`
- `git diff --check` → ไม่มี whitespace error
- **ข้อจำกัดที่ต้องรู้**: เครื่องที่รันงานรอบนี้ไม่มี PHP ติดตั้ง จึงรันเทสต์บน PHP 8.4 ในคอนเทนเนอร์แยก
  ไม่ได้รันบน PHP 8.3 (production) หรือ 8.5 (เครื่อง dev) — ไม่ได้ใช้ไวยากรณ์ 8.4+ แต่ควรรันซ้ำก่อน merge

## ยังไม่ได้ทดสอบ / ความเสี่ยง

- ยังไม่ได้เปิดหน้าจริงบนเบราว์เซอร์ ทดสอบเป็น assertion บน HTML ที่ render เท่านั้น
- `repeat(var(--pos-product-columns), ...)` ใช้ได้ในเบราว์เซอร์ปัจจุบันทั้งหมด แต่ควรดูด้วยตาบนเครื่อง POS จริง
- ยังไม่ได้ทดสอบกับ Device Token จริง — เทสต์ ping ใช้ token ที่ออกในเทสต์
- layout เดิมที่ publish ไว้แล้วจะถูก normalize ตอนอ่าน ถ้ามีบล็อกที่ล้นขอบ canvas (`x + w > 13`)
  จะถูกหดให้พอดีตั้งแต่ตอนแสดงผล — ตรงกับที่ `preview()` ทำอยู่เดิม แต่ต่างจากที่ `savePosLayout` เคยเก็บ

## งานฝั่ง Python ที่ยกให้ Codex ทำต่อ (รอบนี้ไม่แตะตามที่สั่ง)

ข้อมูลเดินทางถึงเครื่องแล้ว — `provisioning.py` เก็บ `pos_layout` ทั้งก้อนลง `device_settings`
และ `_cached_layout()` ตรวจแค่ `schema` กับ `components` จึงปล่อย `runtime`/`css` ผ่านมาอยู่แล้ว
**ไม่ต้องแก้ sync** เหลือแค่เอาไปใช้ใน `apps/pos-python/pos_python/ui.py`:

1. `runtime.product_width` / `cart_width` → `QSplitter` ใน `PosWindow.__init__`
   ตอนนี้ล็อก `setMinimumWidth(620/460)` ตายตัว ควรใช้ `splitter.setSizes()` ตามสัดส่วนที่ตั้งไว้
   (`_layout_x()` ยังใช้ตัดสินลำดับซ้าย/ขวาเหมือนเดิมได้)
2. `runtime.product_columns` → `_product_columns_for_width()` ปัจจุบันคำนวณจากความกว้างล้วน
   ควรใช้ค่าที่ตั้งไว้เป็นหลัก แล้วลดลงเฉพาะตอนที่กว้างไม่พอจริงๆ
3. `runtime.product_rows` → ใช้คุม `tile_height` / จำนวนที่โหลดต่อหน้าใน `refresh_products()`
4. `runtime.density` → `contentsMargins`/`setSpacing`/`gap` ที่ตอนนี้ฝังเป็น 14/12/10
5. `runtime.button_size` → ความสูงปุ่มใน `STYLE`
6. `runtime.show_branch/terminal/seller/shift` → ชิปบนแถบบนของหน้าต่าง POS
7. `layout_version` → ตอนนี้ title ใช้ `layout_config.get("version", 1)` เปลี่ยนไปอ่าน
   `layout_version` ก่อนแล้วค่อย fallback เป็น `version` จะตรงกับเลขรุ่นที่แอดมินเห็นในหน้า Designer

ค่าที่ควรใช้แปลงเป็นหน่วย px คือชุดเดียวกับฝั่งเว็บ อยู่ใน `PosLayout::DENSITY_METRICS`
และ `PosLayout::BUTTON_METRICS` (ping ส่งมาให้แล้วใน `pos_layout.css`)

## งานถัดไปฝั่ง ERP

- ยังไม่ได้อัปเดต `docs/ai/PROJECT_MEMORY.md` เพื่อเลี่ยง conflict ตอน merge
  ถ้ารับงานนี้แล้วควรเพิ่มบรรทัดเรื่อง `pos_layout` runtime contract เข้าไป
- ยังไม่ push และยังไม่ deploy รอคำสั่งเจ้าของโปรเจกต์

# Handoff - 2026-09-21 (Codex ต่อ runtime layout ให้ POS Python)

> งานต่อจาก Claude commit `c0898d8` บน branch `codex/pos-layout-runtime`
> ยังไม่ได้ push และยังไม่ได้ deploy production

## ทำอะไร

- POS Python อ่าน `pos_layout.runtime` จาก `device_settings` หลัง sync แล้ว normalize ค่าให้ปลอดภัย
- ใช้ `product_width` / `cart_width` คุมสัดส่วน QSplitter ให้ตรงกับ Web POS
- ใช้ `product_rows` / `product_columns` คุมจำนวนแถวที่เห็นและคอลัมน์ปุ่มสินค้า
- ใช้ `density` คุมระยะห่าง ขนาดการ์ด และตัวอักษรสินค้า
- ใช้ `button_size` คุมความสูง/ฟอนต์/ระยะ padding ของปุ่มและปุ่มคิดเงิน
- ใช้ `pos_layout.css` ที่ Laravel คำนวณมาเป็น source ของ metric ฝั่ง Python ก่อน fallback ค่าเดิม
  จึงปรับ density/button จากเว็บแล้วไม่ต้อง build installer ใหม่
- เพิ่มแถบบนแบบ Web POS พร้อมชิปสาขา เครื่อง คนขาย และกะ ซึ่งเปิด/ซ่อนได้จาก Designer
- แสดง `layout_version` ใน title/แถบบน เพื่อยืนยันว่าเครื่องอ่าน layout รุ่นใด
- เพิ่ม unit tests กัน cache layout ผิดรูปและยืนยันว่า runtime เปลี่ยน QSS ได้โดยไม่ต้อง build ใหม่

## ทดสอบ

- Python POS: `python3 -m unittest discover -s apps/pos-python/tests -p 'test_*.py'` → **178 tests ผ่าน**
- Laravel POS tests: `php artisan test --filter='Pos(Browser|Layout|Controller)'` → **12 tests ผ่าน**
- Python AST parse และ `git diff --check` ผ่าน

## งานถัดไป

- review diff แล้ว push branch นี้เพื่อให้ owner/Claude ตรวจร่วมกัน
- เมื่อ owner สั่ง deploy ให้รัน production workflow ตาม `docs/OPERATIONS.md`
- หากต้องส่ง installer ใหม่ ต้องรัน Windows UAT build workflow แยก ไม่ใช่ production deploy

## Handoff - 2026-09-21 (Codex ปรับหน้าตา POS Python ให้ตรง Web POS)

- Branch: `codex/pos-python-web-layout`
- ทำอะไร: ปรับแถบบนเป็น `PopCentral Web POS` พร้อมชิปสาขา/เครื่อง/คนขาย/กะ, เพิ่มปุ่มเลือกคนขายและเมนูฟันเฟืองสำหรับตั้งค่า/ยอดวันนี้/เงินสด/ปิดกะ, ย้ายปุ่มล้างรายการไว้หัวบิล, ซ่อนแถบหมวดที่กินพื้นที่, เพิ่มข้อความช่วยสแกน/กรอกจำนวนหรือน้ำหนัก และเพิ่มปุ่มรีเฟรชสินค้า
- ทำอะไรเพิ่มเติม: คง logic ขาย/ชำระเงิน/ออฟไลน์/num pad เดิมไว้ เปลี่ยนเฉพาะการจัดวางและข้อความให้ใกล้ Web POS ที่สุด
- ทดสอบ: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=apps/pos-python python3 -m unittest discover -s apps/pos-python/tests -p 'test_*.py'` → **178 tests ผ่าน**; Python AST parse ผ่าน; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้เปิด Qt บนเครื่องจริงเพื่อถ่ายภาพยืนยัน
- Deploy: production workflow `35578390373` ผ่านครบ และเผยแพร่ installer `0.6.19` ผ่าน Windows workflow `35578559621`; ตรวจ `pos.popstarcenter.com` และ `/download/python-pos` ได้ HTTP 200 แล้ว
- งานถัดไป: ติดตั้ง `PopCentral-POS-UAT-0.6.19-setup.exe` บนเครื่อง POS จริงแล้วตรวจภาพ/การใช้งานหน้างาน

## Handoff - 2026-09-24 (Codex ลดความซับซ้อนหน้า POS)

- Branch: `codex/simplify-pos-customer-flow`
- ทำอะไร: แก้ Vue cart ให้มีพื้นที่ scroll ของตัวเอง ป้องกันรายการขายหลายบรรทัดดันทับส่วนลด/ยอดรวม/ปุ่มชำระเงิน
- ทำอะไรเพิ่มเติม: ย้ายการค้นหาลูกค้าและสมาชิกไปไว้ในปุ่มพับ `ลูกค้า / สมาชิก (ถ้ามี)` เพื่อให้การขายปกติเริ่มจากสินค้าและรายการขายได้ทันที
- ทำอะไรเพิ่มเติม: จัด desktop layout เป็นสินค้า 55% / รายการขาย 45% และคงการทำงาน customer/member เดิมไว้เมื่อผู้ใช้เปิดส่วนเสริม
- ทำอะไรเพิ่มเติม: ล็อกพื้นที่สินค้าให้เห็น 3 แถวที่อ่านง่าย การ์ดไม่ยุบจนข้อความซ้อน และให้สินค้าที่เหลือเลื่อนใน panel สินค้า
- ทำอะไรเพิ่มเติม: แก้ Web POS ที่ `pos.popstarcenter.com` โดยตรงให้การ์ดสินค้ารักษาความสูงตาม runtime ไม่ยุบเป็นแถบ แม้มีค่า layout เก่าหรือผิดพลาด และคงหน้าหลักให้ไม่มีฟอร์มสมาชิก
- ทดสอบ: Laravel POS regression 21 tests / 147 assertions ผ่าน; Python POS 178 tests ผ่าน; `pnpm build` ผ่าน; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ deploy production และยังไม่ได้ถ่ายภาพจาก browser หลัง build; production download URL เดิมยังตอบ HTTP 200 และไฟล์ installer ปัจจุบันคือ `0.6.19`
- งานถัดไป: review diff แล้ว commit/push branch นี้; ก่อน deploy ให้เปิดตรวจบน browser/เครื่อง POS จริงอีกครั้ง

## Handoff - 2026-09-25 (ERP control modules and POS hardware path)

- Branch: `codex/simplify-pos-customer-flow`
- ทำอะไร: เพิ่ม flow ใบรับคืนแบบรออนุมัติก่อนคืนสต๊อก/ปรับลูกหนี้/ลง GL, Supplier Credit/Debit Note แบบ maker-checker, WHT ฝั่งเจ้าหนี้พร้อมใบรับรองและรายการภาษี, Approval Matrix กลาง, และเชื่อมรายงาน/รีเซ็ตข้อมูลกับตารางใหม่
- ทำอะไรเพิ่มเติม: เพิ่มการล็อกสต๊อกก่อนออกขายเชื่อเพื่อไม่ให้ reservation ของเอกสารตัวเองทำให้ขายไม่ได้, เพิ่ม POS Windows printer queue และ raw ESC/POS cash-drawer pulse ที่เปิดได้เฉพาะการรับเงินสด, คง Void แบบไม่ลบบิลและส่ง event ขึ้น ERP
- ทดสอบ: `php artisan test --compact` → 450 tests, 449 passed, 1 skipped, 6 incomplete; `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s apps/pos-python/tests -p 'test_*.py' -q` → 178 passed; `php artisan migrate --pretend --database=sqlite` ผ่าน; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่มีเครื่องพิมพ์/ลิ้นชักจริงในเครื่องพัฒนา จึงต้องทำ hardware UAT บน Windows POS; `compileall` บน macOS เขียน bytecode ไป cache ของระบบไม่ได้ แต่ unittest/import ผ่าน
- Deploy: รอ commit/push และรัน production workflow หลังตรวจสถานะ GitHub; ไม่ล้างข้อมูล production
- งานถัดไป: ตรวจ production health หลัง deploy และทดสอบ UAT ซื้อ → รับของ → ขาย → ลูกหนี้ → รับเงิน → GL/รายงาน รวมถึงเครื่องพิมพ์/ลิ้นชักจริง

## Handoff - 2026-09-26 (Codex แก้กล้อง EAN-13 คลังมือถือ)

- Branch: `codex/simplify-pos-customer-flow`
- Commit: `a201622`
- ทำอะไร: แก้ปัญหา `element width` ตอนเปิดกล้อง โดยรอให้ `#qr-reader` มีความกว้างจริงก่อนเริ่มอ่าน, จำกัด `qrbox` ตามพื้นที่หน้าจอ, เพิ่ม `min-width: 0` ให้กล่องกล้อง และคง fallback ไป ZXing
- ทดสอบ: `php artisan test tests/Feature/WarehouseMobileTest.php` ผ่าน 4 tests / 22 assertions; `git diff --check` ผ่าน
- Deploy: workflow `36226683076` deploy production สำเร็จแล้ว; รวม commit แก้ `a201622` และ handoff `977e4e1`
- งานถัดไป: เปิด `/wh/` บนมือถือทดสอบกล้องจริงกับฉลาก EAN-13 และรีโหลดหน้าให้ได้ asset ล่าสุด

## Handoff - 2026-09-26 (Codex เพิ่ม fallback เมื่อสิทธิ์กล้องถูกปฏิเสธ)

- Branch: `codex/simplify-pos-customer-flow`
- Commits: `66667d2`, `cff7972`
- ทำอะไร: รองรับ `Permission dismissed` ด้วยการถ่ายภาพบาร์โค้ดผ่าน input `capture="environment"` แล้วอ่านภาพด้วย Html5Qrcode; แสดงปุ่ม `ถ่ายภาพบาร์โค้ดแทน` ตั้งแต่เปิด overlay เพื่อไม่ให้ค้างแม้คำขอสิทธิ์กล้องยังไม่ตอบกลับ; เพิ่มข้อความแนะนำให้อนุญาตกล้องใน Chrome
- ทดสอบ: `php artisan test tests/Feature/WarehouseMobileTest.php` ผ่าน 4 tests / 25 assertions; `git diff --check` ผ่าน
- Deploy: workflow `36227161895` ผ่านครบและเผยแพร่ production แล้ว
- ข้อจำกัด: การกดอนุญาตกล้องใน Chrome/ระบบปฏิบัติการยังต้องทำโดยผู้ใช้; หากไม่อนุญาต ให้ใช้ปุ่มถ่ายภาพแทนบนมือถือ

## Handoff - 2026-09-26 (Codex แก้ ZXing ต้องใช้ video element)

- Branch: `codex/simplify-pos-customer-flow`
- Commit: `4e4fbfc`
- ทำอะไร: แยก `<video id="qr-video">` สำหรับ `ZXingBrowser.decodeFromConstraints()` และไม่ส่ง `<div id="qr-reader">` ให้ ZXing อีกต่อไป; สลับแสดง/ซ่อน element ตามตัวอ่านที่กำลังทำงาน และคืน layout เมื่อปิดกล้อง
- ทดสอบ: `php artisan test tests/Feature/WarehouseMobileTest.php` ผ่าน 4 tests / 28 assertions; `git diff --check` ผ่าน
- Deploy: workflow `36227490051` ผ่านครบและเผยแพร่ production แล้ว; ตรวจหน้า `/wh` หลัง reload พบ element `qr-video` แสดงใน overlay และไม่มี error `must be a video element`

## Handoff - 2026-09-26 (Codex เติมเลขศูนย์หน้า EAN-13 จากกล้อง)

- Branch: `codex/simplify-pos-customer-flow`
- Commit: `4262409`
- ทำอะไร: `whApp.scan()` ลองค้นหาเลขที่อ่านได้ก่อน และถ้าเป็นตัวเลข 12 หลักจะลองเติม `0` เป็นเลข EAN-13 13 หลักอัตโนมัติ; รองรับช่องว่างที่ตัวอ่านอาจส่งมา
- ทดสอบ: `php artisan test tests/Feature/WarehouseMobileTest.php` ผ่าน 4 tests / 30 assertions; `git diff --check` ผ่าน
- Deploy: workflow `36227925305` ผ่านครบและเผยแพร่ production แล้ว; ตรวจ source หน้า production พบ `barcodeCandidates`, fallback เติม `0` และ `qr-video` ครบ

## Handoff - 2026-09-26 (Codex Python POS API/layout fix)
- Commit: `daa7af9`
- ทำอะไร: แก้ POS Python ให้แปลง URL เก่า `http://erp.popstarcenter.com` เป็น HTTPS อัตโนมัติก่อน ping/API โดยยังคงรองรับ IP ภายในแบบ HTTP; ลด layout เป็นสินค้า 45% / รายการขาย 55%, compact/small, การ์ดสินค้าไม่ยืดเต็ม viewport และลด numpad เพื่อให้รายการที่ยิงกับยอดรวมเห็นเด่นขึ้น; เครื่องที่ยัง cache layout รุ่น 1 แบบเดิมจะ migrate เป็น layout ใหม่อัตโนมัติ
- ทดสอบ: Python POS `183 tests` ผ่าน; Laravel full test ผ่าน; Laravel POS/layout focused `23 tests / 152 assertions` ผ่าน; `py_compile` และ `git diff --check` ผ่าน
- Deploy: ยังไม่ deploy ERP; รอ Windows workflow build/publish installer รุ่นใหม่
- งานถัดไป: push branch, build installer รุ่นใหม่, ตรวจ artifact/self-check และตรวจลิงก์ดาวน์โหลดก่อนส่งให้ติดตั้งบนเครื่อง POS จริง

## Handoff - 2026-09-26 (Codex Python POS 0.6.21 build)
- Commit: `f8768c2` (source `daa7af9`)
- Build: GitHub Actions `36230896987` ผ่าน `test-and-package` และ `publish` ครบ; Windows executable self-check และ Inno Setup artifact verification ผ่าน
- Publish: `https://popstarcenter.com/download/python-pos` และ `https://erp.popstarcenter.com/download/python-pos` ตอบ HTTP 200, Content-Disposition เป็น `PopCentral-POS-UAT-0.6.21-setup.exe`, ขนาด 174,671,155 bytes
- Deploy: publish เฉพาะ installer แล้ว; ยังไม่ได้ deploy source Laravel/layout default ขึ้น production
- งานถัดไป: ติดตั้งรุ่น 0.6.21 บนเครื่อง POS Windows, ตรวจ ping/API, เลือกคนขาย → เปิดกะ, ยิงสินค้า 1 รายการ และตรวจบิล/คิว sync กับ ERP

## Handoff - 2026-09-26 (Codex แก้หน้าโหลดและ HTTPS startup)
- Commit: `91f652d`
- ทำอะไร: รวมปุ่มดาวน์โหลด Python POS ในหน้า Workbench ให้เหลือปุ่มหลักเดียวพร้อมเลขรุ่น/ชื่อไฟล์/ขนาด/เวลาที่อัปเดต, ปรับการ์ดดาวน์โหลดและข้อความ HTTPS ให้ทันสมัยขึ้น, และแสดงเลขรุ่นใน Settings/Build Center
- ทำอะไรเพิ่มเติม: แยกตัวค้นหา installer กลางเพื่อเลือกไฟล์รุ่นสูงสุดจากทั้งโฟลเดอร์ใหม่และ legacy, บันทึกกติกาใน `PROJECT_MEMORY.md` ว่าหน้าดาวน์โหลดต้องบอกรุ่นและห้ามมีปุ่มซ้ำ
- ทำอะไรเพิ่มเติม: POS Python ล้าง BOM/ช่องว่างและ canonicalize `HTTPS://ERP.POPSTARCENTER.COM`, ยอมรับ scheme ตัวพิมพ์ต่างกัน, อัปเกรด public HTTP เดิมเป็น HTTPS และไม่ re-raise traceback ซ้อนใน Windows windowed build
- ทดสอบ: `python3 -m unittest discover -s apps/pos-python/tests -p 'test_*.py'` → **184 tests ผ่าน**; `php artisan test --compact` → **450 tests, 449 passed, 1 skipped, 6 incomplete**; PHP lint 4 ไฟล์ผ่าน; `git diff --check` ผ่าน
- Deploy: ยังไม่ deploy source Laravel; commit พร้อม push และรอ Windows UAT build/publish รุ่นถัดไป
- งานถัดไป: build/publish installer รุ่นใหม่, ตรวจลิงก์หน้าโหลดบน production และติดตั้งทดสอบบน Windows POS จริง

## Handoff - 2026-09-26 (Codex Python POS 0.6.22 publish)
- Source: `91f652d` และ handoff `e05aa28` บน branch `codex/simplify-pos-customer-flow`
- Build: GitHub Actions `36231997932` ผ่านครบทั้ง Python tests, executable self-check, Inno Setup และ artifact verification
- Publish: workflow publish สำเร็จ; `https://erp.popstarcenter.com/download/python-pos` และ `https://popstarcenter.com/download/python-pos` ตอบ HTTP 200 และส่งไฟล์ `PopCentral-POS-UAT-0.6.22-setup.exe` ขนาด 174,722,646 bytes
- Deploy: เผยแพร่ installer แล้ว; **ยังไม่ได้ deploy source Laravel** เพราะรอคำสั่ง deploy ของเจ้าของโปรเจกต์
- งานถัดไป: ติดตั้งรุ่น 0.6.22 บน Windows POS จริง; หลัง owner สั่ง deploy ให้ deployหน้า Workbench/Settings แล้วตรวจว่ามีปุ่มเดียวพร้อมเลขรุ่นบน production

## Handoff - 2026-09-26 (Codex Python POS 0.6.23 legacy URL repair)
- Commit: `cd833bb` บน branch `codex/simplify-pos-customer-flow`
- สาเหตุ: installer รุ่นก่อนหน้าพบ config ที่เก็บ public endpoint เป็น `https.erp.popstarcenter.com` หรือ hostname โดยไม่มี `://` ทำให้ตัวตรวจ HTTPS ปฏิเสธก่อนเริ่มเรียก `/api/pos/ping`
- ทำอะไร: normalize เฉพาะโดเมน public ของ PopCentral ให้ซ่อมรูปแบบ URL เก่ากลับเป็น `https://erp.popstarcenter.com` อัตโนมัติ และลบปุ่มดาวน์โหลดซ้ำจากรายการประวัติ Build
- ทดสอบ: Python POS **185 tests ผ่าน**; focused Laravel POS download tests **10 tests / 39 assertions ผ่าน**; `git diff --check` ผ่าน
- Build/Publish: GitHub Actions `36232801519` ผ่านครบ; `https://erp.popstarcenter.com/download/python-pos` ตอบ HTTP 200 และส่ง `PopCentral-POS-UAT-0.6.23-setup.exe`
- Deploy: เผยแพร่ installer แล้ว; source Laravel หน้า UI ยังรอคำสั่ง deploy ของเจ้าของโปรเจกต์
- งานถัดไป: ติดตั้ง 0.6.23 ทับบนเครื่อง Windows แล้วทดสอบ ping → ดึงสินค้า → เลือกแคชเชียร์ → เปิดกะ → ขาย/ซิงก์

## Handoff - 2026-09-26 (Codex แยกผล API health ออกจากคิว sync)
- Commit: `79e447d` บน branch `codex/simplify-pos-customer-flow`
- สาเหตุที่รายงานผ่านผิด: `SyncWorker` ตั้งสถานะออนไลน์ตั้งแต่เริ่มและใช้ `pending == 0` เป็นหลัก จึงดูเหมือน sync ผ่านทั้งที่ไม่มี request ยืนยัน Device Token
- ทำอะไร: ให้สถานะออนไลน์เป็นจริงได้หลัง `/api/pos/ping` ผ่านเท่านั้น, แสดง `ยืนยัน Device Token ผ่าน` แยกจากสถานะคิว, และให้ปุ่มทดสอบรายงานผล ping/API โดยตรงพร้อม error ที่อ่านได้
- ทดสอบ: Python POS **186 tests ผ่าน**; `git diff --check` ผ่าน
- Build/Publish: GitHub Actions `36233746539` ผ่านครบ; URL ดาวน์โหลดตอบ HTTP 200 และส่ง `PopCentral-POS-UAT-0.6.24-setup.exe`
- Deploy: เผยแพร่ installer แล้ว; source Laravel หน้าโหลดเดิมยังรอคำสั่ง deploy ของเจ้าของโปรเจกต์
- งานถัดไป: ติดตั้ง 0.6.24 แล้วเปิดเมนูตั้งค่า → การ Sync และ API → กด “ทดสอบการเชื่อมต่อและ sync แคชเชียร์”; ต้องเห็น `Device Token ยืนยันกับ ERP ผ่านแล้ว` ก่อนถือว่าออนไลน์

## Handoff - 2026-09-27 (Codex แก้ token binding และกติกาสินค้าชั่ง)

- Branch: `codex/simplify-pos-customer-flow`
- ทำอะไรฝั่ง ERP: เพิ่มการ์ดขั้นตอนบนหน้าเครื่องมือ POS ให้เห็นชัดว่าแอดมินต้องเลือกสาขา + ผู้ใช้ POS → สร้าง Device Token → วาง token ใน POS; ปุ่มพาไปหน้า `ตั้งค่า?tab=pos-download` โดยตรง และบัญชีที่ไม่มี `settings.manage` จะเห็นข้อความให้ผู้ดูแลระบบดำเนินการ
- ทำอะไรฝั่ง ERP: เปลี่ยนชื่อแท็บเป็น `ผูกเครื่อง / Device Token`, เปิดแท็บจาก query string ได้, และหลังสร้าง/หมุน/ลบ token จะกลับมาที่แท็บผูกเครื่อง ไม่หลุดไปหน้าตั้งค่าทั่วไป; token ยังคงถูกเก็บกับ `branch_id`, `user_id` และ `terminal_code` ของ `PosDevice`
- ทำอะไรฝั่ง Python POS: การเลือกการ์ดสินค้าปกติไม่ถามจำนวน/น้ำหนักแล้ว และเพิ่มเข้าบิล 1 หน่วยทันที; สินค้าชั่งเท่านั้นที่เปิด dialog น้ำหนัก; การยิงบาร์โค้ดปกติยังเพิ่ม 1 หน่วย และป้ายชั่ง 800/801 ยังคำนวณน้ำหนักจากฉลากตาม profile
- ทดสอบ: `python3 -m unittest discover -s apps/pos-python/tests -v` → **187 tests ผ่าน**; `php artisan test --compact` → **450 tests, 449 passed, 1 skipped, 6 incomplete, 3474 assertions**; `php artisan view:cache` และ `git diff --check` ผ่าน
- Build/Publish: GitHub Actions `36294124278` ผ่านครบทั้ง Python tests, executable self-check, Inno Setup และ publish; `https://erp.popstarcenter.com/download/python-pos` ตอบ HTTP 200 และส่งไฟล์ `PopCentral-POS-UAT-0.6.25-setup.exe` ขนาด 174,709,764 bytes
- Deploy: owner สั่ง `deploy` แล้ว; production workflow `36294643809` ผ่านทั้ง full test, frontend build, upload release และ `scripts/deploy.sh` จาก commit `0e53294`
- ตรวจหลัง deploy: `/bplus/pos-workbench` ตอบ `302` ไป login ตามสิทธิ์, `/api/pos/ping` ตอบ `401 Unauthorized` ตามปกติเมื่อไม่ส่ง Device Token (ไม่ใช่ 404), และ `/download/python-pos` ตอบ `200` พร้อม `PopCentral-POS-UAT-0.6.25-setup.exe`
- งานถัดไป: เปิดหน้าเครื่องมือ POS ด้วยบัญชีที่มี `settings.manage` เพื่อกด `ผูกสาขา / ออก Device Token`; จากนั้นติดตั้ง 0.6.25 บน Windows POS จริงและทดสอบ ping → sync → เลือกคนขาย → เปิดกะ → ยิงสินค้าปกติ/สินค้าชั่ง

## Handoff - 2026-10-16 (Claude: แก้สแกน QR/Barcode)
- Branch: `claude/fix-pos-scanner` (จาก `origin/main` 8eaf600)
- ทำอะไร:
  - แก้ bug สแกนกล้อง/รูปบน Web POS แล้วสินค้าไม่เข้าตะกร้า (dedup ของ `acceptScannerCode` ชนกับ `scanSearch`)
  - เลิกกันซ้ำ 1 วินาทีกับเครื่องสแกน keyboard (ยิงสินค้าเดิมติดกันได้); กล้องกันซ้ำ 1.5 วินาทีแยกเอง
  - Web POS และคลังมือถือบันทึก `product_scan_logs` ผ่าน `POST /pos/scan-logs`, `POST /wh/scan-logs` (`ProductScanLogController`)
  - ปุ่มไฟฉาย (ถ้ากล้องรองรับ), ปุ่ม "ถ่ายรูปบาร์โค้ด" (`capture=environment`) ถูกเน้นเมื่อเปิดกล้องสดไม่ได้
  - ป้ายราคา: เลือกบาร์โค้ด+QR / บาร์โค้ด / QR, EAN-13 ผิด check digit fallback เป็น Code128, แสดง error บนป้าย
- ทดสอบ: `php artisan test` (PHP 8.3, SQLite) 470 รายการ ผ่าน 469; ที่ไม่ผ่านคือ
  `FinanceSecurityControlTest::test_operations_page_stays_available_when_a_backup_checksum_is_unreadable` เพราะรันเป็น root (chmod 0000 ไม่มีผล) ไม่เกี่ยวกับงานนี้;
  `ProductScanLogTest` 8/8 ผ่าน; `node --check` สคริปต์ inline ของ `/pos` และ `/wh` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้รัน `pnpm run build`; UAT กล้อง Android/iPhone, ไฟฉาย, เครื่องสแกนจริง, พิมพ์ A4;
  library ยังโหลดจาก unpkg (ยังไม่ bundle ผ่าน Vite); Web POS ยังค้นสินค้าออนไลน์เท่านั้น
- Deploy: ยังไม่ deploy (ไม่มี migration ใหม่)
- งานถัดไป: bundle html5-qrcode/bwip-js/zxing ผ่าน Vite, UAT อุปกรณ์จริง

## Deploy - 2026-10-16 (claude/fix-pos-scanner → production)
- เจ้าของสั่ง deploy; ใช้ GitHub Actions `Deploy ERP` (production) run 38837350569 จาก commit `81e73fb`
- ผล: job test ผ่าน, job deploy ผ่าน (รวม 7 commit ของ main ที่ต่อจาก e535a05 ด้วย เช่น migration `2026_10_04_000201_assign_depreciation_account_roles`)
- Smoke หลัง deploy: `/login` 200, `/build/manifest.json` 200, `/pos` และ `/wh` redirect ไปหน้า login ตามปกติ
- ยังไม่ได้ดู log migration/erp:health ของ run (proxy บล็อกการดาวน์โหลด log) ให้ดูที่หน้า Actions
- ยังต้อง merge branch เข้า main และทำ UAT กล้อง/เครื่องสแกน/พิมพ์ A4 บนอุปกรณ์จริง

## Handoff - 2026-10-16 (Claude: Web POS ขายออฟไลน์)
- Branch: `claude/web-pos-offline` (ต่อจาก `claude/fix-pos-scanner`)
- ทำอะไร: Web POS ขายออฟไลน์แบบ PWA ตาม `docs/POS-WEB-OFFLINE.md`
  - `public/pos-offline.js` (IndexedDB), `public/pos-sw.js` v3, Alpine ใน `pos/index.blade.php`
  - migration `2026_10_16_000001_create_pos_offline_sales_table`, `PosOfflineSaleController`, หน้า `/pos/offline-sales`
  - `PosController::checkout` รับ `X-Offline-Uuid` (web เท่านั้น) กันบิลซ้ำ และใส่หมายเหตุเวลาขายจริงเฉพาะบิลจากคิว
  - `erp:reset-transactions` รวม `pos_offline_sales`
- ทดสอบ: `php artisan test` 480 รายการ ผ่าน 479 (ที่ไม่ผ่านคือ FinanceSecurityControlTest เพราะรันเป็น root เหมือนรอบก่อน);
  `PosOfflineSaleTest` 10/10 รวมเทสต์ที่ผ่าน checkout จริงไม่ mock; ทดลองถอดการค้นบิลเดิมออก → เทสต์แดงจริง;
  `pos-offline.js` ทดสอบใน Chromium (บันทึก/ค้นบาร์โค้ด/แพ็ค/SKU/คิว) ผ่าน; `node --check` สคริปต์ inline ของ `/pos` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ทดสอบ end-to-end บนเบราว์เซอร์กับ Host จริง (UAT 6 ข้อใน docs);
  `pnpm run build` ใน sandbox ไม่ได้ (fonts.bunny.net ถูกบล็อก) ให้ CI build; ไม่ได้แก้ TS
- Deploy: ยังไม่ deploy (มี migration ใหม่ 1 ไฟล์ — สร้างตารางใหม่อย่างเดียว)
- งานถัดไป: UAT ออฟไลน์บนเครื่องสาขา 1 เครื่องก่อนเปิดทุกสาขา

## Deploy - 2026-10-16 (claude/web-pos-offline → production)
- เจ้าของสั่ง deploy; GitHub Actions `Deploy ERP` (production) run 38841224684 จาก `b993c0c`: test ผ่าน, deploy ผ่าน
- Smoke: `/login` 200, `/build/manifest.json` 200, `/pos-offline.js` 200, `/pos-sw.js` 200 (cache `popstar-pos-v3`),
  `/pos`, `/pos/ping`, `/pos/offline-sales` redirect ไป login ตามปกติ
- ยังไม่ได้ดู log migration `pos_offline_sales` (proxy บล็อก log) และยังไม่ได้ทำ UAT ออฟไลน์ 6 ข้อใน `docs/POS-WEB-OFFLINE.md`

## Handoff - 2026-10-16 (Claude: POS Python บิลที่ ERP ปฏิเสธ → ต้องตรวจสอบ)
- Branch: `claude/pos-python-review` (ต่อจาก `claude/web-pos-offline`)
- ปัญหาเดิม: บิลที่ ERP ตอบ 422 ค้างในเครื่อง POS ลองใหม่ทุก ≤15 นาทีไม่รู้จบ ผู้จัดการไม่เห็นใน ERP (มีแค่ Log::warning)
- ทำอะไร:
  - ERP: `PosApiController::checkout` เก็บบิล 422 ที่ key เป็น UUID ลง `pos_offline_sales` (source desktop) ตอบ `needs_review: true`; ส่งใหม่สำเร็จปิดรายการเอง
  - migration `2026_10_16_000002_add_device_source_to_pos_offline_sales`; หน้า `/pos/offline-sales` แสดงเครื่อง POS
  - POS Python: `sync_service` สถานะ `needs_review` หยุดยิงซ้ำ, `review_sales()`, `requeue_review_sales()`; worker นับ `review`; หน้าสถานะมีรายการ + ปุ่มส่งใหม่
- ทดสอบ: `php artisan test` 485 รายการ ผ่าน 483 (FinanceSecurityControlTest ล้มเพราะรันเป็น root, อีก 1 ไม่ใช่ failure);
  `PosDesktopRejectedSaleReviewTest` 5/5; POS Python `unittest` 210 รายการ ผ่าน 208 — 2 error เดิมจาก sandbox ไม่มีโมดูล `qrcode`;
  ถอดการตรวจ needs_review ออก → เทสต์ใหม่แดงจริง; ui.py ตรวจแค่ compile (ไม่มี PySide6 ใน sandbox)
- ยังไม่ทดสอบ: หน้าจอ PySide6 จริง, installer Windows (ต้อง build ผ่าน GitHub Actions + ออกรุ่นใหม่ให้สาขา)
- Deploy: ยังไม่ deploy

## Deploy - 2026-10-16 (claude/pos-python-review → production + POS 0.6.28)
- ERP: GitHub Actions `Deploy ERP` run 38846628464 จาก `46962da` test/deploy ผ่าน (migration `2026_10_16_000002` รันในขั้น deploy — ยังไม่ได้เปิด log ดู)
- POS Python: run 38846794930 (version 0.6.28, publish) ผ่าน test-and-package + publish
- ตรวจ: `/download/python-pos` 200 `PopCentral-POS-UAT-0.6.28-setup.exe` 178,557,216 bytes, `/login` 200, `/api/pos/ping` 401 (ไม่มี token ตามปกติ)
- งานถัดไป: ติดตั้ง 0.6.28 ที่สาขา 1 เครื่อง ทดสอบบิลที่ ERP ปฏิเสธ → ขึ้น "ต้องตรวจสอบ" ทั้งในเครื่องและ `/pos/offline-sales` → แก้ต้นเหตุ → กดส่งใหม่

## Handoff - 2026-10-16 (Claude: เอาหน้าซ้ำซ้อนออก)
- Branch: `claude/remove-redundant-pages` (ต่อจาก `claude/pos-python-review`)
- เอาออก: `/pos/compare` + ปุ่ม "เทียบ UI" + `public/pos-desktop-preview` (เทียบกับ Vue/Tauri POS ที่เลิกใช้แล้ว),
  `/erp-mockup/*` (หน้าข้อมูลจำลอง ErpMockupController/ErpMockData), `/greenfield` (หน้า starter Tailwind v4 + `resources/css/app.css`)
- ไม่เอาออก (ต้องให้เจ้าของตัดสิน): Web POS สาธารณะที่ `pos.popstarcenter.com` (`pos/browser.blade.php`, ใช้ Device Token) ซ้อนกับ `/pos`;
  `dashboard-odoo` (ธีมให้ผู้ใช้เลือก), `/pos/preview` (ใช้ใน POS designer), `apps/pos-desktop` (เก็บไว้ rollback ตาม PROJECT_MEMORY), หน้า legacy (อ้างอิงตามนโยบาย)
- ทดสอบ: `php artisan test` 476 ผ่าน 474 (FinanceSecurityControlTest ล้มเพราะรันเป็น root เหมือนเดิม)
- หมายเหตุ deploy: rsync ไม่มี `--delete` ไฟล์เก่าบน server ยังอยู่แต่ไม่มี route เข้าถึง ยกเว้น `public/pos-desktop-preview/` ที่ยังเปิดได้ตรง ๆ ต้องลบบน server ด้วยมือ

## Handoff - 2026-10-16 (Claude: เลิก Web POS ที่ pos.popstarcenter.com + ล้างไฟล์ค้างบน server)
- เจ้าของยืนยันให้ลบ: `pos.popstarcenter.com/` redirect ไป `/download/python-pos`; ลบ `PosController::browser()` และ `pos/browser.blade.php`
- `scripts/deploy.sh` ลบไฟล์ที่เลิกใช้ตามรายชื่อ `RETIRED_PATHS` (rsync ไม่มี --delete) รวม `public/pos-desktop-preview`
- ทดสอบ: `php artisan test` 475 ผ่าน 473 (FinanceSecurityControlTest ล้มเพราะรันเป็น root)

## Hotfix - 2026-10-16 (Claude): POS checkout ล้มทุกบิลตั้งแต่ deploy web-pos-offline
- อาการ: `PosController::checkout` ใช้ `$clientBillUuid` ใน `DB::transaction` closure แต่ไม่ได้อยู่ใน `use (...)`
  → ErrorException ทุกบิล (ทั้ง Web POS และ `/api/pos/checkout` ของ POS Python) ตั้งแต่ deploy `b993c0c` (~09:40)
- พบจาก: `POS Python e2e` workflow แดงตั้งแต่ `claude/web-pos-offline` และรันซ้ำในเครื่องได้ (`Undefined variable $clientBillUuid`)
- ทำไมเทสต์ไม่จับ: `PosOfflineSaleTest` mock checkout ทั้งหมด และไม่มีเทสต์ checkout จริงฝั่ง web
- แก้: เพิ่ม `$clientBillUuid` ใน `use`; e2e script ยอมรับ key `review` ใหม่
- ตรวจ: e2e Python → Laravel ผ่าน + `uat:reconcile` ผ่านทุกเกณฑ์
- ผลกระทบ: POS Python เก็บบิลในคิวและส่งใหม่เองหลัง deploy; Web POS แสดง error ทุกบิลในช่วงนั้น

## UAT อัตโนมัติ - 2026-10-16 (Claude)
- `ErpJourneyUatTest`: ผ่าน route จริงด้วยข้อมูล UAT- (seed_uat_data.php)
  1) ซื้อเชื่อ 20×40 → สต๊อก +20 → เจ้าหนี้ 800 → จ่ายโอน 800 → เจ้าหนี้ 0 → GL ดุล → `uat:reconcile` ผ่าน
  2) ใบจอง (ไม่ตัดสต๊อก) → แปลงขายเชื่อ (ตัดสต๊อก, ลูกหนี้ 600) → วางบิล → รับโอน 600 → ลูกหนี้ 0 → นำเข้า Statement → กระทบยอดตรง → GL ดุล → reconcile ผ่าน
- `PosWebCheckoutRealTest`: checkout Web POS จริง + `X-Offline-Uuid` ส่งซ้ำได้บิลเดิม, คิวออฟไลน์ลงบิลจริง; ถอด fix ออกแล้วเทสต์แดงจริง
- CI บน main: PostgreSQL UAT ผ่าน, POS Python e2e ผ่านหลัง hotfix (รันในเครื่องพร้อม `uat:reconcile`)
- ยังทำไม่ได้จาก sandbox: restore drill บน server จริง, UAT อุปกรณ์จริง (กล้อง/เครื่องสแกน/POS 0.6.28/ขายออฟไลน์)

## UAT Web POS ในเบราว์เซอร์จริง - 2026-10-16 (Claude)
- `tools/uat/webpos/*` (Playwright + Chromium) บนเซิร์ฟเวอร์ local: ทุก CHECK ผ่าน
  keyboard wedge ยิงซ้ำเร็วได้ 2 ชิ้น, `acceptScannerCode` เพิ่มลงตะกร้า, Service Worker คุมหน้า, catalog 50 รายการใน IndexedDB,
  ตัดเน็ต → ขายในเครื่อง `OFF-…`, ปิดเปิดแอปตอนออฟไลน์คิวยังอยู่, ต่อเน็ต → sync เหลือ 0, เน็ตหลุดหลัง server บันทึก → ไม่เกิดบิลซ้ำ, `uat:reconcile` ผ่าน
- บั๊กที่เจอและแก้: ค้นสินค้าที่ตอบ 500 ทำให้ POS คิดว่า Host ล่ม แล้วบิลออนไลน์ถัดไปไปเข้าคิวออฟไลน์ทั้งที่ server ยังดี
  → นับ Host ล่มเฉพาะเน็ตหลุด/502/503/504 และถาม Host อีกครั้งก่อนสลับไปขายในเครื่อง
- `pnpm run build` ผ่านเมื่อปิดการโหลดฟอนต์ bunny (sandbox บล็อก fonts.bunny.net) — CI build ได้ตามปกติ
- Backup: server มี `erp:backup --keep-days=30` ทุกคืน 02:15 ผ่าน scheduler อยู่แล้ว; ยังขาดสำเนานอกเครื่อง (rclone ไม่ได้ติดตั้ง)

## Handoff - 2026-10-27 (Claude: P1 ข้อ 1–4 จากรายงาน E2E)
- Commits: `581440a` product picker กลาง, `6b415d6` ฟอร์มบันทึกเงียบ, `397ca11` รวมสาขาซ้ำ + กันสาขาไม่มีคลัง,
  `5658e2a` นโยบายสต๊อกติดลบรายสาขา, `f63f66f` ปิด picker จาก backdrop
- Deploy: แล้ว ผ่าน workflow `Deploy ERP` production run `40473812567` (test + deploy ผ่าน, migration
  `2026_10_26_000135_add_negative_stock_policy_to_branches` ผ่าน, `erp:health` ผ่านทุกข้อ) — รอบนี้พา `a35bd59`
  (backup แบบ streaming) ที่ค้าง deploy ขึ้นไปด้วย
- ใหม่: `erp:merge-branches --from --into --dry-run` (เช็คทุก unique index ที่มี branch_id ก่อนย้าย),
  `erp:stock-negative-report --branch --csv --fix-opening --as-of --dry-run` (ยกยอดผ่าน `OpeningBalanceService`
  ลง GL Dr สินค้าคงเหลือ / Cr 3030 และ run ชนิด `stock_negative`), หน้า `/settings/stock-policies`
- ข้อ 5 (approval ใบรับคืน) ไม่ได้ทำ: main มี `WorkflowDefinition` + `SaleReturnController::approve()` อยู่แล้ว
- ยังไม่ได้รันบนข้อมูลจริง: `erp:merge-branches --from=0001 --into=HQ` และ `erp:stock-negative-report --fix-opening`
  — รอเจ้าของสั่ง ให้รัน `--dry-run` ก่อนทุกครั้ง; นโยบายสต๊อกทุกสาขาเริ่มที่ "ยอมให้ติดลบ" (พฤติกรรมเดิม)
- ข้อควรระวังที่เจอ: ห้ามรัน `scripts/deploy-ssh.sh` จาก git worktree — `.git` ใน worktree เป็นไฟล์ ไม่ถูก
  `--exclude='.git/'` กันไว้ rsync `--delete` จะลบ `.git/` บน server ทิ้ง (dry-run เห็น `*deleting .git/...`)

## Handoff - 2026-10-27 (Codex: รับงาน session เดิมและข้อ 10 ใบวางบิล)
- Commit: `8680725` — เปลี่ยนสถานะใบวางบิลตามยอดลูกหนี้อัตโนมัติ
- รับไม้ต่อ: pull main จาก `8c4967a` เป็น `15f31df`; fetch จาก worktree เดิมและ fast-forward งานที่ยังไม่ push ทั้ง 5 commit (`21fd98a`, `02a9266`, `1a04e65`, `6c07f94`, `89eef43`) เข้ามา ไม่มี rebase เพราะฐานตรงกับ origin/main
- ทำอะไร: ลงทะเบียน CustomerOpenItemObserver ด้วย ObservedBy; เมื่อ balance_amount/status เปลี่ยน ตรวจทุกใบวางบิล open/collected ที่เกี่ยวข้อง เปลี่ยนเป็น collected เมื่อทุกยอดค้าง ≤ 0.01 หรือกลับเป็น open เมื่อหนี้กลับมา ไม่เปลี่ยนใบ cancelled และอยู่ใน transaction เดียวกับบริการรับชำระ/ปรับหนี้
- ตรวจเส้นทางเขียนลูกหนี้: CustomerPaymentService, SaleReturnService, CreditDebitNoteService ใช้ model update; query builder ใน OpeningBalanceService เป็น insert ยอดยกมาใหม่ (ยังไม่มีใบวางบิล) และ reset-transactions ล้างใบวางบิลด้วย ไม่พบ query-builder update ยอดลูกหนี้ที่ข้าม observer ใน app
- ทดสอบ: งานเดิมก่อนเพิ่มข้อ 10 `php artisan test` ผ่าน (540 tests, passed 539, skipped 1); หลังเพิ่มข้อ 10 ผ่าน (543 tests, passed 542, skipped 1; runner รายงาน incomplete 6 เหมือน baseline); รวมหลายใบขาย/หลายใบวางบิล, ยอด 0.01, หนี้กลับมา, ใบ cancelled, rollback และรับชำระเช็คจริง→เช็คเด้ง; `vendor/bin/pint --dirty` ผ่าน; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่รัน PostgreSQL หรือ UAT บน production; ไม่ backfill สถานะใบวางบิลเก่าจนกว่าจะมีการเปลี่ยนยอด/สถานะลูกหนี้; มี migration เดิมจากข้อ 8–9 ที่ยังต้อง deploy ตามขั้นตอน
- Deploy: ยังไม่ deploy และไม่ได้แก้ข้อมูล production
- งานถัดไปตามไฟล์ส่งต่อ: ข้อ 11 void พร้อมเหตุผล/กลับสต๊อก GL AR/AP และ audit, 12 เลือกบัญชีธนาคาร, 13 เปิดกะ POS, 14 ผลิต, 16 เลขใบจอง, 17 artisan แก้/รายงานข้อมูลหลักแบบ dry-run, 18 แจ้งเตือนตรวจนับค้าง; ข้อเหล่านี้ยังไม่ได้ทำในรอบนี้ ข้อ 15 อยู่ใน `02a9266` แล้ว
- การคลีน production: รอเจ้าของอนุมัติทุกขั้นและต้องแสดง dry-run ก่อน; ความหมายของ “ใบขายเก่าเอาออก” ยังไม่ได้ยืนยัน ห้ามรัน reset-transactions โดยตีความเอง
- ไฟล์ `docs/servers.md` เป็น untracked ที่มีอยู่ก่อนเริ่ม ไม่แก้และไม่ commit

## Handoff - 2026-10-27 (Codex: รับรายงาน UAT 14 ข้อ)
- Commits: `faf7258` ป้ายราคาแก้ไข/ลบ, `53b32ef` Pipeline AJAX ค้นลูกค้า, `6249c39` จำกัด Backup/schema เฉพาะ central admin, `84a2631` รายการสมาชิกก่อนฟอร์ม, `8d04c72` ซ่อนหมวดยกเลิกใน Web POS, `759548d` เตือน/กรองผู้ใช้ไม่มีสาขา, `cd94810` แนะนำตั้งบัญชีธนาคารและ validation, `4f53022` อธิบายราคา fallback, `b9ef413` เครื่องมือรายงาน read-only และลบป้ายทดสอบตรงตัว; commit ถัดมาเพิ่ม x-data ให้ validation ฟอร์ม Pipeline ทำงาน
- ทำอะไร: แก้โค้ดตามข้างต้น พร้อมเอกสารแยกผลตรวจทุกข้อและงานที่ยังต้องข้อมูลจริงใน `docs/uat/2026-10-27-menu-readiness.md`; บัญชีส่วนกลางยังให้ branch_id=null ตามหน้าที่ ไม่ตั้งสาขาเดาเอง
- ข้อข้อมูลจริง: เตรียม `erp:uat-readiness --dry-run` (อ่านอย่างเดียวเสมอ ไม่เชื่อม MSSQL) รายงานผู้ใช้/ธนาคาร/ลูกค้าที่ข้อมูลขาด/ผู้จำหน่าย 9,A00003/เอกสารที่ต้องตรวจ/วันที่ PO และรอบรับ/ราคาสินค้า/legacy import/ยอดวันนี้และ7วัน; `erp:remove-test-price-tag --dry-run` ตรวจเฉพาะ TEST01 + TEST-Claude ก่อนคำสั่งลบจริงที่เก็บ audit และปฏิเสธชื่อไม่ตรง ยังไม่ได้รันทั้งสองบน production
- ผลตรวจที่ควรรู้: dashboard ค่าเริ่มต้น 7 วัน ส่วน executive วันนี้ ต้องเทียบวัน/สาขาเดียวกันก่อนชี้ว่า GL ผิด; product_prices 0 แถวไม่ได้แปลว่าสินค้า sync 0 เพราะ POS fallback default_price; ห้าม import ประวัติ BPlus เพื่อแก้รายงาน 0 โดยขัดนโยบาย legacy
- ทดสอบ: `php artisan test` รอบสุดท้าย 556 tests, passed 555, skipped 1, ไม่มี failure/error, runner รายงาน incomplete 6 เหมือน baseline; 4023 assertions; รันทั้งชุดระหว่างแต่ละกลุ่มแก้ไขด้วย; `vendor/bin/pint --dirty` ผ่าน; `git diff --check` ผ่าน; `node --check` สคริปต์ Pipeline ผ่าน (แทน Blade route ด้วย URL ชั่วคราวเฉพาะตรวจ syntax)
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ UAT เบราว์เซอร์/อุปกรณ์จริง ไม่ทดสอบ PostgreSQL หรือ production flow; ไม่มี migration ใหม่; เปลี่ยนสิทธิ์ Backup/schema ให้ต้องมี global users.manage+settings.manage จึงต้องตรวจ admin จริงก่อน deploy; การซ่อนหมวดแก้เฉพาะ Web POS ไม่ใช่ Python POS
- Deploy: ยังไม่ deploy; ไม่ลบ TEST01 หรือธุรกรรม production ไม่แก้ master data จริง
- รอข้อมูลจากเจ้าของ: mapping ผู้ใช้→สาขา และบัญชีธนาคาร/ผังบัญชีจริง (ถามแล้วระหว่างทำงาน ยังไม่ตอบ); เกณฑ์ลูกค้า 291 ราย/รายการธุรกรรมทดสอบที่ยืนยันแล้ว/รายงาน BPlus และวันสาขาที่คาดหวัง
- งานถัดไป: รอคำสั่ง deploy ตาม OPERATIONS; รัน dry-run ให้เจ้าของดูก่อนแก้ข้อมูลจริง; งาน session ก่อนข้อ 11–14,16–18 ยังคงค้าง โดยเฉพาะ void กลับ stock/GL/AR/AP และการเลือกบัญชีธนาคารผูก GL ทุกหน้ารับจ่าย ห้ามใช้ reset-transactions แทนการล้างเฉพาะเอกสารทดสอบ
- ไม่แตะ `docs/servers.md` ที่ untracked อยู่ก่อนเริ่ม

## Deploy - 2026-10-27 (Codex: UAT fixes และงาน session เดิม → production)
- เจ้าของสั่ง `deploy`; ใช้ GitHub Actions `Deploy ERP` production run `40492657123` จาก commit `64ee96e76e6758be041477bd592d87b2492feeed`: test และ deploy สำเร็จทั้งคู่; frontend build ผ่าน; rsync ไม่มี --delete
- Scope: รวมโค้ดหลัง deploy เดิม `f63f66f` ทั้ง AP payments, quotation conversion, sale-return source, credit settlement, billing-note observer และ UAT menu fixes ที่ส่งมอบถึง `adf8d3b`
- Backup ก่อน deploy: `/var/www/jeterp/storage/app/backups/erp-db-20261027-175611.sql.gz`; erp:health ก่อน deploy ผ่านทุกข้อ; ตรวจอ่านอย่างเดียวพบ active central admin ที่มี global users.manage+settings.manage 1 บัญชี
- รอบแรก `40492365759` ถูก CI test บล็อกก่อน deploy เพราะ PosCategoryVisibilityTest พึ่ง Vite manifest ในเครื่อง dev; แก้ด้วย withoutVite() ใน `64ee96e` ตามขอบเขตเทสต์ (ไม่ข้าม assertions); รัน php artisan test ในเครื่องซ้ำผ่าน 556 tests (555 passed, 1 skipped, runner incomplete 6 เหมือน baseline) แล้ว push และ deploy รอบใหม่สำเร็จ
- Migration production: `2026_10_27_000001` supplier allocation, `000002` unreferenced-return permission, `000003` source_document_id, `000004` credit_settlement — DONE ทั้ง 4 ใน deploy log และตรวจ migrate:status บน server เป็น batch 130 Ran ทั้งหมด
- ตรวจหลัง deploy: erp:health ผ่าน DB/Migration/Backup/ขาย-GL/Storage/Queue (failed jobs 0); HTTP /login และ /build/manifest.json = 200; /pos, /price-tags, /crm/pipeline, /members, /operations, /database-structure = 302 ไป authentication ตามปกติ
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ UAT หลังล็อกอินหรือสร้างเอกสารธุรกิจบน production ไม่ยืนยัน flow อุปกรณ์จริงจาก HTTP smoke อย่างเดียว
- ข้อมูลจริง: ไม่ได้รัน erp:remove-test-price-tag, erp:prune-products, reset-transactions หรือแก้ master data; TEST01 และข้อมูลทดสอบยังรอตรวจ dry-run/ขั้นตอนเดิม การอนุมัติ deploy ไม่ได้ขยายเป็นการล้างข้อมูล
- งานถัดไป: UAT ป้ายราคา/Pipeline/สมาชิก/สิทธิ์ admin บน production และรับ mapping ผู้ใช้→สาขา/บัญชีธนาคารจริง; รายละเอียดคงค้างใน docs/uat/2026-10-27-menu-readiness.md

## Handoff - 2026-10-27/28 (Claude: ล้างข้อมูลเก่า + นำเข้าลูกค้า/สินค้าชุดใหม่ บน production)
- Commits: `7e9bf8a` erp:purge-products, `7f391ba`+`34a6fd7` erp:purge-legacy-masters, `60b1420`+`57e3a9f` erp:import-popstar-export, `ac9b8da` erp:apply-unit-export (ทุกตัวมี --dry-run, ต้องมี backup ≤2 ชม., transaction เดียว, มี Feature test)
- เจ้าของรันเองบน production ตามลำดับ (deploy ล่าสุด `57e3a9f` run 40525603394): backup `erp-db-20261027-214430` → reset-transactions (1,056 แถว) → purge-products (5,332) → สร้างประเภท 900 "ค่าขนส่ง/บริการ" → backup `erp-db-20261027-215806` → purge-legacy-masters (ลูกค้า 7,422, พนักงานขาย 45, legacy_table_mappings 311) → import-popstar-export
- ผลหลังนำเข้า (ตรวจแล้ว): customers 7,183 (ตัดซ้ำชื่อ+เบอร์ 19), contacts 7,563, products 4,057 (active 3,637; CC ปิดใช้ 420 = ต้นทุน 0/#ยกเลิก#), barcodes 7,658 (SCALE_PLU 801xxx 76; ไม่นำเข้า 801 ที่ยกเลิก 7 ตัว), salesmen 0; erp:health ผ่านทุกข้อ
- ลบ MSSQL_SOURCE_* ออกจาก .env production แล้ว (สำรองที่ `.env.bak-20261027-mssql` ยังมีรหัสผ่าน รอเจ้าของสั่งลบ); LEGACY_POS_SYNC_SECRET ยังอยู่
- ค้าง/ความเสี่ยงก่อน go-live 5 พ.ย. (B006 อำนาจเจริญ):
  1. **ยังไม่ deploy `ac9b8da`** แล้วรัน `erp:apply-unit-export storage/app/imports/legacy_price_units.tsv` (ข้อมูลจากหน้า p_product1.php ของเว็บระบบเดิม อ่านอย่างเดียว) — ตอนนี้ **is_vat=false ทุกสินค้า** และทุกบาร์โค้ด unit_factor=1 (หน่วย PCS) ลัง/แพ็กตัดสต๊อกผิด; 36 SKU หน่วยขัดกันต้องตั้งเอง
  2. ไม่มีพนักงานขาย/แคชเชียร์เลย ต้องตั้งแคชเชียร์ + PIN B006 ใหม่ (เจ้าของตั้งเอง)
  3. สต๊อกเป็น 0 ทุกตัว ต้องรับเข้า/นับตั้งต้น (เว็บเดิมไม่มีคลังอำนาจเจริญ)
  4. สินค้า ~2,400 SKU ไม่ปรากฏในเว็บระบบเดิมเลย (น่าจะเลิกขาย) — เสนอเจ้าของย้ายไป CC ปิดใช้ ยังไม่ได้คำตอบ
  5. บัญชีธนาคาร/QR บริษัท (ยังเป็นเบอร์ส่วนตัว)
- ไฟล์ที่มีข้อมูลลูกค้าบนเซิร์ฟเวอร์: `storage/app/imports/popstar_customers_products.txt` ควรลบหลังเจ้าของยืนยัน
- auto-mode ของ Claude ไม่อนุญาตให้ Claude รันคำสั่งลบ/deploy บน production เอง เจ้าของรันเอง

## Handoff - 2026-10-28 (Claude: ปิดรายการแก้ข้อ 11–18 + จัดสาขา/คนขายสำหรับ go-live B001)
- ข้อมูล production ที่เจ้าของรันแล้ว: unit/VAT จาก BPlus (`erp:apply-unit-export` 4,057 สินค้า, VAT 2,181), ปิดสินค้าที่ BPlus ปิด (เปิดใช้ 1,622), เติมบาร์โค้ด BPlus 1,329 + รหัส 6 หลักให้สินค้าเปิดใช้ครบ, แก้ราคาหลักเป็นหน่วยฐาน 676 + 6 ตัวตามเจ้าของ, `erp:reset-branches` เหลือ HQ + B001 อำนาจเจริญ (เดิม B006), `erp:setup-branch-pos-staff` amnat + B001 แคชเชียร์ + M001 หัวหน้า (เจ้าของตั้ง PIN เอง), ลบหน้า/API/ข้อมูลระบบเดิมทั้งหมด
- โค้ดรายการแก้: ข้อ 11 `f890652` DocumentVoidService (ขายเชื่อ/ขายสด/รับคืน/ซื้อ/ใบเสร็จ กลับสต๊อก GL AR/AP สมุดเงินสด audit, สิทธิ์ใหม่ `documents.void`), ข้อ 13 `1af0c3a`, ข้อ 12 `336de04` เลือกบัญชีธนาคาร, ข้อ 16 `a51a707` เลขใบจอง BK+สาขา+วันที่, ข้อ 14 `5d46e5b`, ข้อ 17 `ea0b0b1` (`erp:repair-master-names`, `erp:report-duplicate-product-names`; เปลี่ยนชื่อคลังวารินไม่ต้องทำแล้วเพราะลบสาขา), ข้อ 18 `372565e`
- ทดสอบ: phpunit 616 ผ่าน, POS e2e CI + PostgreSQL UAT ผ่านบน `372565e`
- ยังไม่ deploy `f890652..372565e` (มี migration `documents.void`)
- ค้าง: ชื่อผู้จำหน่ายเพี้ยน 10 ราย ต้องดึงจาก BPlus APFILE (สคริปต์ให้เจ้าของรัน) แล้วรัน `erp:repair-master-names --suppliers=...`; หน่วยเพี้ยนไม่มีใครใช้ 74 รายการ `--drop-unused-units`; QR/บัญชีธนาคารบริษัท; สต๊อกตั้งต้น; เครื่อง POS จริง; คู่มือเทส `docs/uat/2026-10-28-b001-golive-test.md`

## Handoff - 2026-10-29 (Codex: POS Python unit coverage production preflight)
- แก้ POS barcode cart ให้ใช้ราคาบาร์โค้ด/หน่วยขายที่ ERP ส่งมา, เก็บ unit ID/name ใน SQLite, ไม่รวมบรรทัดขายที่เป็นคนละบาร์โค้ด/หน่วย; ปรับ planner ให้เลือกสินค้าที่มีสต็อกโดยยังบังคับครอบคลุม unit/barcode universe ทั้งแค็ตตาล็อก และตรวจ exact barcode/ราคา live ก่อนเปิดกะ
- Production read-only preflight ผ่าน: เครื่อง `POS-B001-01`, branch 34, สินค้า active 1,622; plan ที่มีสต็อก 82 SKU ครอบคลุมหน่วยขาย 109 class และ barcode `CUSTOM`, `EAN13_STANDARD`, `SCALE_PLU`; exact lookup/ราคา ERP ตรงครบ 109 barcode
- ใบรับเข้าทดสอบที่บันทึกแล้ว: `POB00120261029001`, 82 SKU × 10 หน่วยฐาน, ฿48,086.80 ซื้อเชื่อกับ `UAT-POS-TEST`; เป็นสต็อก/เจ้าหนี้จริง ต้องให้เจ้าของจัดการก่อนเปิดขาย 5 พ.ย. ห้ามล้างเอง; ใบ `POB00120261028001` ถูกยกเลิกและกลับรายการครบ ยอดสุทธิเป็นศูนย์
- POS smoke: รอบแรกหยุดก่อนเปิดกะเพราะ plan เลือก `102397` ที่สต็อก 0; ไม่มี POS shift หรือบิลจากรอบนั้น หลังปรับ planner preflight ผ่านแล้ว แต่ยัง **ไม่ได้** ล็อกอิน/เปิดกะ/ขาย/นำเงินออก/ปิดกะ; เลขบิลและ server shift id จึงยังไม่มี
- ให้เจ้าของรันต่อใน Terminal เพื่อกรอก PIN เองแบบซ่อนตัวอักษร แล้วสคริปต์จะทำรายการขายจริง: `cd apps/pos-python && python3 -u e2e/pos_smoke_production.py --token-from-ssh --unit-coverage`; ห้ามใส่ PIN ในแชต/ไฟล์/log และห้ามล้างบิลหรือกะทดสอบเอง
- ทดสอบล่าสุด `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`: 244 tests ผ่าน; `--help`, AST parse และ `git diff --check` ผ่าน; ยังไม่ deploy

## Handoff - 2026-10-29 (Codex: ตรวจฟอร์ม/บันทึก และเร่ง toast)
- Commit: `f83c9d9`
- ทำอะไร: toast สำเร็จทั่วไปยังแสดงมุมขวาบน แต่ปิดใน 2.2 วินาที (เดิม 2.6–3 วินาที); ลดเวลา animation เข้า/ออกเหลือ 180 ms; error popup ยังคงแสดง 5.2 วินาทีเพื่อให้อ่านทัน
- ทดสอบ: `php -d memory_limit=512M vendor/bin/phpunit` ผ่าน 630 tests, 1 skipped, 6 incomplete, 4,376 assertions; `php artisan test --filter=RouteIntegrityTest` ผ่าน 3 tests / 932 assertions (หน้า GET และฟอร์ม literal Blade 139+ จุด); `DashboardLayoutTest` ผ่าน 12 tests / 44 assertions; `git diff --check` ผ่าน
- หมายเหตุ runner: `php artisan test` ใช้ subprocess ที่ยังจำกัด 128 MB และหยุดตอนสร้าง MIME ของ XLSX ใน `ReportExportTest`; รัน PHPUnit โดยตรงที่ 512 MB แล้วผ่านครบ
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้เดินคลิกทุกปุ่มใน browser ที่ล็อกอิน production; ขอเจ้าของล็อกอินใน Chrome ก่อนตรวจหน้าจอ งานบันทึกขาย/ซื้อ/รับชำระ/โอนที่มีผลต่อ stock หรือบัญชีจริงไม่ยิงซ้ำจาก browser; automated feature suite ครอบคลุม flow บันทึกบนฐานทดสอบ
- Deploy: ยังไม่ deploy
- งานถัดไป: ตรวจ production UI แบบอ่าน/validation เมื่อเจ้าของพร้อมล็อกอิน; หากต้องยิง save จริง ให้ใช้ staging/ฐานทดสอบ หรือกำหนดเอกสารทดสอบและการกลับรายการที่อนุมัติชัดเจน

## UAT - 2026-10-29 (Codex: production deployment และ POS preflight)
- Commit ที่ปล่อย: `11574f6`; GitHub Actions Deploy ERP production run `40869177182` ผ่านทั้ง test, build และ deploy
- `erp:health` หลังปล่อย: ฐานข้อมูล, migration, backup (16.7 ชั่วโมง), ขาย-GL, ตรวจนับค้าง, storage และ queue ผ่าน; failed queue 0
- POS read-only preflight: `POS-B001-01`, branch 34, catalog สินค้า 1,622; 109 หน่วยขาย/บาร์โค้ดทั้ง `CUSTOM`, `EAN13_STANDARD`, `SCALE_PLU` ตรงรหัสและราคากับ ERP; แผน 82 SKU ไม่เกิน 10 หน่วยฐานต่อ SKU
- `python3 -m unittest discover -s tests`: 244 ผ่าน
- สคริปต์ production POS หยุดที่ prompt PIN ของ B001 ตามข้อกำหนดให้เจ้าของกรอกเอง; ยังไม่เปิดกะ/สร้างบิล/นำเงินออก/ปิดกะ จึงไม่มีเลขกะหรือเลขบิลจากรอบนี้
- Browser UAT ยังรอเจ้าของล็อกอินในแท็บ ERP; ยังไม่ได้ตรวจคลิกปุ่มและฟอร์มบน production หลัง deploy
- ไม่ล้างข้อมูลหรือสต๊อก; เมื่อทำ POS UAT ต่อ ให้เก็บเลขบิล/กะทั้งหมดเพื่อกลับรายการและเคลียร์ภายหลังตามที่เจ้าของกำหนด

## Handoff - 2026-10-30
- Commit: `54cbed3`
- ทำอะไร: เพิ่มหน้าแก้ไขใบจองสำหรับรายการที่ยังไม่แปลง/ไม่เริ่มส่งของ โดยคงเลข BK เดิมและย้ายยอดจองสต๊อกแบบ transaction; เลือกลูกค้าแล้วดึงสายการขายตามข้อมูลลูกค้าได้และยังเลือก “ไม่ระบุ” ได้; แสดงเลขชุดใหม่ BK + สาขา + วันที่ + ลำดับให้ชัดเจน; เปลี่ยนคำเตือนตรวจฟอร์มรวมถึง “จำนวนจองเกินสินค้าพร้อมจอง” ให้เป็น toast มุมขวาบน
- ทดสอบ: `php -d memory_limit=512M vendor/bin/phpunit tests/Feature/BookingSalesAreaTest.php` ผ่าน 10 tests / 56 assertions; `php -d memory_limit=512M vendor/bin/phpunit` ผ่าน 635 tests (634 passed, 1 skipped), 4,407 assertions, incomplete 6; `vendor/bin/pint --dirty`, `git diff --check`, `node --check` สำหรับ JS ของฟอร์ม และตรวจ route แก้ไขผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ทดสอบคลิกบน production หลัง deploy; screenshot มีสินค้าคงเหลือพร้อมจอง 0.00 จึงบล็อกการจองอย่างถูกต้อง แม้ย้าย popup ไปมุมขวาบนแล้วก็ยังต้องมีสต๊อกพร้อมจองก่อนบันทึก; ไม่ได้สร้าง/แก้เอกสาร production
- Deploy: ยังไม่ deploy
- งานถัดไป: deploy ตามขั้นตอน `docs/OPERATIONS.md` เมื่อเจ้าของสั่ง แล้วตรวจหน้าใบจองจริงและตำแหน่ง toast บน production

## Handoff - 2026-10-30 (สิทธิ์ IT สำหรับทดสอบ POS)
- Commit: `dd0dd63`
- ทำอะไร: ตรวจหน้า “ผู้ใช้และสิทธิ์” บน production พบ role IT_MGR มี `pos.use`/`pos.void` แต่ไม่มี `pos.sell`/`pos.cash.manage`; เพิ่ม migration ให้ IT_MGR ใช้ POS flow ปกติได้: เปิดกะ/ขาย/ปิดกะและจัดการเงินลิ้นชัก โดยไม่เพิ่มสิทธิ์อนุมัติส่วนลดพิเศษหรือขายต่ำกว่าทุน
- ทดสอบ: `php -d memory_limit=512M vendor/bin/phpunit tests/Feature/ItPosUatAccessTest.php` ผ่าน 1 test / 10 assertions; `php -d memory_limit=512M vendor/bin/phpunit` ผ่าน 636 tests (635 passed, 1 skipped), 4,417 assertions, incomplete 6; `vendor/bin/pint --dirty` และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: migration ยังไม่รันบน production; หลัง deploy role IT_MGR จะขายได้บน POS ทุกสาขาที่อุปกรณ์/สต๊อก/กะพร้อม และจะต้องตั้ง PIN ด้วยตนเองก่อนล็อกอินแคชเชียร์; บิล POS ที่บันทึกจะลงยอดขาย/สต๊อก/บัญชีจริง
- Deploy: ยังไม่ deploy
- งานถัดไป: เจ้าของสั่ง deploy ก่อนจึงมีผลบน production; หลัง deploy ตรวจ role และให้เจ้าของตั้ง PIN เอง แล้วค่อยทดสอบด้วยเอกสารที่จดเลขไว้สำหรับกลับรายการ

## Handoff - 2026-10-30 (ตัวเลือกสินค้าแบบหน้าต่างค้นหากลาง)
- Commit implementation: `572929c`
- ทำอะไร: รวมการเลือกสินค้าลงเอกสารให้ใช้หน้าต่างค้นหากลางแบบหน้าใบขอซื้อ ค้นหารหัส/ชื่อ/บาร์โค้ด ดูหน่วยและราคา และเลือกด้วยเมาส์หรือปุ่มลูกศร/Enter; ใช้กับใบจอง ใบขาย ใบซื้อ ใบคืน ใบเสนอราคา งานโอน/เบิก/ปรับ/แปรรูป การผลิต OCR ตารางราคา Flash sale ป้ายราคา และแคมเปญโปรโมชั่น; เอารายการสินค้า preload 300/1000 รายการออกจากบางหน้าเพื่อให้ค้นหาได้ครบผ่าน endpoint เดิม
- ทดสอบ: `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 637 tests (636 passed, 1 skipped), 4,421 assertions, incomplete 6; regression tests ตัวเลือกแคมเปญ/การผลิตผ่าน; `php artisan view:clear`, `php artisan view:cache`, PHP lint, Pint และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้คลิกทดสอบ UI บน production และไม่ได้บันทึกเอกสารจริง; การค้นหาเรียก endpoint สินค้าเดิมและขึ้นกับสิทธิ์ที่หน้าเดิมกำหนด
- Deploy: ยังไม่ deploy
- งานถัดไป: push commit และรอเจ้าของสั่ง deploy ก่อนตรวจหน้าใช้งาน production

## Handoff - 2026-10-30 (แก้ปุ่มปิดหน้าต่างยกเลิกเอกสาร)
- Commit: `21a8078`
- ทำอะไร: แก้ backdrop โมดัลยกเลิกเอกสารให้ใช้ `d-flex` เฉพาะตอนเปิด เพื่อไม่ให้ Bootstrap บังคับแสดงทับคำสั่งซ่อนจาก Alpine; เพิ่ม regression test ตรวจคลาสและปุ่มปิด
- ทดสอบ: `php -d memory_limit=512M vendor/bin/phpunit tests/Feature/DocumentVoidTest.php` ผ่าน 9 tests / 52 assertions; `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 638 tests (637 passed, 1 skipped), 4,425 assertions, incomplete 6; `vendor/bin/pint --dirty` และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ไม่มีสำหรับการปิดโมดัล; ไม่ได้กดยกเลิกเอกสารและเอกสาร production ยังคงเดิม
- Deploy: GitHub Actions Deploy ERP run `40997413458` (#93) สำเร็จบน production ที่ commit `95a14f67f5765667f429ccb039593f395249d267`; test, asset build, deploy และ `php artisan erp:health` ผ่าน
- ตรวจหลัง deploy: เปิด `/sales/4` และทดสอบเปิดโมดัลแล้วกด “ปิด”; โมดัลหายไปและยังแสดงใบขาย `DSB00120261030001` ตามเดิม
- งานถัดไป: ไม่มี

## Handoff - 2026-10-30 (Codex: flow ใบจองส่งสินค้า → ใบขาย)
- Commit: `4efae2343e20561e05f448c9e3f5bd96a40c786b` (`Enforce booking delivery and sales flow`), push `main` สำเร็จ
- ทำอะไร: ใบส่งของชั่วคราวระบุชัดว่าเป็นเอกสารประกอบและไม่ลงขาย; ใบขึ้นของบันทึกจำนวนที่ตรวจจริงและบังคับให้ของครบตามใบจองก่อนยืนยันขึ้นรถ; หากของขาดยังแก้ใบจองได้ก่อนรถออก โดยล้างรายการขึ้นของเก่าและให้ตรวจใหม่; ลำดับบอร์ดเป็นขึ้นรถ → กำลังส่ง → ส่งครบ พร้อม audit log; ใบขายเชื่อของการส่งจะออกได้เมื่อใบขึ้นของครบและส่งจริงแล้วเท่านั้น ใช้วันที่ส่งจริงทั้งวันที่เอกสาร เลขที่ และวันครบกำหนดชำระ พร้อมปฏิเสธวันที่ในงวดบัญชีปิด
- ทดสอบ: `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 643 tests (642 ผ่าน, 1 skipped), 4,473 assertions, incomplete 6; ทดสอบเฉพาะ 3 ชุดใบจอง/ขนส่ง/ขายผ่าน 29 tests / 215 assertions; `CashTransferScreenTest` ผ่าน 5 tests / 26 assertions; `vendor/bin/pint --dirty`, `git diff --check`, `php artisan view:cache` ผ่าน
- ข้อจำกัด runner: `php -d memory_limit=1G artisan test` ในเครื่องหยุดที่ 128 MB ระหว่างตรวจ MIME ของ XLSX ใน `ReportExportTest`; รัน PHPUnit ตรงด้วย memory 1 GB แล้วผ่านครบ
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ทำ browser UAT บน production; ไม่มี migration และไม่มีการแก้ข้อมูลธุรกิจ production; สินค้าที่ขาดต้องปรับใบจองก่อนขึ้นรถ ส่วนการส่งบางส่วนยังไม่มี workflow แยกเที่ยวในระบบ
- Production preflight: GitHub Actions run `41000157976` ผ่าน; backup `erp-db-20261030-105715.sql.gz` (788K), PostgreSQL restore drill ผ่าน, `health=ok`, `migrations_pending=0`, counts ตรงกันหลัง restore
- Deploy: GitHub Actions `Deploy ERP` run `41000130298` สำเร็จบน production ที่ commit ข้างต้น; test, asset build, upload และ `scripts/deploy.sh` ผ่าน (รวม `php artisan erp:health`)
- งานถัดไป: ทำ browser UAT ตามขั้นตอนใบจอง/ขึ้นรถ/ส่งของบน production โดยไม่สร้างเอกสารจริง เว้นแต่เจ้าของสั่งทดสอบการบันทึก

## Handoff - 2026-10-30 (Codex: สคริปต์เติมสต๊อกสินค้าเพื่อ UAT POS)
- Commits: `2390013c444bbb76b71af2ac5154ddfb72cf82dd` (สคริปต์/เวิร์กโฟลว์) และ `a33c51e` (ปรับเพดานยอดให้เทียบความละเอียด 4 ตำแหน่งของเอกสาร); push แล้วที่ `origin/main`
- ทำอะไร: เพิ่ม Artisan command `erp:uat-receive-all-active-products` และ GitHub Actions `UAT receive all active products`; preview เป็นค่าเริ่มต้น เติมเฉพาะจำนวนที่ขาดให้สินค้าที่เปิดใช้ขายได้หนึ่งครั้งต่อหน่วยขายที่มี barcode โดยใช้ทุนรับเข้าล่าสุดหรือทุนเฉลี่ย และผู้ขาย UAT `UAT-POS-TEST`; บันทึกจริงผ่าน `PurchaseService` ปกติ จึงสร้างใบซื้อเชื่อ เพิ่มสต๊อก เปิด AP และลง GL
- การ์ดป้องกัน: โหมดจริงต้องระบุ admin ผู้บันทึก, เพดานยอดซื้อ, คำยืนยัน; ล็อกสาขาและตรวจ reference ซ้ำใน transaction; สินค้าไม่มีต้นทุนหรือขาด lot/วันหมดอายุหยุดทั้งชุด และปฏิเสธ lot หมดอายุ; ไม่มีการเพิ่มสิทธิ์ admin และไม่ได้ใช้ขั้นอนุมัติใบขอซื้อเพื่อเลี่ยงกฎ self-approval
- ทดสอบล่าสุด: `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 649 tests (648 ผ่าน, 1 skipped), 4,517 assertions, incomplete 6; test สคริปต์ 6 tests / 44 assertions; Pint, PHP lint, workflow YAML parse และ `git diff --check` ผ่าน
- Production preflight: run `41002024039` ผ่าน; backup `erp-db-20261030-111714.sql.gz` (792K), PostgreSQL restore drill ผ่าน, `health=ok`, `migrations_pending=0`; ก่อนรับเข้ามี products 4,057, documents 5, GL journals 11, stock balances 83, stock movements 85
- Deploy: command/workflow รุ่นเริ่มต้น deploy ผ่าน run `41001541659`; รุ่นแก้ precision deploy ผ่าน run `41002092081` (test, asset build, upload และ `scripts/deploy.sh` ผ่าน)
- Production preview: run `41002241005` ผ่านแบบ dry-run; B001 / `UAT-POS-TEST`, active products 1,623, ครบสต๊อกแล้ว 21, รับเพิ่ม 1,602 บรรทัด รวม 19,689 หน่วยฐาน, ประมาณใบซื้อเชื่อ/AP ฿818,160.88 (ยอดเอกสาร 818,160.8800); ไม่แจ้งต้นทุนหรือ lot metadata ขาด; preview ไม่เปลี่ยนข้อมูล
- รับจริง: ยังไม่ได้สร้างเอกสารและไม่มีเลขใบซื้อ เพราะ auto-review ปฏิเสธการสร้างใบซื้อเชื่อจริง ฿818,160.8800 สำหรับ 1,602 รายการ โดยให้ขออนุมัติจากเจ้าของสำหรับยอดและผลกระทบ stock/AP/GL ที่แน่นอนก่อน; ห้ามลองส่งซ้ำหรือเลี่ยง reviewer; reference ที่ตั้งใจใช้คือ `UAT-ALLSKU-B001-20261030`
- งานถัดไป: รอเจ้าของยืนยันยอดรับเข้าจริง; เมื่อได้รับอนุมัติแล้วให้ dispatch workflow `mode=receive` ด้วย reference และ cap ที่ยืนยัน แล้วบันทึกเลขใบซื้อ/ยอดรับจริงก่อนทำ UAT POS

## Handoff - 2026-10-30 (Codex: แก้หน้าต่างเลือกสินค้าถูกโมดัลบังและค้นหาหน่วง)
- Commit: `4046471` (`Fix shared product picker layering and search`)
- ทำอะไร: ย้ายหน้าต่างเลือกสินค้าแบบใช้ร่วมกันไปไว้ใต้ `body` ด้วย Alpine teleport และยกชั้นแสดงผลเหนือโมดัลเอกสาร; ลด debounce ค้นหาจาก 220 เป็น 100 ms และยกเลิกคำขอเก่า/ละทิ้งผลลัพธ์ที่มาช้า เพื่อไม่ให้ผลค้นหาล่าสุดถูกเขียนทับ
- ทดสอบ: `php artisan test --filter=ProductPickerSharedTest` ผ่าน 6 tests / 63 assertions; `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 650 tests (649 ผ่าน, 1 skipped), 4,532 assertions, incomplete 6; `vendor/bin/pint --dirty`, `php artisan view:clear`, `php artisan view:cache` และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ตรวจภาพใน browser หลังแก้; แท็บ Chrome ปัจจุบันอยู่ที่ใบปรับปรุงสต็อก production จึงไม่ได้คลิกหรือบันทึกข้อมูลจริง; ไม่มี migration และไม่ได้แก้ข้อมูล production
- Deploy: ยังไม่ deploy; การส่ง `Deploy ERP` ไป production ถูก auto-review ปฏิเสธเพราะเป็นการปล่อยโค้ดที่อาจกระทบระบบจริง และยังต้องการคำสั่งอนุมัติโดยตรงสำหรับการเปลี่ยนแปลงรอบนี้
- งานถัดไป: deploy เมื่อเจ้าของสั่ง แล้วตรวจเปิดตัวเลือกสินค้าจากใบจองและหน้าเอกสารอื่นว่าหน้าต่างอยู่ด้านหน้าและผลค้นหาตอบสนองทันที

## Handoff - 2026-10-30 (Codex: จัดหน้าใบส่งของให้เป็น A5 แนวนอนจริง)
- Commit: `ee5dbde` (`Fix delivery note A5 landscape layout`)
- ทำอะไร: แก้ CSS กลางที่บังคับหน้าตัวอย่างเป็น A4 แนวตั้ง ทั้งที่ `@page` กำหนด A5 landscape; แยกหน้าใบส่งของให้แสดงกรอบ 210×148 มม., ลดระยะ/ตัวอักษรให้ข้อมูลและยอดรวมพอดี และ override ขนาดจริงตอนพิมพ์
- ทดสอบ: `php artisan test --filter=PrintablePageSizeTest` ผ่าน 3 tests / 11 assertions; `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 650 tests (649 ผ่าน, 1 skipped), 4,540 assertions, incomplete 6; `vendor/bin/pint --dirty`, `php artisan view:clear`, `php artisan view:cache`, `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ไม่ได้ทดลองพิมพ์กับเครื่องพิมพ์จริง; ทดสอบขนาดจาก CSS และ regression test; ไม่ได้แก้หรือสร้างเอกสาร production
- Deploy: ยังไม่ deploy
- งานถัดไป: deploy เมื่อเจ้าของสั่ง แล้วตรวจตัวอย่างใบส่งของบน Chrome และในหน้าต่างพิมพ์ว่าเลือก A5 แนวนอนและยอดไม่ล้น

## Handoff - 2026-10-30 (Codex: รหัสผ่าน ERP ชั่วคราว 6 หลัก)
- Commit: `0ba7ff7` (`Use six-digit temporary ERP passwords`)
- ทำอะไร: เปลี่ยนรหัส ERP ชั่วคราวที่ออกตอนผู้ดูแลรีเซ็ตรหัส ให้สุ่มเลข 6 หลักด้วย `random_int`; รหัสยังเก็บเป็น hash, ไม่ลง audit log และบังคับผู้ใช้เปลี่ยนรหัสหลังเข้าใช้ครั้งแรก; PIN POS ไม่เปลี่ยน
- ทดสอบ: `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 650 tests (649 ผ่าน, 1 skipped), 4,538 assertions, incomplete 6; `vendor/bin/pint --dirty` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ไม่ได้รีเซ็ตรหัสบัญชี production; รหัส 6 หลักมีชุดค่าที่เป็นไปได้น้อยกว่ารหัสยาว แต่หน้า login จำกัดการลองผิด 5 ครั้งต่อนาทีต่อ username และ IP และบังคับเปลี่ยนเมื่อเข้าได้
- Deploy: GitHub Actions `Deploy ERP` production run `41004046336` สำเร็จบน `main` ที่ commit `fe7b6d35171f30f80c18916b1aac82dd33594f46`; test job และ deploy job ผ่าน รวม asset build, upload และ `scripts/deploy.sh`; health check หลัง deploy ผ่าน (migration up to date, backup 0.4 ชั่วโมง, storage ผ่าน, queue failed jobs 0)
- งานถัดไป: หากต้องการรหัสใหม่ ให้ผู้ดูแลกดรีเซ็ตรหัส ERP ของบัญชีเป้าหมายเองหลัง deploy; งานนี้ไม่ได้รีเซ็ตรหัสบัญชี production

## Handoff - 2026-10-30 (Codex: POS Central ยิงขายผ่าน ERP API)
- Commits: `fdafa60` (`Prove POS Central sales through ERP API`) และ `d8d4fcc` (`Add Windows UAT build for POS Central`)
- ทำอะไร: ตั้ง URL เริ่มต้นของ POS Central เป็น `https://erp.popstarcenter.com` และย้าย config เก่าที่ชี้ `http://localhost:8000` ไป URL บริษัทใน startup ปกติ; เพิ่ม E2E ที่ใช้ตัว UI checkout, local outbox และ SyncWorker ของ POS Central ยิงเข้า Laravel API พร้อม barcode UAT; เพิ่ม step นี้เข้า workflow POS E2E เดิม; เพิ่ม Windows UAT workflow ที่สร้าง ZIP artifact แยก ไม่ publish ทับ installer ใช้งานจริง
- ทดสอบ: POS Central `28 passed`; local Laravel + SQLite E2E ได้ใบเสร็จ `CSUAT20261030001`, สแกน `UAT-BC-0001`, แล้ว `uat:reconcile` ผ่าน GL/ต้นทุน/สต๊อก; POS Python E2E เดิมผ่าน 10/10 เงื่อนไขและได้ reconcile ผ่านหลัง candidate; PHPUnit `651 tests` (650 ผ่าน, 1 skipped), 4,543 assertions, incomplete 6; workflow YAML, PHP lint และ `git diff --check` ผ่าน
- ข้อมูล/ความเสี่ยง: การขายทดสอบทั้งหมดอยู่ใน SQLite ชั่วคราว ไม่มีบิลหรือกะทดสอบถูกสร้างใน production; ยังไม่ได้ deploy หรือเปลี่ยน installer/release ซึ่งยังชี้ `apps/pos-python`; candidate ยังไม่มี migration คิว/กะออฟไลน์จาก POS หลักและยัง sync event น้อยกว่า จึงใช้เป็นตัวทดสอบแยกก่อน
- งานถัดไป: ให้ Windows UAT workflow build ZIP artifact แล้วเจ้าของเปิด POS Central และกรอก Device Token/PIN เองเพื่อทดลองขายผ่าน ERP ตามแผน UAT; ยังไม่สลับ installer ใช้งานจริงจนกว่าจะทบทวนข้อมูลค้างและส่วนต่าง flow

## Handoff - 2026-10-30 (Codex: สิทธิ์ทุกสาขาใน POS Workbench)
- Commit: `479962e` (`Honor all-branch access in POS workbench`)
- ทำอะไร: หน้าเครื่องมือ POS ใช้ `reports.all_branches` ปลดล็อกตัวเลือกสาขาและเปิดดูทุกสาขาเป็นค่าเริ่มต้นสำหรับผู้มีสิทธิ์ (รวม IT/GM); ผู้ใช้สาขายังถูกล็อกสาขาเดิม และผู้ใช้ที่ไม่กำหนดสาขา/ไม่มีสิทธิ์จะไม่เห็นบิลข้ามสาขา
- ทดสอบ: `php -d memory_limit=1G vendor/bin/phpunit` ผ่าน 655 tests (654 passed, 1 skipped), 4,585 assertions, incomplete 6; `vendor/bin/pint --dirty`, PHP lint และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ตรวจหน้า production หลัง deploy; ทดสอบ role scope และการกรองสาขาบน SQLite tests เท่านั้น; ไม่ได้แก้ข้อมูล production
- Deploy: ยังไม่ deploy
- งานถัดไป: deploy ตาม `docs/OPERATIONS.md` เมื่อเจ้าของสั่ง แล้วเปิด POS Workbench ด้วยบัญชี IT เพื่อตรวจว่าตัวเลือก “ทุกสาขา” แสดงบิลจากสาขาต่าง ๆ

## Handoff - 2026-10-31 (Codex: Dashboard รวมยอดและจำกัดตามสิทธิ์สาขา)
- Commit: `bcbfea3` (`Fix dashboard branch visibility`)
- ทำอะไร: Dashboard ใช้ `reports.all_branches` แสดงยอดรวมบริษัทและยอดแยกสาขา; ผู้จัดการหลายสาขาเห็นยอดรวมเฉพาะสาขาที่เลือกใน `user_branch_roles`; ผู้ไม่มี `reports.view` เห็นเพียงโครงหน้า ไม่มีข้อมูลธุรกิจ; จำกัดยอดขาย POS ลูกหนี้ จัดซื้อ และคลังตามขอบเขตเดียวกัน; ปรับคำอธิบายขอบเขตบน Dashboard และช่องกำหนดสาขา
- ทดสอบ: `php -d memory_limit=512M vendor/bin/phpunit` ผ่าน 673 tests (672 passed, 1 skipped), 5,716 assertions, incomplete 6; `DashboardLayoutTest` ผ่าน 15 tests / 60 assertions; `vendor/bin/pint --dirty`, `php artisan view:cache` และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: `php artisan erp:health` ในเครื่อง dev รายงาน migration ค้าง 25 รายการและไม่พบไฟล์ backup; ไม่ได้รัน migration หรือแตะข้อมูล production; ยังไม่ได้ยืนยันภาพ Dashboard บน production หลังแก้
- Deploy: ยังไม่ deploy
- งานถัดไป: deploy ตาม `docs/OPERATIONS.md` เมื่อเจ้าของสั่ง แล้วตรวจด้วยบัญชี IT/GM, ผู้จัดการหลายสาขา และบัญชีที่ไม่มี `reports.view` ว่ายอดรวมและการจำกัดสาขาตรงตามสิทธิ์

## Handoff - 2026-10-31 (Claude: แก้ผลตรวจ Dashboard และขอบเขตสาขา)
- ทำอะไร: สต๊อกบน Dashboard ใช้เจ้าของคลังจาก `default_warehouse_location_id` เมื่อ `warehouses.branch_id` เป็น NULL; ทุกสาขาต้องมาจาก global `reports.all_branches` หรือ system admin (`canSeeAllReportBranches()`); รายงาน, Executive Dashboard และ POS Workbench ใช้สาขาที่มอบหมายจริงผ่าน `resolveReportBranch()` เลือกได้ทีละสาขาในขอบเขตสิทธิ์
- ทดสอบ: `php -d memory_limit=512M vendor/bin/phpunit` ผ่าน 678 tests (677 passed, 1 skipped), incomplete 6; ถอด scope สต๊อกแล้วเทสต์แดงจริง; `P0ReportFiguresTest` เลิกใช้ static user ข้ามเทสต์
- ยังไม่ทดสอบ: PostgreSQL จริงและหน้าจอ production; `addBranchRoles()` ยังไม่ได้แก้เรื่อง role เก่าในสาขาเสริม

## Handoff - 2026-10-31 (Claude: เปลี่ยนคนประจำเครื่องและย้ายสาขาจากหน้าเว็บ)
- ทำอะไร: `/pos-admin` เพิ่ม "เปลี่ยนคน" ต่อเครื่อง (ไม่ต้องออก Token ใหม่) และ "ย้ายสาขา" ต่อคนขาย ทั้งสองอย่างกันกะที่เปิดอยู่และบันทึก audit
- ทดสอบ: phpunit เต็มชุดผ่าน; `PosAdminReassignTest` 3 tests; ยังไม่ได้ทดสอบกับเครื่อง POS จริง
- Deploy: รอเจ้าของสั่ง

## Handoff - 2026-10-31 (Claude: คนขายเข้าเครื่องไหนในสาขาก็ได้)
- ทำอะไร: Device Token ระบุเครื่อง/สาขาเท่านั้น; `/api/pos/cashiers` ส่งทุกคนที่มี `pos.sell` ในสาขาของเครื่อง และ user ที่ผูกตอนออก Token ยังเข้าได้; `pull_cashiers` เลิกกรองตาม `device_user_id`
- ทดสอบ: phpunit ผ่าน 681 tests (680 passed, 1 skipped), incomplete 6; pos-python unit tests ผ่าน; ยังไม่ได้ทดสอบเครื่องจริง
- ความเสี่ยง: PIN ซ้ำในสาขาจะให้เลือกชื่อ; เครื่องต้องอัปเดตแอปถึงจะเห็นทุกคน
- Deploy: รอเจ้าของสั่ง พร้อมออกตัวติดตั้ง POS ใหม่

## Handoff - 2026-10-31 (Claude: POS ถาม PIN ตอนเลือกคนขาย)
- ปัญหา: แอปส่งเลือกชื่อโดยไม่มี PIN แต่ production ตั้ง `pos_passwordless_login=0` จึงได้ 422 "กรุณาระบุ PIN"
- แก้: หน้าเริ่มขายถาม PIN ตาม `cashier_login_mode` ทั้งออนไลน์และออฟไลน์
- ทดสอบ: pos-python unit tests ผ่าน; ยังไม่ได้ทดสอบหน้าจอจริง

## Handoff - 2026-10-31 (Claude: เครื่องไม่ผูกคนขายจากมุมผู้ดูแล)
- ทำอะไร: เพิ่มเครื่องได้โดยใช้ user ภายในซ้ำได้; เอาปุ่มเปลี่ยนคนออก; ย้ายสาขาแล้วเครื่องสาขาเดิมเปลี่ยน user ภายในอัตโนมัติ; POS 0.7.4 บังคับตั้ง PIN ใหม่เมื่อเป็น PIN ชั่วคราว
- ทดสอบ: phpunit ผ่าน 679 tests (678 passed, 1 skipped), incomplete 6; pos-python unit tests ผ่าน; ยังไม่ได้ทดสอบหน้าจอจริง
- งานถัดไป: รอรายชื่อพนักงานรายคน

## Handoff - 2026-10-31 (Claude: ค้นสินค้าด้วยบาร์โค้ด)
- ทำอะไร: เพิ่มบาร์โค้ดในค้นหา Flash Sale, ตารางราคา, ป้ายราคา และ grid POS Python; ต่อจาก `a110746` ของหน้า products
- ทดสอบ: phpunit และ pos-python unit tests ผ่าน; หน้า ERP ที่ใช้ `ilike` ไม่มีเทสต์ SQLite ครอบคลุม
- Deploy: รอเจ้าของสั่ง พร้อม POS รุ่นถัดไป

## Handoff - 2026-10-31 (Claude: ตั้งค่า POS ไม่ใช้รหัส, รายชื่อคนขาย, อนุมัติด้วย PIN หัวหน้า)
- ทำอะไร: เจ้าของสั่งเปิดตั้งค่า POS โดยไม่ใช้ PIN; หน้าเปิดกะแสดง `is_seller` (CASHIER/SALES/BRANCH_MGR); ส่วนลด/แก้ราคาให้หัวหน้าเลือกชื่อใส่ PIN ผ่าน `/api/pos/approver/verify` หรือ credential ออฟไลน์ แทน Local IT PIN
- ทดสอบ: phpunit ผ่าน 681 tests (680 passed, 1 skipped), incomplete 6; pos-python unit tests ผ่าน; ยังไม่ได้ทดสอบหน้าจอจริง
- ความเสี่ยง: ใครที่หน้าเครื่องแก้ Token/ตั้งค่าได้; ต้อง deploy ERP พร้อม POS รุ่นใหม่

## Handoff - 2026-10-31 (Claude: ตั้ง PIN หลังบ้าน และค้นสินค้าที่ POS)
- ทำอะไร: `/pos-admin` ให้ผู้ดูแลตั้ง PIN 4 หลักที่ใช้ได้ทันที; POS Enter แล้วค้นชื่อ/รหัส/บาร์โค้ด เจอรายการเดียวเพิ่มเข้าบิล; เลขอารบิกและถามน้ำหนักเฉพาะสินค้าที่ไม่มีป้ายชั่ง
- ทดสอบ: phpunit ผ่าน 682 tests (681 passed, 1 skipped), incomplete 6; pos-python unit tests ผ่าน; ยังไม่ได้ทดสอบเครื่องจริง

## Handoff - 2026-10-31 (Claude: POS เงินทอน, EAN-13, ส่วนลด)
- ทำอะไร: ย่อหน้าต่างเงินทอน; สแกน 12 หลักหา EAN-13 ที่มี 0 นำหน้าและส่งบาร์โค้ดจริงขึ้น ERP; เจ้าของสั่งให้คนขายใส่ส่วนลดเองโดยไม่ต้องให้หัวหน้าอนุมัติ
- ทดสอบ: pos-python unit tests ผ่าน; ยังไม่ได้ทดสอบเครื่องจริง
- Deploy: รอเจ้าของออกรุ่น 0.7.7

## Handoff - 2026-10-31 (Claude: ใบเสร็จ)
- ทำอะไร: พิมพ์ Windows queue ด้วย QPainter ตัวหนา Tahoma และวัดความกว้างจริง แทน Courier ที่ไม่มีอักษรไทย
- ทดสอบ: pos-python unit tests ผ่าน; ยังไม่ได้พิมพ์จริง
- Deploy: รอเจ้าของออกรุ่น POS ถัดไป

## Handoff - 2026-10-31 (Claude: เปิดกะด้วย PIN อย่างเดียว)
- ทำอะไร: POS โหมด PIN ถามแค่ PIN แล้วรู้ตัวคนขาย; PIN ซ้ำออนไลน์ให้เลือกชื่อ, ออฟไลน์ปฏิเสธ; `/pos-admin` กันตั้ง PIN ซ้ำในสาขา
- ทดสอบ: phpunit ผ่าน 682 tests (681 passed, 1 skipped), incomplete 6; pos-python unit tests ผ่าน; ยังไม่ได้ทดสอบเครื่องจริง

## Handoff - 2026-10-31 (Codex: รับสต๊อก UAT จำนวนคงที่ต่อสินค้า)
- Commit: `b77fac7` (`Allow fixed-quantity UAT stock receipts`)
- ทำอะไร: เพิ่ม `--qty-each` ในคำสั่งและ GitHub Actions UAT ให้ preview/รับเพิ่มจำนวนหน่วยฐานที่ระบุต่อสินค้า active แต่ละรายการ; ค่าเริ่มต้นเดิมยังเติมเฉพาะจำนวนขาด; โหมดบันทึกจริงยังคงต้องใช้ actor, เพดานยอด, คำยืนยัน และ lot/วันหมดอายุครบ
- ทดสอบ: `php artisan test --filter=UatReceiveAllActiveProductsTest` ผ่าน 9 tests / 61 assertions; PHPUnit เต็มผ่าน 685 tests, 5,788 assertions (1 skipped, 6 incomplete); POS Python 253 tests ผ่าน; Pint, YAML parse และ `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้บันทึกรับสินค้าจริง; preview เป็นใบซื้อเชื่อและจะเพิ่มเจ้าหนี้/GL ตามยอดทุนที่คำนวณได้ จึงยังต้องกำหนดเพดานยอดก่อน execute
- Deploy: GitHub Actions `Deploy ERP` run `41192385887` (#110) ผ่านบน production, commit `4a4494e638e4ba85ab7f31febf47ba331877cc48`; health ผ่านครบ (DB, migration, backup 3.3 ชม., sales-GL, stock count, storage, queue)
- Production preview: GitHub Actions `UAT receive all active products` run `41192596510` (#3) ผ่านแบบ dry-run; B001 / `UAT-POS-TEST`, เพิ่ม 10 หน่วยฐานให้ active SKU 1,623 รายการ รวม 16,230 หน่วย; ปัจจุบันมีของขายได้รวม 794 หน่วย; ประมาณยอดใบซื้อเชื่อ/AP ฿1,506,995.30; ไม่พบ warning ต้นทุนหรือ lot metadata ขาด; preview ไม่เปลี่ยนสต๊อก

## Handoff - 2026-10-31 (Codex: เตรียมปรับสินค้า 102204 เป็น 20 แพ็คที่ B001)
- Commit: โค้ดฐาน `bac7cca`; รอบนี้เปลี่ยนข้อมูลผ่าน production UI และบันทึกผลเท่านั้น ไม่มีการแก้โค้ดระบบ
- คำสั่งเจ้าของ: สาขา B001 อำนาจเจริญ, ยอดคงเหลือสุดท้าย 20 แพ็ค และอนุญาตให้เปิดใช้งานสินค้า 102204 เพื่อทดลองขาย
- ทำอะไร: เปิดใช้งานสินค้า `102204` (product ID `35441`, หมูเด้ง TKF แพ็ค 500กรัม (หิ้ว5กก.)); ยืนยันรหัส/บาร์โค้ด `102204`, `8859999010239` และราคาขายเริ่มต้น ฿70.00 คงเดิม; สร้างใบปรับสต๊อก `AJB00120261031003` (document ID `56`) ผ่านบัญชีเว็บที่เปิดอยู่ สถานะ `pending_approval`, คลัง MAIN พื้นที่หลัก - สาขาอำนาจเจริญ, ยอดระบบ 0 → ยอดนับ 20 แพ็ค, ผลต่าง +20
- ตรวจจริง: หน้าสินค้าหลัง reload แสดงใช้งาน 1 / ปิดใช้งาน 0; หน้าเอกสารแสดงสินค้า/สาขา/คลัง/จำนวนถูกต้องและข้อความส่งรออนุมัติสำเร็จ; ตรวจใบปรับก่อนหน้าแล้วเป็นสินค้าอื่น ไม่ใช่ 102204; `git diff --check` ผ่านสำหรับบันทึกนี้
- ยังไม่เสร็จ/งานถัดไป: สต๊อกจริงยังไม่เพิ่มจนกว่าผู้มีสิทธิ์อีกคนอนุมัติที่ `https://erp.popstarcenter.com/stock-adjustments/56`; บัญชีผู้สร้างไม่มีปุ่มอนุมัติเอกสารตนเองตาม maker-checker ใน `docs/OPERATIONS.md`; ไม่ได้สลับบัญชีหรือข้ามขั้นตอนอนุมัติ และไม่ได้รับสต๊อกทั้งแค็ตตาล็อกจริง
- Deploy: ไม่ต้อง deploy (ไม่มีโค้ดระบบเปลี่ยน)

## Handoff - 2026-10-31 (Codex: รายงานคลังค้นหาสินค้าครบทุกหน้า)
- Commit: `a07d9f6` (`Make inventory report searchable across the full product catalogue`)
- สาเหตุที่ยืนยัน: หน้ารายงานเดิมส่งมาแค่ 25 แถว ไม่มี pagination จริง, input ไม่มี auto-submit และสินค้าที่ไม่มี `stock_balances` ถูก inner join ตัดออก; production ส่งคำค้น 102204 แล้วได้ 0 รายการ แม้ทะเบียนสินค้าค้นพบ
- ทำอะไร: รายงานสินค้าคงเหลือใช้ทะเบียนสินค้าครบต่อที่เก็บ รวมยอด 0 โดยไม่เขียนแถวสต๊อก, total ก่อนแบ่งหน้า, ปุ่มเปลี่ยนหน้า, ค้นชื่อ/รหัส/บาร์โค้ดบน server ก่อนแบ่งหน้าและแสดงบาร์โค้ด/หน่วย; ค้นอัตโนมัติ 500 ms ผ่าน fetch คงเคอร์เซอร์และกันผลเก่าทับ; ยังคุมสิทธิ์สาขา; แสดงปริมาณ 8 ตำแหน่งตามระบบ และส่งออก XLSX เป็นตัวเลขโดยเก็บบาร์โค้ดเป็นข้อความ; ปุ่ม Excel ส่ง XLSX จริงและปุ่มพิมพ์ขอชุดสำหรับพิมพ์จาก server
- ทดสอบ: PHPUnit เต็ม 694 tests / 5,895 assertions ผ่านโดยไม่มี failure (1 skipped, 6 incomplete เดิม); ชุดเจาะจง Report/Export/Governance รอบสุดท้าย 22 tests / 180 assertions ผ่าน; StockBalanceReportTest 8 tests / 107 assertions; Node report-search 5 tests ผ่าน (debounce, cursor, stale response, IME, retry, pagination); Pint, PHP/JS syntax, workflow YAML, `git diff --check` ผ่าน; ถอด controller ที่แก้ออกแล้ว regression test รายการนอกหน้าแรกล้มเหลวจริง จากนั้นคืนโค้ดแก้กลับ
- Deploy: กำลังเตรียม deploy ตามคำสั่งเจ้าของเดิม "ถ้าผ่านก็ deploy เลย"; รอ PostgreSQL CI, backup/restore check และตรวจหน้าจอจริงหลัง deploy
- ขอบเขต/ความเสี่ยง: ไม่มี migration และไม่มีการแก้รหัส/บาร์โค้ด/ราคา/ต้นทุน/สต๊อก/GL; ใบปรับ 102204 `AJB00120261031003` ยังรออนุมัติอยู่ ณ การสร้างเอกสารรอบก่อน รายงานนี้ไม่ทำให้ยอดเพิ่มเอง; รายงานคงเหลือยังอ่านยอดปัจจุบันตามเดิม

## Handoff - 2026-10-31 (Claude: IT สิทธิ์เต็ม)
- ทำอะไร: เจ้าของสั่งให้ผู้ถือ users.manage + settings.manage แบบ global ผ่านทุกสิทธิ์ รวมสิทธิ์ควบคุมภายในเดิม; กติกาผู้สร้างอนุมัติเอกสารตัวเองไม่ได้ยังอยู่
- ความเสี่ยง: GM และ IT_MGR ได้ผลเหมือนกัน; deploy รอเจ้าของ

## Handoff - 2026-10-31 (Claude: IT อนุมัติเอกสารตัวเองได้)
- ทำอะไร: เจ้าของสั่งให้ `system.admin` ข้ามกฎผู้สร้าง/ผู้ส่งอนุมัติเองและข้ามสาขาในการอนุมัติ
- ทดสอบ: phpunit ผ่าน; ยังไม่มีเทสต์เฉพาะแต่ละหน้าอนุมัติ
- Deploy: รอเจ้าของ
# Handoff — 2026-11-01 (ลด query ที่ทำให้ Dashboard และสินค้าโหลดช้า)

## Commit
ยังไม่ commit — เครื่องมือถูกจำกัดสิทธิ์เขียนใน `.git`

## ทำอะไรไป
- กรองล็อตแจ้งเตือนหมดอายุใน SQL และจำกัดผลลัพธ์ 20 รายการ แทนการดึงล็อตทั้งหมดมากรองใน PHP
- เปลี่ยนการหา PLU สูงสุดของสินค้าเป็น query เรียงลำดับและอ่านเพียงค่าเดียว แทนการดึง barcode ทั้งชุดขึ้นหน่วยความจำ

## ทดสอบไปแล้วแค่ไหน
- ชุดเฉพาะ Dashboard/สินค้า/รายงานสต๊อก: 41 tests, 272 assertions ผ่าน
- PHPUnit ทั้งชุด: 694 tests, 693 ผ่าน, 1 skipped, 6 incomplete, 5,895 assertions
- `git diff --check` และ PHP syntax check ผ่าน

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้ deploy และยังไม่ได้วัดเวลาบน PostgreSQL production
- ควรเก็บ URL ที่ผู้ใช้ยังรู้สึกช้าเพื่อวัด query plan ต่อเป็นรายหน้า

# Handoff — 2026-11-01 (นโยบายขายติดลบทุกสินค้าและรายหมวด)
- Commit: ยังไม่ commit
- ทำอะไร: เพิ่มค่ากลางอนุญาต/ห้ามขายติดลบ, ข้อยกเว้นรายประเภทสินค้า และคงนโยบายรายสาขา/รายสินค้าเดิม; ต่อ resolver เข้าขายสดและแปลงใบจองเป็นใบขายเชื่อ; หน้าตั้งค่าเดิมแสดงปุ่มบันทึกเฉพาะผู้ถือบทบาท `IT_MGR` และ backend ปฏิเสธผู้ใช้อื่นด้วย 403
- ทดสอบ: `php artisan test --filter='NegativeStockPolicyTest|CreditSale'` ผ่าน 10 tests / 48 assertions; PHP syntax ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้รัน PHPUnit ทั้งชุด และยังไม่ได้ deploy; ควรทดสอบกับ PostgreSQL/ข้อมูลจริงก่อนเปิดใช้
- Deploy: ยังไม่ deploy
- งานถัดไป: ตรวจหน้า settings ด้วยบัญชี IT และบัญชีทั่วไป แล้วค่อย commit/push/deploy เมื่อเจ้าของสั่ง

# Handoff — 2026-11-01 (แก้ PostgreSQL UAT ชน memory limit)
- Commit: ยังไม่ commit
- ทำอะไร: ปรับ PostgreSQL UAT ให้รัน PHPUnit ด้วย `memory_limit=1G`; log เดิมจบด้วย `Premature end of PHP process` ระหว่าง `BookingDeliveryDueTest` ก่อนถึง assertion failure
- ทดสอบ: ยังรอ GitHub Actions PostgreSQL UAT รอบใหม่
- Deploy: รอบก่อนยังไม่ deploy เพราะ UAT run `41282634443` ล้มเหลว
- งานถัดไป: push workflow fix แล้วรอ UAT และ Deploy ERP ใหม่
# Handoff — 2026-11-01 (แก้เส้นทางใบรวมจองซ้ำ)

## Commit
- รอ commit หลัง push งานรอบนี้

## ทำอะไรไป
- ลบ route `GET /bookings/summary` ที่ประกาศซ้ำ ทำให้หน้ารายงานใบรวมจองมี route เดียวและไม่เกิดความกำกวมตอน resolve route
- ตรวจระบบ B Plus ผ่าน AnyDesk แบบอ่านอย่างเดียว ยืนยันโครงสร้างใบจอง → ใบส่งของชั่วคราว → DS/DSN และพบว่าระบบ ERP มีเล่ม DS/DSN กับ `no_vat` อยู่แล้ว จึงไม่บล็อกข้อมูลเก่าที่สินค้ายังไม่มีการกำหนดภาษีรายสินค้า

## ทดสอบไปแล้วแค่ไหน
- `php artisan test --filter='Booking|QuotationConversion|NoVatBook'`: 42 tests / 213 assertions ผ่าน
- `git diff --check` ผ่าน
- Full `php artisan test` ในเครื่อง dev ยังชน memory limit 128MB ที่ `ReportExportTest` ระหว่างตรวจ MIME ของ XLSX; ไม่ใช่ failure จากการแก้รอบนี้

## ความเสี่ยง/งานถัดไป
- งานนี้ยังไม่เพิ่มการแยกรายการ DS/DSN อัตโนมัติในใบเดียวกัน; ปัจจุบันเลือกเล่ม DS/DSN ตอนแปลงใบจองได้ และ migration `no_vat` มีอยู่แล้ว
- ต้องรอ workflow PostgreSQL UAT และ production check ก่อนถือว่า deploy สำเร็จ
# Handoff — 2026-11-01 (มาตรฐานรหัส POS และแบรนด์เหมียวฟู้ด)

## Commit
ยังไม่ commit

## ทำอะไรไป
- เพิ่ม migration มาตรฐานเล่มขายสดของสาขาเดียวจาก `PS07` เป็น `PS01` เฉพาะเมื่อไม่มี `PS01` อยู่แล้ว และไม่แตะเอกสารย้อนหลัง
- เปลี่ยนค่า fallback ชื่อบริษัทไทย/อังกฤษเป็น `เหมียวฟู๊ด` / `Meaw Foods`
- ยังไม่ได้ลบข้อมูลบริษัทหรือธุรกรรมเก่า เพราะเสี่ยงทำลายประวัติเอกสารและบัญชี

## ทดสอบไปแล้วแค่ไหน
- `php -d memory_limit=1G vendor/bin/phpunit` — 698 tests, 697 passed, 1 skipped, 6 incomplete, 5903 assertions
- `git diff --check` และ `php -l` migration — ผ่าน

## ความเสี่ยง/งานถัดไป
- หาก production มีทั้ง `PS01` และ `PS07` migration จะไม่ merge ให้อัตโนมัติ ต้องตรวจเอกสาร/เครื่อง POS ก่อน
- งานตั้งค่าให้ครบทุกโมดูล, alert ทุกเมนู และมาตรฐาน auto-code ต้องแตกเป็น backlog รายโมดูล ไม่ควรแก้แบบลบข้อมูลทั้งระบบในครั้งเดียว
- Deploy รอเจ้าของยืนยันผลตรวจ migration บน production

# Handoff — 2026-11-01 (เช็กราคาในหน้า POS Preview)

## Commit
รอ commit หลังทดสอบ

## ทำอะไรไป
- เพิ่มปุ่ม `เช็กราคา` ในหน้า `/pos/preview`
- เพิ่ม modal ค้นหาด้วยชื่อ/SKU หรือยิง barcode จากเครื่องสแกนแล้วกด Enter
- เรียก catalog endpoint แบบ GET เพื่อใช้ราคาปัจจุบัน/ราคาตามช่วงเวลา/โปรโมชั่นที่ backend คำนวณอยู่แล้ว
- โหมดนี้อ่านอย่างเดียว ไม่เปิดกะ ไม่สร้างบิล และไม่ตัดสต๊อก

## ทดสอบไปแล้วแค่ไหน
- `php artisan test tests/Feature/PosWebModeTest.php --compact` — 6 tests, 33 assertions ผ่าน
- `git diff --check` — ผ่าน

## ความเสี่ยง/งานถัดไป
- หน้า Preview ยังเป็นหน้าตัวอย่าง ไม่ใช่หน้าขายจริง; ปุ่มเช็กราคาจึงไม่เพิ่มสินค้าเข้าตะกร้า
- ราคาสาขาจะถูกบังคับตาม branch ของผู้ใช้ที่ล็อกอิน หากไม่มี branch จะใช้ราคากลาง/ราคาสินค้า
- ยังไม่ได้ deploy เพราะคำขอล่าสุดไม่ได้สั่ง deploy
# Handoff — 2026-11-01 (แสดงเวลาใบขายสด)

## Commit
- `08ca0fb` — Add MPM Food Group logo preset

## ทำอะไรไป
- เพิ่มคอลัมน์เวลาในรายการใบขายสด โดยใช้ `created_at` และแสดงรูปแบบ `HH:mm:ss`
- ปรับ colspan ของสถานะไม่มีข้อมูลให้ตรงกับจำนวนคอลัมน์ใหม่

## ทดสอบไปแล้วแค่ไหน
- `php -d memory_limit=1G artisan test tests/Feature/SalesDocumentEndToEndTest.php --compact` — 7 tests, 86 assertions ผ่าน
- `php -l app/Http/Controllers/CashSaleController.php` และ `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- ยังไม่ได้ลบข้อมูล เพราะ `CASH_SALE` หลังบ้านผูกกับสต๊อก/บัญชี และยังไม่มีตัวบ่งชี้ว่าเอกสารมาจาก Python หรือ Vue โดยตรง
- ต้อง backup และทำ dry-run ระบุช่วงเลขที่/เวลา/เครื่องก่อนลบจริง
- ยังไม่ได้ deploy การเปลี่ยนแปลงนี้

# Handoff — 2026-11-01 (เพิ่มโลโก้ MPM Food Group)

## Commit
- รอ commit หลังตรวจงาน

## ทำอะไรไป
- เพิ่มไฟล์โลโก้จริง `public/images/logos/mpm-food-group.jpg` เป็น preset ในหน้าตั้งค่าโลโก้ระบบ
- ระบบจะค้นหาไฟล์ในโฟลเดอร์ preset อัตโนมัติ จึงเลือกใช้ได้จากหน้าตั้งค่าโดยไม่ต้องแก้โค้ดเพิ่ม
- ยังไม่เปลี่ยนชื่อบริษัท เลขภาษี หรือที่อยู่ เพราะโลโก้เพียงอย่างเดียวไม่ยืนยันข้อมูลนิติบุคคล

## ทดสอบไปแล้วแค่ไหน
- ตรวจไฟล์ JPEG สำเร็จ ขนาด 1254x1254
- `git diff --check` ผ่าน
- Deploy workflow `41320929936` ผ่านทั้ง test และ production deploy

## ความเสี่ยง/งานถัดไป
- ต้องเลือกโลโก้นี้ใน Settings หรือกำหนดค่า `logo_path` หลัง deploy จึงจะแสดงทั่วระบบ
- หากต้องเปลี่ยนชื่อบริษัทบนเอกสาร ต้องยืนยันชื่อไทย/อังกฤษ เลขภาษี และที่อยู่ก่อนแก้ข้อมูลกิจการ

# Handoff — 2026-11-01 (วาง installer Vue/Tauri ในหน้า POS Admin)

## Commit
- `7e378bc` — Align POS installer fallback and hidden web menu

## ทำอะไรไป
- เพิ่มลิงก์ดาวน์โหลด Vue/Tauri installer รุ่นล่าสุดไว้ข้าง Python installer ในหน้า `/pos-admin`
- เปลี่ยน `/download/pos` ให้ดาวน์โหลดไฟล์ Vue/Tauri จาก manifest ล่าสุดจริง
- ซ่อนเมนู `เปิด POS ขาย` ของ Web POS จาก navigation โดยไม่ลบ route/โค้ดเดิม
- คง Python installer ไว้สำหรับเครื่องเดิมและการ rollback

## ทดสอบไปแล้วแค่ไหน
- GitHub Actions Vue/Tauri release `41319998812`: checks, Windows native build และ publish ผ่านทั้งหมด
- PHP lint ผ่าน
- `AppLauncherTest` และ `PosWorkbenchTest`: 14 tests, 80 assertions ผ่าน
- Deploy workflow `41321568368` ผ่านทั้ง test และ production deploy

## ความเสี่ยง/งานถัดไป
- Web POS ยังเปิดได้จาก URL โดยตรง แต่ไม่แสดงในเมนู
- ต้องทดสอบดาวน์โหลดจากบัญชี IT หลัง deploy และติดตั้งบน Windows จริง

# Handoff — 2026-11-01 (แก้การอัปโหลดโลโก้)

## Commit
- รอ commit หลังทดสอบ

## ทำอะไรไป
- ทำให้ฟอร์มอัปโหลดโลโก้คงแท็บโลโก้ไว้เมื่อ validation ไม่ผ่าน เพื่อเห็นข้อความผิดพลาดทันที
- เปลี่ยน validation ให้รองรับไฟล์ `png`, `jpg`, `jpeg`, `webp` และ `svg` ตามตัวเลือกหน้าเว็บ
- ตรวจไฟล์อัปโหลดที่เสียหายก่อนบันทึก และสร้างโฟลเดอร์ปลายทางอัตโนมัติ
- ใช้ชื่อไฟล์แบบไม่ซ้ำ เพื่อไม่ให้การอัปโหลดซ้ำทับไฟล์เดิม

## ทดสอบไปแล้วแค่ไหน
- `PosInstallPageTest.php` และ `PosBuildCenterTest.php`: 13 tests, 56 assertions ผ่าน
- PHP lint และ `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- ต้อง deploy production และทดสอบเลือกไฟล์โลโก้จริงจากหน้า Settings

# Handoff — 2026-11-01 (แก้ Vue/Tauri ERP URL scope)

## Commit
- รอ commit หลังทดสอบ

## ทำอะไรไป
- เพิ่ม `erp.popstarcenter.com` ใน Tauri HTTP allowlist ทั้ง HTTP/HTTPS
- เพิ่มโดเมนจริงใน CSP `connect-src` และ `img-src`
- แก้สาเหตุที่ installer รุ่นเดิมปฏิเสธการเชื่อมต่อด้วยข้อความ `url not allowed on the configured scope`

## ทดสอบไปแล้วแค่ไหน
- Vue/Tauri unit tests: 31 tests ผ่าน
- Vue typecheck และ production web build ผ่าน

## ความเสี่ยง/งานถัดไป
- ต้องสร้าง Windows native installer รุ่นใหม่ แล้วเผยแพร่แทนรุ่นเดิม
- หลังติดตั้งรุ่นใหม่ ให้เชื่อมต่อด้วย `https://erp.popstarcenter.com` และทดสอบ ping/catalog/sync

# Handoff — 2026-11-01 (ปรับหน้าเชื่อมต่อ POS)

## Commit
- รอ commit หลังทดสอบ

## ทำอะไรไป
- เปลี่ยนค่าเริ่มต้นและข้อความแนะนำให้ใช้ `https://erp.popstarcenter.com`
- เพิ่มปุ่ม `ปิด` และปุ่ม `X` ให้ modal ตั้งค่าเครื่องปิดได้ แม้ยังเชื่อมต่อไม่สำเร็จ
- เพิ่ม layout ปุ่มใน modal ให้ใช้งานได้บนจอ Windows
- ตั้ง source version เป็น `1.4.4` เพื่อไม่ให้ build ใหม่แสดงค่าเก่า

## ทดสอบไปแล้วแค่ไหน
- Vue/Tauri unit tests: 31 tests ผ่าน
- Vue typecheck และ production web build ผ่าน

## ความเสี่ยง/งานถัดไป
- ต้องเผยแพร่ installer รุ่นถัดไปแทน binary เดิมที่ยังอยู่บนเครื่องร้าน

# Handoff — 2026-11-01 (บังคับ HTTPS ใน POS release)

## Commit
- รอ commit หลังทดสอบ

## ทำอะไรไป
- เปลี่ยน workflow สร้าง manifest ให้สร้างลิงก์ installer เป็น `https://erp.popstarcenter.com`
- เปลี่ยน Tauri updater endpoint เป็น HTTPS โดเมนจริง
- ปรับเอกสาร UAT ไม่ให้ชี้ไป IP/HTTP เดิม

## ทดสอบไปแล้วแค่ไหน
- ตรวจทุกจุดที่สร้างลิงก์ release แล้ว ไม่พบ workflow ที่ยังสร้าง URL IP เดิม

## ความเสี่ยง/งานถัดไป
- ต้อง build/release รุ่นใหม่จึงจะเขียน `latest.json` ชุดใหม่บนเซิร์ฟเวอร์

# Handoff — 2026-11-01 (ตรวจ version installer ให้ตรงป้ายดาวน์โหลด)

## Commit
- รอ commit หลังทดสอบ

## ทำอะไรไป
- ทำให้ `package.json`, `Cargo.toml` และ `tauri.conf.json` ใช้ version ฐานเดียวกัน
- เพิ่มขั้นตอน CI ตรวจ Windows installer metadata ว่าตรงกับ version ที่สั่ง build ก่อน publish

## ทดสอบไปแล้วแค่ไหน
- `git diff --check` ผ่าน
- ต้องยืนยันด้วย native Windows build รุ่นถัดไป

## ความเสี่ยง/งานถัดไป
- รุ่นที่มีอยู่บนเครื่องอาจยังเป็น binary เก่า ต้องติดตั้ง installer รุ่นใหม่ทับ
## Handoff - 2026-11-01
- Commit: `pending`
- ทำอะไร: เพิ่มปุ่มอัปโหลดโลโก้ที่มองเห็นและกดได้จริง พร้อมแสดงชื่อไฟล์ที่เลือกในหน้าตั้งค่า; ตรวจศูนย์ควบคุมโมดูลให้รองรับการเข้าหน้าจัดการข้อมูลตั้งต้นและวงจรเอกสารตามสถานะ โดยไม่เปิดให้ลบเอกสารที่มีผลบัญชี/สต๊อก
- ทดสอบ: `php artisan test --filter='SystemSetting|ModuleControl|Settings'` ผ่าน 8 tests, 37 assertions; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ทดสอบอัปโหลดไฟล์จริงบน production และยังไม่ได้ตรวจทุก workflow ของเอกสารแต่ละประเภทแบบ end-to-end
- Deploy: ยังไม่ deploy
- งานถัดไป: ให้เจ้าของตรวจหน้า Settings และสั่ง deploy เมื่อพร้อม

# Handoff - 2026-11-01 (POS fallback เมื่อ junction ใช้งานไม่ได้)
- Commit: `pending`
- ทำอะไร: แก้ `prepare_local_storage` ให้สร้าง junction ไปไดรฟ์ D แบบไม่บล็อกการขาย; หาก Windows สร้าง junction ไม่ได้ จะคืนกลับโฟลเดอร์เดิมและใช้ SQLite บนเครื่องต่อ ทำให้ปุ่มคิดเงินไม่ค้างที่ “ตรวจฐานข้อมูล”
- ทดสอบ: `git diff --check` ผ่าน; เครื่อง dev ไม่มี `cargo` จึงยังไม่ได้รัน Rust build แบบ native
- Deploy: ยังไม่ deploy
- งานถัดไป: ให้ GitHub Actions สร้าง Windows installer รุ่นใหม่ แล้วทดสอบเปิดกะ/คิดเงินจริงบนเครื่อง Windows

## Handoff - 2026-11-02 (Claude: เวลาเริ่ม-สิ้นสุดโปรตามจำนวน)
- ทำอะไร: เพิ่ม `qty_promotions.starts_at/ends_at`; ERP และ POS Tauri เช็กตามเวลาจริง; POS รุ่นใหม่ดึงโปรล่วงหน้าไว้ใช้ออฟไลน์ด้วย `include_upcoming=1`; pos-python ยังอ่านแค่วันที่
- ทดสอบ: phpunit ผ่าน; Vue test รอ CI; ต้อง migrate

# Handoff - 2026-11-02 (ป้องกันหน้า Settings ล้มจาก VAT table)
- Commit: `pending`
- ทำอะไร: ป้องกัน `SystemSettingController` เรียก `vat_rates` โดยตรงเมื่อ migration ยังไม่อยู่บน production ทำให้ `/settings` ล้ม 500; หน้าใช้ VAT 7% เป็นค่าเริ่มต้น และการบันทึกจะไม่เขียน VAT จนกว่าตารางพร้อม
- ทดสอบ: `php -l app/Http/Controllers/SystemSettingController.php`; `PosInstallPageTest.php` และ `PosBuildCenterTest.php` ผ่าน 13 tests / 56 assertions
- Deploy: ยังไม่ deploy
- งานถัดไป: commit/push แล้ว deploy production จาก workflow ที่เจ้าของอนุมัติ จากนั้นเปิด `/settings` และทดสอบอัปโหลดโลโก้จริง

# Handoff - 2026-11-02 (เพิ่มปุ่มนำเข้าโลโก้โดยตรง)
- Commit: `pending`
- ทำอะไร: ยกเลิกการ submit อัตโนมัติทันทีที่เลือกไฟล์ และเพิ่มปุ่ม `นำเข้าและบันทึกโลโก้` ให้เลือกไฟล์ก่อนแล้วค่อยส่งฟอร์มอย่างชัดเจน
- ทดสอบ: `git diff --check` และ PHP lint ผ่าน
- Deploy: ยังไม่ deploy
- งานถัดไป: deploy แล้วทดสอบเลือกไฟล์โลโก้และกดปุ่มนำเข้าจากหน้า Settings จริง

# Handoff - 2026-11-02 (กัน upload logo เป็น 500)
- Commit: `pending`
- ทำอะไร: ครอบการสร้างโฟลเดอร์/ย้ายไฟล์/บันทึกค่าโลโก้ด้วย error handling เพื่อไม่ให้ permission หรือ filesystem error กลายเป็นหน้า 500; ส่งกลับหน้า Settings พร้อมข้อความแก้ไขได้
- ทดสอบ: PHP lint และ feature tests ที่เกี่ยวข้องต้องรันก่อน deploy
- Deploy: รอ deploy
- งานถัดไป: deploy แล้วทดลองอัปโหลดไฟล์จริงบน production

# Handoff - 2026-11-02 (ย้ายโลโก้ custom ไป Laravel public storage)
- Commit: `pending`
- ทำอะไร: แก้สิทธิ์อัปโหลดถาวรโดยเก็บโลโก้ custom ใน `storage/app/public/images/logos`, สร้าง storage link ตอน deploy และปรับ `AppSetting::logoUrl()` ให้สร้าง URL/ตรวจเวลาไฟล์จาก storage ได้
- ทดสอบ: PHP lint, `git diff --check`, PosInstallPageTest และ PosBuildCenterTest ผ่าน 13 tests / 56 assertions
- Deploy: รอ deploy production
- งานถัดไป: ทดสอบเลือกไฟล์และกดนำเข้าโลโก้จริงหลัง deploy

# Handoff - 2026-11-02 (แก้รายงานติดลบและมูลค่าสินค้าคงเหลือ)
- Commit: `pending`
- ทำอะไร: รายงาน `สต็อกต่ำ / ติดลบ` แสดงเฉพาะยอดติดลบจริง และเพิ่มราคาต่อหน่วยกับมูลค่าคงเหลือ; รายงาน `สินค้าคงเหลือ` เพิ่มสองคอลัมน์เดียวกันโดยคำนวณจาก `default_price`
- ทดสอบ: PHP lint, `git diff --check`, `P0ReportFiguresTest` ผ่าน 6 tests / 32 assertions
- Deploy: ยังไม่ deploy
- งานถัดไป: ตรวจรายงานจริงและ deploy เมื่อเจ้าของอนุมัติ

# Handoff - 2026-11-02 (เพิ่มมูลค่ารายงานสต็อกตามสาขา)
- Commit: `pending`
- ทำอะไร: เพิ่มคอลัมน์ `มูลค่าคงเหลือ` ในรายงานสต็อกตามสาขา โดยรวมจำนวนคงเหลือคูณราคาสินค้า
- ทดสอบ: รัน PHP lint, `git diff --check` และชุดรายงานก่อน deploy
- Deploy: รอ deploy
- งานถัดไป: ตรวจผลรายงานตามสาขาหลัง deploy
# Handoff — 2026-11-02 (เพิ่ม Stock Card รายละเอียด)

## ทำอะไรไป
- เพิ่มรายงานใหม่ `inventory.stock_card_detail` แยกจากรายงานเคลื่อนไหวสินค้าเดิม
- แสดงวันที่/เวลา, สินค้า, คลัง, Lot, เอกสาร, ประเภท, ยอดก่อน, รับเข้า, จ่ายออก, ยอดหลัง, ทุนต่อหน่วย และผู้ทำรายการ
- คำนวณยอดก่อน/หลังจาก movement ย้อนหลังจริง ไม่เริ่มนับใหม่เฉพาะช่วงวันที่ที่เลือก
- เพิ่ม migration ให้รายงานโผล่ในเมนูสินค้าและสต็อก พร้อมใช้ตัวกรองสาขาและค้นหาเดิม

## ทดสอบไปแล้วแค่ไหน
- `php artisan test --filter='ReportGovernanceTest|StockBalanceReportTest' --no-coverage`: 16 tests / 165 assertions ผ่าน
- PHP syntax check และ `git diff --check` ผ่าน
- `git pull origin main` ทำไม่ได้ในสภาพแวดล้อมนี้เพราะสิทธิ์เปิด `.git/FETCH_HEAD` ถูกปฏิเสธ

## งานถัดไป
- รัน migration และเปิดตรวจรายงานจริงบน production หลัง deploy ตามคำสั่งเจ้าของ
- ทดสอบรายการรับเข้า/ขาย/โอน/คืน/ปรับ และตรวจยอดก่อน-หลังกับ Stock Balance
# Handoff — 2026-11-02 (แสดงตัวคูณหน่วยแบบอ่านง่าย)

## ทำอะไรไป
- ปรับตัวคูณหน่วยในแฟ้มสินค้าให้ตัดศูนย์ท้าย เช่น `1.0000` เป็น `1`, `12.0000` เป็น `12`, และยังรองรับทศนิยมจริง เช่น `1.25`
- คงการเก็บข้อมูลและค่าความละเอียดในฐานข้อมูลเดิม ไม่กระทบการคำนวณตัดสต๊อก

## ทดสอบ
- `php artisan view:cache` ผ่าน
- Product catalog tests: 3 tests / 34 assertions ผ่าน
- `git diff --check` ผ่าน

## งานถัดไป
- Deploy production เมื่อเจ้าของสั่ง

# Handoff — 2026-11-02 (แก้ราคาหน่วยฐานในรายงานสต็อก)

## ทำอะไรไป
- ให้รายงานสินค้าคงเหลือใช้ราคาบาร์โค้ดหน่วยฐานที่ใช้งานอยู่ก่อนราคาหลักของสินค้า
- ป้องกันกรณีราคาหลักเป็นราคาแพ็ก แต่ราคาขายหน่วยฐานในแฟ้มสินค้าเป็นราคาที่ถูกต้องกว่า
- เพิ่ม test ยืนยันสินค้า 301261 ราคา 10 บาท คงเหลือ 20 ชิ้น มูลค่า 200 บาท

## ทดสอบ
- `php artisan test --filter=StockBalanceReportTest --no-coverage`: 9 tests / 111 assertions ผ่าน
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

## Deploy
- รอ deploy production เมื่อเจ้าของสั่ง


# Handoff — 2026-11-02 (ปรับ popup แฟ้มสินค้าแบบ minimal)

## ทำอะไรไป
- ปรับ popup แฟ้มสินค้าให้เป็นโทน minimal อ่านง่ายขึ้น และเพิ่มขนาดตัวอักษร/ช่องกรอก
- จัดปุ่มเมนู แท็บ เพิ่มรหัส และบันทึกให้ขนาดสม่ำเสมอ
- ตัดการพึ่งพาหัวระบบเดิมในหน้า popup โดยคงเฉพาะชื่อสินค้าและเครื่องมือที่จำเป็น

## ทดสอบ
- `php artisan view:cache` ผ่าน
- Product catalog tests: 3 tests / 34 assertions ผ่าน
- `git diff --check` ผ่าน

## งานถัดไป
- Deploy production เมื่อเจ้าของสั่ง

# Handoff — 2026-11-02 (เพิ่มตัวกรองสถานะสินค้า)

## ทำอะไรไป
- เพิ่ม dropdown กรองสินค้า `ทุกสถานะ`, `ใช้งาน`, และ `ไม่ใช้งาน / พักไว้` ในหน้าทะเบียนสินค้า
- เพิ่มป้ายสถานะสินค้าให้เห็นชัดใน popup แก้ไข และคงการบันทึก checkbox เดิม
- ไม่มีการเปลี่ยนแปลงข้อมูลสินค้าอัตโนมัติ

## ทดสอบ
- `php artisan view:cache` ผ่าน
- Product catalog tests: 3 tests / 34 assertions ผ่าน
- `git diff --check` ผ่าน

## งานถัดไป
- Deploy production เมื่อเจ้าของสั่ง

# Handoff — 2026-11-02 (ปรับ popup แก้ไขสินค้าให้ทันสมัย)

## ทำอะไรไป
- ไม่ render แถบระบบ `JET ERP` เมื่อเปิดหน้าแก้ไขสินค้าแบบ popup
- เปลี่ยนฟอร์มแก้ไขสินค้าเป็นการ์ด 2 คอลัมน์ ช่องกรอกใหญ่ และระยะห่างอ่านง่าย
- คงการทำงานเดิมของฟอร์มและการบันทึกข้อมูล

## ทดสอบ
- `php artisan view:cache` ผ่าน
- Product catalog tests: 3 tests / 34 assertions ผ่าน
- `git diff --check` ผ่าน

## งานถัดไป
- Deploy production เมื่อเจ้าของสั่ง

# Handoff — 2026-11-02 (จัดรูปแบบรายงานสต็อกต่ำสำหรับพิมพ์)

## ทำอะไรไป
- เอาคอลัมน์คลัง/ที่เก็บออกจากรายงานสต็อกต่ำ เพื่อไม่ให้ข้อความล้นหน้ากระดาษ
- คงชื่อสินค้าและข้อมูลจำนวน/ราคา/มูลค่าไว้ในตาราง
- คงชื่อสาขาไว้เฉพาะหัวเอกสารด้านบน

## ทดสอบ
- `php artisan test --filter='StockBalanceReportTest|ReportSmokeTest' --no-coverage`: 10 tests ผ่าน, 1 skipped
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

# Handoff — 2026-11-02 (พิมพ์เฉพาะหน้าปัจจุบัน)

## ทำอะไรไป
- แก้โหมดพิมพ์ไม่ให้เปลี่ยน `per_page` เป็น 2,000 แถว
- พิมพ์ตาม `page` และ `per_page` เดียวกับหน้าจอทุกเอกสาร
- คง export CSV/XLSX ให้ดึงข้อมูลครบทั้งรายงานเหมือนเดิม

## ทดสอบ
- `php artisan test --filter='StockBalanceReportTest|ReportSmokeTest' --no-coverage`: 10 tests ผ่าน, 1 skipped
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

# Handoff — 2026-11-03 (มาตรฐานงานพิมพ์รายงานและเอกสาร)

## ทำอะไรไป
- ตรวจเส้นทางงานพิมพ์ของรายงาน เอกสาร A4/A5 ใบขึ้นของ และสลิปเงินเดือน โดยคงใบเสร็จความร้อน/ฉลากตามขนาดเฉพาะของเดิม
- แก้สาเหตุหน้าว่างท้ายเอกสาร: shared print theme เคยบังคับความสูง A4 เต็ม 297mm ทั้งที่ `@page` มีขอบกระดาษ
- กำหนดมาตรฐาน A4, หัวตารางซ้ำทุกหน้า และห้ามแยกแถวลายเซ็น/ยอดรวมกลางหน้าให้เอกสารมาตรฐาน
- โหมดพิมพ์รายงานซ่อนหัว panel ที่ซ้ำกับหัวเอกสาร และยกเลิก scroll/max-height ของตารางเพื่อไม่ให้ข้อมูลถูกตัด
- ใบขึ้นของพิมพ์ค่าจริงแทน select/input และสลิปเงินเดือนใช้ระยะขอบ/ตารางที่ปลอดภัยกับ A4

## ทดสอบ
- `php artisan view:cache` ผ่าน
- `php -d memory_limit=1G vendor/bin/phpunit tests/Feature/PrintablePageSizeTest.php`: 3 tests / 12 assertions ผ่าน
- `php -d memory_limit=1G vendor/bin/phpunit --filter='ReportSmokeTest|StockBalanceReportTest'`: 10 passed, 1 skipped / 113 assertions
- `git diff --check` ผ่าน
- หมายเหตุ: `artisan test` spawn child process ที่กลับไปใช้ memory 128MB; full PHPUnit runner ถูกเริ่มด้วย 1GB แต่ CLI session นี้ตัดการรอผลก่อนมี output จึงไม่ใช้เป็นผลยืนยัน

## งานถัดไป
- Push commit แล้วรอเจ้าของสั่ง deploy เพื่อเปิด Chrome print preview บน production ตรวจฉบับจริงอีกครั้ง

# Handoff — 2026-11-03 (ตรวจรับสินค้าและตรวจนับสต๊อก)

## ทำอะไรไป
- ตรวจ flow รับสินค้าอิสระ, รับ PO แบบบางส่วน, ตรวจรับโอน, ตรวจนับสต๊อก และการอนุมัติใบปรับ
- ยืนยันว่า PO ถูก lock, กันรับเกินยอดค้าง และรับแต่ละครั้งสร้างใบซื้อ/ล็อต/GL ผ่าน service กลาง; ตรวจรับโอนเป็นหลักฐานแยก ไม่ทำให้สต๊อกซ้ำ
- แก้ service กลางให้ตำแหน่งเก็บต้องเป็นของสาขาเดียวกับใบตรวจนับและใบปรับสต๊อก
- กันการเปิดใบตรวจนับซ้อนในตำแหน่งเดียวกันขณะที่ใบเดิมยังนับ/รอตรวจ/รอใบปรับ และ lock ใบตอน Post เพื่อกันสร้างใบปรับซ้ำจากการกดพร้อมกัน

## ทดสอบ
- `php artisan test --filter='InventoryApprovalAndCloseTest|PurchaseOrderPartialReceiptTest|InventoryFlowEndToEndTest|StaleStockCountAlertTest' --no-coverage`: 16 tests / 67 assertions ผ่าน
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- ยังไม่ deploy; หลัง deploy ควร UAT รับ PO บางส่วน, สแกนตรวจรับ และตรวจนับ 1 ตำแหน่งแบบจบถึงอนุมัติ โดยใช้ข้อมูลทดสอบเท่านั้น

# Handoff — 2026-11-03 (Rollback shared document print regression)

## ทำอะไรไป
- ถอน CSS ส่วนกลางที่เพิ่มใน `documents.partials.print-theme` รอบมาตรฐานงานพิมพ์ เพราะกระทบใบเสนอราคา/ใบจองหลายหน้าและทำให้ Chrome พิมพ์ต่อหน้าแรกไม่ได้
- คงการแก้เฉพาะหน้า reports, ใบขึ้นของ และสลิปเงินเดือนไว้ เพราะไม่ใช้ shared document theme นี้

## ทดสอบ
- `php artisan test --filter='PrintablePageSizeTest' --no-coverage`: 3 tests / 12 assertions ผ่าน
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

## ความเสี่ยง/งานถัดไป
- ยังไม่ deploy; ต้องเปิด print preview ของใบเสนอราคา/ใบจองที่มีหลายรายการบน production หลัง deploy เพื่อยืนยันจำนวนหน้าจริง

# Handoff — 2026-11-03 (จำนวนใบจองตามหน่วยขาย)

## ทำอะไรไป
- แก้ข้อความสต๊อกพร้อมจองไม่พอให้แสดงรหัสสินค้า จำนวน และหน่วยขายที่อ่านได้ โดยไม่ปล่อยเลขทศนิยม 8 ตำแหน่งจากฐานข้อมูล
- สินค้าชั่งแสดงและปรับจำนวนทีละ `0.01`; สินค้านับเป็นแพ็ก/ชิ้นปรับทีละ `1`.
- เพิ่มปุ่ม `−` / `+` ที่ช่องจำนวน และปรับ hint คงเหลือ/จองแล้ว/พร้อมจองให้แสดงหน่วยทุกค่า.
- คงกฎธุรกิจเดิม: หลังล้างระบบยอดคงเหลือเป็นศูนย์ จึงกันการสร้างใบจองจนกว่าจะรับเข้าหรือลงยอดยกมา.

## ทดสอบ
- `php artisan test --filter=BookingSalesAreaTest --no-coverage`: 11 tests / 73 assertions ผ่าน
- `php artisan test --filter='BookingDeliveryAndCashTransferTest|SalesDocumentEndToEndTest' --no-coverage`: 19 tests / 139 assertions ผ่าน
- `php artisan view:cache` ผ่าน
- `git diff --check` ผ่าน

## งานถัดไป
- ยังไม่ deploy; หลัง deploy ให้ UAT สินค้าแพ็ก 1 รายการและสินค้าชั่ง 1 รายการบนหน้าใบจอง โดยต้องมีสต๊อกเริ่มต้นก่อนจอง.

## Handoff - 2026-11-04
- Commit: `1fbd74b`
- ทำอะไร: ยกระดับ popup สำหรับกรอก/แก้ไขข้อมูลที่ใช้ร่วมกันเป็น workspace เกือบเต็มจอทั้ง desktop และ mobile ครอบคลุมใบจอง เอกสารขาย/ซื้อ/เสนอราคา/วางบิล/เพิ่มลดหนี้ บัญชี ผู้ใช้ ผังองค์กร และ BOM; dialog ยืนยันสั้นยังคงขนาดกระชับ
- ทำอะไร: แก้ปุ่ม “แก้ไข” ในแฟ้มพนักงานให้เปิดโหมดแก้ไขจริง เติมข้อมูลเดิมครบ ใช้ `PUT` ไป route update และเปลี่ยนหัว/ปุ่มบันทึกตามโหมด แทนการเปิดเป็นเพิ่มพนักงานใหม่
- ทดสอบ: `php artisan test --filter=EmployeeCreationTest --no-coverage` ผ่าน 3 tests / 14 assertions; `php artisan view:cache` ผ่าน; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ต้องตรวจด้วย browser หลัง deploy ว่าแต่ละ popup มีการเลื่อนและปุ่ม footer ตามหน้าจอจริง; งานนี้ไม่แตะ print CSS หรือข้อมูล production
- Deploy: ยังไม่ deploy
- งานถัดไป: รอเจ้าของสั่ง deploy แล้ว UAT popup หลักบน production

## Handoff - 2026-11-05 (JET POS Python touch flow)
- ทำอะไร: เพิ่ม `TouchKeypadDialog` สำหรับ PIN คนขาย, เงินทอนเปิดกะ, แก้จำนวนสินค้า, รับเงิน และปิดกะ/Z ให้แตะจอได้โดยไม่ต้องพึ่งคีย์บอร์ด
- ทำอะไร: เพิ่ม keypad ให้รายการเงินสดระหว่างกะ และแสดงข้อผิดพลาดจาก API ตอนเข้า/เปิดกะโดยตรง แทนการสลับไปออฟไลน์เมื่อ ERP ตอบ error
- ความปลอดภัย: ยังคงใช้ API/PIN/กฎราคา/โปรโมชั่น/คิว sync เดิมของ ERP; การเชื่อม production ต้องเปิดตัวเลือกบนเครื่องโดยผู้ใช้ และไม่มีการสร้างบิลในการทดสอบนี้
- ทดสอบ: `PYTHONPATH=apps/jet-pos-python python3 -m unittest discover -s apps/jet-pos-python/tests -v` ผ่าน 25 tests; UI smoke ด้วย `QT_QPA_PLATFORM=offscreen` ผ่าน; `git diff --check` ผ่าน
- งานถัดไป: Build UAT, ติดตั้งบนเครื่อง UAT แล้วตรวจหน้าจอ PIN/เปิดกะด้วย PIN ที่เจ้าของกรอกเอง ก่อนสร้างบิลทดสอบจริง

## Handoff - 2026-11-05 (JET POS Python sales workspace)
- ทำอะไร: ขยายพื้นที่บิลจากหนึ่งในสามเป็นสองในห้าของหน้าจอ และเพิ่มแผงปุ่ม POS แบบตารางขนาดใหญ่สำหรับเข้ากะ, พัก/เรียกบิล, เงินสดกะ, พิมพ์บิล และตั้งค่า
- ทำอะไร: ขยายปุ่ม toolbar, ปุ่มแก้จำนวน/ลบ และปุ่มรับชำระ เพื่อรองรับหน้าจอสัมผัสโดยไม่ย้อนกลับไปใช้ UI legacy
- ทดสอบ: `PYTHONPATH=apps/jet-pos-python python3 -m unittest discover -s apps/jet-pos-python/tests -v` ผ่าน 25 tests; UI smoke ผ่าน; `git diff --check` ผ่าน
- งานถัดไป: Build/install UAT และให้เจ้าของกรอก PIN บนเครื่องจริงเพื่อเก็บ error เปิดกะจาก ERP หากยังไม่ผ่าน

## Workflow Phase 2 (9 พ.ย. 2026, Claude) — branch claude/workflow-improvement
- แปลงใบจองครั้งเดียวแยกเป็น DS (มี VAT) + DSN (ไม่มี VAT) ยอดรวมต้องเท่าใบจอง
- ผู้จัดการถอย Confirm: void ใบขายทุกใบ คืนสต๊อก/ลูกหนี้/GL ใบจองกลับมากันของ (สิทธิ์ documents.void)
- สต๊อกระบบไม่พอ: บันทึกใบจองได้ถ้าติ๊ก รอผู้จัดการยืนยันใน ERP (sales.stock_shortage.approve) แล้วติดลบชั่วคราวได้ แจ้งเตือนเฉพาะผู้มีสิทธิ์
- ตรวจนับ: ไม่ได้นับไม่ปรับ, โหมดนับเต็มต้องผู้จัดการติ๊กยืนยัน
- รายงานตัวหนังสือ 13–16px, พิมพ์หัวตารางไม่ทับ
- PHPUnit 845 ผ่าน; mutation test ข้อ split/shortage/revert แดงจริง

## Handoff - 2026-11-15 (JET POS Python 0.9.21 release and ERP deploy)
- Commit: `2454798` (`fix(pos): enforce fast four-digit JET POS cashier login`) and `d829013` (`fix(pos): include timezone data in Windows test build`)
- ทำอะไร: บังคับ PIN แคชเชียร์ 4 หลักทั้งหน้า POS และ API; ครบ 4 หลักแล้วตรวจ SQLite ก่อนและยืนยันผู้ใช้กับ ERP โดยไม่รอปุ่มเข้าสู่ระบบ; จัดการ candidate PIN ซ้ำและลด false offline audit; สร้าง PIN ชั่วคราวแบบ 4 หลัก; เปลี่ยนชื่อ installer/หน้าดาวน์โหลดให้เป็น JET POS และคง install identity/path เดิมเพื่ออัปเกรดเครื่องเดิม
- ทดสอบ: `apps/pos-python`: pytest 268 passed, 3 skipped; GitHub Actions POS Windows #304 ผ่าน build, smoke test, installer verification และ upload artifact; artifact `JET-POS-0.9.21` (SHA-256 zip `cadad27afec3e6d35ad041fb271a0cf57af4b6e7c2272094a0b683ca08425ffd`); publish ตรวจ SFTP size ตรงและ `HEAD /download/python-pos` ได้ HTTP 200. ERP Deploy #369 ผ่าน route/workflow tests, frontend build และ deploy production; `erp:health` ยืนยัน DB, migrations, backup, sales-to-GL และ storage ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยังไม่ได้ทดสอบกับเครื่องแคชเชียร์จริง, printer/scanner/scale หรือทำรายการขายเงินจริง; ผู้ใช้ที่มี PIN เกิน 4 หลักต้องเปลี่ยน PIN ผ่านหน้าผู้ดูแลก่อนใช้ flow ใหม่; health แจ้ง queue มี failed jobs 2 รายการ ควรตรวจต่อ
- Deploy: ERP production deploy สำเร็จผ่าน workflow #369; JET POS Python 0.9.21 เผยแพร่แล้วผ่าน workflow #304 และดาวน์โหลดจาก `/download/python-pos` ได้
- งานถัดไป: ติดตั้ง JET POS 0.9.21 บนเครื่อง POS จริงและ UAT เปิดกะ/สแกน/พิมพ์/ปิดกะโดยเจ้าของหรือผู้ปฏิบัติงาน; ตรวจ failed queue jobs 2 รายการแยกจาก deploy รอบนี้

## Handoff - 2026-11-15 (JET POS SQLite migration)
- ล็อก SQLite ตั้งแต่ตรวจ schema จนเพิ่มคอลัมน์และ commit เพื่อกัน UI กับ sync worker เพิ่มคอลัมน์เดียวกันพร้อมกัน และเทียบชื่อคอลัมน์ตามพฤติกรรม SQLite
- pytest ผ่าน 268 ข้าม 3 และเปิดฐาน WAL พร้อมกัน 24 ครั้งผ่าน integrity_check
- ยังไม่ build/publish รอบนี้ ต้องตรวจ startup-error.log และสถานะบิลของเครื่องที่มีปัญหาก่อนจัดการบิลจริง

## Handoff - 2026-11-17 (B18 BPlus report audit)
- Commit: `a8ba4b0` (`audit B18 BPlus reports`)
- ทำอะไร: ตรวจรายงาน 26 ตัวและเพิ่มรายงาน BPlus สรุปขายเชื่อรายวัน, ใบเสร็จตัดหนี้ตามเอกสาร, และ Statement ลูกหนี้รายตัว; เพิ่มตัวกรอง/คอลัมน์สายขาย, แก้ยอดตามหัวเอกสารและยอดคงค้างจริง, ตัดเอกสารยกเลิก และใช้พนักงานขายจากเอกสาร; ตารางตรวจครบรายงานและผล mutation อยู่ `docs/ai/codex-b18-report-audit.md`
- ทดสอบ: fixture test ผ่าน 1 test / 147 assertions; `php artisan test --no-coverage` ผ่าน 1,164 tests (1,162 passed, 2 skipped, 6 incomplete), 10,304 assertions; mutation 27 จุดแดงตามที่คาดแล้วคืนโค้ด; `git diff --check` ผ่าน
- ยังไม่ทดสอบ/ความเสี่ยง: ยอดทั้งหมดที่ตรวจเป็น fixture; ไม่ได้อ่าน BPlus หรือ production. PostgreSQL production ไม่ได้เชื่อมต่อ
- Deploy: ยังไม่ deploy
- งานถัดไป: push branch `codex/b18-report-audit` แล้วให้ Claude ตรวจ ก่อนเจ้าของพิจารณา merge/deploy
