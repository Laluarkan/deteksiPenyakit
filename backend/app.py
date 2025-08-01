# app.py (ini adalah file app.py yang berada di direktori DETEKSIPENYAKIT/)

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS # Import CORS
import pandas as pd
import numpy as np
import pickle
import os
from sklearn.feature_selection import SelectKBest, chi2

# Import utilities
# Karena app.py sekarang ada di root, importnya harus relatif ke root
from utils.model_loader import load_model_and_le
from utils.mappings import get_symptom_in_indo, kategori_map

# Konfigurasi Flask untuk menemukan folder templates dan static
# Jika app.py di root, maka folder templates dan web_app (yang berisi static)
# adalah subdirektori langsung dari root.
app = Flask(__name__,
            template_folder='templates', # Folder templates langsung di root
            static_folder='web_app') # Folder static (script.js, style.css) ada di web_app/

# Inisialisasi CORS
# Anda bisa membatasi origin tertentu, misalnya:
# CORS(app, resources={r"/*": {"origins": "http://localhost:8000"}})
# Untuk pengembangan, mengizinkan semua origin (*) seringkali lebih mudah, tapi TIDAK disarankan untuk produksi.
CORS(app) 

# Load models and label encoders once when the app starts
try:
    model_disease, le_disease = load_model_and_le('model_disease', 'le_disease')
    model_category, le_category = load_model_and_le('model_category', 'le_category')
    
    # Path untuk all_symptoms.pkl juga relatif dari root
    with open(os.path.join('models', 'diagnosis_models', 'all_symptoms.pkl'), 'rb') as f:
        all_symptoms = pickle.load(f)

except FileNotFoundError as e:
    print(f"Error loading models or all_symptoms.pkl: {e}. Please run train_models.py first.")
    exit() # Exit if models are not found

user_symptoms = pd.DataFrame(0, index=[0], columns=all_symptoms)
asked_symptoms = set()
current_phase = 1
predicted_category = None
category_confidence = 0
category_diseases_encoded = []
all_possible_symptoms_in_category = []
category_symptoms_asked = set()

# === Helper functions (copied/adapted from your original script) ===
# Perlu sedikit penyesuaian pada get_top_chi2_symptoms
def get_top_chi2_symptoms(X_data_columns, y_data, k, existing_symptoms_mask, df_data_unused):
    # Untuk konteks web, kita asumsikan data training.csv tersedia.
    # Mengisi df_for_chi2 dengan kolom yang sama seperti all_symptoms
    try:
        df_full = pd.read_csv("training.csv") # training.csv juga di root
        df_full.drop(columns=[col for col in ['medicine'] if col in df_full.columns], inplace=True)
        df_full['prognosis'] = df_full['prognosis'].astype(str).str.strip()

        # Pastikan kolom-kolomnya sesuai dengan all_symptoms dan nilai 0/1
        df_for_chi2 = pd.DataFrame(0, index=df_full.index, columns=X_data_columns)
        for col in X_data_columns:
            if col in df_full.columns:
                df_for_chi2[col] = df_full[col].apply(lambda x: 1 if x == 1 else 0)

        y_labels = df_full['prognosis']
        y_category_labels = y_labels.map(kategori_map)

        # Hapus baris di y_category_labels yang NaN (jika ada penyakit yang tidak terpetakan)
        valid_indices = y_category_labels.dropna().index
        y_category_labels_filtered = y_category_labels.loc[valid_indices]
        df_for_chi2_filtered = df_for_chi2.loc[valid_indices]

        if y_category_labels_filtered.isnull().any():
            print("Warning: NaN still present in y_category_labels_filtered after dropna. This should not happen.")
            return []

        y_encoded_category_temp = le_category.transform(y_category_labels_filtered)


    except Exception as e:
        print(f"Error loading data or processing for chi2: {e}")
        return []

    selector = SelectKBest(chi2, k='all')
    selector.fit(df_for_chi2_filtered, y_encoded_category_temp)
    chi2_scores = pd.Series(selector.scores_, index=X_data_columns)

    available_symptoms = chi2_scores[~existing_symptoms_mask].sort_values(ascending=False)
    return available_symptoms.head(k).index.tolist()

def predict_category_probability(user_symptoms_df, X_columns, category_model, le_category):
    input_vector = pd.DataFrame(0, index=[0], columns=X_columns)
    for symptom in user_symptoms_df.columns:
        if symptom in input_vector.columns:
            input_vector[symptom] = user_symptoms_df[symptom].iloc[0]

    probabilities = category_model.predict_proba(input_vector)[0]
    top_3_indices = np.argsort(probabilities)[::-1][:3]
    top_3_categories = [(le_category.inverse_transform([idx])[0], probabilities[idx]) for idx in top_3_indices]
    return top_3_categories, probabilities[top_3_indices[0]]

def predict_disease_in_category(user_symptoms_df, X_columns, model_disease, le_disease, target_diseases_encoded):
    input_vector = pd.DataFrame(0, index=[0], columns=X_columns)
    for symptom in user_symptoms_df.columns:
        if symptom in input_vector.columns:
            input_vector[symptom] = user_symptoms_df[symptom].iloc[0]

    input_vector_aligned = input_vector.reindex(columns=X_columns, fill_value=0)
    all_disease_probabilities = model_disease.predict_proba(input_vector_aligned)[0]

    filtered_probabilities = []
    for encoded_idx in target_diseases_encoded:
        disease_name = le_disease.inverse_transform([encoded_idx])[0]
        prob = all_disease_probabilities[encoded_idx]
        filtered_probabilities.append((disease_name, prob))

    filtered_probabilities.sort(key=lambda x: x[1], reverse=True)
    return filtered_probabilities

# --- Flask Routes ---

# Hapus route '/' karena Laravel akan menangani frontend
# @app.route('/')
# def index():
#     return render_template('index.html')

@app.route('/start_diagnosis', methods=['POST'])
def start_diagnosis():
    global user_symptoms, asked_symptoms, current_phase, predicted_category, category_confidence
    global category_diseases_encoded, all_possible_symptoms_in_category, category_symptoms_asked

    # Reset variables for a new diagnosis session
    user_symptoms = pd.DataFrame(0, index=[0], columns=all_symptoms)
    asked_symptoms = set()
    current_phase = 1
    predicted_category = None
    category_confidence = 0
    category_diseases_encoded = []
    all_possible_symptoms_in_category = []
    category_symptoms_asked = set()

    # Initial symptoms for Phase 1
    remaining_symptoms_mask = user_symptoms.columns.isin(asked_symptoms)
    # Passed None for y_data and df_data_unused, as the function will reload needed data
    top_symptoms = get_top_chi2_symptoms(all_symptoms, None, 10, remaining_symptoms_mask, None) 
    symptoms_for_frontend = []
    for s in top_symptoms:
        if s not in asked_symptoms:
            symptoms_for_frontend.append({"english": s, "indo": get_symptom_in_indo(s)})
            asked_symptoms.add(s)

    return jsonify({
        "status": "success",
        "phase": 1,
        "message": "Mulai deteksi penyakit! Jawab gejala berikut dengan 'Ya' atau 'Tidak'.",
        "symptoms_to_ask": symptoms_for_frontend,
        "current_symptoms_input": user_symptoms.iloc[0].to_dict()
    })

@app.route('/submit_symptoms', methods=['POST'])
def submit_symptoms():
    global user_symptoms, asked_symptoms, current_phase, predicted_category, category_confidence
    global category_diseases_encoded, all_possible_symptoms_in_category, category_symptoms_asked

    data = request.json
    symptom_responses = data.get('symptoms', {})
    current_symptoms_input_from_frontend = data.get('current_symptoms_input', {})

    # Update user_symptoms with responses from the frontend
    # Ensure user_symptoms dataframe is consistent with all_symptoms columns
    updated_user_symptoms = pd.DataFrame(0, index=[0], columns=all_symptoms)
    for sym_eng, val in current_symptoms_input_from_frontend.items():
        if sym_eng in updated_user_symptoms.columns:
            updated_user_symptoms[sym_eng] = val
    user_symptoms = updated_user_symptoms


    for symptom_english, response in symptom_responses.items():
        if symptom_english in user_symptoms.columns:
            user_symptoms[symptom_english] = 1 if response == 'ya' else 0
        asked_symptoms.add(symptom_english)


    response_data = {"status": "success", "phase": current_phase}

    if current_phase == 1:
        top_categories_prob, max_category_prob = predict_category_probability(user_symptoms, all_symptoms, model_category, le_category)
        predicted_category = top_categories_prob[0][0]
        category_confidence = top_categories_prob[0][1] * 100

        response_data["category_prediction"] = [{
            "category": cat,
            "probability": f"{prob:.2%}"
        } for cat, prob in top_categories_prob]

        if category_confidence >= 60:
            current_phase = 2
            response_data["message"] = f"Kategori terdeteksi: '{predicted_category}' ({category_confidence:.2f}%). Lanjut ke prediksi penyakit spesifik."
            response_data["phase"] = 2

            # Prepare for Phase 2
            diseases_in_category = [disease for disease, category in kategori_map.items() if category == predicted_category]
            category_diseases_encoded = [le_disease.transform([d.strip()])[0] for d in diseases_in_category if d.strip() in le_disease.classes_]

            # Re-load X_full and y_full from training.csv as it's not global
            try:
                df_full = pd.read_csv("training.csv")
                df_full['prognosis'] = df_full['prognosis'].astype(str).str.strip()
                X_full = df_full.drop('prognosis', axis=1)
                y_full = df_full['prognosis']
                y_category_full = y_full.map(kategori_map)

                # --- PERBAIKAN DI SINI ---
                # Pastikan kolom-kolom di X_full adalah numerik (0 atau 1)
                for col in X_full.columns:
                    # Coba konversi ke numerik. Jika gagal, mungkin ada nilai non-numerik.
                    # Kita asumsikan hanya 0 atau 1 yang valid.
                    X_full[col] = pd.to_numeric(X_full[col], errors='coerce').fillna(0).astype(int)
                # --- AKHIR PERBAIKAN ---

                relevant_X = X_full[y_category_full == predicted_category]
                all_possible_symptoms_in_category = [col for col in relevant_X.columns if relevant_X[col].sum() > 0]
            except Exception as e:
                print(f"Error preparing for Phase 2: {e}")
                return jsonify({"status": "error", "message": "Internal server error during phase transition."}), 500


            remaining_category_symptoms = [s for s in all_possible_symptoms_in_category if s not in category_symptoms_asked and s not in asked_symptoms]
            symptoms_to_ask_for_phase2 = []
            for s in remaining_category_symptoms:
                if s not in asked_symptoms:
                    symptoms_to_ask_for_phase2.append({"english": s, "indo": get_symptom_in_indo(s)})
                if len(symptoms_to_ask_for_phase2) >= 5:
                    break
            response_data["symptoms_to_ask"] = symptoms_to_ask_for_phase2
            response_data["current_symptoms_input"] = user_symptoms.iloc[0].to_dict()

        else:
            response_data["message"] = f"Kepercayaan kategori utama ({category_confidence:.2f}%) masih rendah. Mohon jawab beberapa gejala lagi."
            remaining_symptoms_mask = user_symptoms.columns.isin(asked_symptoms)
            top_symptoms = get_top_chi2_symptoms(all_symptoms, None, 5, remaining_symptoms_mask, None)
            symptoms_for_frontend = []
            for s in top_symptoms:
                if s not in asked_symptoms:
                    symptoms_for_frontend.append({"english": s, "indo": get_symptom_in_indo(s)})
                    asked_symptoms.add(s)
            if not symptoms_for_frontend:
                response_data["message"] += "\nTidak ada gejala relevan lagi untuk ditanyakan."
                response_data["phase"] = 3
                response_data["final_diagnosis"] = "Kategori belum dapat ditentukan dengan pasti."
                response_data["possible_diseases"] = []
            response_data["symptoms_to_ask"] = symptoms_for_frontend
            response_data["current_symptoms_input"] = user_symptoms.iloc[0].to_dict()


    elif current_phase == 2:
        max_disease_confidence = 0
        most_likely_disease = None
        final_prediction_made = False

        disease_probabilities = predict_disease_in_category(user_symptoms, all_symptoms, model_disease, le_disease, category_diseases_encoded)

        # Selalu kirimkan disease_prediction, bahkan jika belum final
        response_data["disease_prediction"] = [{
            "disease": dis,
            "probability": f"{prob:.2%}"
        } for dis, prob in disease_probabilities]

        for disease, prob in disease_probabilities:
            if prob * 100 > max_disease_confidence:
                max_disease_confidence = prob * 100
                most_likely_disease = disease

        if max_disease_confidence >= 80:
            final_prediction_made = True
            current_phase = 3
            response_data["phase"] = 3
            response_data["message"] = f"Prediksi akhir: {most_likely_disease} ({max_disease_confidence:.2f}%)."
            response_data["final_diagnosis"] = most_likely_disease
            response_data["final_confidence"] = f"{max_disease_confidence:.2f}%"
            response_data["possible_diseases"] = []
        else:
            response_data["message"] = f"Kategori '{predicted_category}', kepercayaan masih rendah ({max_disease_confidence:.2f}%). Jawab gejala spesifik berikut."

            # Mark symptoms asked in this phase
            for symptom_english in symptom_responses.keys():
                category_symptoms_asked.add(symptom_english)
                asked_symptoms.add(symptom_english)

            remaining_category_symptoms = [s for s in all_possible_symptoms_in_category if s not in category_symptoms_asked and s not in asked_symptoms]
            symptoms_to_ask_for_phase2 = []
            for s in remaining_category_symptoms:
                if s not in asked_symptoms:
                    symptoms_to_ask_for_phase2.append({"english": s, "indo": get_symptom_in_indo(s)})
                if len(symptoms_to_ask_for_phase2) >= 5: # Batasi hingga 5 gejala baru
                    break

            if not symptoms_to_ask_for_phase2:
                response_data["message"] += "\nTidak ada gejala spesifik lagi di kategori ini."
                current_phase = 3
                response_data["phase"] = 3
                response_data["final_diagnosis"] = "Diagnosis belum dapat ditentukan dengan pasti."
                # Di sini, kita akan tetap menggunakan disease_prediction yang sudah ada
                # response_data["possible_diseases"] = [{
                #     "disease": dis,
                #     "probability": f"{prob:.2%}"
                # } for dis, prob in disease_probabilities]
            response_data["symptoms_to_ask"] = symptoms_to_ask_for_phase2
            response_data["current_symptoms_input"] = user_symptoms.iloc[0].to_dict()

    if current_phase == 3 and not final_prediction_made:
        response_data["final_message"] = "Terima kasih telah menggunakan sistem ini. Untuk hasil pasti, konsultasikan ke dokter."
        if "disease_prediction" in response_data and not response_data.get("final_diagnosis"):
            response_data["possible_diseases"] = response_data["disease_prediction"][:5]
            del response_data["disease_prediction"]


    response_data["current_symptoms_input"] = user_symptoms.iloc[0].to_dict() # Always send updated symptoms

    return jsonify(response_data)

if __name__ == '__main__':
    # Pastikan Flask berjalan di port yang berbeda dari Laravel (misalnya 5000)
    app.run(debug=True, host='0.0.0.0', port=5000)
