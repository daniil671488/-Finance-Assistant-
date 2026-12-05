import json
from pathlib import Path

DATA_FILE = Path("data/expenses.json")

def load_expenses(path: Path = DATA_FILE) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))

def save_expenses(expenses: list[dict], path: Path = DATA_FILE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(expenses, ensure_ascii=False, indent=2), encoding="utf-8")

def append_expense(expense: dict, path: Path = DATA_FILE) -> None:
    expenses = load_expenses(path)
    expenses.append(expense)
    save_expenses(expenses, path)

def delete_expense(index: int, path: Path = DATA_FILE) -> bool:
    expenses = load_expenses(path)
    if 0 <= index < len(expenses):
        expenses.pop(index)
        save_expenses(expenses, path)
        return True
    return False

# НОВАЯ ФУНКЦИЯ: Обновление записи по индексу
def update_record(index: int, updated_record: dict, path: Path = DATA_FILE) -> bool:
    records = load_expenses(path)
    if 0 <= index < len(records):
        records[index] = updated_record
        save_expenses(records, path)
        return True
    return False