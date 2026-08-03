"""
Unit tests for bot.validators — no network access or credentials required.

Run with:
    python -m unittest tests/test_validators.py -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot.validators import ValidationError, validate_order_request  # noqa: E402


class TestValidateOrderRequest(unittest.TestCase):
    def test_valid_market_order(self):
        req = validate_order_request("btcusdt", "buy", "market", "0.01")
        self.assertEqual(req.symbol, "BTCUSDT")
        self.assertEqual(req.side, "BUY")
        self.assertEqual(req.order_type, "MARKET")
        self.assertEqual(req.quantity, 0.01)
        self.assertIsNone(req.price)

    def test_valid_limit_order(self):
        req = validate_order_request("ETHUSDT", "SELL", "LIMIT", "1.5", "3200")
        self.assertEqual(req.order_type, "LIMIT")
        self.assertEqual(req.price, 3200.0)
        self.assertEqual(req.time_in_force, "GTC")

    def test_missing_price_for_limit_raises(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "LIMIT", "0.01")

    def test_invalid_symbol_raises(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BT!", "BUY", "MARKET", "0.01")

    def test_invalid_side_raises(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "HOLD", "MARKET", "0.01")

    def test_invalid_order_type_raises(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "STOP", "0.01")

    def test_non_numeric_quantity_raises(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "MARKET", "abc")

    def test_zero_quantity_raises(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "MARKET", "0")

    def test_negative_price_raises(self):
        with self.assertRaises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "LIMIT", "0.01", "-100")

    def test_market_order_ignores_stray_price(self):
        req = validate_order_request("BTCUSDT", "BUY", "MARKET", "0.01", "50000")
        self.assertIsNone(req.price)


if __name__ == "__main__":
    unittest.main()
