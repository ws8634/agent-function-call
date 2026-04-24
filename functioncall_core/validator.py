from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import jsonschema
from jsonschema.exceptions import ValidationError as JSONSchemaValidationError

from functioncall_core.models import Tool, JsonType


@dataclass
class ValidationError:
    path: str
    message: str
    error_type: str
    schema_path: str | None = None
    value: Any = None

    @classmethod
    def from_jsonschema_error(cls, error: JSONSchemaValidationError) -> ValidationError:
        path_parts = [str(p) for p in error.path] if error.path else []
        path = ".".join(path_parts) if path_parts else "."

        schema_parts = [str(p) for p in error.schema_path] if error.schema_path else []
        schema_path = "/" + "/".join(schema_parts) if schema_parts else None

        return cls(
            path=path,
            message=error.message,
            error_type=cls._get_error_type(error),
            schema_path=schema_path,
            value=error.instance,
        )

    @staticmethod
    def _get_error_type(error: JSONSchemaValidationError) -> str:
        if error.validator == "required":
            return "missing_required"
        elif error.validator == "type":
            return "type_mismatch"
        elif error.validator == "enum":
            return "invalid_enum"
        elif error.validator in ("minimum", "maximum"):
            return "out_of_range"
        elif error.validator in ("minLength", "maxLength"):
            return "length_constraint"
        elif error.validator == "additionalProperties":
            return "unexpected_property"
        elif error.validator == "pattern":
            return "pattern_mismatch"
        elif error.validator in ("minItems", "maxItems"):
            return "item_count_constraint"
        else:
            return f"validation_failed:{error.validator or 'unknown'}"

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "path": self.path,
            "message": self.message,
            "error_type": self.error_type,
        }
        if self.schema_path is not None:
            result["schema_path"] = self.schema_path
        if self.value is not None:
            result["value"] = self.value
        return result


@dataclass
class ValidationResult:
    valid: bool
    errors: list[ValidationError] = field(default_factory=list)

    @property
    def first_error(self) -> ValidationError | None:
        return self.errors[0] if self.errors else None

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "errors": [e.to_dict() for e in self.errors],
        }


class Validator:
    def __init__(self, schema: JsonType):
        self._schema = schema
        self._jsonschema_validator = jsonschema.Draft202012Validator(schema)

    @classmethod
    def from_tool(cls, tool: Tool) -> Validator:
        return cls(tool.get_json_schema())

    def validate(self, instance: Any) -> ValidationResult:
        errors: list[ValidationError] = []

        for error in self._jsonschema_validator.iter_errors(instance):
            errors.append(ValidationError.from_jsonschema_error(error))

        return ValidationResult(valid=len(errors) == 0, errors=errors)

    def is_valid(self, instance: Any) -> bool:
        return self._jsonschema_validator.is_valid(instance)
