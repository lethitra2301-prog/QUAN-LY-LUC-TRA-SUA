
import unittest
from decimal import Decimal

from order_calculation import calculate_order_total


class TestOrderTotal(unittest.TestCase):

    def test_one_product(self):
        items = [
            {"unit_price": 30000, "quantity": 2}
        ]
        self.assertEqual(
            calculate_order_total(items),
            Decimal("60000")
        )

    def test_multiple_products(self):
        items = [
            {"unit_price": 30000, "quantity": 2},
            {"unit_price": 40000, "quantity": 1},
            {"unit_price": 20000, "quantity": 3}
        ]
        self.assertEqual(
            calculate_order_total(items),
            Decimal("160000")
        )

    def test_decimal_price(self):
        items = [
            {"unit_price": Decimal("12500.50"), "quantity": 2}
        ]
        self.assertEqual(
            calculate_order_total(items),
            Decimal("25001.00")
        )

    def test_empty_order(self):
        with self.assertRaises(ValueError):
            calculate_order_total([])

    def test_zero_quantity(self):
        items = [{"unit_price": 30000, "quantity": 0}]
        with self.assertRaises(ValueError):
            calculate_order_total(items)

    def test_negative_quantity(self):
        items = [{"unit_price": 30000, "quantity": -1}]
        with self.assertRaises(ValueError):
            calculate_order_total(items)

    def test_invalid_quantity(self):
        items = [{"unit_price": 30000, "quantity": 1.5}]
        with self.assertRaises(ValueError):
            calculate_order_total(items)

    def test_negative_price(self):
        items = [{"unit_price": -30000, "quantity": 2}]
        with self.assertRaises(ValueError):
            calculate_order_total(items)

    def test_invalid_price(self):
        items = [{"unit_price": "abc", "quantity": 2}]
        with self.assertRaises(ValueError):
            calculate_order_total(items)

    def test_missing_price(self):
        items = [{"quantity": 2}]
        with self.assertRaises(ValueError):
            calculate_order_total(items)

    def test_missing_quantity(self):
        items = [{"unit_price": 30000}]
        with self.assertRaises(ValueError):
            calculate_order_total(items)


if __name__ == "__main__":
    unittest.main()
