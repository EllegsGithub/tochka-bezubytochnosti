"""Маршруты: SQLite хранит исходные сценарии, результаты считаются при показе."""
import sqlite3
import json
from decimal import Decimal, InvalidOperation
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from . import get_db
from .calculations import calculate, validate_form
from .business import portfolio

bp = Blueprint("main", __name__)


def init_db():
    db = get_db()
    db.execute("""CREATE TABLE IF NOT EXISTS scenarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        price TEXT NOT NULL,
        variable_cost TEXT NOT NULL,
        fixed_cost TEXT NOT NULL,
        plan INTEGER NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS portfolio_scenarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        products_json TEXT NOT NULL,
        fixed_cost TEXT NOT NULL,
        tax_mode TEXT NOT NULL,
        history_json TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""")
    db.commit()


def fetch_scenarios():
    init_db()
    return get_db().execute("SELECT * FROM scenarios ORDER BY id DESC").fetchall()


def present(row):
    item = dict(row)
    item["result"] = calculate(item["price"], item["variable_cost"], item["fixed_cost"], item["plan"])
    return item


@bp.route("/", methods=["GET", "POST"])
def index():
    errors, values = {}, {}
    if request.method == "POST":
        values, errors = validate_form(request.form)
        if not errors:
            init_db()
            db = get_db()
            db.execute("INSERT INTO scenarios(name, price, variable_cost, fixed_cost, plan) VALUES (?, ?, ?, ?, ?)",
                       (values["name"], values["price"], values["variable_cost"], values["fixed_cost"], int(DecimalSafe(values["plan"]))))
            db.commit()
            flash("Сценарий сохранён. Результаты рассчитаны.", "success")
            return redirect(url_for("main.index"))
    scenarios = [present(row) for row in fetch_scenarios()]
    # В hero показываем самый прибыльный сценарий, чтобы дашборд сразу был содержательным.
    hero_scenario = max(scenarios, key=lambda item: item["result"]["profit"], default=None)
    return render_template("index.html", scenarios=scenarios, hero_scenario=hero_scenario, errors=errors, values=values)


def DecimalSafe(value):
    """Конвертация уже проверенного целого количества в int."""
    return int(value)


@bp.post("/scenario/<int:scenario_id>/delete")
def delete_scenario(scenario_id):
    db = get_db()
    db.execute("DELETE FROM scenarios WHERE id = ?", (scenario_id,))
    db.commit()
    flash("Сценарий удалён.", "success")
    return redirect(url_for("main.index"))


@bp.post("/demo")
def load_demo():
    """Добавляет вымышленные примеры по явному действию пользователя."""
    examples = [
        ("Учебная кофейня «Лист»", "1000", "600", "80000", 250),
        ("Учебная мастерская «Форма»", "500", "300", "50000", 150),
        ("Учебная лавка «Эксперимент»", "400", "450", "20000", 100),
    ]
    init_db()
    db = get_db()
    for row in examples:
        exists = db.execute("SELECT 1 FROM scenarios WHERE name=? AND price=? AND variable_cost=? AND fixed_cost=? AND plan=?", row).fetchone()
        if not exists:
            db.execute("INSERT INTO scenarios(name, price, variable_cost, fixed_cost, plan) VALUES (?, ?, ?, ?, ?)", row)
    db.commit()
    flash("Добавлены три вымышленных учебных сценария.", "success")
    return redirect(url_for("main.index"))


@bp.get("/compare")
def compare():
    # Обе формы сценариев приводятся к единой структуре для сравнительной таблицы.
    all_scenarios = []
    for row in fetch_scenarios():
        item = present(row)
        item["key"] = f"single:{item['id']}"
        item["kind"] = "Один продукт"
        all_scenarios.append(item)
    init_db()
    for row in get_db().execute("SELECT * FROM portfolio_scenarios ORDER BY id DESC").fetchall():
        products = [{**item, "price": Decimal(item["price"]), "cost": Decimal(item["cost"]), "plan": Decimal(item["plan"])} for item in json.loads(row["products_json"])]
        result = portfolio(products, row["fixed_cost"], row["tax_mode"], json.loads(row["history_json"]))
        units = sum((p["plan"] for p in products), Decimal(0))
        avg_price = result["revenue"] / units if units else Decimal(0)
        avg_cost = result["variable"] / units if units else Decimal(0)
        break_even = result["break_even_revenue"]
        result.update({"margin": (result["contribution"] / units if units else Decimal(0)),
                       "whole_units": result["break_even_whole"], "profit": result["profit_before_tax"],
                       "safety": (result["revenue"] - break_even if break_even is not None else None),
                       "safety_percent": ((result["revenue"] - break_even) / result["revenue"] * 100 if break_even is not None and result["revenue"] else None)})
        all_scenarios.append({"id": row["id"], "key": f"portfolio:{row['id']}", "kind": "Ассортимент",
                              "name": row["name"], "price": avg_price, "variable_cost": avg_cost,
                              "fixed_cost": Decimal(row["fixed_cost"]), "plan": units, "result": result})
    # Если пользователь выбрал модели, сохраняем этот порядок: базовая, вариант 1, вариант 2.
    selected_base = request.args.get("base", "")
    selected_alternatives = request.args.getlist("alternative")
    by_key = {item["key"]: item for item in all_scenarios}
    if selected_base in by_key:
        # Базу задаёт отдельная radio-кнопка; рядом можно выбрать максимум две альтернативы.
        alternative_keys = [key for key in dict.fromkeys(selected_alternatives) if key in by_key and key != selected_base][:2]
        scenarios = [by_key[selected_base], *(by_key[key] for key in alternative_keys)]
    else:
        scenarios = all_scenarios[:3]
    return render_template("compare.html", scenarios=scenarios, all_scenarios=all_scenarios)


@bp.route("/business", methods=["GET", "POST"])
def business_planner():
    """Сохраняет и показывает многопродуктовые бизнес-сценарии."""
    init_db()
    db = get_db()
    error = None
    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()
            if not name or len(name) > 100:
                raise ValueError("Добавьте короткое название сценария.")
            fixed = Decimal(request.form.get("fixed_cost", "").replace(",", "."))
            if not fixed.is_finite() or fixed < 0:
                raise ValueError("Постоянные затраты должны быть неотрицательными.")
            tax_mode = request.form.get("tax_mode", "revenue_6")
            if tax_mode not in {"revenue_6", "profit_15"}:
                raise ValueError("Выберите один из учебных режимов налога.")
            product_names = request.form.getlist("product_name")
            prices = request.form.getlist("product_price")
            costs = request.form.getlist("product_cost")
            plans = request.form.getlist("product_plan")
            if len(product_names) > 20:
                raise ValueError("В одной модели можно указать не больше 20 товаров или услуг.")
            products = []
            for item_name, price, cost, plan in zip(product_names, prices, costs, plans):
                if not item_name.strip():
                    continue
                p, c, q = (Decimal(v.replace(",", ".")) for v in (price, cost, plan))
                if not all(v.is_finite() for v in (p, c, q)) or p <= 0 or c < 0 or q < 0 or q != q.to_integral_value():
                    raise ValueError("У каждого товара цена должна быть больше нуля, затраты и план — неотрицательными, план целым.")
                products.append({"name": item_name.strip()[:100], "price": str(p), "cost": str(c), "plan": str(q)})
            if not products:
                raise ValueError("Добавьте хотя бы один товар.")
            history_raw = request.form.get("history", "").replace(";", ",").split(",")
            history = [str(Decimal(value.strip().replace(",", "."))) for value in history_raw if value.strip()]
            if len(history) > 12 or any(not Decimal(value).is_finite() or Decimal(value) < 0 for value in history):
                raise ValueError("История спроса: до 12 неотрицательных месячных значений.")
            db.execute("INSERT INTO portfolio_scenarios(name, products_json, fixed_cost, tax_mode, history_json) VALUES (?, ?, ?, ?, ?)",
                       (name, json.dumps(products, ensure_ascii=False), str(fixed), tax_mode, json.dumps(history)))
            db.commit()
            flash("Бизнес-сценарий сохранён.", "success")
            return redirect(url_for("main.business_planner"))
        except (ValueError, InvalidOperation, ArithmeticError) as exc:
            error = str(exc) or "Проверьте введённые числа."
    records = []
    for row in db.execute("SELECT * FROM portfolio_scenarios ORDER BY id DESC").fetchall():
        products = [{**item, "price": Decimal(item["price"]), "cost": Decimal(item["cost"]), "plan": Decimal(item["plan"])} for item in json.loads(row["products_json"])]
        result = portfolio(products, row["fixed_cost"], row["tax_mode"], json.loads(row["history_json"]))
        records.append({"id": row["id"], "name": row["name"], "products": products, "result": result})
    return render_template("business.html", records=records, error=error)


@bp.post("/business/demo")
def business_demo():
    """Идемпотентно добавляет три вымышленные бизнес-модели для показа."""
    init_db()
    db = get_db()
    examples = [
        ("Демо · Городская кофейня", [{"name":"Капучино","price":"320","cost":"105","plan":"900"},{"name":"Фильтр-кофе","price":"240","cost":"65","plan":"500"},{"name":"Круассан","price":"210","cost":"98","plan":"420"}], "185000", "revenue_6", [780, 820, 910, 880, 960, 1020]),
        ("Демо · Студия керамики", [{"name":"Кружка","price":"1800","cost":"620","plan":"80"},{"name":"Ваза","price":"3900","cost":"1450","plan":"35"},{"name":"Мастер-класс","price":"2600","cost":"700","plan":"24"}], "120000", "profit_15", [98, 105, 112, 130, 126, 145]),
        ("Демо · Магазин растений", [{"name":"Комнатные растения","price":"1250","cost":"510","plan":"160"},{"name":"Горшки","price":"690","cost":"260","plan":"120"},{"name":"Уход и пересадка","price":"1500","cost":"380","plan":"55"}], "98000", "revenue_6", [270, 288, 301, 295, 330, 348]),
    ]
    for name, products, fixed, tax_mode, history in examples:
        exists = db.execute("SELECT 1 FROM portfolio_scenarios WHERE name = ?", (name,)).fetchone()
        if not exists:
            db.execute("INSERT INTO portfolio_scenarios(name, products_json, fixed_cost, tax_mode, history_json) VALUES (?, ?, ?, ?, ?)",
                       (name, json.dumps(products, ensure_ascii=False), fixed, tax_mode, json.dumps(history)))
    db.commit()
    flash("Добавлены три вымышленные бизнес-модели с ассортиментом и историей спроса.", "success")
    return redirect(url_for("main.business_planner"))
