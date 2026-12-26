from functools import wraps
import jwt
from flask import current_app, g, jsonify, request
from builds_api.models import User

def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        parts = auth_header.split()

        if len(parts) != 2 or parts[0] != "Bearer":
            return jsonify({
                "error": {
                    "code": "UNAUTHORIZED",
                    "message": "Missing or invalid Authorization header",
                }
            }), 401

        token = parts[1]

        try:
            payload = jwt.decode(
                token,
                current_app.config["JWT_SECRET_KEY"],
                algorithms=["HS256"],
                options={"require": ["exp"], "verify_exp": True},
            )
            g.current_user_id = int(payload["sub"])
        except jwt.ExpiredSignatureError:
            return jsonify({
                "error": {
                    "code": "UNAUTHORIZED",
                    "message": "Token has expired",
                }
            }), 401  
        except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
            return jsonify({
                "error": {
                    "code": "UNAUTHORIZED",
                    "message": "Invalid token",
                }
            }), 401        
        
        return fn(*args, **kwargs)
    
    return wrapper

def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = User.query.get(g.current_user_id)
        if not user:
            return jsonify({
                "error": {
                    "code": "NOT_FOUND",
                    "message": "User not found",
                }
            }), 404

        if user.role != "admin":
            return jsonify({
                "error": {
                    "code": "FORBIDDEN",
                    "message": "Admin access required",
                }
            }), 403
        return fn(*args, **kwargs)

    return wrapper