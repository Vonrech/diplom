<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class CompressedFile extends Model
{
    use HasFactory;

    protected $fillable = [
        'user_id',
        'original_name',
        'original_path',
        'compressed_path',
        'original_size',
        'compressed_size',
        'compression_method',
        'compression_ratio',
    ];

    protected $casts = [
        'compression_ratio' => 'float',
    ];

    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }
}