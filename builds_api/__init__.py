import os
from flask import Flask
from extensions import db, migrate
from config import Config, DevelopmentConfig, TestingConfig, ProductionConfig
from builds_api.routes import error_response

def create_app(config_name="development"):
    app = Flask(__name__)

    env = config_name or os.environ.get("APP_ENV", "dev")
    config_map = {
        "dev": DevelopmentConfig,
        "development": DevelopmentConfig,
        "test": TestingConfig,
        "testing": TestingConfig,
        "prod": ProductionConfig,
        "production": ProductionConfig,
    }
    config_class = config_map.get(env, Config)
    app.config.from_object(config_class)

    print("DEBUG JWT_SECRET_KEY:", app.config.get("JWT_SECRET_KEY"))
    print("DEBUG DB URI:", app.config.get("SQLALCHEMY_DATABASE_URI"))


    db.init_app(app)
    migrate.init_app(app, db)

    from builds_api.routes import main_bp
    from builds_api.auth_routes import auth_bp
    from builds_api import models
    
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)

    @app.errorhandler(400)
    def handle_bad_request(err):
        return error_response(400, "BAD_REQUEST", "Bad request")

    @app.errorhandler(401)
    def handle_forbidden(err):
        return error_response(401, "UNAUTHORIZED", "Unauthorized")

    @app.errorhandler(403)
    def handle_forbidden(err):
        return error_response(403, "FORBIDDEN", "Forbidden")

    @app.errorhandler(404)
    def handle_not_found(err):
        return error_response(404, "NOT_FOUND", "Resource not found")

    @app.errorhandler(405)
    def handle_method_not_allowed(err):
        return error_response(405, "METHOD_NOT_ALLOWED", "Method not allowed")

    @app.errorhandler(500)
    def handle_internal_error(err):
        return error_response(500, "INTERNAL_SERVER_ERROR", "Internal server error")

    return app