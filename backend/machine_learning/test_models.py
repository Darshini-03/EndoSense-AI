
from machine_learning.predict import (
    predict_pcos,
    predict_thyroid,
    predict_diabetes
)

def test_all_models():

    pcos_input = {
        "I beta-HCG(mIU/mL)": 1.99,
        "II beta-HCG(mIU/mL)": 1.99,
        "AMH(ng/mL)": 2.07
    }

    thyroid_input = {
        "T3_resin_uptake": 107,
        "Total_serum_thyroxin": 10.1,
        "Total_serum_triiodothyronine": 2.2,
        "Basal_TSH": 0.9,
        "Max_TSH_difference": 2.7
    }

    diabetes_input = {
        "Pregnancies": 6,
        "Glucose": 148,
        "BloodPressure": 72,
        "SkinThickness": 35,
        "Insulin": 0,
        "BMI": 33.6,
        "DiabetesPedigreeFunction": 0.627,
        "Age": 50
    }

    print("ENDOSENSE-AI MODEL TEST")
    print("=" * 40)

    print("PCOS:", predict_pcos(pcos_input))
    print("Thyroid:", predict_thyroid(thyroid_input))
    print("Diabetes:", predict_diabetes(diabetes_input))

    print("=" * 40)
    print("All model tests executed successfully.")

if __name__ == "__main__":
    test_all_models()
