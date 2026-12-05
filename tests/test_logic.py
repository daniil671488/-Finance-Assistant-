import pytest
from app.logic import add_expense, calculate_statistics, get_top_category

def test_valid_expense():
    result = add_expense(150.0, "Еда", "2026-12-01", "Обед")
    assert result == {"amount": 150.0, "category": "Еда", "date": "2026-12-01", "description": "Обед"}

@pytest.mark.parametrize(
    "amount, category, date, description",
    [(-50.0, "Транспорт", "2026-12-01", ""), (100.0, "", "2026-12-01", ""), (100.0, "Еда", "2026-02-29", "")]
)
def test_invalid_expense(amount, category, date, description):
    with pytest.raises(ValueError):
        add_expense(amount, category, date, description)

def test_calculate_statistics():
    expenses = [{"amount": 500.0, "category": "Еда"}, {"amount": 1000.0, "category": "Транспорт"}]
    stats = calculate_statistics(expenses)
    assert stats["total"] == 1500.0
    assert stats["categories"]["Еда"]["percent"] == 33.3

def test_get_top_category():
    expenses = [{"amount": 500.0, "category": "Еда"}, {"amount": 1000.0, "category": "Транспорт"}]
    assert get_top_category(expenses) == "Транспорт"
    assert get_top_category([]) is None