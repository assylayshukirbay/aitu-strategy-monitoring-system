"""One comparison policy for entry, dashboard and exports."""

from decimal import Decimal


def validate_value(kind, value, ceiling=None):
    if value is None:
        return True
    if value < 0:
        return False
    if kind == "stage":
        return value in (0, 1, 2)
    if kind == "count":
        return value == int(value)
    return ceiling is None or value <= ceiling


def outcome(kind, direction, target, actual):
    if target is None:
        return "no_target"
    if actual is None:
        return "missing"
    if kind == "stage":
        return ("pending", "active", "done")[int(actual)]
    met = actual >= target if direction == "up" else actual <= target
    return "met" if met else "miss"


def display(kind, v, ru=False):
    if v is None:
        return "—"
    if kind == "stage":
        return (
            ["Не начато", "В работе", "Завершено"]
            if ru
            else ["Not started", "In progress", "Completed"]
        )[int(v)]
    return format(Decimal(v).normalize(), "f") + ("%" if kind == "percent" else "")
