"""Tests covering all language constructs of Variant 28."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

# Make src importable
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from parser import ConfigError, parse_and_evaluate, to_json  # noqa: E402


def test_simple_number():
    assert parse_and_evaluate("0o10") == 8
    assert parse_and_evaluate("0O17") == 15


def test_empty_dict():
    assert parse_and_evaluate("{}") == {}


def test_simple_dict():
    src = """
    {
        width : 0o100,
        height : 0o50
    }
    """
    assert parse_and_evaluate(src) == {"width": 64, "height": 40}


def test_nested_dict():
    src = """
    {
        server : {
            port : 0o1500,
            host : {
                ip : 0o1
            }
        }
    }
    """
    expected = {
        "server": {
            "port": 832,  # 0o1500 = 1*512 + 5*64 = 512+320=832
            "host": {"ip": 1},
        }
    }
    assert parse_and_evaluate(src) == expected


def test_constant_declaration_and_use():
    src = """
    let BASE = 0o10
    let OFFSET = 0o2
    {
        size : @(BASE OFFSET +),
        absVal : @(OFFSET 0o5 - abs)
    }
    """
    # BASE=8, OFFSET=2 → 8+2=10
    # 2-5 = -3 → abs = 3
    assert parse_and_evaluate(src) == {"size": 10, "absVal": 3}


def test_pow():
    src = """
    let TWO = 0o2
    {
        result : @(TWO 0o3 pow)
    }
    """
    assert parse_and_evaluate(src) == {"result": 8}  # 2**3


def test_expression_only():
    assert parse_and_evaluate("@(0o5 0o3 -)") == 2


def test_trailing_comma():
    src = "{ a : 0o1, b : 0o2, }"
    assert parse_and_evaluate(src) == {"a": 1, "b": 2}


def test_multiple_constants_and_last_value():
    src = """
    let A = 0o1
    let B = 0o2
    { sum : @(A B +) }
    """
    assert parse_and_evaluate(src) == {"sum": 3}


def test_undefined_constant():
    with pytest.raises(ConfigError, match="Undefined constant"):
        parse_and_evaluate("{ x : @(MISSING 0o1 +) }")


def test_duplicate_key():
    with pytest.raises(ConfigError, match="Duplicate key"):
        parse_and_evaluate("{ a : 0o1, a : 0o2 }")


def test_redefined_constant():
    with pytest.raises(ConfigError, match="already defined"):
        parse_and_evaluate("let X = 0o1\nlet X = 0o2\n0o0")


def test_syntax_error():
    with pytest.raises(ConfigError, match="Syntax error"):
        parse_and_evaluate("{ a : }")


def test_not_enough_operands():
    with pytest.raises(ConfigError, match="Not enough operands"):
        parse_and_evaluate("@(+)")


def test_to_json():
    value = {"a": 8, "nested": {"b": 1}}
    text = to_json(value)
    assert json.loads(text) == value
    assert text.endswith("\n")


def test_deep_nesting_with_expr():
    src = """
    let UNIT = 0o10
    {
        level1 : {
            level2 : {
                value : @(UNIT 0o2 pow),
                delta : @(UNIT 0o1 -)
            }
        }
    }
    """
    # 8**2 = 64, 8-1 = 7
    assert parse_and_evaluate(src) == {
        "level1": {"level2": {"value": 64, "delta": 7}}
    }
