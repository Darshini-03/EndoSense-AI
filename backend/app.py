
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


app = Flask(__name__)

app.config.from_object(Config)

CORS(app)

db.init_app(app)

jwt = JWTManager(app)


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


# Register all API modules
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


with app.app_context():

    db.create_all()


# List pending community posts
@app.cli.command("pending-posts")
def pending_posts():

    posts = models.CommunityPost.query.filter_by(
        moderation_status="pending"
    ).all()

    if not posts:

        click.echo("No pending posts.")
        return

    for post in posts:

        click.echo(
            f"Post ID: {post.post_id}"
        )

        click.echo(
            f"Title: {post.title!r}"
        )

        click.echo(
            f"Content: {post.content!r}"
        )

        click.echo("-" * 40)


# Local administrator moderation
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

        raise click.ClickException(
            "Post not found"
        )

    if post.moderation_status != "pending":

        raise click.ClickException(
            "Post is not pending moderation"
        )

    post.moderation_status = decision

    db.session.commit()

    click.echo(
        f"Post {post_id}: {decision}"
    )


@app.route("/", methods=["GET"])
def home():

    return jsonify({
        "success": True,
        "message": "EndoSense-AI Backend Running"
    }), 200


if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5001,
        debug=False
    )
