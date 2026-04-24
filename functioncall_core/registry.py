from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Generic, TypeVar

from functioncall_core.models import FunctionCall, Tool
from functioncall_core.validator import Validator, ValidationResult


T = TypeVar("T")


class UnknownToolError(Exception):
    def __init__(self, tool_name: str):
        self.tool_name = tool_name
        super().__init__(f"未知的工具: {tool_name}")


class DuplicateToolError(Exception):
    def __init__(self, tool_name: str):
        self.tool_name = tool_name
        super().__init__(f"工具重复注册: {tool_name}")


@dataclass
class ExecutionResult(Generic[T]):
    success: bool
    tool_name: str
    result: T | None = None
    validation_result: ValidationResult | None = None
    error_message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "success": self.success,
            "tool_name": self.tool_name,
        }
        if self.result is not None:
            result["result"] = self.result
        if self.validation_result is not None:
            result["validation"] = self.validation_result.to_dict()
        if self.error_message is not None:
            result["error_message"] = self.error_message
        return result


@dataclass
class RegisteredTool:
    tool: Tool
    implementation: Callable[..., Any]
    validator: Validator

    def validate(self, arguments: dict[str, Any]) -> ValidationResult:
        return self.validator.validate(arguments)

    def execute(self, arguments: dict[str, Any]) -> Any:
        return self.implementation(**arguments)


class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, RegisteredTool] = {}

    def register(
        self,
        tool: Tool,
        implementation: Callable[..., Any],
    ) -> None:
        if tool.name in self._tools:
            raise DuplicateToolError(tool.name)

        validator = Validator.from_tool(tool)
        self._tools[tool.name] = RegisteredTool(
            tool=tool,
            implementation=implementation,
            validator=validator,
        )

    def unregister(self, tool_name: str) -> bool:
        if tool_name in self._tools:
            del self._tools[tool_name]
            return True
        return False

    def get(self, tool_name: str) -> RegisteredTool | None:
        return self._tools.get(tool_name)

    def get_or_raise(self, tool_name: str) -> RegisteredTool:
        registered = self._tools.get(tool_name)
        if registered is None:
            raise UnknownToolError(tool_name)
        return registered

    def has_tool(self, tool_name: str) -> bool:
        return tool_name in self._tools

    def get_tool_declarations(self) -> list[dict[str, Any]]:
        return [
            registered.tool.to_openai_tool_declaration()
            for registered in self._tools.values()
        ]

    def execute(self, function_call: FunctionCall) -> ExecutionResult[Any]:
        try:
            registered = self.get_or_raise(function_call.name)
        except UnknownToolError as e:
            return ExecutionResult(
                success=False,
                tool_name=function_call.name,
                error_message=str(e),
            )

        validation_result = registered.validate(function_call.arguments)
        if not validation_result.valid:
            return ExecutionResult(
                success=False,
                tool_name=function_call.name,
                validation_result=validation_result,
                error_message=f"参数校验失败: {len(validation_result.errors)} 个错误",
            )

        try:
            result = registered.execute(function_call.arguments)
            return ExecutionResult(
                success=True,
                tool_name=function_call.name,
                result=result,
            )
        except Exception as e:
            return ExecutionResult(
                success=False,
                tool_name=function_call.name,
                error_message=f"执行错误: {type(e).__name__}: {e}",
            )

    def execute_batch(
        self,
        function_calls: list[FunctionCall],
    ) -> list[ExecutionResult[Any]]:
        return [self.execute(fc) for fc in function_calls]

    def list_tools(self) -> list[str]:
        return list(self._tools.keys())
