<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasOne;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Illuminate\Support\Str;

/**
 * Token ต่อเครื่องสำหรับ JET POS Python. device ล็อก "สาขา" ไว้ ส่วน "คนขาย"
 * มาจากการยืนยัน PIN ที่ /api/pos/cashier/login ซึ่งบันทึกไว้ที่ active_cashier_id
 * ทำให้ client ปลอม cashier_id ของคนอื่นในสาขาไม่ได้
 */
class PosDevice extends Model
{
    protected $fillable = [
        'name', 'user_id', 'branch_id', 'terminal_code',
        'token_hash', 'token_encrypted', 'last_seen_at', 'last_ip', 'revoked_at',
        'active_cashier_id', 'active_cashier_user_id', 'cashier_verified_at', 'pair_code',
        'sync_reported_at', 'pending_bills', 'app_version', 'applied_versions', 'master_pulled_at',
    ];

    protected $casts = [
        'last_seen_at' => 'datetime',
        'revoked_at' => 'datetime',
        'cashier_verified_at' => 'datetime',
        'sync_reported_at' => 'datetime',
        'master_pulled_at' => 'datetime',
        'pending_bills' => 'integer',
        'applied_versions' => 'array',
        'token_encrypted' => 'encrypted',
    ];

    protected $hidden = ['token_hash', 'token_encrypted'];

    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }

    public function branch(): BelongsTo
    {
        return $this->belongsTo(Branch::class);
    }

    public function activeCashier(): BelongsTo
    {
        return $this->belongsTo(Salesman::class, 'active_cashier_id');
    }

    public function activeCashierUser(): BelongsTo
    {
        return $this->belongsTo(User::class, 'active_cashier_user_id');
    }

    public function latestDiagnostic(): HasOne
    {
        return $this->hasOne(PosDeviceDiagnosticRun::class)->latestOfMany();
    }

    public function diagnosticRuns(): HasMany
    {
        return $this->hasMany(PosDeviceDiagnosticRun::class);
    }

    public function isActive(): bool
    {
        return $this->revoked_at === null;
    }

    /** บันทึกว่าคนขายถูกเลือก/ยืนยันแล้ว — ใช้ตอนเริ่มกะหรือสลับคนบนเครื่องเดิม */
    public function markCashierVerified(Salesman $cashier): void
    {
        $this->forceFill([
            'active_cashier_id' => $cashier->id,
            'active_cashier_user_id' => $cashier->user_id,
            'cashier_verified_at' => now(),
        ])->saveQuietly();
    }

    /**
     * คนขายที่ยืนยัน PIN ไว้บนเครื่องนี้ และยังไม่หมดอายุ (null = ยังไม่ยืนยัน/หมดอายุ)
     * อายุเซสชันตั้งได้ที่ pos_cashier_session_hours, 0 = ไม่หมดอายุ
     */
    public function verifiedCashierId(): ?int
    {
        if (! $this->active_cashier_id || ! $this->cashier_verified_at) {
            return null;
        }

        $hours = (int) (AppSetting::get('pos_cashier_session_hours') ?? 16);
        if ($hours > 0 && $this->cashier_verified_at->lt(now()->subHours($hours))) {
            return null;
        }

        return (int) $this->active_cashier_id;
    }

    /** รหัสประจำเครื่อง 8 หลัก แอดมินเปิดดูได้ตลอด ใช้แทนการวาง Token */
    public static function newPairCode(): string
    {
        do {
            $code = str_pad((string) random_int(0, 99999999), 8, '0', STR_PAD_LEFT);
        } while (self::where('pair_code', $code)->exists());

        return $code;
    }

    protected static function booted(): void
    {
        static::creating(fn (self $device) => $device->pair_code ??= self::newPairCode());
    }

    public static function hashToken(string $token): string
    {
        return hash('sha256', $token);
    }

    /** สร้าง device + คืน [PosDevice, plaintextToken] — token โชว์ครั้งเดียวตอนสร้าง */
    public static function issue(array $attributes): array
    {
        $token = Str::random(48);
        $device = static::create($attributes + [
            'token_hash' => static::hashToken($token),
            'token_encrypted' => $token,
        ]);

        return [$device, $token];
    }

    public function rotateToken(): string
    {
        $token = Str::random(48);
        $this->update([
            'token_hash' => static::hashToken($token),
            'token_encrypted' => $token,
            'revoked_at' => null,
        ]);

        return $token;
    }
}
