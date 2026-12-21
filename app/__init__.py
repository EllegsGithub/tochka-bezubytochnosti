"""Фабрика Flask-приложения и настройка SQLite."""
from pathlib import Path
import hmac
from decimal import Decimal
import os
import secrets
import sqlite3
from flask import Flask, abort, current_app, g, request, session


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-this"),
        DATABASE=os.environ.get("DATABASE", str(Path(app.instance_path) / "scenarios.sqlite3")),
    )
    if test_config:
        app.config.update(test_config)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    @app.context_processor
    def csrf_context():
        # Случайный токен хранится в подписанной Flask-сессии.
        token = session.setdefault("csrf_token", secrets.token_urlsafe(32))
        return {"csrf_token": lambda: token}

    @app.before_request
    def validate_csrf():
        if request.method == "POST" and not app.config.get("WTF_CSRF_ENABLED") is False:
            expected = session.get("csrf_token", "")
            supplied = request.form.get("csrf_token", "")
            if not expected or not hmac.compare_digest(expected, supplied):
                abort(400, description="Не удалось проверить форму. Обновите страницу и попробуйте снова.")

    @app.template_filter("moneyfmt")
    def moneyfmt(value):
        return f"{Decimal(str(value)):,.2f}".replace(",", " ").replace(".", ",")

    @app.teardown_appcontext
    def close_db(_error=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    from .routes import bp
    app.register_blueprint(bp)
    return app


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db
