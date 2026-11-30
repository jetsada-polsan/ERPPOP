@extends('layout')

@section('title', 'ใบจอง - MPM Food Group')
@section('page-title', 'ใบจอง / ขายเชื่อ')
@section('page-subtitle', 'สร้างใบจองจากข้อมูลจำเป็น แล้วแปลงเป็นใบขายเชื่อเมื่อต้องการตัดสต็อกจริง')

@php
    $statusLabel = [
        'pending' => 'รอดำเนินการ',
        'converted_to_sale' => 'แปลงเป็นใบขายแล้ว',
        'cancelled' => 'ยกเลิก',
    ];
    $statusColor = [
        'pending' => 'text-bg-warning',
        'converted_to_sale' => 'booking-badge-done',
        'cancelled' => 'booking-badge-cancelled',
    ];
@endphp

@section('content')
<div x-data="docEntryPage({
    unitRows: true,
    preferLargeUnit: true,
    draftEnabled: true,
    partyType: 'customer',
    partyLabel: 'ลูกค้า',
    partyRequired: true,
    defaultBranchId: @js($bookingDefaults['branch_id']),
    defaultSalesUserId: @js($bookingDefaults['sales_user_id']),
    defaultSalesUserName: @js($bookingDefaults['sales_user_name']),
    defaultSalesAreaId: @js($bookingDefaults['sales_area_id']),
    salesUserFromParty: false,
    salesAreaFromParty: true,
    showStock: true,
    salesAreas: @js($salesAreas->map(fn ($area) => [
        'id' => $area->id,
        'area_type' => $area->area_type,
        'branch_id' => $area->branch_id,
    ])->values()),
})" x-cloak>
    <div class="doc-shell">
        @php
            $statusLinkParams = array_filter(['q' => $q, 'book' => $bookId, 'branch_id' => $branchId, 'sales_area_id' => $salesAreaId, 'sales_user_id' => $salesUserId, 'date_from' => $dateRange->from, 'date_to' => $dateRange->to]);
            $moreFilterCount = collect([$bookId, $branchId, $salesAreaId, $salesUserId])->filter()->count();
        @endphp
        <div class="booking-topbar">
            <div class="doc-tabs mb-0">
                <span class="doc-tab active">ใบจอง / ขายเชื่อ</span>
                <a href="{{ route('cash-sales.index') }}" class="doc-tab">ใบขายสด</a>
                <a href="{{ route('sale-returns.index') }}" class="doc-tab">ใบรับคืน</a>
                <a href="{{ route('purchases.index') }}" class="doc-tab">ใบซื้อ</a>
            </div>
            <div class="booking-toolbar-actions">
                <a href="{{ route('bookings.summary') }}" class="btn btn-sm btn-light border rounded-pill px-3"><i class="bi bi-list-check me-1"></i> ใบรวมจอง</a>
                <a href="{{ route('bookings.cover-sheet') }}" class="btn btn-sm btn-light border rounded-pill px-3"><i class="bi bi-truck me-1"></i> ใบปะหน้า (ขนส่ง)</a>
                <a href="{{ route('bookings.comparison') }}" class="btn btn-sm btn-light border rounded-pill px-3"><i class="bi bi-arrow-left-right me-1"></i> เทียบใบจองกับใบขาย</a>
                <button type="button" class="btn btn-primary rounded-pill px-4" @click="openModal()">
                    <i class="bi bi-plus-lg me-1"></i> สร้างใบจอง
                </button>
            </div>
        </div>
        <form method="get" class="booking-filter mb-3" x-data="{ more: @js($moreFilterCount > 0) }">
            <input type="hidden" name="status" value="{{ $status }}">
            <div class="booking-filter-row">
                <div class="booking-status-tabs">
                    <a href="{{ route('bookings.index', $statusLinkParams) }}"
                       class="btn btn-sm {{ $status === '' ? 'btn-dark' : 'btn-light border' }} rounded-pill px-3">
                        ทั้งหมด <span class="badge text-bg-secondary ms-1">{{ number_format($counts['all']) }}</span>
                    </a>
                    <a href="{{ route('bookings.index', $statusLinkParams + ['status' => 'pending']) }}"
                       class="btn btn-sm {{ $status === 'pending' ? 'btn-warning' : 'btn-light border' }} rounded-pill px-3">
                        รอดำเนินการ <span class="badge text-bg-warning ms-1">{{ number_format($counts['pending']) }}</span>
                    </a>
                    <a href="{{ route('bookings.index', $statusLinkParams + ['status' => 'converted_to_sale']) }}"
                       class="btn btn-sm {{ $status === 'converted_to_sale' ? 'btn-success' : 'btn-light border' }} rounded-pill px-3">
                        แปลงเป็นใบขายแล้ว <span class="badge text-bg-success ms-1">{{ number_format($counts['converted_to_sale']) }}</span>
                    </a>
                </div>
                @include('partials.list-date-range', ['dateRange' => $dateRange])
                <div class="booking-search">
                    <i class="bi bi-search"></i>
                    <input name="q" value="{{ $q }}" class="form-control form-control-sm" placeholder="ค้นหาเลขที่ / ชื่อลูกค้า" aria-label="ค้นหาเลขที่ หรือชื่อลูกค้า">
                </div>
                <div class="booking-filter-actions">
                    <button type="button" class="btn btn-sm rounded-pill px-3" :class="more ? 'btn-secondary' : 'btn-light border'" @click="more = !more" :aria-expanded="more">
                        <i class="bi bi-sliders me-1"></i> ตัวกรองเพิ่มเติม
                        @if($moreFilterCount > 0)<span class="badge text-bg-primary ms-1">{{ $moreFilterCount }}</span>@endif
                    </button>
                    <button class="btn btn-sm btn-primary rounded-pill px-3">กรอง</button>
                    <a href="{{ route('bookings.index') }}" class="btn btn-sm btn-link text-muted px-1">ล้าง</a>
                </div>
            </div>
            <div class="booking-filter-more" x-show="more" x-cloak>
                <div class="filter-field">
                    <label>สมุดเอกสาร</label>
                    <select name="book" class="form-select form-select-sm">
                        <option value="">ทุกเล่ม</option>
                        @foreach($documentBooks as $book)
                            <option value="{{ $book->id }}" @selected($bookId === $book->id)>{{ $book->code }} - {{ $book->name }}</option>
                        @endforeach
                    </select>
                </div>
                <div class="filter-field">
                    <label>สาขา</label>
                    <select name="branch_id" class="form-select form-select-sm">
                        <option value="">ทุกสาขา</option>
                        @foreach($branches as $branch)
                            <option value="{{ $branch->id }}" @selected($branchId === $branch->id)>{{ $branch->code }} - {{ $branch->name_th }}</option>
                        @endforeach
                    </select>
                </div>
                <div class="filter-field">
                    <label>เขต/สายการขาย</label>
                    <select name="sales_area_id" class="form-select form-select-sm">
                        <option value="">ทุกสาย</option>
                        @foreach($salesAreas as $area)
                            <option value="{{ $area->id }}" @selected($salesAreaId === $area->id)>{{ $area->code }} - {{ $area->name }}</option>
                        @endforeach
                    </select>
                </div>
                <div class="filter-field">
                    <label>ผู้รับผิดชอบใบจอง</label>
                    <select name="sales_user_id" class="form-select form-select-sm">
                        <option value="">ทุกคน</option>
                        @foreach($salesUsers as $salesUser)
                            <option value="{{ $salesUser->id }}" @selected($salesUserId === $salesUser->id)>{{ $salesUser->username }} - {{ $salesUser->name }}</option>
                        @endforeach
                    </select>
                </div>
            </div>
        </form>

        <div class="content-card p-4" x-data="{
            selectedIds: [],
            toggleAll(e) {
                if (e.target.checked) {
                    this.selectedIds = Array.from(document.querySelectorAll('.booking-row-check')).map(el => el.value);
                } else {
                    this.selectedIds = [];
                }
            },
            updateSelectAll() {
                const all = document.querySelectorAll('.booking-row-check');
                const master = document.getElementById('bookingSelectAll');
                if (master) {
                    master.checked = all.length > 0 && this.selectedIds.length === all.length;
                }
            },
            printSelected() {
                if (this.selectedIds.length === 0) return;
                const url = '{{ route('documents.delivery-notes.batch') }}?' + this.selectedIds.map(id => 'ids[]=' + encodeURIComponent(id)).join('&');
                window.open(url, '_blank');
            }
        }">
            <div class="d-flex align-items-center justify-content-between mb-3 flex-wrap gap-2">
                <div class="d-flex align-items-center gap-2">
                    <button type="button"
                            class="btn btn-sm btn-outline-primary rounded-pill px-3"
                            :disabled="selectedIds.length === 0"
                            @click="printSelected()">
                        <i class="bi bi-printer me-1"></i> พิมพ์ใบส่งของที่เลือก <span x-show="selectedIds.length > 0" x-text="'(' + selectedIds.length + ')'"></span>
                    </button>
                    <span class="text-muted small" x-show="selectedIds.length > 0">เลือกแล้ว <b x-text="selectedIds.length"></b> รายการ</span>
                </div>
                <div class="text-end" data-testid="bookings-total">
                    <span class="text-muted small">ยอดรวมตามตัวกรอง (ไม่รวมใบยกเลิก)</span>
                    <span class="fw-semibold ms-2">{{ number_format((int) $totals->bills) }} ใบ</span>
                    <span class="fs-5 fw-bold text-primary ms-2">{{ number_format((float) $totals->amount, 2) }}</span>
                </div>
            </div>
            @php $showSalesUser = $bookings->contains(fn ($b) => $b->document->salesUser !== null); @endphp
            <div class="table-responsive">
                <table class="table align-middle booking-table">
                    <thead>
                        <tr>
                            <th style="width: 40px;">
                                <input type="checkbox" id="bookingSelectAll" class="form-check-input" @change="toggleAll($event)" title="เลือกทั้งหมดในหน้านี้">
                            </th>
                            <th>เลขที่</th>
                            <th>วันที่</th>
                            <th class="d-none d-xxl-table-cell">สาขา</th>
                            <th>ลูกค้า</th>
                            <th>เขต/สาย</th>
                            @if($showSalesUser)<th>ผู้รับผิดชอบ</th>@endif
                            <th class="text-end">ยอดรวม</th>
                            <th>สถานะ</th>
                            <th></th>
                        </tr>
                    </thead>
                    <tbody>
                        @forelse($bookings as $booking)
                            <tr class="booking-row-{{ $booking->status }}">
                                <td>
                                    <input type="checkbox" class="form-check-input booking-row-check" value="{{ $booking->document->id }}" x-model="selectedIds" @change="updateSelectAll()">
                                </td>
                                <td class="fw-semibold text-nowrap">{{ $booking->document->doc_number }}</td>
                                <td class="text-nowrap">{{ $booking->document->doc_date->thaiDate() }} <span class="text-muted small">{{ $booking->document->created_at?->format('H:i') }}</span></td>
                                <td class="text-muted small text-nowrap d-none d-xxl-table-cell">{{ $booking->document->branch->name_th }}</td>
                                <td class="booking-customer">{{ $booking->document->customer->name_th }}</td>
                                <td class="text-muted small"><span class="booking-area" title="{{ $booking->document->salesArea?->name }}">{{ $booking->document->salesArea?->name ?? '-' }}</span></td>
                                @if($showSalesUser)<td class="text-muted small">{{ $booking->document->salesUser?->name ?? '-' }}</td>@endif
                                <td class="text-end fw-semibold text-nowrap">{{ number_format($booking->document->total_amount, 2) }}</td>
                                <td>
                                    <span class="badge {{ $statusColor[$booking->status] ?? 'text-bg-light' }}">
                                        {{ $statusLabel[$booking->status] ?? \App\Support\DocumentStatus::label($booking->status) }}
                                    </span>
                                </td>
                                <td class="text-end text-nowrap">
                                    <a href="{{ route('bookings.show', $booking) }}" class="btn btn-sm btn-light border">ดู</a>
                                    @if($booking->status === 'pending' && $booking->delivery_status === 'pending')
                                        <a href="{{ route('bookings.edit', $booking) }}" class="btn btn-sm btn-outline-primary">แก้ไข</a>
                                    @endif
                                </td>
                            </tr>
                        @empty
                            <tr><td colspan="10" class="doc-empty">ยังไม่มีใบจอง</td></tr>
                        @endforelse
                    </tbody>
                </table>
            </div>
            <div class="mt-3">{{ $bookings->links() }}</div>
        </div>

    </div>

    @include('documents.partials.entry-modal', [
        'title' => 'ใบจองสินค้า',
        'subtitle' => 'เลือกสาขา ลูกค้า พนักงาน และรายการสินค้าเท่านั้น',
        'action' => route('bookings.store'),
        'branches' => $branches,
        'salesAreas' => $salesAreas,
        'partyType' => 'customer',
        'partyLabel' => 'ลูกค้า',
        'partyRequired' => true,
        'showSalesman' => true,
        'showSalesArea' => true,
        'salesUsers' => $salesUsers,
        'itemTitle' => 'รายการจอง',
        'submitLabel' => 'บันทึกใบจอง',
        'remarkPlaceholder' => 'เงื่อนไขส่งของ / หมายเหตุการจอง',
        'allowStockShortage' => true,
    ])
</div>
@endsection

@include('documents.partials.entry-assets')

@push('head')
<style>
    .booking-topbar { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
    .booking-toolbar-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
    .booking-filter {
        border: 1px solid var(--erp-border);
        background: var(--erp-surface-2);
        border-radius: 14px;
        padding: 10px 12px;
    }
    .booking-filter-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .booking-status-tabs { display: flex; gap: 6px; flex-wrap: wrap; }
    /* The date inputs already show the range; the extra label badge only repeats it. */
    .booking-filter .list-date-range-container > .badge { display: none !important; }
    .booking-search { position: relative; flex: 1 1 180px; min-width: 160px; }
    /* Keep the three buttons together so "ล้าง" never wraps onto a line by itself. */
    .booking-filter-actions { display: flex; align-items: center; gap: 8px; flex-wrap: nowrap; margin-left: auto; }
    .booking-search > i { position: absolute; left: 10px; top: 50%; transform: translateY(-50%); color: #94a3b8; font-size: 13px; pointer-events: none; }
    .booking-search > .form-control { padding-left: 30px; border-radius: 999px; }
    .booking-filter-more { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 10px; padding-top: 10px; border-top: 1px dashed var(--erp-border); }
    .booking-filter-more .filter-field { flex: 1 1 200px; min-width: 0; }
    .booking-filter-more label { display: block; margin-bottom: 4px; color: #2563eb; font-size: 11px; font-weight: 800; }
    .booking-table .booking-area { display: inline-block; max-width: 130px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; vertical-align: bottom; }
    .booking-table .booking-customer { min-width: 150px; }
    /* peak-style-ui.css forces white rows with !important, so this needs a more specific selector. */
    body:not(.pos-body) .table.booking-table > tbody > tr.booking-row-pending > td { background-color: #fffbeb !important; }
    .booking-table tr.booking-row-pending > td:first-child { box-shadow: inset 3px 0 0 #f59e0b, inset 0 0 0 9999px #fffbeb; }
    .booking-table tr.booking-row-cancelled > td { color: #94a3b8; }
    .booking-table tr.booking-row-cancelled > td.fw-semibold { text-decoration: line-through; }
    .booking-badge-done { background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; font-weight: 600; }
    .booking-badge-cancelled { background: #f1f5f9; color: #64748b; border: 1px solid #e2e8f0; font-weight: 600; }
</style>
@endpush
