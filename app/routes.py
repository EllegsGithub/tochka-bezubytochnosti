"""Маршруты: SQLite хранит исходные сценарии, результаты считаются при показе."""
import sqlite3
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from . import get_db
from .calculations import calculate, validate_form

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
    return render_template("index.html", scenarios=scenarios, errors=errors, values=values)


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


@bp.get("/compare")
def compare():
    scenarios = [present(row) for row in fetch_scenarios()[:3]]
    return render_template("compare.html", scenarios=scenarios)
