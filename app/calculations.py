"""Денежная математика без двоичных float и преждевременного округления."""
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP

CENT = Decimal("0.01")


def money(value):
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def calculate(price, variable_cost, fixed_cost, plan):
    p, v, f, q = map(Decimal, (str(price), str(variable_cost), str(fixed_cost), str(plan)))
    margin = p - v
    revenue = p * q
    profit = margin * q - f
    if margin > 0:
        exact_units = f / margin
        break_even_revenue = p * exact_units
        whole_units = int(exact_units.to_integral_value(rounding=ROUND_CEILING))
        safety = revenue - break_even_revenue
        safety_percent = safety / revenue * 100 if revenue > 0 else None
        status = "Есть точка безубыточности"
    elif f == 0:
        exact_units = Decimal(0) if margin > 0 else None
        break_even_revenue = Decimal(0) if margin > 0 else None
        whole_units = 0 if margin > 0 else None
        safety = revenue if margin > 0 else None
        safety_percent = safety / revenue * 100 if safety is not None and revenue > 0 else None
        status = ("Нулевая прибыль при любом объёме" if margin == 0 else "Точка безубыточности — 0 единиц" if margin > 0 else "Отрицательная маржа: продажа увеличивает убыток")
    else:
        exact_units = break_even_revenue = whole_units = safety = safety_percent = None
        status = "Конечной точки нет: цена не покрывает переменные затраты"
    return {
        "margin": money(margin), "revenue": money(revenue), "profit": money(profit),
        "exact_units": exact_units, "whole_units": whole_units,
        "break_even_revenue": money(break_even_revenue) if break_even_revenue is not None else None,
        "safety": money(safety) if safety is not None else None,
        "safety_percent": safety_percent.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if safety_percent is not None else None,
        "status": status,
    }


def validate_form(form):
    errors = {}
    values = {}
    name = form.get("name", "").strip()
    if not name:
        errors["name"] = "Введите название бизнеса."
    elif len(name) > 100:
        errors["name"] = "Название должно быть короче 101 символа."
    else:
        values["name"] = name
    for field, label, positive in [("price", "Цена", True), ("variable_cost", "Переменные затраты", False), ("fixed_cost", "Постоянные затраты", False), ("plan", "Плановый объём", False)]:
        raw = form.get(field, "").strip().replace(",", ".")
        try:
            number = Decimal(raw)
            if not number.is_finite():
                raise ValueError
            if number < 0 or (positive and number <= 0) or number > Decimal("999999999.99"):
                raise ValueError
            if field == "plan" and number > Decimal("1000000000"):
                raise ValueError
            if field == "plan" and number != number.to_integral_value():
                errors[field] = "Объём должен быть целым числом."
            elif number.as_tuple().exponent < -2:
                errors[field] = "Укажите не более двух знаков после запятой."
            else:
                values[field] = str(number)
        except (ValueError, ArithmeticError):
            errors[field] = f"{label}: {'укажите значение больше нуля' if positive else 'укажите неотрицательное число'} (не более двух знаков после запятой)."
    return values, errors
