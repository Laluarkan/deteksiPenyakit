package com.example.mobile_app

import android.graphics.Color
import android.os.Bundle
import android.text.TextUtils
import android.util.Log
import android.util.TypedValue
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.RadioButton
import android.widget.RadioGroup
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.Body
import retrofit2.http.POST

// 1. Definisikan antarmuka API Anda
interface ApiService {
    @POST("start_diagnosis")
    suspend fun startDiagnosis(): DiagnosisResponse

    @POST("submit_symptoms")
    suspend fun submitSymptoms(@Body request: SubmitSymptomsRequest): DiagnosisResponse
}

// 2. Definisikan kelas data untuk permintaan dan respons
data class SymptomData(val english: String, val indo: String)
data class CategoryPrediction(val category: String, val probability: String)
data class DiseasePrediction(val disease: String, val probability: String)

data class DiagnosisResponse(
    val status: String,
    val phase: Int,
    val message: String?,
    val symptoms_to_ask: List<SymptomData>?,
    val category_prediction: List<CategoryPrediction>?,
    val disease_prediction: List<DiseasePrediction>?,
    val final_diagnosis: String?,
    val final_confidence: String?,
    val possible_diseases: List<DiseasePrediction>?,
    val current_symptoms_input: Map<String, Int>?, // Map of symptom_english to 0/1
    val final_message: String? // New field for final message
)

data class SubmitSymptomsRequest(
    val symptoms: Map<String, String>, // Map of symptom_english to "ya" atau "tidak"
    val current_symptoms_input: Map<String, Int> // All symptoms collected so far
)

class MainActivity : AppCompatActivity() {

    private lateinit var tvTitle: TextView
    private lateinit var tvMessage: TextView
    private lateinit var llSymptomsContainer: LinearLayout
    private lateinit var btnStartDiagnosis: Button
    private lateinit var var btnSubmitSymptoms: Button
    private lateinit var tvResult: TextView
    private lateinit var btnRestartDiagnosis: Button

    private lateinit var apiService: ApiService
    private var currentPhase: Int = 0 // 0: Initial, 1: Category, 2: Disease, 3: Final
    private var symptomsToAsk: List<SymptomData> = emptyList()
    private var userSymptomsMap: MutableMap<String, Int> = mutableMapOf() // Stores all user responses (english_symptom -> 0/1)

    // Ganti dengan IP lokal komputer Anda jika Anda menjalankan API di komputer yang sama
    // Jika API di-deploy ke cloud, gunakan URL publiknya
    private val BASE_URL = "http://10.50.43.241:5000/" // GANTI DENGAN IP KOMPUTER ANDA!
    // Jika menggunakan EMULATOR, GANTI DENGAN: private val BASE_URL = "http://10.0.2.2:5000/"

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        tvTitle = findViewById(R.id.tvTitle)
        tvMessage = findViewById(R.id.tvMessage)
        llSymptomsContainer = findViewById(R.id.llSymptomsContainer)
        btnStartDiagnosis = findViewById(R.id.btnStartDiagnosis)
        btnSubmitSymptoms = findViewById(R.id.btnSubmitSymptoms)
        tvResult = findViewById(R.id.tvResult)
        btnRestartDiagnosis = findViewById(R.id.btnRestartDiagnosis)

        // Konfigurasi Retrofit
        val logging = HttpLoggingInterceptor().apply {
            level = HttpLoggingInterceptor.Level.BODY // Untuk melihat request/response di Logcat
        }
        val httpClient = OkHttpClient.Builder()
            .addInterceptor(logging)
            .build()

        val retrofit = Retrofit.Builder()
            .baseUrl(BASE_URL)
            .addConverterFactory(GsonConverterFactory.create())
            .client(httpClient) // Tambahkan client dengan logging
            .build()

        apiService = retrofit.create(ApiService::class.java)

        // Set listener untuk tombol
        btnStartDiagnosis.setOnClickListener {
            startDiagnosis()
        }

        btnSubmitSymptoms.setOnClickListener {
            submitSymptoms()
        }

        btnRestartDiagnosis.setOnClickListener {
            resetUI()
            startDiagnosis()
        }

        // Kode untuk edge-to-edge
        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.tvTitle)) { v, insets ->
            val systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            v.setPadding(systemBars.left, systemBars.top, systemBars.right, systemBars.bottom)
            insets
        }

        // Tampilkan UI awal
        resetUI()
    }

    private fun resetUI() {
        tvMessage.text = "Tekan 'Mulai Diagnosis' untuk memulai."
        llSymptomsContainer.visibility = View.GONE
        llSymptomsContainer.removeAllViews() // Hapus semua gejala sebelumnya
        btnStartDiagnosis.visibility = View.VISIBLE
        btnSubmitSymptoms.visibility = View.GONE
        tvResult.visibility = View.GONE
        tvResult.text = "Hasil Prediksi: -"
        btnRestartDiagnosis.visibility = View.GONE
        currentPhase = 0
        userSymptomsMap.clear() // Bersihkan gejala yang terkumpul
        symptomsToAsk = emptyList()
    }

    private fun startDiagnosis() {
        btnStartDiagnosis.isEnabled = false // Disable button to prevent multiple clicks
        tvMessage.text = "Memulai diagnosis..."
        tvResult.visibility = View.GONE

        CoroutineScope(Dispatchers.IO).launch {
            try {
                val response = apiService.startDiagnosis()
                withContext(Dispatchers.Main) {
                    handleApiResponse(response)
                }
            } catch (e: Exception) {
                withContext(Dispatchers.Main) {
                    Toast.makeText(this@MainActivity, "Koneksi Error: ${e.message}", Toast.LENGTH_LONG).show()
                    Log.e("API_CALL", "Error starting diagnosis", e)
                    tvMessage.text = "Koneksi error, coba lagi."
                    btnStartDiagnosis.isEnabled = true // Re-enable button on error
                }
            }
        }
    }

    private fun submitSymptoms() {
        val currentResponses = mutableMapOf<String, String>()
        var allAnswered = true

        // Kumpulkan jawaban dari RadioGroup yang ada di llSymptomsContainer
        for (i in 0 until llSymptomsContainer.childCount) {
            val childView = llSymptomsContainer.getChildAt(i)
            if (childView is LinearLayout) { // Setiap gejala adalah LinearLayout
                val symptomEnglish = childView.tag as? String // Ambil tag yang menyimpan nama gejala (english)
                val radioGroup = childView.findViewWithTag<RadioGroup>("radioGroup_${symptomEnglish}")

                if (symptomEnglish != null && radioGroup != null) {
                    val checkedRadioButtonId = radioGroup.checkedRadioButtonId
                    if (checkedRadioButtonId == -1) {
                        allAnswered = false
                        break // Ada gejala yang belum dijawab
                    } else {
                        val selectedRadioButton = findViewById<RadioButton>(checkedRadioButtonId)
                        val response = if (selectedRadioButton.text.toString().equals("Ya", ignoreCase = true)) "ya" else "tidak"
                        currentResponses[symptomEnglish] = response

                        // Update userSymptomsMap based on current response
                        userSymptomsMap[symptomEnglish] = if (response == "ya") 1 else 0
                    }
                }
            }
        }

        if (!allAnswered) {
            Toast.makeText(this, "Mohon jawab semua gejala sebelum mengirim.", Toast.LENGTH_SHORT).show()
            return
        }

        btnSubmitSymptoms.isEnabled = false // Disable button to prevent multiple clicks
        tvMessage.text = "Mengirim gejala..."

        CoroutineScope(Dispatchers.IO).launch {
            try {
                // Pastikan current_symptoms_input selalu dikirim lengkap
                val request = SubmitSymptomsRequest(
                    symptoms = currentResponses,
                    current_symptoms_input = userSymptomsMap.toMap() // Kirim semua gejala yang sudah dikumpulkan
                )
                val response = apiService.submitSymptoms(request)

                // Jika ada current_symptoms_input di response, perbarui userSymptomsMap
                response.current_symptoms_input?.let {
                    userSymptomsMap.clear()
                    userSymptomsMap.putAll(it)
                }

                withContext(Dispatchers.Main) {
                    handleApiResponse(response)
                }
            } catch (e: Exception) {
                withContext(Dispatchers.Main) {
                    Toast.makeText(this@MainActivity, "Koneksi Error: ${e.message}", Toast.LENGTH_LONG).show()
                    Log.e("API_CALL", "Error submitting symptoms", e)
                    tvMessage.text = "Koneksi error, coba lagi."
                    btnSubmitSymptoms.isEnabled = true // Re-enable button on error
                }
            }
        }
    }

    private fun handleApiResponse(response: DiagnosisResponse) {
        btnStartDiagnosis.isEnabled = true // Re-enable start button after initial call
        btnSubmitSymptoms.isEnabled = true // Re-enable submit button

        tvMessage.text = response.message ?: "Tidak ada pesan dari server."
        currentPhase = response.phase

        when (currentPhase) {
            1, 2 -> { // Fase pertanyaan gejala
                llSymptomsContainer.visibility = View.VISIBLE
                llSymptomsContainer.removeAllViews() // Hapus gejala lama
                btnStartDiagnosis.visibility = View.GONE
                btnSubmitSymptoms.visibility = View.VISIBLE
                tvResult.visibility = View.GONE
                btnRestartDiagnosis.visibility = View.GONE

                symptomsToAsk = response.symptoms_to_ask ?: emptyList()
                if (symptomsToAsk.isNotEmpty()) {
                    for (symptom in symptomsToAsk) {
                        addSymptomQuestionToUI(symptom.indo, symptom.english)
                    }
                } else {
                    tvMessage.text = response.message ?: "Tidak ada gejala lebih lanjut untuk ditanyakan. Menunggu hasil akhir..."
                    btnSubmitSymptoms.visibility = View.GONE
                }
            }
            3 -> { // Fase hasil akhir
                llSymptomsContainer.visibility = View.GONE
                btnStartDiagnosis.visibility = View.GONE
                btnSubmitSymptoms.visibility = View.GONE
                tvResult.visibility = View.VISIBLE
                btnRestartDiagnosis.visibility = View.VISIBLE

                val finalMessage = response.final_message ?: "Diagnosis selesai."
                val finalDiagnosis = response.final_diagnosis
                val finalConfidence = response.final_confidence
                val possibleDiseases = response.possible_diseases

                val resultText = StringBuilder()
                resultText.append("Status: ${response.status}\n")
                resultText.append("Fase: ${response.phase}\n")
                resultText.append("Pesan: ${finalMessage}\n\n")

                if (finalDiagnosis != null && finalConfidence != null) {
                    resultText.append("Diagnosis Akhir: $finalDiagnosis ($finalConfidence)\n\n")
                } else {
                    resultText.append("Diagnosis belum dapat ditentukan dengan pasti.\n\n")
                }

                if (!possibleDiseases.isNullOrEmpty()) {
                    resultText.append("Kemungkinan Penyakit:\n")
                    possibleDiseases.forEach {
                        resultText.append("- ${it.disease} (${it.probability})\n")
                    }
                } else if (!response.disease_prediction.isNullOrEmpty()) {
                    resultText.append("Prediksi Penyakit (Kepercayaan Rendah):\n")
                    response.disease_prediction.take(5).forEach {
                        resultText.append("- ${it.disease} (${it.probability})\n")
                    }
                } else if (!response.category_prediction.isNullOrEmpty()) {
                    resultText.append("Prediksi Kategori:\n")
                    response.category_prediction.forEach {
                        resultText.append("- ${it.category} (${it.probability})\n")
                    }
                }

                tvResult.text = resultText.toString()
            }
            else -> { // Fase tidak dikenal atau error
                tvMessage.text = response.message ?: "Terjadi kesalahan yang tidak diketahui."
                btnStartDiagnosis.visibility = View.VISIBLE
                btnSubmitSymptoms.visibility = View.GONE
                tvResult.visibility = View.GONE
                btnRestartDiagnosis.visibility = View.GONE
            }
        }
    }

    private fun addSymptomQuestionToUI(symptomIndo: String, symptomEnglish: String) {
        val linearLayout = LinearLayout(this).apply {
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                resources.getDimensionPixelSize(R.dimen.symptom_item_min_height) // Mengatur tinggi tetap
            ).apply {
                bottomMargin = resources.getDimensionPixelSize(R.dimen.symptom_margin_bottom)
            }
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            tag = symptomEnglish
            setBackgroundResource(R.drawable.symptom_item_background)
            setPadding(
                resources.getDimensionPixelSize(R.dimen.symptom_item_padding_horizontal),
                resources.getDimensionPixelSize(R.dimen.symptom_item_padding_vertical),
                resources.getDimensionPixelSize(R.dimen.symptom_item_padding_horizontal),
                resources.getDimensionPixelSize(R.dimen.symptom_item_padding_vertical)
            )
            if (llSymptomsContainer.childCount > 0) {
                (layoutParams as LinearLayout.LayoutParams).topMargin = resources.getDimensionPixelSize(R.dimen.symptom_margin_top_between_items)
            }
        }

        val textView = TextView(this).apply {
            layoutParams = LinearLayout.LayoutParams(
                0, // Lebar 0 dengan weight akan mengambil ruang yang tersedia
                LinearLayout.LayoutParams.WRAP_CONTENT,
                1f // Weight 1 untuk mengambil sisa ruang
            ).apply {
                marginEnd = resources.getDimensionPixelSize(R.dimen.symptom_text_padding_right)
            }
            text = symptomIndo
            textSize = TypedValue.applyDimension(
                TypedValue.COMPLEX_UNIT_SP,
                16f, // Ukuran teks disamakan dengan tvMessage (16sp)
                resources.displayMetrics
            )
            maxLines = 3
            ellipsize = TextUtils.TruncateAt.END
            setTextColor(ContextCompat.getColor(context, R.color.dark_text_primary))
        }

        val radioGroup = RadioGroup(this).apply {
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            )
            orientation = LinearLayout.HORIZONTAL
            tag = "radioGroup_${symptomEnglish}"
        }

        val radioButtonYa = RadioButton(this).apply {
            text = "Ya"
            id = View.generateViewId()
            textSize = TypedValue.applyDimension(
                TypedValue.COMPLEX_UNIT_SP,
                16f, // Ukuran teks disamakan dengan tvMessage (16sp)
                resources.displayMetrics
            )
            setTextColor(ContextCompat.getColor(context, R.color.dark_text_primary))
        }

        val radioButtonTidak = RadioButton(this).apply {
            text = "Tidak"
            id = View.generateViewId()
            textSize = TypedValue.applyDimension(
                TypedValue.COMPLEX_UNIT_SP,
                16f, // Ukuran teks disamakan dengan tvMessage (16sp)
                resources.displayMetrics
            )
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            ).apply {
                marginStart = resources.getDimensionPixelSize(R.dimen.symptom_text_padding_right)
            }
            setTextColor(ContextCompat.getColor(context, R.color.dark_text_primary))
        }

        radioGroup.addView(radioButtonYa)
        radioGroup.addView(radioButtonTidak)

        linearLayout.addView(textView)
        linearLayout.addView(radioGroup)

        llSymptomsContainer.addView(linearLayout)
    }
}
