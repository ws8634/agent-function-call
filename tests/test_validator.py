import pytest

from functioncall_core.models import Tool, ToolParameter
from functioncall_core.validator import Validator, ValidationError


class TestValidator:
    @pytest.fixture
    def calculator_tool(self) -> Tool:
        return Tool(
            name="calculator",
            description="数学计算",
            parameters=[
                ToolParameter(
                    name="operation",
                    type="string",
                    required=True,
                    enum=["add", "subtract", "multiply", "divide"],
                ),
                ToolParameter(
                    name="a",
                    type="number",
                    required=True,
                ),
                ToolParameter(
                    name="b",
                    type="number",
                    required=True,
                ),
            ],
        )

    @pytest.fixture
    def string_constraint_tool(self) -> Tool:
        return Tool(
            name="string_tool",
            description="字符串约束测试",
            parameters=[
                ToolParameter(
                    name="text",
                    type="string",
                    required=True,
                    min_length=2,
                    max_length=10,
                ),
            ],
        )

    @pytest.fixture
    def number_constraint_tool(self) -> Tool:
        return Tool(
            name="number_tool",
            description="数字约束测试",
            parameters=[
                ToolParameter(
                    name="value",
                    type="integer",
                    required=True,
                    minimum=0,
                    maximum=100,
                ),
            ],
        )

    def test_from_tool(self, calculator_tool: Tool):
        validator = Validator.from_tool(calculator_tool)
        assert validator is not None

    def test_validate_valid_input(self, calculator_tool: Tool):
        validator = Validator.from_tool(calculator_tool)
        result = validator.validate({
            "operation": "add",
            "a": 5,
            "b": 3,
        })

        assert result.valid is True
        assert len(result.errors) == 0

    def test_validate_missing_required(self, calculator_tool: Tool):
        validator = Validator.from_tool(calculator_tool)
        result = validator.validate({
            "operation": "add",
            "a": 5,
        })

        assert result.valid is False
        assert len(result.errors) == 1

        error = result.errors[0]
        assert error.error_type == "missing_required"
        assert "b" in error.message

    def test_validate_type_mismatch(self, calculator_tool: Tool):
        validator = Validator.from_tool(calculator_tool)
        result = validator.validate({
            "operation": "add",
            "a": "not_a_number",
            "b": 3,
        })

        assert result.valid is False
        assert len(result.errors) == 1

        error = result.errors[0]
        assert error.error_type == "type_mismatch"
        assert error.path == "a"

    def test_validate_invalid_enum(self, calculator_tool: Tool):
        validator = Validator.from_tool(calculator_tool)
        result = validator.validate({
            "operation": "power",
            "a": 2,
            "b": 3,
        })

        assert result.valid is False
        assert len(result.errors) == 1

        error = result.errors[0]
        assert error.error_type == "invalid_enum"
        assert error.path == "operation"

    def test_validate_additional_properties(self, calculator_tool: Tool):
        validator = Validator.from_tool(calculator_tool)
        result = validator.validate({
            "operation": "add",
            "a": 1,
            "b": 2,
            "extra_field": "should_not_be_here",
        })

        assert result.valid is False
        assert len(result.errors) == 1

        error = result.errors[0]
        assert error.error_type == "unexpected_property"

    def test_validate_string_length_too_short(self, string_constraint_tool: Tool):
        validator = Validator.from_tool(string_constraint_tool)
        result = validator.validate({"text": "a"})

        assert result.valid is False
        error = result.errors[0]
        assert error.error_type == "length_constraint"

    def test_validate_string_length_too_long(self, string_constraint_tool: Tool):
        validator = Validator.from_tool(string_constraint_tool)
        result = validator.validate({"text": "a" * 20})

        assert result.valid is False
        error = result.errors[0]
        assert error.error_type == "length_constraint"

    def test_validate_string_length_valid(self, string_constraint_tool: Tool):
        validator = Validator.from_tool(string_constraint_tool)
        result = validator.validate({"text": "hello"})

        assert result.valid is True

    def test_validate_number_out_of_range_low(self, number_constraint_tool: Tool):
        validator = Validator.from_tool(number_constraint_tool)
        result = validator.validate({"value": -1})

        assert result.valid is False
        error = result.errors[0]
        assert error.error_type == "out_of_range"

    def test_validate_number_out_of_range_high(self, number_constraint_tool: Tool):
        validator = Validator.from_tool(number_constraint_tool)
        result = validator.validate({"value": 101})

        assert result.valid is False
        error = result.errors[0]
        assert error.error_type == "out_of_range"

    def test_validate_number_in_range(self, number_constraint_tool: Tool):
        validator = Validator.from_tool(number_constraint_tool)
        result = validator.validate({"value": 50})

        assert result.valid is True

    def test_validate_bounds_inclusive(self, number_constraint_tool: Tool):
        validator = Validator.from_tool(number_constraint_tool)
        assert validator.validate({"value": 0}).valid is True
        assert validator.validate({"value": 100}).valid is True

    def test_is_valid(self, calculator_tool: Tool):
        validator = Validator.from_tool(calculator_tool)

        assert validator.is_valid({"operation": "add", "a": 1, "b": 2}) is True
        assert validator.is_valid({"operation": "add", "a": 1}) is False

    def test_validation_result_to_dict(self, calculator_tool: Tool):
        validator = Validator.from_tool(calculator_tool)
        result = validator.validate({"operation": "add", "a": "x", "b": 2})

        output = result.to_dict()

        assert output["valid"] is False
        assert len(output["errors"]) == 1
        assert "path" in output["errors"][0]
        assert "error_type" in output["errors"][0]
        assert "message" in output["errors"][0]

    def test_validation_error_structured(self, calculator_tool: Tool):
        validator = Validator.from_tool(calculator_tool)
        result = validator.validate({
            "operation": "add",
            "a": "not_a_number",
            "b": 3,
        })

        error = result.errors[0]
        assert error.path == "a"
        assert error.error_type == "type_mismatch"
        assert error.value == "not_a_number"
        assert error.schema_path is not None

    def test_validation_error_to_dict(self, calculator_tool: Tool):
        validator = Validator.from_tool(calculator_tool)
        result = validator.validate({"operation": "add", "a": "x", "b": 2})

        error = result.errors[0]
        error_dict = error.to_dict()

        assert "path" in error_dict
        assert "error_type" in error_dict
        assert "message" in error_dict
