from flask import Blueprint, jsonify, request, current_app, g
from werkzeug.security import generate_password_hash
from extensions import db
from builds_api.models import User, Build
import jwt, math
from datetime import datetime, timezone, timedelta
from builds_api.auth import require_auth, require_admin

main_bp = Blueprint("main", __name__)

def error_response(status_code, code, message, field=None):
    payload = {"error": {"code": code, "message": message}}
    if field:
        payload["error"]["details"] = {"field": field}
    return jsonify(payload), status_code    

@main_bp.get("/")
def index():
    return "OK"

@main_bp.get("/me")
@require_auth
def me():
    user = User.query.get(g.current_user_id)
    if not user:
        return error_response(404, "NOT_FOUND", "User not found")
    
    return jsonify({
        "id": user.id,
        "email": user.email,
        "created_at": user.created_at.isoformat(),
    }), 200    

@main_bp.post("/builds")
@require_auth
def create_build():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response(400, "VALIDATION_ERROR", "Request body must be valid JSON")

    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        return error_response(400, "VALIDATION_ERROR", "Name is required", field="name")

    name = name.strip()
    if len(name) > 120:
        return error_response(400, "VALIDATION_ERROR", "Build name must be 120 characters or fewer", field="name")

    build = Build(user_id=g.current_user_id, name=name)
    db.session.add(build)
    db.session.commit()

    return jsonify(build.to_dict()), 201

@main_bp.get("/builds")
@require_auth
def list_builds():
    raw_page = request.args.get("page", "1")
    raw_per_page = request.args.get("per_page", "10")

    try:
        page = int(raw_page)
        per_page = int(raw_per_page)
    except (TypeError, ValueError):
        return error_response(400, "VALIDATION_ERROR", "page and per_page must be integers")

    if page < 1:
        return error_response(400, "VALIDATION_ERROR", "page must be at least 1", field="page")

    if per_page < 1 or per_page > 50:
        return error_response(400, "VALIDATION_ERROR", "per_page must be between 1 and 50", field="per_page")

    query = Build.query.filter_by(user_id=g.current_user_id).order_by(Build.id.asc())
    total = query.count()
    pages = math.ceil(total / per_page) if total > 0 else 0

    offset = (page - 1) * per_page
    builds = query.offset(offset).limit(per_page).all()

    return jsonify({
        "builds": [b.to_dict() for b in builds],
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": pages,
        },
    }), 200

@main_bp.route("/builds/<int:build_id>", methods=["GET"])
@require_auth
def get_build(build_id):
    build = Build.query.get(build_id)
    if not build:
        return error_response(404, "NOT_FOUND", "Build not found")
    if build.user_id != g.current_user_id:
        return error_response(403, "FORBIDDEN", "You do not have permission to access this build")
    
    return jsonify(build.to_dict()), 200

@main_bp.route("/builds/<int:build_id>", methods=["PATCH"])
@require_auth
def update_build(build_id):
    build = Build.query.get(build_id)
    if not build:
        return error_response(404, "NOT_FOUND", "Build not found")
    if build.user_id != g.current_user_id:
        return error_response(403, "FORBIDDEN", "You do not have permission to modify this build")

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response(400, "VALIDATION_ERROR", "Request body must be valid JSON")

    if not data:
        return error_response(400, "VALIDATION_ERROR", "At least one editable field is required")

    allowed_fields = {"name"}
    extra_fields = set(data.keys()) - allowed_fields
    if extra_fields:
        return error_response(400, "VALIDATION_ERROR", "Unknown or forbidden field")

    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        return error_response(400, "VALIDATION_ERROR", "Build name is required", field="name")

    name = name.strip()
    if len(name) > 120:
        return error_response(400, "VALIDATION_ERROR", "Build name must be 120 characters of fewer", field="name")

    build.name = name
    db.session.commit()

    return jsonify(build.to_dict()), 200

@main_bp.route("/builds/<int:build_id>", methods=["DELETE"])
@require_auth
def delete_build(build_id):
    build = Build.query.get(build_id)
    if not build:
        return error_response(404, "NOT_FOUND", "Build not found")
    if build.user_id != g.current_user_id:
        return error_response(403, "FORBIDDEN", "You do not have permission to delete this build")

    db.session.delete(build)
    db.session.commit()

    return "", 204

@main_bp.get("/health")
def health():
    return jsonify({"status": "ok"}), 200

@main_bp.post("/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response(400, "VALIDATION_ERROR", "Request body must be valid JSON")

    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not email.strip() or not isinstance(password, str):
        return error_response(400, "VALIDATION_ERROR", "Email and password are required")

    # Return a generic 401 on wrong email or password so attackers cannot enumerate valid emails
    user = User.query.filter_by(email=email.strip()).first()
    if not user or not user.check_password(password):
        return error_response(401, "INVALID_CREDENTIALS", "Invalid email or password")

    lifetime_minutes = current_app.config["JWT_ACCESS_TOKEN_LIFETIME_MINUTES"]
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=lifetime_minutes),
    }
    token = jwt.encode(
        payload,
        current_app.config["JWT_SECRET_KEY"],
        algorithm="HS256",
    )

    return jsonify({"access_token": token}), 200

@main_bp.patch("/me")
@require_auth
def update_me():
    user = User.query.get(g.current_user_id)
    if not user:
        return error_response(404, "NOT_FOUND", "User not found")

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response(400, "VALIDATION_ERROR", "Request body must be valid JSON")

    allowed_fields = {"email"}
    extra_fields = set(data.keys()) - allowed_fields
    if extra_fields:
        return error_response(400, "VALIDATION_ERROR", "Unknown or forbidden field")

    if "email" in data:
        email = data.get("email")
        if not isinstance(email, str) or not email.strip():
            return error_response(400, "VALIDATION_ERROR", "Email is required",field="email")

        email = email.strip()
        if len(email) > 255:
            return error_response(400, "VALIDATION_ERROR", "Email must be 255 characters or fewer", field="email")

        existing_user = User.query.filter(
            User.email == email,
            User.id != user.id,
        ).first()
        if existing_user:
            return error_response(409, "EMAIL_TAKEN", "Email is already taken", field="email")

        user.email = email
        db.session.commit()

    return jsonify({
        "id": user.id,
        "email": user.email,
        "created_at": user.created_at.isoformat(),
    }), 200    

@main_bp.get("/admin/panel")
@require_auth
@require_admin
def admin_panel():
    return jsonify({
        "message": "Welcome to the admin panel",
        "admin_id": g.current_user_id,
    }), 200
