<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class PosDeviceDiagnosticRun extends Model
{
    protected $fillable = [
        'pos_device_id', 'run_uuid', 'mode', 'started_at', 'duration_ms', 'grade', 'metrics', 'assessment',
    ];

    protected $casts = [
        'started_at' => 'datetime',
        'metrics' => 'array',
        'assessment' => 'array',
    ];

    public function device(): BelongsTo
    {
        return $this->belongsTo(PosDevice::class, 'pos_device_id');
    }
}
