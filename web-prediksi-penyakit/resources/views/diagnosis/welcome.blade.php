<!-- resources/views/diagnosis/welcome.blade.php -->
<!DOCTYPE html>
<html lang="en" data-bs-theme="dark"> <!-- Default mode gelap -->
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Selamat Datang di Sistem Deteksi Penyakit</title>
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
    </style>
</head>
<body>
    <div class="container bg-body-tertiary p-5 rounded shadow-lg text-center" style="max-width: 500px;">
        <div class="d-flex justify-content-end mb-3"> <!-- Flex container for the button, aligned to end -->
            <button id="themeToggleBtn" class="btn btn-outline-secondary btn-sm">
                <i class="fas fa-sun"></i> <!-- Ikon default untuk mode terang -->
            </button>
        </div>
        <h1 class="h3 mb-4">Selamat Datang di Sistem Deteksi Penyakit</h1>
        <p class="mb-4"> <!-- Changed mb-6 to mb-4 for Bootstrap consistency -->
            Sistem ini akan membantu Anda mengidentifikasi kemungkinan penyakit berdasarkan gejala yang Anda alami.
            Jawab serangkaian pertanyaan dengan jujur untuk mendapatkan hasil prediksi yang akurat.
        </p>
        <a href="{{ route('diagnosis.index') }}" class="btn btn-primary btn-lg"> <!-- Removed Tailwind transition classes -->
            Mulai Diagnosis
        </a>
    </div>

    <!-- Bootstrap Bundle with Popper -->
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js" xintegrity="sha384-YvpcrYf0tY3lHB60NNkmXc5s9fDVZLESaAA55NDzOxhy9GkcIdslK1eN7N6jIeHz" crossorigin="anonymous"></script>

    <script>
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
        });

        // Toggle theme on button click
        themeToggleBtn.addEventListener('click', () => {
            const currentTheme = htmlElement.getAttribute('data-bs-theme');
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            setTheme(newTheme);
        });
    </script>
</body>
</html>
