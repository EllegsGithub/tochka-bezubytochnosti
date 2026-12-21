import tempfile
import unittest
from pathlib import Path
from decimal import Decimal
from app import create_app
from app.calculations import calculate, validate_form
from app.business import portfolio


class CalculationTests(unittest.TestCase):
    def test_portfolio_aggregates_products_and_forecast(self):
        result = portfolio([
            {"price": Decimal("500"), "cost": Decimal("200"), "plan": Decimal("100")},
            {"price": Decimal("300"), "cost": Decimal("100"), "plan": Decimal("50")},
        ], "10000", "revenue_6", ["100", "120", "110"])
        self.assertEqual(result["revenue"], Decimal("65000.00"))
        self.assertEqual(result["profit_before_tax"], Decimal("30000.00"))
        self.assertEqual(result["tax"], Decimal("3900.00"))
        self.assertEqual(result["forecast"], Decimal("110.00"))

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

    def test_business_scenario_saves_and_displays_multiple_products(self):
        response = self.client.post("/business", data={
            "name": "Тестовая модель", "fixed_cost": "10000", "tax_mode": "revenue_6",
            "product_name": ["Кофе", "Десерт", "", ""],
            "product_price": ["500", "300", "", ""],
            "product_cost": ["200", "100", "", ""],
            "product_plan": ["100", "50", "", ""], "history": "100, 120, 110",
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("Кофе".encode(), response.data)
        self.assertIn("Десерт".encode(), response.data)
        self.assertIn("110,00 шт./мес.".encode(), response.data)

    def test_business_demo_is_idempotent(self):
        self.client.post("/business/demo")
        self.client.post("/business/demo")
        response = self.client.get("/business")
        self.assertEqual(response.data.count("Демо · Городская кофейня".encode()), 1)

    def test_compare_can_select_portfolio_as_base(self):
        self.client.post("/business/demo")
        response = self.client.get("/compare?base=portfolio:1")
        self.assertIn("БАЗОВЫЙ · Демо · Городская кофейня".encode(), response.data)
        self.assertIn("Ассортимент".encode(), response.data)

    def test_compare_limits_selection_to_one_base_and_two_alternatives(self):
        self.client.post("/business/demo")
        response = self.client.get("/compare?base=portfolio:1&alternative=portfolio:2&alternative=portfolio:3&alternative=single:1")
        page = response.get_data(as_text=True)
        self.assertIn("БАЗОВЫЙ · Демо · Городская кофейня", page)
        self.assertIn("ВАРИАНТ 1 · Демо · Студия керамики", page)
        self.assertIn("ВАРИАНТ 2 · Демо · Магазин растений", page)
        self.assertNotIn("ВАРИАНТ 3", page)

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
