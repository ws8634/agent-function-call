from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from functioncall_core.example_tools import register_example_tools
from functioncall_core.models import FunctionCall
from functioncall_core.parser import FunctionCallParser
from functioncall_core.registry import ToolRegistry


def print_json(data: Any, title: str | None = None) -> None:
    if title:
        print(f"--- {title} ---")
    print(json.dumps(data, ensure_ascii=False, indent=2))
    print()


def demo_tool_declarations(registry: ToolRegistry) -> None:
    declarations = registry.get_tool_declarations()
    print_json(declarations, "生成的 OpenAI tools 声明 (可直接传给模型)")


def demo_valid_calculator_call(registry: ToolRegistry) -> None:
    model_output = {
        "name": "calculator",
        "arguments": json.dumps({
            "operation": "add",
            "a": 15,
            "b": 27,
        }),
    }

    print_json(model_output, "模型输出 (模拟)")

    parse_result = FunctionCallParser.parse_single(model_output)
    print_json(parse_result.to_dict(), "解析结果")

    if parse_result.success and parse_result.function_calls:
        call = parse_result.function_calls[0]
        exec_result = registry.execute(call)
        print_json(exec_result.to_dict(), "执行结果")


def demo_valid_weather_call(registry: ToolRegistry) -> None:
    model_output = {
        "name": "get_weather",
        "arguments": json.dumps({
            "city": "北京",
            "unit": "celsius",
        }),
    }

    print_json(model_output, "模型输出 (模拟)")

    parse_result = FunctionCallParser.parse_single(model_output)
    print_json(parse_result.to_dict(), "解析结果")

    if parse_result.success and parse_result.function_calls:
        call = parse_result.function_calls[0]
        exec_result = registry.execute(call)
        print_json(exec_result.to_dict(), "执行结果")


def demo_invalid_arguments_type(registry: ToolRegistry) -> None:
    model_output = {
        "name": "calculator",
        "arguments": json.dumps({
            "operation": "add",
            "a": "not_a_number",
            "b": 27,
        }),
    }

    print_json(model_output, "模型输出 (模拟 - 类型错误)")

    parse_result = FunctionCallParser.parse_single(model_output)
    print_json(parse_result.to_dict(), "解析结果")

    if parse_result.success and parse_result.function_calls:
        call = parse_result.function_calls[0]
        exec_result = registry.execute(call)
        print_json(exec_result.to_dict(), "执行结果 (参数校验失败)")

        if exec_result.validation_result and exec_result.validation_result.errors:
            error = exec_result.validation_result.errors[0]
            print(f"结构化错误信息:")
            print(f"  - 字段路径: {error.path}")
            print(f"  - 错误类型: {error.error_type}")
            print(f"  - 错误消息: {error.message}")
            print(f"  - 问题值: {error.value}")
            print()


def demo_invalid_arguments_enum(registry: ToolRegistry) -> None:
    model_output = {
        "name": "calculator",
        "arguments": json.dumps({
            "operation": "power",
            "a": 2,
            "b": 3,
        }),
    }

    print_json(model_output, "模型输出 (模拟 - 枚举值错误)")

    parse_result = FunctionCallParser.parse_single(model_output)
    print_json(parse_result.to_dict(), "解析结果")

    if parse_result.success and parse_result.function_calls:
        call = parse_result.function_calls[0]
        exec_result = registry.execute(call)
        print_json(exec_result.to_dict(), "执行结果 (参数校验失败)")


def demo_invalid_arguments_missing_required(registry: ToolRegistry) -> None:
    model_output = {
        "name": "calculator",
        "arguments": json.dumps({
            "operation": "add",
            "a": 10,
        }),
    }

    print_json(model_output, "模型输出 (模拟 - 缺少必填字段)")

    parse_result = FunctionCallParser.parse_single(model_output)
    print_json(parse_result.to_dict(), "解析结果")

    if parse_result.success and parse_result.function_calls:
        call = parse_result.function_calls[0]
        exec_result = registry.execute(call)
        print_json(exec_result.to_dict(), "执行结果 (参数校验失败)")


def demo_unknown_tool(registry: ToolRegistry) -> None:
    model_output = {
        "name": "non_existent_tool",
        "arguments": json.dumps({
            "param": "value",
        }),
    }

    print_json(model_output, "模型输出 (模拟 - 未知工具)")

    parse_result = FunctionCallParser.parse_single(model_output)
    print_json(parse_result.to_dict(), "解析结果")

    if parse_result.success and parse_result.function_calls:
        call = parse_result.function_calls[0]
        exec_result = registry.execute(call)
        print_json(exec_result.to_dict(), "执行结果 (未知工具)")


def demo_parse_invalid_json() -> None:
    model_output = {
        "name": "calculator",
        "arguments": "not valid json {",
    }

    print_json(model_output, "模型输出 (模拟 - JSON 解析错误)")

    parse_result = FunctionCallParser.parse_single(model_output)
    print_json(parse_result.to_dict(), "解析结果 (失败)")


def demo_batch_execution(registry: ToolRegistry) -> None:
    model_outputs = [
        {
            "name": "calculator",
            "arguments": json.dumps({"operation": "multiply", "a": 5, "b": 7}),
        },
        {
            "name": "get_weather",
            "arguments": json.dumps({"city": "上海"}),
        },
    ]

    print_json(model_outputs, "批量模型输出 (模拟)")

    parse_result = FunctionCallParser.parse_batch(model_outputs)
    print_json(parse_result.to_dict(), "批量解析结果")

    if parse_result.success and parse_result.function_calls:
        exec_results = registry.execute_batch(parse_result.function_calls)
        print_json([r.to_dict() for r in exec_results], "批量执行结果")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="结构化工具调用演示 - FunctionCall 核心逻辑示例",
    )
    parser.add_argument(
        "--demo",
        choices=[
            "all",
            "declarations",
            "valid-calc",
            "valid-weather",
            "invalid-type",
            "invalid-enum",
            "invalid-missing",
            "unknown-tool",
            "parse-error",
            "batch",
        ],
        default="all",
        help="选择要运行的演示 (默认: all)",
    )
    args = parser.parse_args()

    registry = ToolRegistry()
    register_example_tools(registry)

    print("=" * 60)
    print("结构化工具调用核心逻辑演示")
    print("=" * 60)
    print()

    if args.demo == "all" or args.demo == "declarations":
        print("【1】生成工具声明")
        print("-" * 40)
        demo_tool_declarations(registry)

    if args.demo == "all" or args.demo == "valid-calc":
        print("【2】合法调用示例 - 计算器 (加法)")
        print("-" * 40)
        demo_valid_calculator_call(registry)

    if args.demo == "all" or args.demo == "valid-weather":
        print("【3】合法调用示例 - 天气查询")
        print("-" * 40)
        demo_valid_weather_call(registry)

    if args.demo == "all" or args.demo == "invalid-type":
        print("【4】非法参数示例 - 类型错误")
        print("-" * 40)
        demo_invalid_arguments_type(registry)

    if args.demo == "all" or args.demo == "invalid-enum":
        print("【5】非法参数示例 - 枚举值错误")
        print("-" * 40)
        demo_invalid_arguments_enum(registry)

    if args.demo == "all" or args.demo == "invalid-missing":
        print("【6】非法参数示例 - 缺少必填字段")
        print("-" * 40)
        demo_invalid_arguments_missing_required(registry)

    if args.demo == "all" or args.demo == "unknown-tool":
        print("【7】路由错误示例 - 未知工具")
        print("-" * 40)
        demo_unknown_tool(registry)

    if args.demo == "all" or args.demo == "parse-error":
        print("【8】解析错误示例 - 无效 JSON")
        print("-" * 40)
        demo_parse_invalid_json()

    if args.demo == "all" or args.demo == "batch":
        print("【9】批量执行示例")
        print("-" * 40)
        demo_batch_execution(registry)

    print("=" * 60)
    print("演示结束")
    print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
