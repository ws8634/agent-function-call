from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from functioncall_core.models import FunctionCall


@dataclass
class ParseError:
    message: str
    error_type: str
    raw_input: Any = None

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "message": self.message,
            "error_type": self.error_type,
        }
        if self.raw_input is not None:
            result["raw_input"] = self.raw_input
        return result


@dataclass
class ParseResult:
    success: bool
    function_calls: list[FunctionCall] = field(default_factory=list)
    errors: list[ParseError] = field(default_factory=list)

    @property
    def first_error(self) -> ParseError | None:
        return self.errors[0] if self.errors else None

    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "function_calls": [
                {"name": fc.name, "arguments": fc.arguments, "id": fc.id}
                for fc in self.function_calls
            ],
            "errors": [e.to_dict() for e in self.errors],
        }


class FunctionCallParser:
    @staticmethod
    def _parse_single_call(data: dict[str, Any]) -> FunctionCall:
        name = data.get("name")
        if name is None:
            raise ValueError("缺少 'name' 字段")
        if not isinstance(name, str):
            raise TypeError(f"'name' 必须是字符串，实际类型: {type(name).__name__}")

        arguments_data = data.get("arguments")
        if arguments_data is None:
            return FunctionCall(name=name, arguments={})

        if isinstance(arguments_data, str):
            try:
                arguments = json.loads(arguments_data)
            except json.JSONDecodeError as e:
                raise ValueError(f"arguments JSON 解析失败: {e}") from e
        else:
            arguments = arguments_data

        if not isinstance(arguments, dict):
            raise TypeError(f"arguments 必须是对象，实际类型: {type(arguments).__name__}")

        call_id = data.get("id")

        return FunctionCall(name=name, arguments=arguments, id=call_id)

    @classmethod
    def parse_single(cls, data: dict[str, Any]) -> ParseResult:
        try:
            call = cls._parse_single_call(data)
            return ParseResult(success=True, function_calls=[call])
        except (ValueError, TypeError) as e:
            return ParseResult(
                success=False,
                errors=[ParseError(
                    message=str(e),
                    error_type=type(e).__name__,
                    raw_input=data,
                )],
            )

    @classmethod
    def parse_batch(cls, data_list: list[dict[str, Any]]) -> ParseResult:
        calls: list[FunctionCall] = []
        errors: list[ParseError] = []

        for i, data in enumerate(data_list):
            try:
                call = cls._parse_single_call(data)
                calls.append(call)
            except (ValueError, TypeError) as e:
                errors.append(ParseError(
                    message=f"第 {i} 项: {e}",
                    error_type=type(e).__name__,
                    raw_input=data,
                ))

        return ParseResult(
            success=len(errors) == 0,
            function_calls=calls,
            errors=errors,
        )

    @classmethod
    def parse_openai_response(cls, choices: list[dict[str, Any]]) -> ParseResult:
        calls: list[FunctionCall] = []
        errors: list[ParseError] = []

        for i, choice in enumerate(choices):
            message = choice.get("message", {})
            tool_calls = message.get("tool_calls", [])

            if not tool_calls:
                continue

            for tc in tool_calls:
                tc_id = tc.get("id")
                function = tc.get("function", {})
                func_name = function.get("name")
                func_args = function.get("arguments")

                if func_name is None:
                    errors.append(ParseError(
                        message=f"第 {i} 个 choice: tool_call 缺少 function.name",
                        error_type="missing_field",
                        raw_input=tc,
                    ))
                    continue

                try:
                    call = FunctionCall.from_model_output(name=func_name, arguments=func_args)
                    call.id = tc_id
                    calls.append(call)
                except (json.JSONDecodeError, TypeError) as e:
                    errors.append(ParseError(
                        message=f"第 {i} 个 choice: arguments 解析失败: {e}",
                        error_type=type(e).__name__,
                        raw_input=func_args,
                    ))

        return ParseResult(
            success=len(errors) == 0,
            function_calls=calls,
            errors=errors,
        )
