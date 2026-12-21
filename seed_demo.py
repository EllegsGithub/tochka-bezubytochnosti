"""Добавляет три вымышленных учебных примера, не создавая повторов."""
from app import create_app, get_db
from app.routes import init_db

app = create_app()
examples = [
    ("Учебная кофейня «Лист»", "1000", "600", "80000", 250),
    ("Учебная мастерская «Форма»", "500", "300", "50000", 150),
    ("Учебная лавка «Эксперимент»", "400", "450", "20000", 100),
]
with app.app_context():
    init_db()
    db = get_db()
    for row in examples:
        # Сверяемся по всем параметрам, чтобы повтор команды не создавал дубли.
        exists = db.execute("SELECT 1 FROM scenarios WHERE name=? AND price=? AND variable_cost=? AND fixed_cost=? AND plan=?", row).fetchone()
        if not exists:
            db.execute("INSERT INTO scenarios(name, price, variable_cost, fixed_cost, plan) VALUES (?, ?, ?, ?, ?)", row)
    db.commit()
    print("Учебные примеры добавлены (повторный запуск безопасен).")
