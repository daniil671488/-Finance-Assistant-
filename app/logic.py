from datetime import datetime

def add_expense(amount: float, category: str, date: str, description: str = "") -> dict:
    if amount <= 0:
        raise ValueError("Сумма расхода должна быть больше нуля")
    if not category or not category.strip():
        raise ValueError("Категория не может быть пустой")
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("Дата должна быть в формате YYYY-MM-DD") from exc
    return {"amount": amount, "category": category, "date": date, "description": description}

def calculate_statistics(expenses: list[dict]) -> dict:
    if not expenses:
        return {"total": 0.0, "categories": {}}
    total = sum(exp["amount"] for exp in expenses)
    categories = {}
    for exp in expenses:
        cat = exp["category"]
        if cat not in categories:
            categories[cat] = {"sum": 0.0, "percent": 0.0}
        categories[cat]["sum"] += exp["amount"]
    for cat, data in categories.items():
        if total > 0:
            data["percent"] = round((data["sum"] / total) * 100, 1)
    return {"total": total, "categories": categories}

def get_top_category(expenses: list[dict]) -> str | None:
    if not expenses:
        return None
    category_sums = {}
    for exp in expenses:
        cat = exp["category"]
        category_sums[cat] = category_sums.get(cat, 0.0) + exp["amount"]
    return max(category_sums, key=category_sums.get)