# utils/model_loader.py

import pickle
import os

def load_model_and_le(model_name, le_name):
    model_path = os.path.join('models', 'diagnosis_models', f'{model_name}.pkl')
    le_path = os.path.join('models', 'diagnosis_models', f'{le_name}.pkl')

    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model file not found: {model_path}. Please run train_models.py first.")
    if not os.path.exists(le_path):
        raise FileNotFoundError(f"LabelEncoder file not found: {le_path}. Please run train_models.py first.")

    with open(model_path, 'rb') as f:
        model = pickle.load(f)
    with open(le_path, 'rb') as f:
        le = pickle.load(f)
    return model, le