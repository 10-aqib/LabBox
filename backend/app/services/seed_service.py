from app.config.settings import ALLOWED_LAB_IMAGES
from app.extensions import db
from app.models.lab_template import LabTemplate
from app.models.resource_config import ResourceConfiguration
from app.models.user import User


DEFAULT_TEMPLATES = [
    {
        "slug": "python",
        "name": "Python 3.12",
        "language": "Python",
        "version": "3.12",
        "description": "Write and execute Python programs with pip and browser VS Code.",
        "docker_image": ALLOWED_LAB_IMAGES["python"],
        "default_port": 8080,
        "is_enabled": True,
        "cpu_limit": 1.0,
        "memory_limit_mb": 1024,
        "max_sessions_per_user": 1,
        "idle_timeout_minutes": 30,
    },
    {
        "slug": "cpp",
        "name": "C++",
        "language": "C++",
        "version": "GCC 13 / G++",
        "description": "Build and compile C++ programs with GCC/G++, Make, and CMake.",
        "docker_image": ALLOWED_LAB_IMAGES["cpp"],
        "default_port": 8080,
        "is_enabled": True,
        "cpu_limit": 1.0,
        "memory_limit_mb": 1024,
        "max_sessions_per_user": 1,
        "idle_timeout_minutes": 30,
    },
    {
        "slug": "mysql",
        "name": "MySQL 8",
        "language": "SQL",
        "version": "8.0",
        "description": "Work with relational databases using MySQL 8 and SQL workspace tools.",
        "docker_image": ALLOWED_LAB_IMAGES["mysql"],
        "default_port": 8080,
        "is_enabled": True,
        "cpu_limit": 1.0,
        "memory_limit_mb": 1536,
        "max_sessions_per_user": 1,
        "idle_timeout_minutes": 30,
    },
]


def ensure_default_data(app) -> None:
    """Seed required baseline lab templates, global resource config, and optional bootstrap instructor."""
    for tpl_data in DEFAULT_TEMPLATES:
        existing = LabTemplate.query.filter_by(slug=tpl_data["slug"]).first()
        if not existing:
            db.session.add(LabTemplate(**tpl_data))

    if not ResourceConfiguration.query.filter_by(key="global").first():
        db.session.add(
            ResourceConfiguration(
                key="global",
                max_total_containers=app.config.get("LAB_MAX_TOTAL_CONTAINERS", 30),
                default_max_sessions_per_student=app.config.get(
                    "LAB_DEFAULT_MAX_CONCURRENT_SESSIONS", 2
                ),
                default_cpu_limit=1.0,
                default_memory_limit_mb=1024,
                default_idle_timeout_minutes=app.config.get(
                    "LAB_IDLE_TIMEOUT_MINUTES", 30
                ),
                preserve_workspace_on_delete=True,
            )
        )

    admin_email = app.config.get("INSTRUCTOR_ADMIN_EMAIL", "").strip().lower()
    admin_password = app.config.get("INSTRUCTOR_ADMIN_PASSWORD", "")
    admin_name = app.config.get("INSTRUCTOR_ADMIN_NAME", "Dr. Ahmed").strip()
    if admin_email and admin_password:
        existing_admin = User.query.filter_by(email=admin_email).first()
        if not existing_admin:
            instructor = User(
                email=admin_email,
                full_name=admin_name or "Instructor Admin",
                role="instructor",
                is_active=True,
                max_concurrent_sessions=5,
            )
            instructor.set_password(admin_password)
            db.session.add(instructor)

    db.session.commit()

