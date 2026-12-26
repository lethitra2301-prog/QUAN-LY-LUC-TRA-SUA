import unittest
from decimal import Decimal

from order_calculation import calculate_order_total


class TestOrderTotal(unittest.TestCase):

    def test_one_product(self):
        items = [{"unit_price": 30000, "quantity": 2}]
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

    # Cac test case bo sung

    def test_zero_price(self):
        items = [{"unit_price": 0, "quantity": 2}]
        self.assertEqual(
            calculate_order_total(items),
            Decimal("0")
        )

    def test_boolean_quantity(self):
        items = [{"unit_price": 30000, "quantity": True}]
        with self.assertRaises(ValueError):
            calculate_order_total(items)

    def test_non_finite_price(self):
        for price in ["NaN", "Infinity", "-Infinity"]:
            with self.subTest(price=price):
                items = [{"unit_price": price, "quantity": 2}]
                with self.assertRaises(ValueError):
                    calculate_order_total(items)

    def test_string_quantity(self):
        items = [{"unit_price": 30000, "quantity": "2"}]
        with self.assertRaises(ValueError):
            calculate_order_total(items)


    def test_multiple_products_with_decimal_prices(self):
        items = [
            {"unit_price": Decimal("12500.50"), "quantity": 2},
            {"unit_price": Decimal("999.99"), "quantity": 3}
        ]
        self.assertEqual(
            calculate_order_total(items),
            Decimal("28000.97")
        )

    def test_missing_price_in_later_item(self):
        items = [
            {"unit_price": 30000, "quantity": 2},
            {"quantity": 1}
        ]
        with self.assertRaises(ValueError):
            calculate_order_total(items)

    def test_boolean_price(self):
        items = [{"unit_price": True, "quantity": 2}]
        with self.assertRaises(ValueError):
            calculate_order_total(items)


if __name__ == "__main__":
    unittest.main()