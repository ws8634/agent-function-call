from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Literal, Sequence


JsonType = dict[str, Any] | list[Any] | str | int | float | bool | None


@dataclass
class ToolParameter:
    name: str
    type: Literal["string", "number", "integer", "boolean", "array", "object"]
    description: str = ""
    required: bool = False
    enum: Sequence[str | int | float] | None = None
    minimum: int | float | None = None
    maximum: int | float | None = None
    min_length: int | None = None
    max_length: int | None = None
    items: ToolParameter | None = None
    properties: dict[str, ToolParameter] | None = None

    def to_json_schema(self) -> JsonType:
        schema: JsonType = {"type": self.type}

        if self.description:
            schema["description"] = self.description
        if self.enum is not None:
            schema["enum"] = list(self.enum)
        if self.minimum is not None:
            schema["minimum"] = self.minimum
        if self.maximum is not None:
            schema["maximum"] = self.maximum
        if self.min_length is not None:
            schema["minLength"] = self.min_length
        if self.max_length is not None:
            schema["maxLength"] = self.max_length
        if self.items is not None:
            schema["items"] = self.items.to_json_schema()
        if self.properties is not None:
            schema["properties"] = {
                name: prop.to_json_schema()
                for name, prop in self.properties.items()
            }

        return schema


@dataclass
class Tool:
    name: str
    description: str
    parameters: list[ToolParameter] = field(default_factory=list)

    def to_openai_tool_declaration(self) -> JsonType:
        required = [p.name for p in self.parameters if p.required]
        properties = {p.name: p.to_json_schema() for p in self.parameters}

        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                    "additionalProperties": False,
                },
            },
        }

    def get_json_schema(self) -> JsonType:
        required = [p.name for p in self.parameters if p.required]
        properties = {p.name: p.to_json_schema() for p in self.parameters}

        return {
            "type": "object",
            "properties": properties,
            "required": required,
            "additionalProperties": False,
        }


@dataclass
class FunctionCall:
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)
    id: str | None = None

    def to_model_output_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "name": self.name,
            "arguments": json.dumps(self.arguments, ensure_ascii=False),
        }
        if self.id is not None:
            result["id"] = self.id
        return result

    @classmethod
    def from_model_output(cls, name: str, arguments: str | dict[str, Any]) -> FunctionCall:
        if isinstance(arguments, str):
            parsed_arguments = json.loads(arguments)
        else:
            parsed_arguments = arguments

        if not isinstance(parsed_arguments, dict):
            raise TypeError(f"arguments 必须是 JSON 对象，实际类型: {type(parsed_arguments).__name__}")

        return cls(name=name, arguments=parsed_arguments)
