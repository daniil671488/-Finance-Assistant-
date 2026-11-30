from datetime import datetime


def add_expense(amount: float, category: str, date: str, description: str = "") -> dict:
    if amount <= 0:
        raise ValueError("Сумма расхода должна быть больше нуля")

    if not category or not category.strip():
        raise ValueError("Категория не может быть пустой")

    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("Дата должна быть в формате YYYY-MM-DD и являться реальной датой") from exc

    return {
        "amount": amount,
        "category": category,
        "date": date,
        "description": description
    }