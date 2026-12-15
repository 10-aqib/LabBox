import os
from datetime import timedelta


ALLOWED_LAB_IMAGES = {
    "python": "labbox/python-lab:3.12",
    "cpp": "labbox/cpp-lab:latest",
    "mysql": "labbox/mysql-lab:8.0",
}

ALLOWED_IMAGE_ALLOWLIST = set(ALLOWED_LAB_IMAGES.values())


class BaseConfig:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-insecure-secret-key-change-me-32chars")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-insecure-jwt-key-change-me-32chars")
    JWT_ALGORITHM = "HS256"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        minutes=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES_MINUTES", "60"))
    )
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(
        days=int(os.getenv("JWT_REFRESH_TOKEN_EXPIRES_DAYS", "7"))
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000"
        ).split(",")
        if origin.strip()
    ]

    # Docker & Lab Runtime
    DOCKER_HOST = os.getenv("DOCKER_HOST", "")
    LAB_NETWORK_NAME = os.getenv("LAB_NETWORK_NAME", "labbox_labs_net")
    LAB_BASE_DOMAIN = os.getenv("LAB_BASE_DOMAIN", "labs.localhost")
    LAB_URL_SCHEME = os.getenv("LAB_URL_SCHEME", "http")
    TRAEFIK_PUBLIC_URL = os.getenv("TRAEFIK_PUBLIC_URL", "http://localhost")
    LAB_CODE_SERVER_PASSWORD_SECRET = os.getenv(
        "LAB_CODE_SERVER_PASSWORD_SECRET", "dev-code-server-secret-change-me"
    )
    LAB_IDLE_TIMEOUT_MINUTES = int(os.getenv("LAB_IDLE_TIMEOUT_MINUTES", "30"))
    LAB_IDLE_CHECK_INTERVAL_SECONDS = int(
        os.getenv("LAB_IDLE_CHECK_INTERVAL_SECONDS", "60")
    )
    LAB_DEFAULT_MAX_CONCURRENT_SESSIONS = int(
        os.getenv("LAB_DEFAULT_MAX_CONCURRENT_SESSIONS", "2")
    )
    LAB_MAX_TOTAL_CONTAINERS = int(os.getenv("LAB_MAX_TOTAL_CONTAINERS", "30"))

    # Monitoring
    PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://localhost:9090")
    CADVISOR_URL = os.getenv("CADVISOR_URL", "http://localhost:8080")
    GRAFANA_URL = os.getenv("GRAFANA_URL", "http://localhost:3001")

    # Azure Blob Backup
    AZURE_STORAGE_CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "")
    AZURE_STORAGE_ACCOUNT_NAME = os.getenv("AZURE_STORAGE_ACCOUNT_NAME", "")
    AZURE_STORAGE_SAS_TOKEN = os.getenv("AZURE_STORAGE_SAS_TOKEN", "")
    AZURE_STORAGE_CONTAINER_NAME = os.getenv(
        "AZURE_STORAGE_CONTAINER_NAME", "labbox-backups"
    )
    BACKUP_LOCAL_STAGING_DIR = os.getenv(
        "BACKUP_LOCAL_STAGING_DIR", os.path.join(os.getcwd(), "backups")
    )
    BACKUP_STAGING_VOLUME_NAME = os.getenv("BACKUP_STAGING_VOLUME_NAME", "")
    BACKUP_RETENTION_DAYS = int(os.getenv("BACKUP_RETENTION_DAYS", "30"))

    # Seeding (off by default unless explicitly opted in)
    SEED_SAMPLE_DATA = os.getenv("SEED_SAMPLE_DATA", "false").lower() == "true"
    INSTRUCTOR_ADMIN_EMAIL = os.getenv("INSTRUCTOR_ADMIN_EMAIL", "")
    INSTRUCTOR_ADMIN_PASSWORD = os.getenv("INSTRUCTOR_ADMIN_PASSWORD", "")
    INSTRUCTOR_ADMIN_NAME = os.getenv("INSTRUCTOR_ADMIN_NAME", "Dr. Ahmed")

    RATELIMIT_HEADERS_ENABLED = True
    RATELIMIT_ENABLED = True


class DevelopmentConfig(BaseConfig):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "sqlite:///labbox_dev.db"
    )


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    SECRET_KEY = "test-secret-key-for-pytest-only-32chars"
    JWT_SECRET_KEY = "test-jwt-secret-key-for-pytest-only-32chars"
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    RATELIMIT_ENABLED = False
    LAB_IDLE_CHECK_INTERVAL_SECONDS = 3600


class ProductionConfig(BaseConfig):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "")

    @classmethod
    def validate(cls):
        weak_values = {
            "",
            "change-this-to-a-long-random-secret-key-at-least-32-chars",
            "change-this-to-a-separate-jwt-secret-key-at-least-32-chars",
            "dev-insecure-secret-key-change-me-32chars",
            "dev-insecure-jwt-key-change-me-32chars",
        }
        if not cls.SQLALCHEMY_DATABASE_URI:
            raise RuntimeError("DATABASE_URL must be configured in production")
        if os.getenv("SECRET_KEY", "") in weak_values or len(os.getenv("SECRET_KEY", "")) < 32:
            raise RuntimeError("A strong SECRET_KEY (>=32 chars) must be set in production")
        if os.getenv("JWT_SECRET_KEY", "") in weak_values or len(os.getenv("JWT_SECRET_KEY", "")) < 32:
            raise RuntimeError("A strong JWT_SECRET_KEY (>=32 chars) must be set in production")


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}

