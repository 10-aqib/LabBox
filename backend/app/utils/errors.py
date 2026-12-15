from flask import jsonify
from marshmallow import ValidationError
from werkzeug.exceptions import HTTPException


def api_error(code: str, message: str, status_code: int = 400, details=None):
    payload = {
        "error": {
            "code": code,
            "message": message,
        }
    }
    if details is not None:
        payload["error"]["details"] = details
    return jsonify(payload), status_code


def register_error_handlers(app):
    @app.errorhandler(ValidationError)
    def handle_marshmallow_error(err: ValidationError):
        return api_error(
            "VALIDATION_ERROR",
            "Request validation failed.",
            422,
            details=err.messages,
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        code_map = {
            400: "BAD_REQUEST",
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            405: "METHOD_NOT_ALLOWED",
            409: "CONFLICT",
            422: "UNPROCESSABLE_ENTITY",
            429: "RATE_LIMIT_EXCEEDED",
        }
        return api_error(
            code_map.get(err.code, "HTTP_ERROR"),
            err.description or "Request failed.",
            err.code or 500,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        app.logger.exception("Unhandled exception: %s", err)
        return api_error(
            "INTERNAL_SERVER_ERROR",
            "An unexpected server error occurred.",
            500,
        )

