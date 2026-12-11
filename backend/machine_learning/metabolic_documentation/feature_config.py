
# Metabolic Syndrome model feature configuration

METABOLIC_FEATURES = [
    "RIDAGEYR",
    "RIAGENDR",
    "RIDRETH3",
    "BMXBMI",
    "DMDEDUC2",
    "INDFMPIR"
]

TARGET_COLUMN = "METABOLIC_LABEL"

# NHANES category codes
SEX_CODES = {
    1: "Male",
    2: "Female"
}

RACE_ETHNICITY_CODES = {
    1: "Mexican American",
    2: "Other Hispanic",
    3: "Non-Hispanic White",
    4: "Non-Hispanic Black",
    6: "Non-Hispanic Asian",
    7: "Other Race - Including Multi-Racial"
}

EDUCATION_CODES = {
    1: "Less than 9th grade",
    2: "9th-11th grade",
    3: "High school graduate",
    4: "Some college or Associate degree",
    5: "College graduate or above"
}

MODEL_FILENAME = "metabolic_syndrome_model.pkl"

print("Metabolic Syndrome feature configuration created!")
print("Required features:", METABOLIC_FEATURES)
