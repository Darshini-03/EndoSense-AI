import click

from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from werkzeug.exceptions import RequestEntityTooLarge

from config import Config
from database import db
import models

from routes.auth_routes import auth_bp
from routes.profile_routes import profile_bp
from routes.assessment_routes import assessment_bp
from routes.screening_routes import screening_bp
from routes.food_routes import food_bp
from routes.daily_log_routes import daily_log_bp
from routes.history_routes import history_bp
from routes.lab_routes import lab_bp
from routes.alert_routes import alert_bp
from routes.digital_twin_routes import digital_twin_bp
from routes.community_routes import community_bp
from routes.analytics_routes import analytics_bp
from routes.advanced_routes import advanced_bp
from routes.tracking_routes import tracking_bp

# --------------------------------------------------
# FLASK APPLICATION INITIALIZATION
# --------------------------------------------------

app = Flask(__name__)

app.config.from_object(Config)

# JWT CONFIGURATION
app.config["JWT_SECRET_KEY"] = (
    "EndoSenseAI_Dev_2026_Secure_Key_Change_Before_Deployment_987654"
)

app.config["JWT_ACCESS_TOKEN_EXPIRES"] = 3600

jwt = JWTManager(app)

# CORS CONFIGURATION
CORS(app)

# DATABASE INITIALIZATION
db.init_app(app)


# --------------------------------------------------
# REQUEST SIZE LIMIT
# --------------------------------------------------

UPLOAD_LIMITS_MB = {
    "lab.upload_lab_report": 11,
    "advanced.analyze_image": 6,
    "advanced.analyze_voice_upload": 8,
}

def request_limit_mb():

    if request.method != "POST":
        return 1

    return UPLOAD_LIMITS_MB.get(request.endpoint, 1)


@app.before_request
def apply_request_size_limit():

    request.max_content_length = request_limit_mb() * 1024 * 1024

    if (
        request.content_length is not None
        and request.content_length > request.max_content_length
    ):
        raise RequestEntityTooLarge()


@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(error):

    limit = request_limit_mb()

    return jsonify({
        "success": False,
        "message": (
            f"Request too large. Maximum allowed "
            f"request size is {limit} MB."
        )
    }), 413


# --------------------------------------------------
# REGISTER API BLUEPRINTS
# --------------------------------------------------

app.register_blueprint(auth_bp)
app.register_blueprint(profile_bp)
app.register_blueprint(assessment_bp)
app.register_blueprint(screening_bp)
app.register_blueprint(food_bp)
app.register_blueprint(daily_log_bp)
app.register_blueprint(history_bp)
app.register_blueprint(lab_bp)
app.register_blueprint(alert_bp)
app.register_blueprint(digital_twin_bp)
app.register_blueprint(community_bp)
app.register_blueprint(analytics_bp)
app.register_blueprint(advanced_bp)
app.register_blueprint(tracking_bp)

# --------------------------------------------------
# DATABASE TABLE CREATION
# --------------------------------------------------

with app.app_context():
    db.create_all()


# --------------------------------------------------
# COMMUNITY MODERATION COMMANDS
# --------------------------------------------------

@app.cli.command("pending-posts")
def pending_posts():

    posts = models.CommunityPost.query.filter_by(
        moderation_status="pending"
    ).all()

    if not posts:
        click.echo("No pending posts.")
        return

    for post in posts:

        click.echo(f"Post ID: {post.post_id}")
        click.echo(f"Title: {post.title!r}")
        click.echo(f"Content: {post.content!r}")
        click.echo("-" * 40)


@app.cli.command("moderate-post")
@click.argument("post_id", type=int)
@click.argument(
    "decision",
    type=click.Choice(["approved", "rejected"])
)
def moderate_post(post_id, decision):

    post = db.session.get(
        models.CommunityPost,
        post_id
    )

    if not post:
        raise click.ClickException("Post not found")

    if post.moderation_status != "pending":
        raise click.ClickException(
            "Post is not pending moderation"
        )

    post.moderation_status = decision

    db.session.commit()

    click.echo(f"Post {post_id}: {decision}")


# --------------------------------------------------
# HOME / HEALTH CHECK API
# --------------------------------------------------

@app.route("/", methods=["GET"])
def home():

    return jsonify({
        "success": True,
        "message": "EndoSense-AI Backend Running"
    }), 200


# --------------------------------------------------
# RUN SERVER
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5001,
        debug=False
    )