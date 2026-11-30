import pytest
from app.logic import add_expense
def test_valid_expense():
    result = add_expense(150.0, "Еда", "2026-12-01", "Обед")
    assert result == {
        "amount": 150.0,
        "category": "Еда",
        "date": "2026-12-01",
        "description": "Обед"
    }
@pytest.mark.parametrize(
    "amount, category, date, description",
    [
        (-50.0, "Транспорт", "2026-12-01", ""),     
        (100.0, "", "2026-12-01", ""),                 
        (100.0, "Еда", "2026-02-29", ""),              
        (100.0, "Еда", "01.12.2026", ""),              
    ]
)
def test_invalid_expense(amount, category, date, description):
    with pytest.raises(ValueError):
        add_expense(amount, category, date, description)
