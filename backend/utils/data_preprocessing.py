import pandas as pd
from sklearn.preprocessing import LabelEncoder
from utils.mappings import kategori_map

def load_and_preprocess_data(file_path="training.csv"):
    try:
        df = pd.read_csv(file_path)
    except FileNotFoundError:
        raise FileNotFoundError(f"Error: File '{file_path}' not found. Make sure the file is in the correct directory.")

    # Remove unneeded columns
    drop_cols = [col for col in ['medicine'] if col in df.columns]
    df.drop(columns=drop_cols, inplace=True)

    # Drop duplicate data and missing values
    df.drop_duplicates(inplace=True)
    df.dropna(inplace=True)

    # Clean labels (remove spaces & strange characters)
    df['prognosis'] = df['prognosis'].astype(str).str.strip()

    # Ensure all features are 0 or 1
    for col in df.columns:
        if col != 'prognosis':
            df[col] = df[col].apply(lambda x: 1 if x == 1 else 0)

    X = df.drop('prognosis', axis=1)
    y = df['prognosis']

    # Map diseases to categories
    y_category = y.map(kategori_map)

    # Handle diseases not found in kategori_map
    if y_category.isnull().any():
        missing_diseases = y[y_category.isnull()].unique()
        print(f"Warning: The following diseases do not have a matching category in `kategori_map` and will be removed: {missing_diseases}")
        X = X[~y_category.isnull()]
        y = y[~y_category.isnull()]
        y_category = y_category.dropna()

    # Encode disease labels
    le_disease = LabelEncoder()
    y_encoded_disease = le_disease.fit_transform(y)

    # Encode category labels
    le_category = LabelEncoder()
    y_encoded_category = le_category.fit_transform(y_category)

    return X, y_encoded_disease, y_encoded_category, le_disease, le_category, X.columns.tolist()