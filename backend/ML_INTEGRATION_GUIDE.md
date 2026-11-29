# EndoSense-AI ML Integration Guide

Integrated models: PCOS, Thyroid and Diabetes.
Metabolic model: Not available.

Local URL: http://127.0.0.1:5001
Android emulator URL: http://10.0.2.2:5001

All screening endpoints require JWT authentication.

GET /ml-status
GET /screenings/features/{category}
POST /screenings
GET /screenings
GET /screenings/{screening_id}
DELETE /screenings/{screening_id}

Example POST /screenings request:

{
    "assessment_id": 1,
    "screening_category": "pcos",
    "input_data": {
        "I beta-HCG(mIU/mL)": 1.99,
        "II beta-HCG(mIU/mL)": 1.99,
        "AMH(ng/mL)": 2.07
    }
}

Use the actual assessment ID of the authenticated user.
Retrieve required features before submitting predictions.
Do not send client-generated screening results.

Python: 3.10
Scikit-learn: 1.6.1

Educational prototype only.
Clinical class meanings and input units require confirmation.
Risk levels and probabilities are intentionally null.
Training dependency compatibility is not fully verified.
Use synthetic data for demonstrations.
