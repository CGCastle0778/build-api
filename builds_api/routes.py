from flask import Blueprint, jsonify, request
from werkzeug.security import generate_password_hash
from extensions import db
from builds_api.models import User

main_bp = Blueprint("main", __name__)

def error_response(status_code, code, message, field=None):
    payload = {"error": {"code": code, "message": message}}
    if field:
        payload["error"]["details"] = {"field": field}
    return jsonify(payload), status_code    

@main_bp.get("/")
def index():
    return "OK"

@main_bp.get("/health")
def health():
    return jsonify({"status": "ok"}), 200

@main_bp.post("/register")
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response(400, "VALIDATION_ERROR", "Request body must be valid JSON",
        )

    email = data.get("email")
    if not isinstance(email, str) or not email.strip():
        return error_response(400, "VALIDATION_ERROR", "Email is required", field="email")

    email = email.strip()
    if len(email) > 255:
        return error_response(400, "VALIDATION_ERROR", "Email must be 255 characters or fewer", field="email")

    password = data.get("password")
    if not isinstance(password, str) or len(password) < 8:
        return error_response(400, "VALIDATION_ERROR", "Password must be at least 8 characters", field="password")

    existing_user = User.query.filter_by(email=email).first()
    if existing_user:
        return error_response(409, "EMAIL_TAKEN", "Email is already taken", field="email")

    user = User(
        email=email,
        password_hash=generate_password_hash(password),
    )
    db.session.add(user)
    db.session.commit()

    return jsonify({
        "id": user.id,
        "email": user.email,
        "created_at": user.created_at.isoformat(),
    }), 201

@main_bp.post("/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response(400, "VALIDATION_ERROR", "Request body must be valid JSON")

    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not email.strip() or not isinstance(password, str):
        return error_response(400, "VALIDATION_ERROR", "Email and password are required")

    user = User.query.filter_by(email=email.strip()).first()
    if not user or not user.check_password(password):
        return error_response(401, "INVALID_CREDENTIALS", "Invalid email or password")

    return jsonify({"id": user.id, "email": user.email}), 200