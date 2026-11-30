<?php

namespace Tests\Feature;

use App\Models\Branch;
use App\Models\Permission;
use App\Models\PosDevice;
use App\Models\PosDeviceDiagnosticRun;
use App\Models\PosReceipt;
use App\Models\Role;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Str;
use Tests\TestCase;

class PosDeviceDiagnosticTest extends TestCase
{
    use RefreshDatabase;

    public function test_diagnostic_report_is_device_scoped_idempotent_and_does_not_touch_receipts(): void
    {
        $branch = Branch::create(['code' => 'DGN', 'name_th' => 'ตรวจเครื่อง', 'is_active' => true]);
        $user = User::factory()->create(['username' => 'diag_'.uniqid(), 'branch_id' => $branch->id]);
        $role = Role::firstOrCreate(['code' => 'POS_SELLER'], ['name' => 'POS Seller']);
        $role->permissions()->syncWithoutDetaching(
            Permission::firstOrCreate(['code' => 'pos.sell'], ['name' => 'pos.sell'])->id,
        );
        $user->roles()->attach($role->id);
        [$device, $token] = PosDevice::issue([
            'name' => 'POS diagnostics', 'user_id' => $user->id, 'branch_id' => $branch->id,
        ]);
        $uuid = (string) Str::uuid();
        $payload = $this->payload($uuid);

        $this->withToken($token)->postJson('/api/pos/diagnostics', $payload)->assertOk();
        $this->withToken($token)->postJson('/api/pos/diagnostics', array_replace($payload, ['duration_ms' => 2400]))->assertOk();

        $this->assertSame(1, PosDeviceDiagnosticRun::where('pos_device_id', $device->id)->count());
        $this->assertSame(2400, PosDeviceDiagnosticRun::where('pos_device_id', $device->id)->value('duration_ms'));
        $this->assertSame(0, PosReceipt::count());
    }

    public function test_diagnostic_report_requires_a_device_token(): void
    {
        $this->postJson('/api/pos/diagnostics', $this->payload((string) Str::uuid()))->assertUnauthorized();
    }

    private function payload(string $uuid): array
    {
        return [
            'run_uuid' => $uuid,
            'mode' => 'quick',
            'started_at' => now()->toIso8601String(),
            'duration_ms' => 1200,
            'metrics' => [
                'mode_label' => 'เร็ว',
                'machine' => [
                    'os' => 'Windows', 'os_release' => '11', 'cpu_logical_cores' => 8,
                    'cpu_busy_pct' => null, 'memory_total_mb' => 16384, 'memory_free_mb' => 8192,
                    'memory_free_pct' => 50, 'disk_total_mb' => 500000, 'disk_free_mb' => 250000,
                    'disk_free_pct' => 50,
                ],
                'storage' => ['db_mb' => 10, 'wal_mb' => 0, 'shm_mb' => 0],
                'local' => ['datasets' => []],
                'sqlite' => ['integrity' => 'skipped'],
                'network' => [
                    'attempts' => 1, 'successes' => 1, 'failures' => 0,
                    'min_ms' => 4, 'median_ms' => 4, 'p95_ms' => 4, 'max_ms' => 4,
                ],
            ],
            'assessment' => [
                'grade' => 'healthy', 'flags' => [], 'recommendations' => [],
                'current_sync_interval_minutes' => 5,
                'sync_cadence_advice' => 'เก็บข้อมูลซ้ำช่วงเวลาขายจริง',
                'decision' => 'ปกติ',
            ],
        ];
    }
}
