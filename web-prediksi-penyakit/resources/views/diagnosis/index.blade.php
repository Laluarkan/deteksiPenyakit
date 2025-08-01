<!-- resources/views/diagnosis/index.blade.php -->
<!DOCTYPE html>
<html lang="en" data-bs-theme="dark"> <!-- Default mode gelap -->
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Deteksi Penyakit</title>
    <!-- Bootstrap CSS -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet" xintegrity="sha384-QWTKZyjpPEjISv5WaRU9OFeRpok6YctnYmDr5pNlyT2bRjXh0JMhjY6hW+ALEwIH" crossorigin="anonymous">
    <!-- Font Awesome untuk ikon bulan/matahari -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css" xintegrity="sha512-Fo3rlrZj/k7ujTnHg4CGR2D7kSs0V4LLanw2qksYuRlEzO+tcaEPQogQ0KaoGN26/zrn20ImR1DfuLWnOo7aBA==" crossorigin="anonymous" referrerpolicy="no-referrer" />
    <style>
        body {
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            /* Background color will be handled by Bootstrap's data-bs-theme */
        }
        #themeToggleBtn {
            position: absolute;
            top: 1rem;
            right: 1rem;
            z-index: 1000;
        }
        /* Custom styles for the symptom buttons */
        .symptom-response-buttons .btn {
            min-width: 80px; /* Ensure buttons have a consistent width */
        }
        /* Ensure cards in a row stretch to the same height */
        .symptoms-row .symptom-question-card {
            height: 100%;
            display: flex;
            flex-direction: column;
        }
        .symptoms-row .symptom-question-card .card-body {
            flex-grow: 1; /* Allow card body to grow and fill available space */
            display: flex;
            flex-direction: column;
            justify-content: space-between; /* Push buttons to bottom if needed */
        }
        .symptoms-row .symptom-question-card .card-title {
            margin-bottom: auto; /* Push title to top, allowing buttons to be at bottom */
        }
        /* Styles for prediction sections: category, disease, and final result */
        #categoryPrediction,
        #diseasePrediction,
        #finalResult {
            border: 1px solid var(--bs-border-color);
            border-radius: var(--bs-border-radius); /* Use Bootstrap variable for border radius */
            padding: 1rem; /* Keep custom padding for more control, or rely on Bootstrap p-3 */
            margin-top: 1.5rem; /* Add some space above it */
            /* New styles for darker background and indentation */
            background-color: var(--bs-secondary-bg); /* Menggunakan warna yang lebih gelap dari kartu pertanyaan */
            margin-left: 1rem; /* Indent from left */
            margin-right: 1rem; /* Indent from right */
            box-shadow: inset 0 0 8px rgba(0, 0, 0, 0.6); /* Inset shadow for "tenggelam" effect */
        }
        /* Ensure text in prediction sections is visible in dark mode */
        #categoryPrediction p,
        #diseasePrediction p,
        #finalResult p,
        #finalResult ul li {
            color: var(--bs-body-color); /* Use Bootstrap's default body text color for better visibility */
        }
        #categoryPrediction .fw-bold,
        #diseasePrediction .fw-bold,
        #finalResult .fw-bold {
            color: var(--bs-body-color); /* Ensure bold text is also visible */
        }
    </style>
</head>
<body>
    <div id="app" class="container bg-body-tertiary p-4 rounded shadow-lg position-relative" style="max-width: 768px;"> <!-- Increased max-width for two columns -->
        <button id="themeToggleBtn" class="btn btn-outline-secondary btn-sm">
            <i class="fas fa-sun"></i> <!-- Ikon default untuk mode terang -->
        </button>
        <h1 class="h3 mb-4 text-center">Deteksi Penyakit</h1>
        <button id="startDiagnosisBtn" class="btn btn-primary w-100 mb-3">
            Mulai Deteksi
        </button>

        <div id="message" class="alert alert-info mb-3" role="alert"></div>
        <div id="symptomsContainer" class="row g-3"> <!-- Added row and gap for grid --></div>
        
        <!-- Prediksi Kategori, Penyakit, dan Hasil Akhir disembunyikan secara default -->
        <div id="categoryPrediction" class="mb-3 p-3 rounded d-none"></div> 
        <div id="diseasePrediction" class="mb-3 p-3 rounded d-none"></div> 
        <div id="finalResult" class="mb-3 p-3 rounded d-none"></div> 

        <button id="submitSymptomsBtn" class="btn btn-success w-100 d-none"> <!-- d-none for hidden in Bootstrap -->
            Kirim Jawaban
        </button>
    </div>

    <!-- Bootstrap Bundle with Popper -->
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js" xintegrity="sha384-YvpcrYf0tY3lHB60NNkmXc5s9fDVZLESaAA55NDzOxhy9GkcIdslK1eN7N6jIeHz" crossorigin="anonymous"></script>

    <script>
        const flaskApiBaseUrl = 'http://localhost:5000'; // Sesuaikan dengan alamat Flask Anda

        let currentSymptomsInput = {}; // Untuk menyimpan status gejala yang sudah dijawab
        let symptomsToAsk = [];
        let currentPhase = 1;

        const htmlElement = document.documentElement;
        const themeToggleBtn = document.getElementById('themeToggleBtn');
        const themeIcon = themeToggleBtn.querySelector('i');

        // Function to set the theme
        function setTheme(theme) {
            htmlElement.setAttribute('data-bs-theme', theme);
            localStorage.setItem('theme', theme); // Simpan preferensi tema
            if (theme === 'dark') {
                themeIcon.classList.remove('fa-moon');
                themeIcon.classList.add('fa-sun');
            } else {
                themeIcon.classList.remove('fa-sun');
                themeIcon.classList.add('fa-moon');
            }
        }

        // Load theme on page load
        document.addEventListener('DOMContentLoaded', () => {
            const savedTheme = localStorage.getItem('theme');
            if (savedTheme) {
                setTheme(savedTheme);
            } else {
                setTheme('dark'); // Default ke mode gelap jika belum ada preferensi
            }

            document.getElementById('message').innerText = 'Klik "Mulai Deteksi" untuk memulai diagnosis.';
            document.getElementById('message').className = 'alert alert-info mb-3';
        });

        // Toggle theme on button click
        themeToggleBtn.addEventListener('click', () => {
            const currentTheme = htmlElement.getAttribute('data-bs-theme');
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            setTheme(newTheme);
        });


        document.getElementById('startDiagnosisBtn').addEventListener('click', startDiagnosis);
        document.getElementById('submitSymptomsBtn').addEventListener('click', submitSymptoms);

        async function startDiagnosis() {
            try {
                const response = await fetch(`${flaskApiBaseUrl}/start_diagnosis`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                });
                const data = await response.json();
                
                if (data.status === 'success') {
                    currentSymptomsInput = data.current_symptoms_input;
                    symptomsToAsk = data.symptoms_to_ask;
                    currentPhase = data.phase;
                    updateUI(data);
                } else {
                    document.getElementById('message').innerText = `Error: ${data.message}`;
                    document.getElementById('message').className = 'alert alert-danger mb-3'; // Change to danger alert
                }
            } catch (error) {
                console.error('Error starting diagnosis:', error);
                document.getElementById('message').innerText = 'Terjadi kesalahan saat memulai diagnosis. Coba lagi.';
                document.getElementById('message').className = 'alert alert-danger mb-3'; // Change to danger alert
            }
        }

        async function submitSymptoms() {
            // Collect responses from the custom buttons
            const symptomResponses = {};
            document.querySelectorAll('.symptom-question-card').forEach(card => {
                const symptomEnglish = card.dataset.symptomEnglish;
                const selectedButton = card.querySelector('.symptom-response-buttons .btn.active');
                if (selectedButton) {
                    symptomResponses[symptomEnglish] = selectedButton.dataset.response;
                }
            });

            try {
                const response = await fetch(`${flaskApiBaseUrl}/submit_symptoms`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        symptoms: symptomResponses,
                        current_symptoms_input: currentSymptomsInput // Kirim status gejala yang sudah ada
                    }),
                });
                const data = await response.json();
                
                if (data.status === 'success') {
                    currentSymptomsInput = data.current_symptoms_input;
                    symptomsToAsk = data.symptoms_to_ask || [];
                    currentPhase = data.phase;
                    updateUI(data);
                } else {
                    document.getElementById('message').innerText = `Error: ${data.message}`;
                    document.getElementById('message').className = 'alert alert-danger mb-3';
                }
            } catch (error) {
                console.error('Error submitting symptoms:', error);
                document.getElementById('message').innerText = 'Terjadi kesalahan saat mengirim gejala. Coba lagi.';
                document.getElementById('message').className = 'alert alert-danger mb-3';
            }
        }

        function updateUI(data) {
            // Update message
            const messageElement = document.getElementById('message');
            messageElement.innerText = data.message;
            messageElement.className = 'alert mb-3 ' + (data.status === 'success' ? 'alert-info' : 'alert-danger');

            const symptomsContainer = document.getElementById('symptomsContainer');
            symptomsContainer.innerHTML = ''; // Clear previous symptoms

            if (data.symptoms_to_ask && data.symptoms_to_ask.length > 0) {
                data.symptoms_to_ask.forEach(symptom => {
                    // Create a column div for each symptom card
                    const colDiv = document.createElement('div');
                    // Mengubah col-md-6 menjadi col-12 agar selalu satu kolom
                    colDiv.className = 'col-12 d-flex'; // col-12 for all screens, d-flex for equal height

                    const symptomDiv = document.createElement('div');
                    symptomDiv.className = 'card mb-3 symptom-question-card w-100'; // w-100 to fill the column
                    symptomDiv.dataset.symptomEnglish = symptom.english; // Store English symptom for submission

                    symptomDiv.innerHTML = `
                        <div class="card-body d-flex flex-column"> <!-- Added d-flex flex-column here -->
                            <h5 class="card-title fw-semibold">${symptom.indo}?</h5>
                            <div class="symptom-response-buttons d-flex justify-content-center gap-2 mt-auto"> <!-- mt-auto to push buttons to bottom -->
                                <button type="button" class="btn btn-outline-success" data-response="ya">Ya</button>
                                <button type="button" class="btn btn-outline-danger" data-response="tidak">Tidak</button>
                            </div>
                        </div>
                    `;
                    colDiv.appendChild(symptomDiv); // Append card to column
                    symptomsContainer.appendChild(colDiv); // Append column to row container

                    // Add event listeners to the new buttons
                    const yaButton = symptomDiv.querySelector('[data-response="ya"]');
                    const tidakButton = symptomDiv.querySelector('[data-response="tidak"]');

                    // Function to handle button click
                    const handleButtonClick = (event) => {
                        // Remove 'active' class from all buttons in this question's card
                        symptomDiv.querySelectorAll('.symptom-response-buttons .btn').forEach(btn => {
                            btn.classList.remove('active');
                        });
                        // Add 'active' class to the clicked button
                        event.target.classList.add('active');
                    };

                    yaButton.addEventListener('click', handleButtonClick);
                    tidakButton.addEventListener('click', handleButtonClick);
                });
                document.getElementById('submitSymptomsBtn').classList.remove('d-none'); // Use d-none for Bootstrap
                document.getElementById('startDiagnosisBtn').classList.add('d-none'); // Use d-none for Bootstrap
            } else {
                document.getElementById('submitSymptomsBtn').classList.add('d-none'); // Use d-none for Bootstrap
            }

            // Sembunyikan semua bagian prediksi secara default
            document.getElementById('categoryPrediction').classList.add('d-none');
            document.getElementById('diseasePrediction').classList.add('d-none');
            document.getElementById('finalResult').classList.add('d-none');


            const categoryPredictionDiv = document.getElementById('categoryPrediction');
            categoryPredictionDiv.innerHTML = '';
            if (data.category_prediction) {
                let categoryHtml = '<p class="fw-bold">Prediksi Kategori:</p>';
                data.category_prediction.forEach(cat => {
                    categoryHtml += `<p>${cat.category}: ${cat.probability}</p>`;
                });
                categoryPredictionDiv.innerHTML = categoryHtml;
                categoryPredictionDiv.classList.remove('d-none'); // Tampilkan jika ada konten
            }

            const diseasePredictionDiv = document.getElementById('diseasePrediction');
            diseasePredictionDiv.innerHTML = '';
            if (data.disease_prediction) {
                let diseaseHtml = '<p class="fw-bold">Prediksi Penyakit:</p>';
                data.disease_prediction.forEach(dis => {
                    diseaseHtml += `<p>${dis.disease}: ${dis.probability}</p>`;
                });
                diseasePredictionDiv.innerHTML = diseaseHtml;
                diseasePredictionDiv.classList.remove('d-none'); // Tampilkan jika ada konten
            }

            const finalResultDiv = document.getElementById('finalResult');
            finalResultDiv.innerHTML = '';
            if (data.phase === 3) {
                let finalHtml = '<p class="fw-bold fs-5">Hasil Akhir Diagnosis:</p>';
                if (data.final_diagnosis) {
                    finalHtml += `<p><strong>${data.final_diagnosis}</strong> (${data.final_confidence || ''})</p>`;
                }
                if (data.final_message) {
                    finalHtml += `<p>${data.final_message}</p>`;
                }
                if (data.possible_diseases && data.possible_diseases.length > 0) {
                    finalHtml += '<p class="fw-bold mt-2">Penyakit yang Mungkin:</p><ul class="list-group">';
                    data.possible_diseases.forEach(pd => {
                        finalHtml += `<li class="list-group-item">${pd.disease}: ${pd.probability}</li>`;
                    });
                    finalHtml += '</ul>';
                }
                finalResultDiv.innerHTML = finalHtml;
                finalResultDiv.classList.remove('d-none'); // Tampilkan jika ada konten
                document.getElementById('startDiagnosisBtn').classList.remove('d-none'); // Allow restarting, use d-none
            }
        }
    </script>
</body>
</html>