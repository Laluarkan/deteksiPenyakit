<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;

class DiagnosisController extends Controller
{
    /**
     * Menampilkan halaman selamat datang untuk memulai diagnosis.
     * @return \Illuminate\View\View
     */
    public function welcome()
    {
        return view('diagnosis.welcome'); // Mengarahkan ke view baru: diagnosis/welcome.blade.php
    }

    /**
     * Menampilkan halaman sistem prediksi penyakit.
     * @return \Illuminate\View\View
     */
    public function index()
    {
        return view('diagnosis.index'); // Ini adalah view sistem prediksi yang sudah ada
    }
}
