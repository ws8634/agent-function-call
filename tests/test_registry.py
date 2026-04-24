import pytest

from functioncall_core.models import Tool, ToolParameter, FunctionCall
from functioncall_core.registry import (
    ToolRegistry,
    UnknownToolError,
    DuplicateToolError,
    ExecutionResult,
)


class TestToolRegistry:
    @pytest.fixture
    def echo_tool(self) -> Tool:
        return Tool(
            name="echo",
            description="回显消息",
            parameters=[
                ToolParameter(
                    name="message",
                    type="string",
                    required=True,
                ),
            ],
        )

    @pytest.fixture
    def add_tool(self) -> Tool:
        return Tool(
            name="add",
            description="加法",
            parameters=[
                ToolParameter(name="a", type="number", required=True),
                ToolParameter(name="b", type="number", required=True),
            ],
        )

    def test_register_tool(self, echo_tool: Tool):
        def echo_impl(message: str) -> str:
            return message

        registry = ToolRegistry()
        registry.register(echo_tool, echo_impl)

        assert registry.has_tool("echo") is True
        assert "echo" in registry.list_tools()

    def test_register_duplicate_tool_raises(self, echo_tool: Tool):
        def echo_impl(message: str) -> str:
            return message

        registry = ToolRegistry()
        registry.register(echo_tool, echo_impl)

        with pytest.raises(DuplicateToolError) as exc_info:
            registry.register(echo_tool, echo_impl)

        assert exc_info.value.tool_name == "echo"

    def test_unregister_tool(self, echo_tool: Tool):
        def echo_impl(message: str) -> str:
            return message

        registry = ToolRegistry()
        registry.register(echo_tool, echo_impl)

        assert registry.unregister("echo") is True
        assert registry.has_tool("echo") is False

    def test_unregister_nonexistent_tool(self):
        registry = ToolRegistry()
        assert registry.unregister("nonexistent") is False

    def test_get_tool(self, echo_tool: Tool):
        def echo_impl(message: str) -> str:
            return message

        registry = ToolRegistry()
        registry.register(echo_tool, echo_impl)

        registered = registry.get("echo")
        assert registered is not None
        assert registered.tool.name == "echo"
        assert registered.implementation is echo_impl

    def test_get_nonexistent_tool(self):
        registry = ToolRegistry()
        assert registry.get("nonexistent") is None

    def test_get_or_raise_success(self, echo_tool: Tool):
        def echo_impl(message: str) -> str:
            return message

        registry = ToolRegistry()
        registry.register(echo_tool, echo_impl)

        registered = registry.get_or_raise("echo")
        assert registered is not None

    def test_get_or_raise_fails(self):
        registry = ToolRegistry()

        with pytest.raises(UnknownToolError) as exc_info:
            registry.get_or_raise("nonexistent")

        assert exc_info.value.tool_name == "nonexistent"

    def test_get_tool_declarations(self, echo_tool: Tool, add_tool: Tool):
        def echo_impl(message: str) -> str:
            return message

        def add_impl(a: float, b: float) -> float:
            return a + b

        registry = ToolRegistry()
        registry.register(echo_tool, echo_impl)
        registry.register(add_tool, add_impl)

        declarations = registry.get_tool_declarations()

        assert len(declarations) == 2
        assert all(d["type"] == "function" for d in declarations)
        tool_names = [d["function"]["name"] for d in declarations]
        assert "echo" in tool_names
        assert "add" in tool_names

    def test_execute_valid_call(self, add_tool: Tool):
        def add_impl(a: float, b: float) -> float:
            return a + b

        registry = ToolRegistry()
        registry.register(add_tool, add_impl)

        call = FunctionCall(name="add", arguments={"a": 3, "b": 5})
        result = registry.execute(call)

        assert result.success is True
        assert result.tool_name == "add"
        assert result.result == 8

    def test_execute_validation_failure(self, add_tool: Tool):
        def add_impl(a: float, b: float) -> float:
            return a + b

        registry = ToolRegistry()
        registry.register(add_tool, add_impl)

        call = FunctionCall(name="add", arguments={"a": "not_a_number", "b": 5})
        result = registry.execute(call)

        assert result.success is False
        assert result.validation_result is not None
        assert result.validation_result.valid is False
        assert "参数校验失败" in (result.error_message or "")

    def test_execute_unknown_tool(self):
        registry = ToolRegistry()

        call = FunctionCall(name="nonexistent", arguments={})
        result = registry.execute(call)

        assert result.success is False
        assert "未知的工具" in (result.error_message or "")
        assert result.validation_result is None

    def test_execute_implementation_exception(self, add_tool: Tool):
        def failing_impl(a: float, b: float) -> float:
            raise ValueError("有意抛出的错误")

        registry = ToolRegistry()
        registry.register(add_tool, failing_impl)

        call = FunctionCall(name="add", arguments={"a": 1, "b": 2})
        result = registry.execute(call)

        assert result.success is False
        assert "执行错误" in (result.error_message or "")
        assert "有意抛出的错误" in (result.error_message or "")

    def test_execute_batch(self, echo_tool: Tool, add_tool: Tool):
        def echo_impl(message: str) -> str:
            return message.upper()

        def add_impl(a: float, b: float) -> float:
            return a + b

        registry = ToolRegistry()
        registry.register(echo_tool, echo_impl)
        registry.register(add_tool, add_impl)

        calls = [
            FunctionCall(name="echo", arguments={"message": "hello"}),
            FunctionCall(name="add", arguments={"a": 10, "b": 20}),
        ]

        results = registry.execute_batch(calls)

        assert len(results) == 2
        assert results[0].success is True
        assert results[0].result == "HELLO"
        assert results[1].success is True
        assert results[1].result == 30

    def test_execute_result_to_dict(self, add_tool: Tool):
        def add_impl(a: float, b: float) -> float:
            return a + b

        registry = ToolRegistry()
        registry.register(add_tool, add_impl)

        call = FunctionCall(name="add", arguments={"a": 1, "b": 2})
        result = registry.execute(call)

        output = result.to_dict()

        assert output["success"] is True
        assert output["tool_name"] == "add"
        assert output["result"] == 3

    def test_execution_result_with_validation_error(self, add_tool: Tool):
        def add_impl(a: float, b: float) -> float:
            return a + b

        registry = ToolRegistry()
        registry.register(add_tool, add_impl)

        call = FunctionCall(name="add", arguments={"a": "x", "b": 2})
        result = registry.execute(call)

        output = result.to_dict()

        assert output["success"] is False
        assert "validation" in output
        assert output["validation"]["valid"] is False

    def test_list_tools(self, echo_tool: Tool, add_tool: Tool):
        def echo_impl(message: str) -> str:
            return message

        def add_impl(a: float, b: float) -> float:
            return a + b

        registry = ToolRegistry()
        assert registry.list_tools() == []

        registry.register(echo_tool, echo_impl)
        registry.register(add_tool, add_impl)

        tools = registry.list_tools()
        assert len(tools) == 2
        assert "echo" in tools
        assert "add" in tools
