
from datetime import datetime, timezone, date
from database import db


def utc_now():
    return datetime.now(timezone.utc)


# 1. USER MODEL
class User(db.Model):
    __tablename__ = "users"

    user_id = db.Column(
        db.Integer, primary_key=True
    )

    name = db.Column(
        db.String(100), nullable=False
    )

    email = db.Column(
        db.String(150), unique=True,
        nullable=False, index=True
    )

    password_hash = db.Column(
        db.String(255), nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now
    )


# 2. HEALTH PROFILE MODEL
class HealthProfile(db.Model):
    __tablename__ = "health_profiles"

    profile_id = db.Column(
        db.Integer, primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        unique=True
    )

    age = db.Column(db.Integer)
    height_cm = db.Column(db.Float)
    weight_kg = db.Column(db.Float)
    waist_cm = db.Column(db.Float)

    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now
    )


# 3. ASSESSMENT MODEL
class Assessment(db.Model):
    __tablename__ = "assessments"

    assessment_id = db.Column(
        db.Integer, primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    symptom_data = db.Column(
        db.JSON, nullable=False
    )

    measurement_data = db.Column(
        db.JSON, nullable=False
    )

    additional_information = db.Column(
        db.JSON
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now
    )


# 4. SCREENING HISTORY MODEL
class ScreeningHistory(db.Model):
    __tablename__ = "screening_history"

    screening_id = db.Column(
        db.Integer, primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    assessment_id = db.Column(
        db.Integer,
        db.ForeignKey("assessments.assessment_id"),
        nullable=False
    )

    screening_category = db.Column(
        db.String(50), nullable=False
    )

    screening_result = db.Column(
        db.JSON, nullable=False
    )

    model_version = db.Column(
        db.String(50)
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now
    )


# 5. FOOD DIARY MODEL
class FoodLog(db.Model):
    __tablename__ = "food_logs"

    food_log_id = db.Column(
        db.Integer, primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    log_date = db.Column(
        db.Date,
        nullable=False,
        default=date.today
    )

    meal_type = db.Column(
        db.String(30),
        nullable=False
    )

    food_items = db.Column(
        db.JSON,
        nullable=False
    )

    notes = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now
    )


# 6. DAILY HEALTH LOG MODEL
class DailyHealthLog(db.Model):
    __tablename__ = "daily_health_logs"

    __table_args__ = (
        db.UniqueConstraint(
            "user_id",
            "log_date",
            name="unique_user_daily_log"
        ),
    )

    daily_log_id = db.Column(
        db.Integer, primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    log_date = db.Column(
        db.Date,
        nullable=False,
        default=date.today
    )

    sleep_hours = db.Column(db.Float)

    stress_level = db.Column(
        db.String(20)
    )

    water_intake_ml = db.Column(
        db.Integer
    )

    exercise_minutes = db.Column(
        db.Integer
    )

    mood = db.Column(
        db.String(30)
    )

    energy_level = db.Column(
        db.String(20)
    )

    symptoms = db.Column(db.JSON)

    menstrual_status = db.Column(
        db.String(30)
    )

    notes = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now
    )


# 7. LAB REPORT MODEL
class LabReport(db.Model):
    __tablename__ = "lab_reports"

    lab_report_id = db.Column(
        db.Integer, primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    report_name = db.Column(
        db.String(150),
        nullable=False
    )

    file_path = db.Column(
        db.String(255)
    )

    report_date = db.Column(db.Date)

    extracted_text = db.Column(
        db.Text
    )

    extracted_values = db.Column(
        db.JSON
    )

    analysis_result = db.Column(
        db.JSON
    )

    processing_status = db.Column(
        db.String(30),
        nullable=False,
        default="pending"
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now
    )


# 8. RISK ALERT MODEL
class RiskAlert(db.Model):
    __tablename__ = "risk_alerts"

    alert_id = db.Column(
        db.Integer, primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    alert_type = db.Column(
        db.String(50),
        nullable=False
    )

    title = db.Column(
        db.String(150),
        nullable=False
    )

    message = db.Column(
        db.Text,
        nullable=False
    )

    severity = db.Column(
        db.String(20),
        nullable=False,
        default="info"
    )

    is_read = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now
    )


# 9. COMMUNITY POST MODEL
class CommunityPost(db.Model):
    __tablename__ = "community_posts"

    post_id = db.Column(
        db.Integer, primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    title = db.Column(
        db.String(150),
        nullable=False
    )

    content = db.Column(
        db.Text,
        nullable=False
    )

    category = db.Column(
        db.String(50)
    )

    is_anonymous = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    moderation_status = db.Column(
        db.String(30),
        nullable=False,
        default="pending"
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now
    )


# 10. DIGITAL TWIN SIMULATION MODEL
class DigitalTwinSimulation(db.Model):
    __tablename__ = "digital_twin_simulations"

    simulation_id = db.Column(
        db.Integer, primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    baseline_data = db.Column(
        db.JSON,
        nullable=False
    )

    lifestyle_changes = db.Column(
        db.JSON,
        nullable=False
    )

    simulation_days = db.Column(
        db.Integer,
        nullable=False,
        default=14
    )

    baseline_score = db.Column(
        db.Float
    )

    simulated_score = db.Column(
        db.Float
    )

    simulation_result = db.Column(
        db.JSON
    )

    model_version = db.Column(
        db.String(50)
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now
    )


# 11. ADVANCED FEATURE RESULT
class AdvancedFeatureRecord(db.Model):
    __tablename__ = "advanced_feature_records"

    record_id = db.Column(
        db.Integer, primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    feature_name = db.Column(
        db.String(40),
        nullable=False,
        index=True
    )

    result = db.Column(
        db.JSON,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now
    )


# 12. CONSENTED ANONYMOUS TWIN PROFILE
class AnonymousTwinProfile(db.Model):
    __tablename__ = "anonymous_twin_profiles"

    twin_profile_id = db.Column(
        db.Integer, primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        unique=True,
        index=True
    )

    consent_given = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    sleep_hours = db.Column(db.Float, nullable=False)
    stress_level = db.Column(db.Float, nullable=False)
    cycle_length = db.Column(db.Float, nullable=False)
    acne_score = db.Column(db.Float, nullable=False)
    fatigue_score = db.Column(db.Float, nullable=False)
    cravings_score = db.Column(db.Float, nullable=False)

    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now
    )

# 13. SYMPTOM TRACKING MODEL
class SymptomEntry(db.Model):
    __tablename__ = "symptom_entries"

    symptom_id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    symptom_name = db.Column(db.String(100), nullable=False)
    severity = db.Column(db.Integer, nullable=False)
    log_date = db.Column(db.Date, nullable=False, default=date.today)
    duration = db.Column(db.String(50))
    notes = db.Column(db.Text)

    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)


# 14. HEALTH MEASUREMENT MODEL
class HealthMeasurement(db.Model):
    __tablename__ = "health_measurements"

    measurement_id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    weight_kg = db.Column(db.Float)
    systolic_bp = db.Column(db.Integer)
    diastolic_bp = db.Column(db.Integer)
    glucose_mg_dl = db.Column(db.Float)
    heart_rate_bpm = db.Column(db.Integer)

    log_date = db.Column(db.Date, nullable=False, default=date.today)
    notes = db.Column(db.Text)

    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)