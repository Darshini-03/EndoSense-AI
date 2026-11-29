
# EndoSense-AI Backend

## Project Overview

EndoSense-AI is a hormonal and metabolic health
screening application designed for Android users.

The application supports four screening categories:
- PCOS
- Thyroid
- Diabetes
- Metabolic syndrome

This application is a screening prototype,
not a medical diagnosis system.

## Technology Stack

- Python 3.10
- Flask
- SQLite
- SQLAlchemy
- JWT Authentication
- Tesseract OCR
- PyMuPDF
- Scikit-learn integration interface

## Backend Features

- User registration and login
- Health profile management
- Symptom and physiological assessment
- Screening history
- Daily and weekly food tracking
- Daily health monitoring
- Health history
- Lab report OCR and verification
- Health pattern analysis
- Risk alerts
- Lifestyle Digital Twin simulation
- Community support and moderation
- EndoScore tracking consistency
- Health summary generation

## Setup Instructions

Create a virtual environment:

    python -m venv venv

Activate on Windows:

    .\venv\Scripts\Activate.ps1

Install dependencies:

    python -m pip install -r requirements.txt

Create a .env file containing separate, securely
generated SECRET_KEY and JWT_SECRET_KEY values.

Install Tesseract OCR for lab report processing.

## Run Backend

    python -m flask --app app run --port=5001

## Android Emulator Connection

    http://10.0.2.2:5001

## Authentication

Protected APIs require the following HTTP header:

    Authorization: Bearer YOUR_ACCESS_TOKEN

JSON requests require:

    Content-Type: application/json

Lab report uploads use multipart/form-data.

## Main API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /register | Register user |
| POST | /login | Login |
| GET | /me | Current user |
| GET/PUT | /profile | Health profile |
| POST/GET | /assessments | Assessments |
| POST/GET | /screenings | Screening records |
| POST/GET | /food-logs | Food tracking |
| POST/GET | /daily-logs | Daily health tracking |
| GET | /history | Health history |
| POST/GET | /lab-reports | Lab reports |
| POST | /alerts/generate | Generate alerts |
| GET | /alerts | View alerts |
| POST | /digital-twin/simulate | Lifestyle simulation |
| GET | /digital-twin/simulations | Simulation history |
| POST/GET | /community/posts | Community posts |
| GET | /community/my-posts | Own posts |
| GET | /health-patterns | Health analytics |
| GET | /endoscore | Tracking score |
| GET | /health-report | Health summary |
| GET | /ml-status | ML availability |

See API_ENDPOINTS.txt for the full route list.

## Community Moderation

List pending posts:

    python -m flask --app app pending-posts

Approve a reviewed post:

    python -m flask --app app moderate-post 1 approved

Reject a reviewed post:

    python -m flask --app app moderate-post 1 rejected

## Database

The database contains 10 tables:

- users
- health_profiles
- assessments
- screening_history
- food_logs
- daily_health_logs
- lab_reports
- risk_alerts
- digital_twin_simulations
- community_posts

## Automated Testing

    python -m unittest discover -s tests -p "test_*.py" -q

Last confirmed result: 125 tests passed.

## Security Features

- Password hashing
- JWT authentication
- User-specific record access
- Input validation
- Request size limits
- Private lab report storage
- Community moderation
- Environment-based secret keys

## Current Limitations

- Trained ML models are awaiting integration.
- EndoScore measures tracking consistency.
- Digital Twin is a rule-based lifestyle simulation.
- OCR results require user verification.
- Health reports are returned as JSON.
- Face, neck and hair analysis is not integrated.
- Production security and clinical validation
  have not been completed.

Use synthetic health data during demonstrations.
Do not commit secret keys, databases or health reports.

## Backend Compatibility Update

- Registration requires name, email and password.
- Minimum password length: 10 characters.
- Maximum password length: 128 characters.
- GET /me retrieves authenticated account details.
- PUT /me updates the account name.
- PUT /me request body: {"name": "Updated Name"}
- Account email changes are not currently supported.
- Phone number, date of birth and gender are not stored.
- Health profile measurements use consistent validation ranges.
- Secure email-based password recovery is pending.
- Android emulator base URL: http://10.0.2.2:5001
- Protected requests require Bearer JWT authentication.
- Refer to ML_INTEGRATION_GUIDE.md for screening integration.
- Metabolic Syndrome model integration is pending.
- This is an educational screening prototype.

