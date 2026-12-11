"""calculate: safe arithmetic (no eval of arbitrary code)."""

import ast
import operator as op

_OPS = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv,
        ast.Mod: op.mod, ast.Pow: op.pow, ast.USub: op.neg, ast.UAdd: op.pos}


def _ev(n):
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
        return n.value
    if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
        return _OPS[type(n.op)](_ev(n.left), _ev(n.right))
    if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
        return _OPS[type(n.op)](_ev(n.operand))
    raise ValueError("only numbers and + - * / % ** are allowed")


def calculate(expression: str) -> dict:
    """Evaluate an arithmetic expression such as "3 * 800" or "6000 - 5000".

    Args:
        expression: The arithmetic to compute. Numbers and + - * / % ** and brackets only.

    Returns:
        A dict with the expression and its result.
    """
    try:
        value = _ev(ast.parse(expression.replace(",", "").replace("₹", ""), mode="eval").body)
        return {"expression": expression, "result": round(value, 2)}
    except Exception as e:  # noqa: BLE001
        return {"expression": expression, "error": str(e)}
