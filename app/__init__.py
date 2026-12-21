"""Фабрика Flask-приложения и настройка SQLite."""
from pathlib import Path
import hmac
from decimal import Decimal
import os
import secrets
import sqlite3
import time
from collections import defaultdict, deque
from flask import Flask, abort, current_app, g, request, session


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-this"),
        DATABASE=os.environ.get("DATABASE", str(Path(app.instance_path) / "scenarios.sqlite3")),
        MAX_CONTENT_LENGTH=16 * 1024,
        RATE_LIMIT_PER_MINUTE=90,
        GLOBAL_RATE_LIMIT_PER_MINUTE=300,
    )
    if test_config:
        app.config.update(test_config)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    # Ограничитель в памяти подходит учебному серверу в одном процессе.
    # Он не заменяет сетевую защиту от распределённых атак на публичный сайт.
    recent_requests = defaultdict(deque)
    global_requests = deque()

    @app.context_processor
    def csrf_context():
        # Случайный токен хранится в подписанной Flask-сессии.
        token = session.setdefault("csrf_token", secrets.token_urlsafe(32))
        return {"csrf_token": lambda: token}

    @app.before_request
    def limit_requests():
        # Не считаем CSS и JS: они создаются браузером при загрузке страницы.
        if request.endpoint == "static":
            return None
        now = time.monotonic()
        cutoff = now - 60
        ip = request.remote_addr or "unknown"
        own = recent_requests[ip]
        while own and own[0] <= cutoff:
            own.popleft()
        while global_requests and global_requests[0] <= cutoff:
            global_requests.popleft()
        if len(own) >= app.config["RATE_LIMIT_PER_MINUTE"] or len(global_requests) >= app.config["GLOBAL_RATE_LIMIT_PER_MINUTE"]:
            return "Слишком много запросов. Подождите минуту и попробуйте снова.", 429, {"Retry-After": "60"}
        own.append(now)
        global_requests.append(now)
        # Убираем давно неактивные адреса, чтобы список клиентов не рос бесконечно.
        for address in list(recent_requests):
            if not recent_requests[address] or recent_requests[address][-1] <= cutoff:
                del recent_requests[address]
        return None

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

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response

    @app.template_filter("percentfmt")
    def percentfmt(value):
        if value is None:
            return "—"
        return f"{Decimal(str(value)):.2f}".replace(".", ",")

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
