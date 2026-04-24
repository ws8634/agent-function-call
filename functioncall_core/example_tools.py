from __future__ import annotations

import math
from typing import Any

from functioncall_core.models import Tool, ToolParameter
from functioncall_core.registry import ToolRegistry


def get_calculator_tool() -> Tool:
    return Tool(
        name="calculator",
        description="执行基础数学计算，支持加、减、乘、除运算",
        parameters=[
            ToolParameter(
                name="operation",
                type="string",
                description="要执行的运算类型",
                required=True,
                enum=["add", "subtract", "multiply", "divide"],
            ),
            ToolParameter(
                name="a",
                type="number",
                description="第一个操作数",
                required=True,
            ),
            ToolParameter(
                name="b",
                type="number",
                description="第二个操作数",
                required=True,
            ),
        ],
    )


def calculator_implementation(operation: str, a: float, b: float) -> dict[str, Any]:
    if operation == "add":
        result = a + b
    elif operation == "subtract":
        result = a - b
    elif operation == "multiply":
        result = a * b
    elif operation == "divide":
        if b == 0:
            raise ValueError("除数不能为零")
        result = a / b
    else:
        raise ValueError(f"不支持的运算: {operation}")

    return {
        "operation": operation,
        "a": a,
        "b": b,
        "result": result,
    }


def get_weather_tool() -> Tool:
    return Tool(
        name="get_weather",
        description="查询指定城市的天气信息",
        parameters=[
            ToolParameter(
                name="city",
                type="string",
                description="城市名称，支持中英文",
                required=True,
                min_length=1,
                max_length=50,
            ),
            ToolParameter(
                name="unit",
                type="string",
                description="温度单位，摄氏度或华氏度",
                required=False,
                enum=["celsius", "fahrenheit"],
            ),
        ],
    )


def weather_implementation(city: str, unit: str = "celsius") -> dict[str, Any]:
    mock_data = {
        "北京": {"temperature": 18, "condition": "晴朗", "humidity": 45},
        "上海": {"temperature": 22, "condition": "多云", "humidity": 65},
        "深圳": {"temperature": 26, "condition": "小雨", "humidity": 80},
        "广州": {"temperature": 25, "condition": "晴转多云", "humidity": 70},
    }

    city_zh = city
    if city.lower() in ["beijing", "bj"]:
        city_zh = "北京"
    elif city.lower() in ["shanghai", "sh"]:
        city_zh = "上海"
    elif city.lower() in ["shenzhen", "sz"]:
        city_zh = "深圳"
    elif city.lower() in ["guangzhou", "gz"]:
        city_zh = "广州"

    data = mock_data.get(city_zh)
    if data is None:
        return {
            "city": city,
            "unit": unit,
            "error": f"未找到城市 {city} 的天气数据",
        }

    temp = data["temperature"]
    if unit == "fahrenheit":
        temp = temp * 9 / 5 + 32

    return {
        "city": city_zh if city_zh != city else city,
        "unit": unit,
        "temperature": round(temp, 1),
        "condition": data["condition"],
        "humidity": data["humidity"],
    }


def register_example_tools(registry: ToolRegistry) -> None:
    registry.register(get_calculator_tool(), calculator_implementation)
    registry.register(get_weather_tool(), weather_implementation)
