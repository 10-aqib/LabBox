from marshmallow import Schema, fields, validate, validates, ValidationError
from app.config.settings import ALLOWED_IMAGE_ALLOWLIST
from app.utils.security import validate_password_strength


class RegisterSchema(Schema):
    email = fields.Email(required=True, validate=validate.Length(max=255))
    full_name = fields.Str(required=True, validate=validate.Length(min=2, max=120))
    password = fields.Str(required=True, validate=validate.Length(min=8, max=128))

    @validates("password")
    def validate_password(self, value: str, **kwargs):
        err = validate_password_strength(value)
        if err:
            raise ValidationError(err)


class LoginSchema(Schema):
    email = fields.Email(required=True, validate=validate.Length(max=255))
    password = fields.Str(required=True, validate=validate.Length(min=1, max=128))
    portal = fields.Str(
        load_default=None, validate=validate.OneOf(["student", "instructor"])
    )


class ProfileUpdateSchema(Schema):
    full_name = fields.Str(required=True, validate=validate.Length(min=2, max=120))


class CreateLabSchema(Schema):
    template_slug = fields.Str(
        required=True, validate=validate.OneOf(["python", "cpp", "mysql"])
    )
    auto_start = fields.Bool(load_default=True)


class TemplateUpdateSchema(Schema):
    name = fields.Str(validate=validate.Length(min=2, max=100))
    version = fields.Str(validate=validate.Length(min=1, max=40))
    description = fields.Str(validate=validate.Length(min=5, max=500))
    docker_image = fields.Str(validate=validate.OneOf(sorted(ALLOWED_IMAGE_ALLOWLIST)))
    is_enabled = fields.Bool()
    cpu_limit = fields.Float(validate=validate.Range(min=0.25, max=4.0))
    memory_limit_mb = fields.Int(validate=validate.Range(min=128, max=8192))
    max_sessions_per_user = fields.Int(validate=validate.Range(min=1, max=5))
    idle_timeout_minutes = fields.Int(validate=validate.Range(min=5, max=240))


class TemplateCreateSchema(Schema):
    slug = fields.Str(
        required=True, validate=validate.Regexp(r"^[a-z0-9-]{2,32}$")
    )
    name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    language = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    version = fields.Str(required=True, validate=validate.Length(min=1, max=40))
    description = fields.Str(required=True, validate=validate.Length(min=5, max=500))
    docker_image = fields.Str(
        required=True, validate=validate.OneOf(sorted(ALLOWED_IMAGE_ALLOWLIST))
    )
    default_port = fields.Int(load_default=8080, validate=validate.Range(min=80, max=65535))
    is_enabled = fields.Bool(load_default=True)
    cpu_limit = fields.Float(load_default=1.0, validate=validate.Range(min=0.25, max=4.0))
    memory_limit_mb = fields.Int(
        load_default=1024, validate=validate.Range(min=128, max=8192)
    )
    max_sessions_per_user = fields.Int(
        load_default=1, validate=validate.Range(min=1, max=5)
    )
    idle_timeout_minutes = fields.Int(
        load_default=30, validate=validate.Range(min=5, max=240)
    )


class BackupCreateSchema(Schema):
    workspace_id = fields.Int(required=True, validate=validate.Range(min=1))


class RestoreBackupSchema(Schema):
    confirm_overwrite = fields.Bool(required=True)
    target_mode = fields.Str(
        load_default="new_volume",
        validate=validate.OneOf(["new_volume", "in_place"]),
    )


class ResourceConfigUpdateSchema(Schema):
    max_total_containers = fields.Int(validate=validate.Range(min=1, max=200))
    default_max_sessions_per_student = fields.Int(validate=validate.Range(min=1, max=10))
    default_cpu_limit = fields.Float(validate=validate.Range(min=0.25, max=4.0))
    default_memory_limit_mb = fields.Int(validate=validate.Range(min=128, max=8192))
    default_idle_timeout_minutes = fields.Int(validate=validate.Range(min=5, max=240))
    preserve_workspace_on_delete = fields.Bool()

