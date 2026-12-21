import tempfile
import unittest
from pathlib import Path
from decimal import Decimal
from app import create_app
from app.calculations import calculate, validate_form


class CalculationTests(unittest.TestCase):
    def test_acceptance_example(self):
        r = calculate("1000", "600", "80000", "250")
        self.assertEqual(r["whole_units"], 200)
        self.assertEqual(r["break_even_revenue"], Decimal("200000.00"))
        self.assertEqual(r["profit"], Decimal("20000.00"))
        self.assertEqual(r["safety"], Decimal("50000.00"))
        self.assertEqual(r["safety_percent"], Decimal("20.00"))

    def test_no_finite_break_even(self):
        self.assertIsNone(calculate("100", "100", "1", "10")["whole_units"])

    def test_zero_fixed_cost(self):
        self.assertEqual(calculate("100", "50", "0", "10")["whole_units"], 0)

    def test_form_rejects_fractional_plan(self):
        _, errors = validate_form({"name":"Тест", "price":"10", "variable_cost":"2", "fixed_cost":"1", "plan":"1.5"})
        self.assertIn("plan", errors)


class WebTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.temp.name) / "test.sqlite3")
        self.app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False, "DATABASE": self.db, "SECRET_KEY":"test"})
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp.cleanup()

    def test_save_and_compare(self):
        response = self.client.post("/", data={"name":"Учебная кофейня", "price":"1000", "variable_cost":"600", "fixed_cost":"80000", "plan":"250"}, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("20 000,00 ₽".encode(), response.data)
        self.assertIn("Учебная кофейня".encode(), self.client.get("/compare").data)

    def test_csrf_rejects_missing_token(self):
        app = create_app({"TESTING": True, "DATABASE": self.db, "SECRET_KEY":"test"})
        response = app.test_client().post("/", data={"name":"x"})
        self.assertEqual(response.status_code, 400)

    def test_rate_limit_blocks_repeated_requests(self):
        app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False, "DATABASE": self.db,
                          "SECRET_KEY":"test", "RATE_LIMIT_PER_MINUTE": 3,
                          "GLOBAL_RATE_LIMIT_PER_MINUTE": 30})
        client = app.test_client()
        self.assertEqual([client.get("/").status_code for _ in range(3)], [200, 200, 200])
        blocked = client.get("/")
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(blocked.headers.get("Retry-After"), "60")

    def test_percentage_uses_russian_decimal_separator(self):
        with self.app.app_context():
            formatter = self.app.jinja_env.filters["percentfmt"]
            self.assertEqual(formatter(Decimal("20.00")), "20,00")

    def test_security_headers_are_present(self):
        response = self.client.get("/")
        self.assertEqual(response.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertIn("frame-ancestors 'none'", response.headers.get("Content-Security-Policy", ""))

    def test_bad_input_does_not_save(self):
        response = self.client.post("/", data={"name":"Проверка", "price":"0", "variable_cost":"1", "fixed_cost":"2", "plan":"5"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("price".encode(), response.data)
        self.assertNotIn("Проверка".encode(), self.client.get("/compare").data)


if __name__ == "__main__":
    unittest.main()
