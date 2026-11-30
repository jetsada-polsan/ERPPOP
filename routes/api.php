<?php

use App\Http\Controllers\Api\BplusSyncApiController;
use App\Http\Controllers\Api\MemberApiController;
use App\Http\Controllers\Api\OcrDocumentController;
use App\Http\Controllers\Api\PosApiController;
use App\Http\Controllers\LineWebhookController;
use App\Http\Controllers\MemberPortalController;
use App\Http\Controllers\PosController;
use Illuminate\Session\Middleware\StartSession;
use Illuminate\Support\Facades\Route;

// เครื่องในร้านส่งเอกสาร BPlus ขึ้นมาเอง (Bearer token จาก bplus:sync-token) แทนการอัปโหลดไฟล์
Route::get('/bplus/sync/ping', [BplusSyncApiController::class, 'ping'])->middleware('throttle:30,1')->name('api.bplus.sync.ping');
// เครื่องในร้านถามผลการบันทึกของรอบที่ส่งไป (ERP ตอบ 202 แล้วบันทึกเบื้องหลัง) เห็นได้เฉพาะรอบของ token ตัวเอง
Route::get('/bplus/sync/runs/{run}', [BplusSyncApiController::class, 'showRun'])->whereNumber('run')->middleware('throttle:60,1')->name('api.bplus.sync.run');
Route::post('/bplus/sync', [BplusSyncApiController::class, 'store'])->middleware('throttle:10,1')->name('api.bplus.sync');

// API สำหรับ POS desktop (Tauri) — auth ด้วย Bearer device token (AuthenticatePosDevice)
// ไม่ใช้ session/CSRF. ตรรกะขาย/กะ ใช้ร่วมกับ PosController เดิม (device login แทน cashier user)
Route::post('/pos/pair', [PosApiController::class, 'pair'])->middleware('throttle:5,1')->name('api.device-pair');

Route::prefix('pos')->middleware('pos.device')->name('api.pos.')->group(function () {
    Route::get('/ping', [PosApiController::class, 'ping'])->name('ping');
    Route::post('/sync-check', [PosApiController::class, 'syncCheck'])->name('sync-check');
    Route::post('/diagnostics', [PosApiController::class, 'storeDiagnostics'])->middleware('throttle:20,1')->name('diagnostics.store');
    Route::get('/cashiers', [PosApiController::class, 'cashiers'])->name('cashiers');
    Route::post('/cashier/login', [PosApiController::class, 'cashierLogin'])->name('cashier.login');
    Route::post('/approver/verify', [PosApiController::class, 'verifyApprover'])->name('approver.verify');
    Route::post('/cashier/pin', [PosApiController::class, 'changeCashierPin'])->name('cashier.pin');
    Route::post('/auth-events', [PosApiController::class, 'authEvents'])->name('auth-events');
    Route::post('/admin/authorize', [PosApiController::class, 'authorizeAdmin'])->name('admin.authorize');
    Route::get('/products', [PosController::class, 'products'])->name('products');
    Route::post('/scan', [PosController::class, 'scan'])->name('scan');
    Route::get('/promotions', [PosController::class, 'promotions'])->name('promotions');
    Route::get('/members', [PosController::class, 'members'])->name('members');
    Route::get('/members/search', [MemberApiController::class, 'search'])->name('members.search');
    Route::post('/members', [MemberApiController::class, 'store'])->name('members.store');
    Route::get('/members/{member}', [MemberApiController::class, 'show'])->name('members.show');
    Route::get('/shift', [PosController::class, 'activeShift'])->name('shift');
    Route::post('/shift/open', [PosController::class, 'openShift'])->name('shift.open');
    Route::post('/shift/close', [PosController::class, 'closeShift'])->name('shift.close');
    Route::post('/shift/cash-movement', [PosController::class, 'recordCashMovement'])->name('shift.cash-movement');
    Route::post('/discount-card/check', [PosApiController::class, 'checkDiscountCard'])->name('discount-card.check');
    Route::get('/held-bills', [PosController::class, 'heldBills'])->name('held-bills.index');
    Route::post('/held-bills', [PosController::class, 'holdBill'])->name('held-bills.store');
    Route::post('/held-bills/{heldBill}/resume', [PosController::class, 'resumeHeldBill'])->name('held-bills.resume');
    Route::post('/checkout', [PosApiController::class, 'checkout'])->name('checkout');
    Route::post('/receipt/void', [PosApiController::class, 'voidReceipt'])->name('receipt.void');
    Route::post('/receipt/return', [PosApiController::class, 'returnReceipt'])->name('receipt.return');
});

Route::post('/line/webhook', LineWebhookController::class)->name('api.line.webhook');
Route::post('/member/auth/liff', [MemberPortalController::class, 'authenticateLiff'])->middleware(StartSession::class)->name('api.member.auth.liff');
Route::post('/member/logout', [MemberPortalController::class, 'logout'])->middleware(StartSession::class)->name('api.member.logout');
Route::prefix('member/me')->middleware([StartSession::class, 'member.portal'])->name('api.member.me.')->group(function () {
    Route::get('/', [MemberPortalController::class, 'me'])->name('show');
    Route::get('/points', [MemberPortalController::class, 'points'])->name('points');
    Route::get('/point-history', [MemberPortalController::class, 'pointHistory'])->name('point-history');
    Route::get('/coupons', [MemberPortalController::class, 'coupons'])->name('coupons');
    Route::get('/rewards', [MemberPortalController::class, 'rewards'])->name('rewards');
    Route::get('/purchases', [MemberPortalController::class, 'purchases'])->name('purchases');
});

Route::prefix('ocr')->middleware('auth')->name('api.ocr.')->group(function () {
    Route::get('/documents', [OcrDocumentController::class, 'index'])->name('documents.index');
    Route::post('/documents', [OcrDocumentController::class, 'store'])->name('documents.store');
    Route::get('/documents/{document}', [OcrDocumentController::class, 'show'])->name('documents.show');
    Route::get('/documents/{document}/file', [OcrDocumentController::class, 'file'])->name('documents.file');
    Route::post('/documents/{document}/process', [OcrDocumentController::class, 'process'])->name('documents.process');
    Route::post('/documents/{document}/review', [OcrDocumentController::class, 'review'])->name('documents.review');
    Route::post('/documents/{document}/approve', [OcrDocumentController::class, 'approve'])->name('documents.approve');
    Route::post('/documents/{document}/reject', [OcrDocumentController::class, 'reject'])->name('documents.reject');
    Route::post('/documents/{document}/post-to-goods-receipt', [OcrDocumentController::class, 'postToGoodsReceipt'])->name('documents.post');
});
