import os
from apscheduler.schedulers.background import BackgroundScheduler
from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS
from app.config.settings import CONFIG_MAP, ProductionConfig
from app.extensions import db, limiter, migrate
from app.routes.auth import auth_bp
from app.routes.instructor import instructor_bp
from app.routes.student import student_bp
from app.routes.system import system_bp
from app.services.idle_cleanup_service import cleanup_idle_sessions
from app.services.seed_service import ensure_default_data
from app.utils.errors import register_error_handlers


def create_app(config_name: str | None = None) -> Flask:
    if config_name != "testing":
        load_dotenv()
    env = config_name or os.getenv("FLASK_ENV", "development")
    config_cls = CONFIG_MAP.get(env, CONFIG_MAP["development"])
    if env == "production":
        ProductionConfig.validate()

    app = Flask(__name__)
    app.config.from_object(config_cls)

    db.init_app(app)
    migrate.init_app(app, db)
    limiter.init_app(app)

    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
    )

    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(instructor_bp)
    app.register_blueprint(system_bp)
    register_error_handlers(app)

    @app.after_request
    def set_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault(
            "Referrer-Policy", "strict-origin-when-cross-origin"
        )
        return response

    with app.app_context():
        # Ensure tables exist in dev/test when migrations haven't been run manually
        if env in ("development", "testing") and os.getenv("LABBOX_AUTO_CREATE_TABLES", "true").lower() == "true":
            db.create_all()
            ensure_default_data(app)

    if not app.config.get("TESTING") and os.getenv("LABBOX_ENABLE_SCHEDULER", "true").lower() == "true":
        interval = app.config.get("LAB_IDLE_CHECK_INTERVAL_SECONDS", 60)
        scheduler = BackgroundScheduler(daemon=True)

        def _idle_job():
            with app.app_context():
                cleanup_idle_sessions()

        scheduler.add_job(
            _idle_job,
            "interval",
            seconds=interval,
            id="labbox_idle_cleanup",
            replace_existing=True,
        )
        scheduler.start()
        app.extensions["scheduler"] = scheduler

    @app.cli.command("seed-defaults")
    def seed_defaults_cmd():
        """Seed baseline lab templates, global resource config, and optional admin instructor."""
        ensure_default_data(app)
        print("LabBox default templates and configuration seeded.")

    return app

