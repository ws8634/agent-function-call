import json

import pytest

from functioncall_core.models import (
    FunctionCall,
    Tool,
    ToolParameter,
)


class TestToolParameter:
    def test_to_json_schema_basic(self):
        param = ToolParameter(
            name="city",
            type="string",
            description="城市名称",
        )
        schema = param.to_json_schema()

        assert schema == {
            "type": "string",
            "description": "城市名称",
        }

    def test_to_json_schema_with_constraints(self):
        param = ToolParameter(
            name="age",
            type="integer",
            description="年龄",
            minimum=0,
            maximum=120,
        )
        schema = param.to_json_schema()

        assert schema["type"] == "integer"
        assert schema["minimum"] == 0
        assert schema["maximum"] == 120

    def test_to_json_schema_with_enum(self):
        param = ToolParameter(
            name="operation",
            type="string",
            enum=["add", "subtract", "multiply", "divide"],
        )
        schema = param.to_json_schema()

        assert schema["enum"] == ["add", "subtract", "multiply", "divide"]

    def test_to_json_schema_with_length_constraints(self):
        param = ToolParameter(
            name="name",
            type="string",
            min_length=1,
            max_length=50,
        )
        schema = param.to_json_schema()

        assert schema["minLength"] == 1
        assert schema["maxLength"] == 50


class TestTool:
    def test_to_openai_tool_declaration(self):
        tool = Tool(
            name="calculator",
            description="数学计算",
            parameters=[
                ToolParameter(
                    name="operation",
                    type="string",
                    description="运算类型",
                    required=True,
                    enum=["add", "subtract"],
                ),
                ToolParameter(
                    name="a",
                    type="number",
                    description="第一个数",
                    required=True,
                ),
                ToolParameter(
                    name="b",
                    type="number",
                    description="第二个数",
                    required=False,
                ),
            ],
        )

        declaration = tool.to_openai_tool_declaration()

        assert declaration["type"] == "function"
        func_decl = declaration["function"]
        assert func_decl["name"] == "calculator"
        assert func_decl["description"] == "数学计算"

        params = func_decl["parameters"]
        assert params["required"] == ["operation", "a"]
        assert "b" not in params["required"]
        assert params["properties"]["operation"]["enum"] == ["add", "subtract"]

    def test_get_json_schema(self):
        tool = Tool(
            name="echo",
            description="回显",
            parameters=[
                ToolParameter(name="message", type="string", required=True),
            ],
        )

        schema = tool.get_json_schema()

        assert schema["type"] == "object"
        assert "message" in schema["properties"]
        assert schema["required"] == ["message"]


class TestFunctionCall:
    def test_to_model_output_dict(self):
        call = FunctionCall(
            name="calculator",
            arguments={"operation": "add", "a": 1, "b": 2},
        )
        output = call.to_model_output_dict()

        assert output["name"] == "calculator"
        args = json.loads(output["arguments"])
        assert args == {"operation": "add", "a": 1, "b": 2}

    def test_to_model_output_dict_with_id(self):
        call = FunctionCall(
            name="get_weather",
            arguments={"city": "北京"},
            id="call_123",
        )
        output = call.to_model_output_dict()

        assert output["id"] == "call_123"

    def test_from_model_output_with_string_arguments(self):
        call = FunctionCall.from_model_output(
            name="calculator",
            arguments=json.dumps({"operation": "subtract", "a": 10, "b": 3}),
        )

        assert call.name == "calculator"
        assert call.arguments == {"operation": "subtract", "a": 10, "b": 3}

    def test_from_model_output_with_dict_arguments(self):
        call = FunctionCall.from_model_output(
            name="get_weather",
            arguments={"city": "上海"},
        )

        assert call.name == "get_weather"
        assert call.arguments == {"city": "上海"}

    def test_from_model_output_invalid_json_raises(self):
        with pytest.raises(json.JSONDecodeError):
            FunctionCall.from_model_output(
                name="test",
                arguments="not valid json {",
            )

    def test_from_model_output_non_dict_raises(self):
        with pytest.raises(TypeError):
            FunctionCall.from_model_output(
                name="test",
                arguments='["a", "b", "c"]',
            )
