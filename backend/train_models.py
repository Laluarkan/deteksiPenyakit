# train_models.py

import pandas as pd
import numpy as np
import pickle
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.feature_selection import SelectKBest, chi2
import warnings
import os

# Import utility functions
from utils.data_preprocessing import load_and_preprocess_data
from utils.mappings import get_symptom_in_indo, kategori_map

# Ignore FutureWarning from scikit-learn
warnings.filterwarnings("ignore", category=FutureWarning)

# Ensure the models directory exists
models_dir = os.path.join('models', 'diagnosis_models')
os.makedirs(models_dir, exist_ok=True)

# === 1. Load and preprocess data ===
X, y_encoded_disease, y_encoded_category, le_disease, le_category, all_symptoms = load_and_preprocess_data("training.csv")


# === 2. Split data training and testing (for disease model) ===
X_train_disease, X_test_disease, y_train_disease, y_test_disease = train_test_split(
    X, y_encoded_disease, test_size=0.2, random_state=42
)

# --- Train Model for Disease Prediction (XGBoost) ---

# === 3. Train XGBoost model (for disease prediction) ===
model_disease = XGBClassifier(
    objective='multi:softmax',
    num_class=len(le_disease.classes_),
    eval_metric='mlogloss',
    use_label_encoder=False,
    random_state=42
)
model_disease.fit(X_train_disease, y_train_disease)

# === 4. Evaluate disease model ===
y_pred_disease = model_disease.predict(X_test_disease)
accuracy_disease = accuracy_score(y_test_disease, y_pred_disease)
print(f"\n🎯 Akurasi Model XGBoost (Penyakit): {accuracy_disease:.2%}\n")
print("📄 Classification Report (Penyakit):")
print(classification_report(
    y_test_disease, y_pred_disease,
    labels=np.unique(np.concatenate((y_test_disease, y_pred_disease))),
    target_names=le_disease.inverse_transform(np.unique(np.concatenate((y_test_disease, y_pred_disease)))),
    zero_division=0
))

print("\n" + "="*50 + "\n")

# === 5. Split data training and testing (for category model) ===
X_train_category, X_test_category, y_train_category, y_test_category = train_test_split(
    X, y_encoded_category, test_size=0.2, random_state=42
)

# --- Train Model for Category Prediction (Naive Bayes) ---

# === 6. Train Naive Bayes model (for category prediction) ===
model_category = MultinomialNB()
model_category.fit(X_train_category, y_train_category)

# === 7. Evaluate category model ===
y_pred_category = model_category.predict(X_test_category)
accuracy_category = accuracy_score(y_test_category, y_pred_category)
print(f"\n🎯 Akurasi Model Naive Bayes (Kategori): {accuracy_category:.2%}\n")
print("📄 Classification Report (Kategori):")
print(classification_report(
    y_test_category, y_pred_category,
    labels=np.unique(np.concatenate((y_test_category, y_pred_category))),
    target_names=le_category.inverse_transform(np.unique(np.concatenate((y_test_category, y_pred_category)))),
    zero_division=0
))

# === 8. Save models and LabelEncoders ===
with open(os.path.join(models_dir, 'model_disease.pkl'), 'wb') as f:
    pickle.dump(model_disease, f)
with open(os.path.join(models_dir, 'le_disease.pkl'), 'wb') as f:
    pickle.dump(le_disease, f)
with open(os.path.join(models_dir, 'model_category.pkl'), 'wb') as f:
    pickle.dump(model_category, f)
with open(os.path.join(models_dir, 'le_category.pkl'), 'wb') as f:
    pickle.dump(le_category, f)
with open(os.path.join(models_dir, 'all_symptoms.pkl'), 'wb') as f: # Save all symptom names
    pickle.dump(all_symptoms, f)

print("\nModels and LabelEncoders saved successfully in 'models/diagnosis_models/' directory.")