import unittest

from aegis.tools.calculator import (
    CalculatorError,
    evaluate_expression,
)


class CalculatorTests(unittest.TestCase):

    def test_basic_arithmetic(self):
        self.assertEqual(evaluate_expression("125 * 48 + 12"), 6012)

    def test_parentheses_and_precedence(self):
        self.assertEqual(
            evaluate_expression("(125 * 48) + 12"),
            6012,
        )

    def test_division(self):
        self.assertEqual(evaluate_expression("10 / 4"), 2.5)

    def test_floor_division(self):
        self.assertEqual(evaluate_expression("10 // 3"), 3)

    def test_modulo(self):
        self.assertEqual(evaluate_expression("10 % 3"), 1)

    def test_unary_operators(self):
        self.assertEqual(evaluate_expression("-3 * (2 + 4)"), -18)

    def test_exponentiation(self):
        self.assertEqual(evaluate_expression("2 ** 10"), 1024)

    def test_division_by_zero(self):
        with self.assertRaises(CalculatorError):
            evaluate_expression("10 / 0")

    def test_excessive_exponent(self):
        with self.assertRaises(CalculatorError):
            evaluate_expression("2 ** 13")

    def test_unsupported_expressions(self):
        expressions = [
            "x + 5",
            "1 + True",
            "__import__('os')",
            "open('file.txt')",
            "(1).__class__",
            "[1, 2, 3]",
            "1 < 2",
        ]

        for expression in expressions:
            with self.subTest(expression=expression):
                with self.assertRaises(CalculatorError):
                    evaluate_expression(expression)

    def test_invalid_syntax(self):
        with self.assertRaises(CalculatorError):
            evaluate_expression("1 +")

    def test_empty_expression(self):
        with self.assertRaises(CalculatorError):
            evaluate_expression("")

    def test_expression_too_long(self):
        with self.assertRaises(CalculatorError):
            evaluate_expression("1" * 257)


if __name__ == "__main__":
    unittest.main()