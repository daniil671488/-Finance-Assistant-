import sys
from app.logic import add_expense, calculate_statistics, get_top_category
from app.storage import append_expense, load_expenses

def main():
    if len(sys.argv) < 2:
        print("Использование: python main.py add <сумма> <категория> YYYY-MM-DD ИЛИ python main.py stats")
        return 2

    command = sys.argv[1]

    if command == "add":
        if len(sys.argv) < 5:
            print("Ошибка: Недостаточно аргументов")
            return 2
        try:
            amount = float(sys.argv[2])
            category = sys.argv[3]
            date = sys.argv[4]
            description = sys.argv[5] if len(sys.argv) > 5 else ""
        except ValueError:
            print("Ошибка: Сумма должна быть числом")
            return 1
        try:
            expense = add_expense(amount, category, date, description)
        except ValueError as exc:
            print(f"Ошибка: {exc}")
            return 1
        append_expense(expense)
        print(f"Успешно добавлен расход {expense['amount']} руб. в категорию '{expense['category']}'.")
        return 0

    elif command == "stats":
        expenses = load_expenses()
        if not expenses:
            print("Список расходов пуст.")
            return 0
        stats = calculate_statistics(expenses)
        top_cat = get_top_category(expenses)
        print(f"Общая сумма расходов: {stats['total']} руб.")
        for cat, data in stats["categories"].items():
            print(f"  - {cat}: {data['sum']} руб. ({data['percent']}%)")
        print(f"Больше всего потрачено на: {top_cat}")
        return 0
    else:
        print(f"Неизвестная команда: {command}")
        return 2

if __name__ == "__main__":
    sys.exit(main())
from bot import bot

if __name__ == "__main__":
    print("Запуск Финансового помощника...")
    bot.polling(none_stop=True)