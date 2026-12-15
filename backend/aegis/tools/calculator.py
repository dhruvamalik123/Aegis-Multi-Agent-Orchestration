import ast
import math
import operator


class CalculatorError(ValueError):
    """Raised when an expression is invalid or unsafe."""


MAX_EXPRESSION_LENGTH = 256
MAX_AST_NODES = 64
MAX_AST_DEPTH = 16
MAX_NUMERIC_MAGNITUDE = 1e100
MAX_EXPONENT = 12


BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _validate_number(value: int | float) -> None:
    """Ensure a result is a reasonable, finite real number."""

    if type(value) not in (int, float):
        raise CalculatorError("Only real numbers are supported.")

    if isinstance(value, float) and not math.isfinite(value):
        raise CalculatorError("Result must be finite.")

    if abs(value) > MAX_NUMERIC_MAGNITUDE:
        raise CalculatorError("Result exceeds the permitted magnitude.")


def _evaluate(node: ast.AST, depth: int = 0) -> int | float:
    """Evaluate only explicitly permitted arithmetic AST nodes."""

    if depth > MAX_AST_DEPTH:
        raise CalculatorError("Expression is too deeply nested.")

    if isinstance(node, ast.Expression):
        return _evaluate(node.body, depth + 1)

    if isinstance(node, ast.Constant):
        value = node.value
        _validate_number(value)
        return value

    if isinstance(node, ast.BinOp):
        operator_function = BINARY_OPERATORS.get(type(node.op))

        if operator_function is None:
            raise CalculatorError("Unsupported arithmetic operator.")

        left = _evaluate(node.left, depth + 1)
        right = _evaluate(node.right, depth + 1)

        if isinstance(node.op, ast.Pow):
            if type(right) is not int:
                raise CalculatorError(
                    "Exponent must be an integer."
                )

            if abs(right) > MAX_EXPONENT:
                raise CalculatorError(
                    f"Exponent cannot exceed {MAX_EXPONENT} in magnitude."
                )

        try:
            result = operator_function(left, right)
        except ArithmeticError as error:
            raise CalculatorError(
                f"Arithmetic error: {error}"
            ) from error

        _validate_number(result)
        return result

    if isinstance(node, ast.UnaryOp):
        operator_function = UNARY_OPERATORS.get(type(node.op))

        if operator_function is None:
            raise CalculatorError("Unsupported unary operator.")

        value = _evaluate(node.operand, depth + 1)
        result = operator_function(value)

        _validate_number(result)
        return result

    raise CalculatorError(
        f"Unsupported expression element: {type(node).__name__}"
    )


def evaluate_expression(expression: str) -> int | float:
    """
    Safely evaluate a basic arithmetic expression.

    Supported:
    - Addition (+)
    - Subtraction (-)
    - Multiplication (*)
    - Division (/)
    - Floor division (//)
    - Modulo (%)
    - Integer exponentiation (**)
    - Parentheses and unary +/-

    Arbitrary Python execution is not supported.
    """

    if not isinstance(expression, str):
        raise CalculatorError("Expression must be a string.")

    expression = expression.strip()

    if not expression:
        raise CalculatorError("Expression cannot be empty.")

    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise CalculatorError("Expression is too long.")

    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError, RecursionError) as error:
        raise CalculatorError("Invalid arithmetic expression.") from error

    if sum(1 for _ in ast.walk(tree)) > MAX_AST_NODES:
        raise CalculatorError("Expression is too complex.")

    return _evaluate(tree)


def calculator(expression: str) -> int | float:
    """Public calculator tool entry point."""

    return evaluate_expression(expression)