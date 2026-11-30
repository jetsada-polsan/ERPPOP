<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('pos_device_diagnostic_runs', function (Blueprint $table) {
            $table->id();
            $table->foreignId('pos_device_id')->constrained('pos_devices')->cascadeOnDelete();
            $table->uuid('run_uuid');
            $table->string('mode', 20);
            $table->timestamp('started_at');
            $table->unsignedInteger('duration_ms');
            $table->string('grade', 20);
            $table->json('metrics');
            $table->json('assessment');
            $table->timestamps();
            $table->unique(['pos_device_id', 'run_uuid']);
            $table->index(['pos_device_id', 'id']);
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('pos_device_diagnostic_runs');
    }
};
