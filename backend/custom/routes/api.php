<?php

use Illuminate\Support\Facades\Route;
use App\Http\Controllers\AuthController;
use App\Http\Controllers\FileController;

Route::post('/register', [AuthController::class, 'register']);
Route::post('/login', [AuthController::class, 'login']);

Route::middleware('auth:sanctum')->group(function () {
    Route::post('/logout', [AuthController::class, 'logout']);
    Route::get('/user', [AuthController::class, 'user']);
    
    Route::post('/compress', [FileController::class, 'compress']);
    Route::post('/decompress', [FileController::class, 'decompress']);
    Route::get('/my-files', [FileController::class, 'myFiles']);
    Route::get('/download-compressed/{id}', [FileController::class, 'downloadCompressed']);
    Route::get('/download-decompressed/{id}', [FileController::class, 'downloadDecompressed']);
    Route::delete('/files/{id}', [FileController::class, 'destroy']);
});