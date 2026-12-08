
# Metabolic Syndrome Screening Model

## Project
EndoSense-AI

## Description
An educational machine learning model that estimates
metabolic syndrome screening risk using demographic
and body measurement information.

## Dataset
CDC NHANES 2017-2018.

## Dataset Preparation
- Adults aged 20 years and above
- Eligible fasting subsample
- Fasting duration of at least 8 and less than 24 hours
- Complete required metabolic measurements
- Final dataset: 2,085 participants

## Input Features
1. RIDAGEYR - Age
2. RIAGENDR - Sex
3. RIDRETH3 - Race/Ethnicity category
4. BMXBMI - Body Mass Index
5. DMDEDUC2 - Education level
6. INDFMPIR - Income-to-poverty ratio

## Model
Logistic Regression

## Preprocessing
- Median imputation
- Standard scaling
- Most frequent imputation
- One-hot encoding

## Test Results
Accuracy: 71.94%
Precision: 62.77%
Recall: 71.52%
F1 Score: 66.86%

## Model File
models/metabolic_syndrome_model.pkl

## Prediction Module
predict.py

## Important Limitations
- This is an educational screening prototype, not a diagnosis.
- The dataset represents a US population, not specifically India.
- The label is constructed from measured metabolic components.
- Medication treatment was not included in the label.
- External validation is required before real-world use.
