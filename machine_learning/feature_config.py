
PCOS_FEATURES = [
    "I beta-HCG(mIU/mL)",
    "II beta-HCG(mIU/mL)",
    "AMH(ng/mL)"
]

THYROID_FEATURES = [
    "T3_resin_uptake",
    "Total_serum_thyroxin",
    "Total_serum_triiodothyronine",
    "Basal_TSH",
    "Max_TSH_difference"
]

DIABETES_FEATURES = [
    "Pregnancies",
    "Glucose",
    "BloodPressure",
    "SkinThickness",
    "Insulin",
    "BMI",
    "DiabetesPedigreeFunction",
    "Age"
]

MODEL_PATHS = {
    "pcos": "models/pcos_model.pkl",
    "thyroid": "models/thyroid_model.pkl",
    "diabetes": "models/diabetes_model.pkl"
}

print("Project feature configuration updated successfully!")
