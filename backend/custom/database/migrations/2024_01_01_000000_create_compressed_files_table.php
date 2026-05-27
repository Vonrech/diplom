<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('compressed_files', function (Blueprint $table) {
            $table->id();
            $table->foreignId('user_id')->constrained()->onDelete('cascade');
            $table->string('original_name');
            $table->string('original_path')->nullable();
            $table->string('compressed_path');
            $table->unsignedBigInteger('original_size');
            $table->unsignedBigInteger('compressed_size');
            $table->string('compression_method')->default('unknown');
            $table->float('compression_ratio')->default(1.0);
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('compressed_files');
    }
};