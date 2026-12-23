import pandas as pd
import pickle
import re

# 1. Data load pannu
df = pd.read_csv('petition_data.csv')
print("Total petitions:", len(df))

# 2. Simple keyword base model - sklearn vendaam
# Category-ku keywords
keywords = {
    'Water': ['water', 'drinking', 'pipe', 'leakage', 'supply'],
    'Road': ['road', 'pothole', 'potholes', 'damaged'],
    'Electricity': ['power', 'light', 'electricity', 'cut'],
    'Drainage': ['drainage', 'drain', 'smell'],
    'Sanitation': ['garbage', 'dustbin', 'clean'],
    'Health': ['hospital', 'doctor', 'ambulance'],
    'Ration': ['ration'],
    'Land': ['land', 'document'],
    'School': ['school'],
    'Transport': ['bus'],
    'Public Safety': ['dog', 'dogs', 'attacking', 'children']
}

# 3. Model-a save pannu
with open('model.pkl', 'wb') as f:
    pickle.dump(keywords, f)

print("Model training mudinjiduchu! model.pkl ready!")