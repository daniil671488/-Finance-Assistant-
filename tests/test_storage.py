from app.storage import append_expense, load_expenses

def test_append_expense(tmp_path):
    path = tmp_path / "expenses.json"
    expense = {"amount": 500.0, "category": "Еда", "date": "2026-12-01", "description": "Обед"}
    append_expense(expense, path)
    assert load_expenses(path) == [expense]