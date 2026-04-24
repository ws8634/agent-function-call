import json

import pytest

from functioncall_core.parser import FunctionCallParser, ParseResult, ParseError


class TestFunctionCallParser:
    def test_parse_single_valid(self):
        data = {
            "name": "calculator",
            "arguments": json.dumps({"operation": "add", "a": 1, "b": 2}),
        }

        result = FunctionCallParser.parse_single(data)

        assert result.success is True
        assert len(result.function_calls) == 1
        call = result.function_calls[0]
        assert call.name == "calculator"
        assert call.arguments == {"operation": "add", "a": 1, "b": 2}

    def test_parse_single_with_dict_arguments(self):
        data = {
            "name": "get_weather",
            "arguments": {"city": "北京"},
        }

        result = FunctionCallParser.parse_single(data)

        assert result.success is True
        assert result.function_calls[0].arguments == {"city": "北京"}

    def test_parse_single_with_id(self):
        data = {
            "name": "test",
            "arguments": json.dumps({}),
            "id": "call_12345",
        }

        result = FunctionCallParser.parse_single(data)

        assert result.success is True
        assert result.function_calls[0].id == "call_12345"

    def test_parse_single_missing_name(self):
        data = {
            "arguments": json.dumps({"param": "value"}),
        }

        result = FunctionCallParser.parse_single(data)

        assert result.success is False
        assert len(result.errors) == 1
        assert "缺少 'name'" in result.errors[0].message

    def test_parse_single_name_not_string(self):
        data = {
            "name": 123,
            "arguments": json.dumps({}),
        }

        result = FunctionCallParser.parse_single(data)

        assert result.success is False
        assert "name" in result.errors[0].message
        assert "字符串" in result.errors[0].message

    def test_parse_single_invalid_json_arguments(self):
        data = {
            "name": "test",
            "arguments": "not valid json {",
        }

        result = FunctionCallParser.parse_single(data)

        assert result.success is False
        assert "JSON 解析失败" in result.errors[0].message

    def test_parse_single_arguments_not_object(self):
        data = {
            "name": "test",
            "arguments": '["a", "b", "c"]',
        }

        result = FunctionCallParser.parse_single(data)

        assert result.success is False
        assert "必须是对象" in result.errors[0].message

    def test_parse_single_missing_arguments(self):
        data = {
            "name": "test",
        }

        result = FunctionCallParser.parse_single(data)

        assert result.success is True
        assert result.function_calls[0].arguments == {}

    def test_parse_batch_all_valid(self):
        data_list = [
            {
                "name": "tool1",
                "arguments": json.dumps({"param": "value1"}),
            },
            {
                "name": "tool2",
                "arguments": json.dumps({"param": "value2"}),
            },
        ]

        result = FunctionCallParser.parse_batch(data_list)

        assert result.success is True
        assert len(result.function_calls) == 2
        assert len(result.errors) == 0

    def test_parse_batch_some_invalid(self):
        data_list = [
            {
                "name": "tool1",
                "arguments": json.dumps({"param": "value1"}),
            },
            {
                "arguments": json.dumps({"param": "value2"}),
            },
            {
                "name": "tool3",
                "arguments": json.dumps({"param": "value3"}),
            },
        ]

        result = FunctionCallParser.parse_batch(data_list)

        assert result.success is False
        assert len(result.function_calls) == 2
        assert len(result.errors) == 1
        assert "第 1 项" in result.errors[0].message

    def test_parse_openai_response(self):
        choices = [
            {
                "message": {
                    "tool_calls": [
                        {
                            "id": "call_001",
                            "function": {
                                "name": "get_weather",
                                "arguments": json.dumps({"city": "北京"}),
                            },
                        },
                    ],
                },
            },
        ]

        result = FunctionCallParser.parse_openai_response(choices)

        assert result.success is True
        assert len(result.function_calls) == 1
        call = result.function_calls[0]
        assert call.name == "get_weather"
        assert call.arguments == {"city": "北京"}
        assert call.id == "call_001"

    def test_parse_openai_response_multiple_tool_calls(self):
        choices = [
            {
                "message": {
                    "tool_calls": [
                        {
                            "id": "call_001",
                            "function": {
                                "name": "tool1",
                                "arguments": json.dumps({"x": 1}),
                            },
                        },
                        {
                            "id": "call_002",
                            "function": {
                                "name": "tool2",
                                "arguments": json.dumps({"y": 2}),
                            },
                        },
                    ],
                },
            },
        ]

        result = FunctionCallParser.parse_openai_response(choices)

        assert result.success is True
        assert len(result.function_calls) == 2

    def test_parse_openai_response_no_tool_calls(self):
        choices = [
            {
                "message": {
                    "content": "这是普通回答，没有工具调用",
                },
            },
        ]

        result = FunctionCallParser.parse_openai_response(choices)

        assert result.success is True
        assert len(result.function_calls) == 0

    def test_parse_openai_response_missing_function_name(self):
        choices = [
            {
                "message": {
                    "tool_calls": [
                        {
                            "id": "call_001",
                            "function": {
                                "arguments": json.dumps({"city": "北京"}),
                            },
                        },
                    ],
                },
            },
        ]

        result = FunctionCallParser.parse_openai_response(choices)

        assert result.success is False
        assert len(result.errors) == 1
        assert "缺少 function.name" in result.errors[0].message

    def test_parse_openai_response_invalid_arguments(self):
        choices = [
            {
                "message": {
                    "tool_calls": [
                        {
                            "id": "call_001",
                            "function": {
                                "name": "get_weather",
                                "arguments": "not valid json",
                            },
                        },
                    ],
                },
            },
        ]

        result = FunctionCallParser.parse_openai_response(choices)

        assert result.success is False
        assert len(result.errors) == 1

    def test_parse_result_to_dict(self):
        data = {
            "name": "test",
            "arguments": json.dumps({"key": "value"}),
            "id": "call_123",
        }

        result = FunctionCallParser.parse_single(data)
        output = result.to_dict()

        assert output["success"] is True
        assert len(output["function_calls"]) == 1
        assert output["function_calls"][0]["name"] == "test"
        assert output["function_calls"][0]["arguments"] == {"key": "value"}
        assert output["function_calls"][0]["id"] == "call_123"

    def test_parse_result_error_to_dict(self):
        data = {
            "arguments": json.dumps({}),
        }

        result = FunctionCallParser.parse_single(data)
        output = result.to_dict()

        assert output["success"] is False
        assert len(output["errors"]) == 1
        assert "message" in output["errors"][0]
        assert "error_type" in output["errors"][0]

    def test_parse_result_first_error(self):
        data = {
            "arguments": json.dumps({}),
        }

        result = FunctionCallParser.parse_single(data)

        assert result.first_error is not None
        assert result.first_error == result.errors[0]

    def test_parse_result_first_error_none_when_success(self):
        data = {
            "name": "test",
            "arguments": json.dumps({}),
        }

        result = FunctionCallParser.parse_single(data)

        assert result.first_error is None

    def test_parse_error_to_dict(self):
        data = {"bad": "input"}
        result = FunctionCallParser.parse_single(data)

        error = result.errors[0]
        error_dict = error.to_dict()

        assert "message" in error_dict
        assert "error_type" in error_dict
        assert "raw_input" in error_dict
