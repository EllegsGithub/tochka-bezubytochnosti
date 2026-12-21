"""Расчёты портфеля товаров, учебной налоговой оценки и прогноза продаж."""
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP

CENT = Decimal("0.01")


def portfolio(products, fixed_cost, tax_mode, history):
    """Считает сценарий с заданным ассортиментным миксом и историей спроса."""
    fixed = Decimal(str(fixed_cost))
    revenue = sum((p["price"] * p["plan"] for p in products), Decimal(0))
    variable = sum((p["cost"] * p["plan"] for p in products), Decimal(0))
    contribution = revenue - variable
    profit_before_tax = contribution - fixed
    total_units = sum((p["plan"] for p in products), Decimal(0))
    unit_margin = contribution / total_units if total_units else Decimal(0)
    break_even_units = (fixed / unit_margin) if unit_margin > 0 else None
    break_even_revenue = (break_even_units * revenue / total_units) if break_even_units is not None and total_units else None
    tax_rate = Decimal("0.06") if tax_mode == "revenue_6" else Decimal("0.15")
    tax_base = revenue if tax_mode == "revenue_6" else max(profit_before_tax, Decimal(0))
    tax = tax_base * tax_rate
    after_tax = profit_before_tax - tax
    normalized_history = [Decimal(str(value)) for value in history]
    forecast = sum(normalized_history, Decimal(0)) / len(normalized_history) if normalized_history else None
    forecast_profit = unit_margin * forecast - fixed if forecast is not None else None
    return {
        "revenue": revenue.quantize(CENT, rounding=ROUND_HALF_UP),
        "variable": variable.quantize(CENT, rounding=ROUND_HALF_UP),
        "contribution": contribution.quantize(CENT, rounding=ROUND_HALF_UP),
        "profit_before_tax": profit_before_tax.quantize(CENT, rounding=ROUND_HALF_UP),
        "tax": tax.quantize(CENT, rounding=ROUND_HALF_UP),
        "after_tax": after_tax.quantize(CENT, rounding=ROUND_HALF_UP),
        "break_even_units": break_even_units.quantize(CENT, rounding=ROUND_HALF_UP) if break_even_units is not None else None,
        "break_even_whole": int(break_even_units.to_integral_value(rounding=ROUND_CEILING)) if break_even_units is not None else None,
        "break_even_revenue": break_even_revenue.quantize(CENT, rounding=ROUND_HALF_UP) if break_even_revenue is not None else None,
        "forecast": forecast.quantize(CENT, rounding=ROUND_HALF_UP) if forecast is not None else None,
        "forecast_profit": forecast_profit.quantize(CENT, rounding=ROUND_HALF_UP) if forecast_profit is not None else None,
        "tax_label": "6% от выручки (учебный режим)" if tax_mode == "revenue_6" else "15% от положительной прибыли (учебный режим)",
    }
