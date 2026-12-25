"""Request-body parsing with Pydantic, mapped to the standard error shape."""

from __future__ import annotations

from flask import request
from pydantic import BaseModel, ValidationError

from app.api.errors import ApiError


def _field_path(loc: tuple) -> str:
    return ".".join(str(part) for part in loc) or "body"


def parse_json_body[ModelT: BaseModel](model: type[ModelT]) -> ModelT:
    if not request.is_json:
        raise ApiError(415, "unsupported_media_type", "Request body must be JSON.")
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError(400, "invalid_json", "Request body must be a valid JSON object.")
    try:
        return model.model_validate(payload)
    except ValidationError as exc:
        # Deliberately omit the submitted values: they may be personal data.
        details = [
            {"field": _field_path(err["loc"]), "message": err["msg"]}
            for err in exc.errors(include_url=False, include_input=False, include_context=False)
        ]
        raise ApiError(422, "validation_error", "Some fields are invalid.", details) from None
