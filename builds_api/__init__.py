import os
from flask import Flask
from extensions import db, migrate
from config import Config, DevelopmentConfig, TestingConfig, ProductionConfig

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
    app.register_blueprint(main_bp)
    from builds_api import models

    return app