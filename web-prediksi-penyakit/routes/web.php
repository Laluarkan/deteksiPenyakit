<?php

use Illuminate\Support\Facades\Route;
use App\Http\Controllers\DiagnosisController;

// Rute untuk halaman selamat datang (akses awal ke sistem)
Route::get('/', [DiagnosisController::class, 'welcome'])->name('diagnosis.welcome');

// Rute untuk halaman sistem prediksi penyakit
Route::get('/diagnosis', [DiagnosisController::class, 'index'])->name('diagnosis.index');