
# EndoSense-AI – Machine Learning Module

## 1. Project Overview

EndoSense-AI is an educational preliminary screening prototype
that uses machine learning to screen for potential PCOS, Thyroid,
and Diabetes risk based on selected physiological measurements.

This system is not a medical diagnostic tool and does not replace
professional medical advice.

## 2. Machine Learning Models

Three classification algorithms were compared:
- Logistic Regression
- Decision Tree
- Random Forest

## 3. Selected Models

| Screening Task | Selected Algorithm |
|---|---|
| PCOS | Decision Tree |
| Thyroid | Random Forest |
| Diabetes | Logistic Regression |

## 4. Evaluation

Models were evaluated using:
- Accuracy
- Precision
- Recall
- F1-score
- Confusion Matrix
- Cross-validation

Refer to reports/evaluation_report.txt for detailed results.

## 5. Project Structure

machine_learning/
    models/
    reports/
    feature_config.py
    predict.py
    requirements.txt
    README.md

## 6. Installation

pip install -r requirements.txt

## 7. Prediction Functions

- predict_pcos()
- predict_thyroid()
- predict_diabetes()

## 8. Limitations

This is an educational preliminary screening prototype.
Predictions must not be treated as medical diagnoses.
