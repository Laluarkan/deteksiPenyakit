// web_app/script.js

document.addEventListener('DOMContentLoaded', () => {
    const startButton = document.getElementById('start-button');
    const diagnosisArea = document.getElementById('diagnosis-area');
    const loadingDiv = document.getElementById('loading');
    const messageDiv = document.getElementById('message');
    const symptomQuestionsDiv = document.getElementById('symptom-questions-container'); // Sesuaikan ID
    const symptomForm = document.getElementById('symptom-form');
    const symptomsSection = document.getElementById('symptoms-section');
    const finalResultArea = document.getElementById('final-result-area');
    const restartButton = document.getElementById('restart-button');
    const finalDiagnosisP = document.getElementById('final-diagnosis');
    const finalConfidenceP = document.getElementById('final-confidence');
    const finalMessageP = document.getElementById('final-message');
    const possibleDiseasesFinalDiv = document.getElementById('possible-diseases-final');
    const possibleDiseasesList = document.getElementById('possible-diseases-list');

    // Category prediction elements
    const categoryPredictionArea = document.getElementById('category-prediction-area');
    const categoryList = document.getElementById('category-list');

    // New: Disease prediction elements
    const diseasePredictionArea = document.getElementById('disease-prediction-area');
    const diseaseList = document.getElementById('disease-list');

    // New: Reset Symptoms Button
    const resetSymptomsButton = document.getElementById('reset-symptoms-button');

    let currentSymptomsInput = {}; // To store the state of user's symptoms

    // Fungsi untuk merender pertanyaan gejala dan mengisi pilihan yang sudah ada
    function renderSymptoms(symptomsToAsk) {
        symptomQuestionsDiv.innerHTML = ''; // Clear previous questions
        symptomsToAsk.forEach(symptom => {
            const symptomDiv = document.createElement('div');
            symptomDiv.classList.add('symptom-question');
            symptomDiv.innerHTML = `
                <p>${symptom.indo}</p>
                <div class="button-group-radio">
                    <input type="radio" id="${symptom.english}-ya" name="${symptom.english}" value="ya" required>
                    <label for="${symptom.english}-ya">Ya</label>
                    
                    <input type="radio" id="${symptom.english}-tidak" name="${symptom.english}" value="tidak" required>
                    <label for="${symptom.english}-tidak">Tidak</label>
                </div>
            `;
            symptomQuestionsDiv.appendChild(symptomDiv);

            // Set radio button jika sudah ada di currentSymptomsInput
            // currentSymptomsInput[symptom.english] akan berisi 1 (ya) atau 0 (tidak)
            if (currentSymptomsInput[symptom.english] !== undefined) {
                const selectedValue = currentSymptomsInput[symptom.english] === 1 ? 'ya' : 'tidak';
                const radio = symptomDiv.querySelector(`input[name="${symptom.english}"][value="${selectedValue}"]`);
            }
        });
    }


    startButton.addEventListener('click', async () => {
        loadingDiv.classList.remove('hidden');
        startButton.classList.add('hidden');
        diagnosisArea.classList.add('hidden');
        finalResultArea.classList.add('hidden'); // Sembunyikan hasil akhir saat memulai ulang
        resetSymptomsButton.classList.add('hidden'); // Sembunyikan tombol reset saat awal

        try {
            const response = await fetch('/start_diagnosis', { method: 'POST' });
            const data = await response.json();
            processResponse(data);
        } catch (error) {
            console.error('Error starting diagnosis:', error);
            messageDiv.textContent = 'Terjadi kesalahan saat memulai diagnosa.';
            messageDiv.style.color = 'red';
            loadingDiv.classList.add('hidden');
            startButton.classList.remove('hidden');
        }
    });

    symptomForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        loadingDiv.classList.remove('hidden');
        symptomsSection.classList.add('hidden'); // Sembunyikan form gejala sementara loading
        resetSymptomsButton.classList.add('hidden'); // Sembunyikan tombol reset saat submit

        // Ambil respons gejala dari form
        const formData = new FormData(symptomForm);
        const symptomsResponses = {};
        for (const [key, value] of formData.entries()) {
            symptomsResponses[key] = value;
            // Update currentSymptomsInput dengan respons baru
            currentSymptomsInput[key] = (value === 'ya' ? 1 : 0);
        }
        
        // Pastikan gejala yang sebelumnya sudah dijawab (currentSymptomsInput) juga ikut dikirim
        // Ini penting jika ada gejala yang tidak muncul di pertanyaan saat ini tapi sudah dijawab sebelumnya
        // currentSymptomsInput sudah menyimpan state global yang benar, jadi payloadSymptoms bisa langsung dari itu.
        const payloadSymptoms = { ...currentSymptomsInput }; 


        const payload = {
            symptoms: symptomsResponses, // Ini hanya gejala yang baru dijawab di form
            current_symptoms_input: payloadSymptoms // Ini adalah keseluruhan state gejala pengguna
        };

        try {
            const response = await fetch('/submit_symptoms', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(payload)
            });
            const data = await response.json();
            processResponse(data);
        } catch (error) {
            console.error('Error submitting symptoms:', error);
            messageDiv.textContent = 'Terjadi kesalahan saat mengirim gejala.';
            messageDiv.style.color = 'red';
            loadingDiv.classList.add('hidden');
            symptomsSection.classList.remove('hidden'); // Tampilkan kembali form gejala jika ada error
            // Tambahkan kembali tombol reset jika ada error
            if (Object.keys(currentSymptomsInput).length > 0) { // Cek apakah ada gejala yang sudah dijawab
                 resetSymptomsButton.classList.remove('hidden');
            }
        }
    });

    restartButton.addEventListener('click', () => {
        // Reset UI elements
        diagnosisArea.classList.add('hidden');
        finalResultArea.classList.add('hidden');
        startButton.classList.remove('hidden');
        messageDiv.textContent = '';
        symptomQuestionsDiv.innerHTML = '';
        categoryPredictionArea.classList.add('hidden');
        categoryList.innerHTML = '';
        diseasePredictionArea.classList.add('hidden');
        diseaseList.innerHTML = '';
        finalDiagnosisP.textContent = '';
        finalConfidenceP.textContent = '';
        finalMessageP.textContent = '';
        possibleDiseasesFinalDiv.classList.add('hidden');
        possibleDiseasesList.innerHTML = '';
        resetSymptomsButton.classList.add('hidden'); // Sembunyikan tombol reset

        currentSymptomsInput = {}; // Reset symptoms state
    });

    // New: Event listener for reset symptoms button
    resetSymptomsButton.addEventListener('click', () => {
        // Reset only the current symptom selections on the form
        const radioButtons = symptomForm.querySelectorAll('input[type="radio"]');
        radioButtons.forEach(radio => {
            radio.checked = false; // Uncheck all radio buttons
        });
        // Ini tidak mereset state di backend atau `currentSymptomsInput`.
        // Untuk reset total, tombol `restart-button` harus digunakan.
    });


    function processResponse(data) {
        loadingDiv.classList.add('hidden');
        diagnosisArea.classList.remove('hidden');
        messageDiv.innerHTML = data.message;

        // Update currentSymptomsInput dari data yang diterima (backend sudah kirim seluruh state)
        if (data.current_symptoms_input) {
            currentSymptomsInput = data.current_symptoms_input;
        }

        // Handle Category Prediction (Phase 1)
        if (data.category_prediction && data.category_prediction.length > 0) {
            categoryPredictionArea.classList.remove('hidden');
            categoryList.innerHTML = '';
            data.category_prediction.forEach(pred => {
                const li = document.createElement('li');
                li.textContent = `${pred.category}: ${pred.probability}`; // Menampilkan nama kategori dan probabilitas
                categoryList.appendChild(li);
            });
        } else {
            categoryPredictionArea.classList.add('hidden');
            categoryList.innerHTML = '';
        }

        // Handle Disease Prediction (Phase 2)
        if (data.disease_prediction && data.disease_prediction.length > 0) {
            diseasePredictionArea.classList.remove('hidden');
            diseaseList.innerHTML = '';
            // Tampilkan 3-5 penyakit teratas
            data.disease_prediction.slice(0, 5).forEach(pred => {
                const li = document.createElement('li');
                li.textContent = `${pred.disease}: ${pred.probability}`; // Menampilkan nama penyakit dan probabilitas
                diseaseList.appendChild(li);
            });
        } else {
            diseasePredictionArea.classList.add('hidden');
            diseaseList.innerHTML = '';
        }

        if (data.phase === 3) {
            symptomsSection.classList.add('hidden');
            finalResultArea.classList.remove('hidden');
            finalDiagnosisP.textContent = data.final_diagnosis || '';
            finalConfidenceP.textContent = data.final_confidence || '';
            finalMessageP.textContent = data.final_message || '';
            resetSymptomsButton.classList.add('hidden'); // Sembunyikan tombol reset di fase final

            // Tampilkan daftar penyakit yang mungkin terkait jika ada
            if (data.possible_diseases && data.possible_diseases.length > 0) {
                possibleDiseasesFinalDiv.classList.remove('hidden');
                possibleDiseasesList.innerHTML = '';
                data.possible_diseases.forEach(pred => {
                    const li = document.createElement('li');
                    li.textContent = `${pred.disease}: ${pred.probability}`;
                    possibleDiseasesList.appendChild(li);
                });
            } else {
                possibleDiseasesFinalDiv.classList.add('hidden');
                possibleDiseasesList.innerHTML = '';
            }

        } else if (data.symptoms_to_ask && data.symptoms_to_ask.length > 0) {
            symptomsSection.classList.remove('hidden');
            renderSymptoms(data.symptoms_to_ask); // Panggil fungsi baru untuk merender gejala
            // Tampilkan tombol reset saat ada gejala yang ditanyakan
            resetSymptomsButton.classList.remove('hidden');
        } else {
            // Jika tidak ada gejala untuk ditanyakan dan bukan fase final, mungkin sudah di akhir
            symptomsSection.classList.add('hidden');
            resetSymptomsButton.classList.add('hidden'); // Sembunyikan jika tidak ada gejala
        }
    }
});