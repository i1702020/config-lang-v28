"""Parser and evaluator for the educational configuration language (Variant 28).

Language summary
----------------
- Numbers      : octal literals 0o[0-7]+ or 0O[0-7]+
- Dictionaries : { name : value, name : value, ... }
- Names        : [a-zA-Z][_a-zA-Z0-9]*
- Values       : number | dictionary | constant expression
- Constants    : let name = value
- Expressions  : @(postfix...)  where postfix uses +, -, pow, abs
                 Example: @(NAME 0o1 +)  →  NAME + 1

Input is read from stdin. The last top-level value becomes the result.
Constants defined earlier may be referenced in later expressions.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lark import Lark, Token, Tree, UnexpectedInput


GRAMMAR_PATH = Path(__file__).parent / "grammar.lark"


class ConfigError(Exception):
    """Semantic or evaluation error in the configuration."""


def create_parser() -> Lark:
    grammar = GRAMMAR_PATH.read_text(encoding="utf-8")
    return Lark(grammar, parser="lalr", propagate_positions=True)


def _octal_to_int(text: str) -> int:
    """Convert 0o... or 0O... literal to int."""
    return int(text[2:], 8)


def _eval_postfix(constants: dict[str, Any], tokens: list[Any]) -> int:
    """Evaluate a postfix expression. Returns an integer."""
    stack: list[int] = []

    for tok in tokens:
        if isinstance(tok, int):
            stack.append(tok)
            continue

        if not isinstance(tok, str):
            raise ConfigError(f"Unexpected token in expression: {tok!r}")

        if tok == "+":
            if len(stack) < 2:
                raise ConfigError("Not enough operands for '+'")
            b = stack.pop()
            a = stack.pop()
            stack.append(a + b)
        elif tok == "-":
            if len(stack) < 2:
                raise ConfigError("Not enough operands for '-'")
            b = stack.pop()
            a = stack.pop()
            stack.append(a - b)
        elif tok == "pow":
            if len(stack) < 2:
                raise ConfigError("Not enough operands for 'pow'")
            b = stack.pop()
            a = stack.pop()
            if b < 0:
                raise ConfigError("Negative exponent is not supported by pow")
            stack.append(a ** b)
        elif tok == "abs":
            if len(stack) < 1:
                raise ConfigError("Not enough operands for 'abs'")
            a = stack.pop()
            stack.append(abs(a))
        else:
            # name reference
            if tok not in constants:
                raise ConfigError(f"Undefined constant '{tok}'")
            val = constants[tok]
            if not isinstance(val, int):
                raise ConfigError(
                    f"Constant '{tok}' is not a number and cannot be used "
                    "in an arithmetic expression"
                )
            stack.append(val)

    if len(stack) != 1:
        raise ConfigError(
            f"Invalid postfix expression: expected exactly one result, "
            f"got {len(stack)}"
        )
    return stack[0]


def _token_to_postfix_item(tok: Token) -> Any:
    """Convert a terminal token into a value usable by the postfix evaluator."""
    if tok.type == "NUMBER":
        return _octal_to_int(str(tok))
    if tok.type == "NAME":
        return str(tok)
    if tok.type in ("OP_PLUS", "OP_MINUS", "OP_POW", "OP_ABS"):
        return str(tok)  # "+", "-", "pow", "abs"
    raise ConfigError(f"Unexpected token in postfix expression: {tok}")


def _transform_value(node: Tree | Token, constants: dict[str, Any]) -> Any:
    """Recursively turn a value subtree into a Python object."""
    if isinstance(node, Token):
        if node.type == "NUMBER":
            return _octal_to_int(str(node))
        raise ConfigError(f"Unexpected token in value position: {node}")

    if not isinstance(node, Tree):
        raise ConfigError(f"Unexpected node type: {type(node)}")

    if node.data == "dict":
        result: dict[str, Any] = {}
        for pair in node.children:
            if pair is None:
                continue
            key_tok = pair.children[0]
            key = str(key_tok)
            val = _transform_value(pair.children[1], constants)
            if key in result:
                raise ConfigError(f"Duplicate key '{key}' in dictionary")
            result[key] = val
        return result

    if node.data == "expr":
        postfix_tree = node.children[0]  # postfix_expr
        tokens: list[Any] = []
        for item in postfix_tree.children:
            # item may be a Token (inlined) or a Tree(postfix_item)
            if isinstance(item, Token):
                tokens.append(_token_to_postfix_item(item))
            elif isinstance(item, Tree):
                # should contain exactly one child Token
                child = item.children[0]
                if isinstance(child, Token):
                    tokens.append(_token_to_postfix_item(child))
                else:
                    raise ConfigError(f"Unexpected structure in postfix_item: {item}")
            else:
                raise ConfigError(f"Unexpected postfix item: {item}")
        return _eval_postfix(constants, tokens)

    if node.data == "value":
        return _transform_value(node.children[0], constants)

    raise ConfigError(f"Unexpected value node: {node.data}")


def parse_and_evaluate(source: str) -> Any:
    """Parse source and evaluate. Returns the last top-level value."""
    parser = create_parser()
    try:
        tree = parser.parse(source)
    except UnexpectedInput as exc:
        raise ConfigError(f"Syntax error: {exc}") from exc

    constants: dict[str, Any] = {}
    result: Any = None

    for stmt in tree.children:
        # Because of inlining (?value) a statement may be:
        # - Tree(data="const_decl", ...)
        # - Tree(data="dict" | "expr", ...)
        # - Token (NUMBER)
        if isinstance(stmt, Token):
            if stmt.type == "NUMBER":
                result = _octal_to_int(str(stmt))
            else:
                raise ConfigError(f"Unexpected top-level token: {stmt}")
            continue

        if not isinstance(stmt, Tree):
            raise ConfigError(f"Unexpected node: {type(stmt)}")

        if stmt.data == "const_decl":
            name = str(stmt.children[0])
            value = _transform_value(stmt.children[1], constants)
            if name in constants:
                raise ConfigError(f"Constant '{name}' is already defined")
            constants[name] = value
        elif stmt.data in ("dict", "expr", "value"):
            result = _transform_value(stmt, constants)
        else:
            raise ConfigError(f"Unexpected statement type: {stmt.data}")

    if result is None:
        raise ConfigError("No configuration value found in input")
    return result


def to_json(value: Any, indent: int = 2) -> str:
    """Serialize evaluated value to a JSON string (with trailing newline)."""
    return json.dumps(value, indent=indent, ensure_ascii=False) + "\n"
