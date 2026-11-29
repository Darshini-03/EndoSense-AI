
from flask import Blueprint, request, jsonify

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)

from database import db
from models import CommunityPost, User


community_bp = Blueprint("community", __name__)


ALLOWED_CATEGORIES = {
    "pcos",
    "thyroid",
    "diabetes",
    "metabolic",
    "nutrition",
    "mental_wellness",
    "general"
}


# VALIDATE COMMUNITY POST
def validate_post(data):

    if not isinstance(data, dict):

        return "Valid JSON data required"

    allowed_fields = {
        "title",
        "content",
        "category",
        "is_anonymous"
    }

    if set(data) - allowed_fields:

        return "Unexpected post field"

    title = data.get("title")
    content = data.get("content")
    category = data.get("category", "general")
    anonymous = data.get("is_anonymous", True)

    if (
        not isinstance(title, str)
        or not 3 <= len(title.strip()) <= 150
    ):

        return "Title must contain 3 to 150 characters"

    if (
        not isinstance(content, str)
        or not 10 <= len(content.strip()) <= 3000
    ):

        return "Content must contain 10 to 3000 characters"

    if (
        not isinstance(category, str)
        or category not in ALLOWED_CATEGORIES
    ):

        return "Invalid community category"

    if not isinstance(anonymous, bool):

        return "is_anonymous must be true or false"

    return None


# SERIALIZE COMMUNITY POST
def serialize_post(post, current_user_id):

    author_name = "Anonymous"

    if not post.is_anonymous:

        author = db.session.get(
            User,
            post.user_id
        )

        if author:

            author_name = author.name

    return {
        "post_id": post.post_id,
        "title": post.title,
        "content": post.content,
        "category": post.category,
        "author_name": author_name,
        "is_anonymous": post.is_anonymous,
        "is_owner": post.user_id == current_user_id,
        "moderation_status": post.moderation_status,
        "created_at": post.created_at.isoformat(),
        "updated_at": (
            post.updated_at.isoformat()
            if post.updated_at else None
        )
    }


# CREATE COMMUNITY POST
@community_bp.route(
    "/community/posts",
    methods=["POST"]
)
@jwt_required()
def create_post():

    user_id = int(get_jwt_identity())

    data = request.get_json(silent=True)

    error = validate_post(data)

    if error:

        return jsonify({
            "success": False,
            "message": error
        }), 400

    post = CommunityPost(
        user_id=user_id,
        title=data["title"].strip(),
        content=data["content"].strip(),
        category=data.get("category", "general"),
        is_anonymous=data.get("is_anonymous", True),
        moderation_status="pending"
    )

    db.session.add(post)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Post submitted for moderation",
        "post": serialize_post(post, user_id)
    }), 201


# GET APPROVED COMMUNITY POSTS
@community_bp.route(
    "/community/posts",
    methods=["GET"]
)
@jwt_required()
def get_posts():

    user_id = int(get_jwt_identity())

    category = request.args.get("category")

    query = CommunityPost.query.filter_by(
        moderation_status="approved"
    )

    if category is not None:

        if category not in ALLOWED_CATEGORIES:

            return jsonify({
                "message": "Invalid community category"
            }), 400

        query = query.filter_by(
            category=category
        )

    try:

        page = int(request.args.get("page", 1))
        per_page = int(
            request.args.get("per_page", 20)
        )

        if page < 1 or not 1 <= per_page <= 50:

            raise ValueError()

    except ValueError:

        return jsonify({
            "message": "Invalid pagination values"
        }), 400

    pagination = query.order_by(
        CommunityPost.created_at.desc(),
        CommunityPost.post_id.desc()
    ).paginate(
        page=page,
        per_page=per_page,
        error_out=False
    )

    return jsonify({
        "success": True,
        "total_posts": pagination.total,
        "page": page,
        "total_pages": pagination.pages,
        "posts": [
            serialize_post(post, user_id)
            for post in pagination.items
        ],
        "disclaimer": (
            "Community posts reflect personal experiences "
            "and are not professional medical advice."
        )
    }), 200


# GET MY COMMUNITY POSTS
@community_bp.route(
    "/community/my-posts",
    methods=["GET"]
)
@jwt_required()
def get_my_posts():

    user_id = int(get_jwt_identity())

    posts = CommunityPost.query.filter_by(
        user_id=user_id
    ).order_by(
        CommunityPost.created_at.desc()
    ).all()

    return jsonify({
        "success": True,
        "total_posts": len(posts),
        "posts": [
            serialize_post(post, user_id)
            for post in posts
        ]
    }), 200


# GET SINGLE COMMUNITY POST
@community_bp.route(
    "/community/posts/<int:post_id>",
    methods=["GET"]
)
@jwt_required()
def get_post(post_id):

    user_id = int(get_jwt_identity())

    post = db.session.get(
        CommunityPost,
        post_id
    )

    if not post:

        return jsonify({
            "message": "Post not found"
        }), 404

    if (
        post.moderation_status != "approved"
        and post.user_id != user_id
    ):

        return jsonify({
            "message": "Post not found"
        }), 404

    return jsonify({
        "success": True,
        "post": serialize_post(post, user_id)
    }), 200


# UPDATE OWN COMMUNITY POST
@community_bp.route(
    "/community/posts/<int:post_id>",
    methods=["PUT"]
)
@jwt_required()
def update_post(post_id):

    user_id = int(get_jwt_identity())

    post = CommunityPost.query.filter_by(
        post_id=post_id,
        user_id=user_id
    ).first()

    if not post:

        return jsonify({
            "message": "Post not found"
        }), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:

        return jsonify({
            "message": "Valid update data required"
        }), 400

    updated_data = {
        "title": post.title,
        "content": post.content,
        "category": post.category,
        "is_anonymous": post.is_anonymous
    }

    updated_data.update(data)

    error = validate_post(updated_data)

    if error:

        return jsonify({
            "message": error
        }), 400

    post.title = updated_data["title"].strip()
    post.content = updated_data["content"].strip()
    post.category = updated_data["category"]
    post.is_anonymous = updated_data["is_anonymous"]

    # Edited posts require moderation again
    post.moderation_status = "pending"

    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Post updated and submitted for moderation",
        "post": serialize_post(post, user_id)
    }), 200


# DELETE OWN COMMUNITY POST
@community_bp.route(
    "/community/posts/<int:post_id>",
    methods=["DELETE"]
)
@jwt_required()
def delete_post(post_id):

    user_id = int(get_jwt_identity())

    post = CommunityPost.query.filter_by(
        post_id=post_id,
        user_id=user_id
    ).first()

    if not post:

        return jsonify({
            "message": "Post not found"
        }), 404

    db.session.delete(post)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Community post deleted successfully"
    }), 200
