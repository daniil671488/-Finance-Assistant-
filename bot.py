import telebot
from telebot import types
from pathlib import Path
from datetime import datetime
from config import BOT_TOKEN
from app.logic import add_expense, calculate_statistics, get_top_category
from app.storage import append_expense, load_expenses, delete_expense, update_record

bot = telebot.TeleBot(BOT_TOKEN)

MONTHS = {
    "01": "Январь", "02": "Февраль", "03": "Март", "04": "Апрель",
    "05": "Май", "06": "Июнь", "07": "Июль", "08": "Август",
    "09": "Сентябрь", "10": "Октябрь", "11": "Ноябрь", "12": "Декабрь"
}


# --- КЛАВИАТУРА ---
def get_main_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("➕ Добавить расход"), types.KeyboardButton("💵 Добавить доход"))
    markup.add(types.KeyboardButton("📊 Статистика"), types.KeyboardButton("🔍 Мои категории"))
    markup.add(types.KeyboardButton("✏️ Редактировать"), types.KeyboardButton("🗑 Удалить"))
    return markup


# --- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ---
def get_user_records(message_or_call):
    user_id = message_or_call.from_user.id
    return load_expenses(Path(f"data/expenses_{user_id}.json"))


def format_date(date_str):
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").strftime("%d.%m.%Y")
    except:
        return date_str


@bot.message_handler(commands=['start'])
def start_message(message):
    text = "Привет! Я твой Финансовый помощник. 💰\nВыбери действие на клавиатуре ниже:"
    bot.send_message(message.chat.id, text, reply_markup=get_main_keyboard())


# ==========================================
# --- ДОБАВЛЕНИЕ РАСХОДА / ДОХОДА ---
# ==========================================
@bot.message_handler(func=lambda message: message.text in ["➕ Добавить расход", "💵 Добавить доход"])
def ask_amount(message):
    rec_type = "expense" if "расход" in message.text else "income"
    word = "расхода" if rec_type == "expense" else "дохода"
    msg = bot.send_message(message.chat.id, f"Введите сумму {word} (только цифры):",
                           reply_markup=types.ReplyKeyboardRemove())
    bot.register_next_step_handler(msg, process_amount_step, rec_type)


def process_amount_step(message, rec_type):
    try:
        amount = float(message.text)
        if amount <= 0: raise ValueError
    except ValueError:
        msg = bot.send_message(message.chat.id, "❌ Ошибка. Введите корректную сумму (например, 500):")
        bot.register_next_step_handler(msg, process_amount_step, rec_type)
        return

    # ИЗМЕНЕНИЕ: Если это доход, пропускаем шаг ввода категории
    if rec_type == "income":
        msg = bot.send_message(message.chat.id, "Введите дату в формате ДД.ММ.ГГГГ (например, 01.12.2026):")
        bot.register_next_step_handler(msg, process_date_step, amount, "Доход", rec_type)
    else:
        msg = bot.send_message(message.chat.id, "Введите категорию (например, Еда, Транспорт):")
        bot.register_next_step_handler(msg, process_category_step, amount, rec_type)


def process_category_step(message, amount, rec_type):
    category = message.text.strip()
    if not category:
        msg = bot.send_message(message.chat.id, "❌ Категория не может быть пустой. Введите категорию:")
        bot.register_next_step_handler(msg, process_category_step, amount, rec_type)
        return
    msg = bot.send_message(message.chat.id, "Введите дату в формате ДД.ММ.ГГГГ (например, 01.12.2026):")
    bot.register_next_step_handler(msg, process_date_step, amount, category, rec_type)


def process_date_step(message, amount, category, rec_type):
    date_input = message.text.strip()
    try:
        date_obj = datetime.strptime(date_input, "%d.%m.%Y")
        date_for_logic = date_obj.strftime("%Y-%m-%d")

        record = add_expense(amount, category, date_for_logic, "")
        record["type"] = rec_type

        user_file = Path(f"data/expenses_{message.from_user.id}.json")
        append_expense(record, user_file)

        pretty_date = date_obj.strftime("%d.%m.%Y")
        action = "добавлен расход" if rec_type == "expense" else "добавлен доход"
        bot.send_message(message.chat.id, f"✅ Успешно {action}: {amount} руб. на дату {pretty_date}.",
                         reply_markup=get_main_keyboard())
    except ValueError:
        msg = bot.send_message(message.chat.id,
                               "❌ Ошибка: Неверный формат или несуществующая дата.\nВведите снова (ДД.ММ.ГГГГ):")
        bot.register_next_step_handler(msg, process_date_step, amount, category, rec_type)


# ==========================================
# --- СТАТИСТИКА ---
# ==========================================
@bot.message_handler(func=lambda message: message.text == "📊 Статистика")
def handle_stats_menu(message):
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("📅 За всё время", callback_data="stats_all"),
        types.InlineKeyboardButton("📆 Выбрать год", callback_data="stats_choose_year"),
        types.InlineKeyboardButton("🗓 Выбрать месяц", callback_data="stats_choose_month")
    )
    bot.send_message(message.chat.id, "Выберите период:", reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data == 'stats_all')
def show_stats_all(call):
    records = get_user_records(call)
    exp = [e for e in records if e.get("type", "expense") == "expense"]
    inc = [e for e in records if e.get("type") == "income"]

    total_inc = sum(e['amount'] for e in inc)
    total_exp = sum(e['amount'] for e in exp)
    balance = total_inc - total_exp

    text = "📊 <b>Статистика за всё время</b>\n\n"
    text += f"💵 <b>Доходы:</b> {total_inc} руб.\n"
    text += f"💸 <b>Расходы:</b> {total_exp} руб.\n"
    text += f"⚖️ <b>Баланс:</b> {balance} руб.\n\n"

    if exp:
        stats = calculate_statistics(exp)
        top_cat = get_top_category(exp)
        text += "📂 <b>Траты по категориям:</b>\n"
        for cat, data in stats["categories"].items():
            text += f"▪️ {cat}: {data['sum']} руб. ({data['percent']}%)\n"
        text += f"\n🔥 <b>Больше всего потрачено на:</b> {top_cat}"

    markup = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("⬅️ Назад", callback_data="stats_menu"))
    try:
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode='HTML',
                              reply_markup=markup)
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data == 'stats_choose_year')
def choose_year(call):
    records = get_user_records(call)
    years = sorted(list(set(e['date'][:4] for e in records)), reverse=True)
    if not years: return bot.answer_callback_query(call.id, "Нет записей.")
    markup = types.InlineKeyboardMarkup(row_width=2)
    for y in years: markup.add(types.InlineKeyboardButton(f"{y} год", callback_data=f"stats_year_{y}"))
    markup.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="stats_menu"))
    try:
        bot.edit_message_text("Выберите год:", call.message.chat.id, call.message.message_id, reply_markup=markup)
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data.startswith('stats_year_'))
def show_stats_year(call):
    year = call.data.split('_')[2]
    records = get_user_records(call)
    exp = [e for e in records if e.get("type", "expense") == "expense" and e['date'].startswith(year)]
    inc = [e for e in records if e.get("type") == "income" and e['date'].startswith(year)]

    total_inc = sum(e['amount'] for e in inc)
    total_exp = sum(e['amount'] for e in exp)

    text = f"📊 <b>Статистика за {year} год</b>\n\n"
    text += f"💵 <b>Доходы:</b> {total_inc} руб.\n"
    text += f"💸 <b>Расходы:</b> {total_exp} руб.\n"
    text += f"⚖️ <b>Баланс:</b> {total_inc - total_exp} руб.\n\n"

    if exp:
        stats = calculate_statistics(exp)
        for cat, data in stats["categories"].items():
            text += f"▪️ {cat}: {data['sum']} руб. ({data['percent']}%)\n"

    markup = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("⬅️ Назад", callback_data="stats_choose_year"))
    try:
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode='HTML',
                              reply_markup=markup)
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data == 'stats_choose_month')
def choose_month_year(call):
    records = get_user_records(call)
    years = sorted(list(set(e['date'][:4] for e in records)), reverse=True)
    if not years: return bot.answer_callback_query(call.id, "Нет записей.")
    markup = types.InlineKeyboardMarkup(row_width=2)
    for y in years: markup.add(types.InlineKeyboardButton(f"{y} год", callback_data=f"stats_monthyear_{y}"))
    markup.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="stats_menu"))
    try:
        bot.edit_message_text("Выберите год:", call.message.chat.id, call.message.message_id, reply_markup=markup)
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data.startswith('stats_monthyear_'))
def choose_month(call):
    year = call.data.split('_')[2]
    records = get_user_records(call)
    filtered = [e for e in records if e['date'].startswith(year)]
    months = sorted(list(set(e['date'][5:7] for e in filtered)))
    if not months: return bot.answer_callback_query(call.id, "Нет записей.")
    markup = types.InlineKeyboardMarkup(row_width=2)
    for m in months: markup.add(types.InlineKeyboardButton(MONTHS[m], callback_data=f"stats_month_{year}_{m}"))
    markup.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="stats_choose_month"))
    try:
        bot.edit_message_text(f"Выберите месяц за {year}:", call.message.chat.id, call.message.message_id,
                              reply_markup=markup)
    except:
        pass


@bot.callback_query_handler(
    func=lambda call: call.data.startswith('stats_month_') and call.data != 'stats_choose_month')
def show_stats_month(call):
    parts = call.data.split('_')
    year, month = parts[2], parts[3]
    records = get_user_records(call)
    exp = [e for e in records if e.get("type", "expense") == "expense" and e['date'].startswith(f"{year}-{month}")]
    inc = [e for e in records if e.get("type") == "income" and e['date'].startswith(f"{year}-{month}")]

    total_inc = sum(e['amount'] for e in inc)
    total_exp = sum(e['amount'] for e in exp)

    text = f"📊 <b>Статистика за {MONTHS[month]} {year}</b>\n\n"
    text += f"💵 <b>Доходы:</b> {total_inc} руб.\n"
    text += f"💸 <b>Расходы:</b> {total_exp} руб.\n"
    text += f"⚖️ <b>Баланс:</b> {total_inc - total_exp} руб.\n\n"

    if exp:
        stats = calculate_statistics(exp)
        for cat, data in stats["categories"].items():
            text += f"▪️ {cat}: {data['sum']} руб. ({data['percent']}%)\n"

    markup = types.InlineKeyboardMarkup().add(
        types.InlineKeyboardButton("⬅️ Назад", callback_data=f"stats_monthyear_{year}"))
    try:
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode='HTML',
                              reply_markup=markup)
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data == 'stats_menu')
def back_to_stats_menu(call):
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("📅 За всё время", callback_data="stats_all"),
        types.InlineKeyboardButton("📆 Выбрать год", callback_data="stats_choose_year"),
        types.InlineKeyboardButton("🗓 Выбрать месяц", callback_data="stats_choose_month")
    )
    try:
        bot.edit_message_text("Выберите период:", call.message.chat.id, call.message.message_id, reply_markup=markup)
    except:
        pass


# ==========================================
# --- РЕДАКТИРОВАНИЕ ---
# ==========================================
@bot.message_handler(func=lambda message: message.text == "✏️ Редактировать")
def edit_menu(message):
    records = get_user_records(message)
    if not records:
        bot.send_message(message.chat.id, "📭 У вас нет записей.", reply_markup=get_main_keyboard())
        return

    categories = sorted(list(set(exp["category"] for exp in records)))
    markup = types.InlineKeyboardMarkup(row_width=2)
    for cat in categories:
        markup.add(types.InlineKeyboardButton(text=cat, callback_data=f"edt_cat|{cat}"))
    markup.add(types.InlineKeyboardButton("⬅️ Отмена", callback_data="edt_cancel"))

    bot.send_message(message.chat.id, "1️⃣ Выберите категорию для редактирования:", reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data.startswith('edt_cat|'))
def edit_choose_year(call):
    cat = call.data.split('|')[1]
    records = get_user_records(call)
    filtered = [e for e in records if e['category'] == cat]
    years = sorted(list(set(e['date'][:4] for e in filtered)), reverse=True)

    markup = types.InlineKeyboardMarkup(row_width=2)
    for y in years:
        markup.add(types.InlineKeyboardButton(f"{y} год", callback_data=f"edt_year|{cat}|{y}"))
    markup.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="edt_main"))
    try:
        bot.edit_message_text(f"2️⃣ <b>{cat}</b>. Выберите год:", call.message.chat.id, call.message.message_id,
                              parse_mode='HTML', reply_markup=markup)
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data.startswith('edt_year|'))
def edit_choose_month(call):
    parts = call.data.split('|')
    cat, year = parts[1], parts[2]
    records = get_user_records(call)
    filtered = [e for e in records if e['category'] == cat and e['date'].startswith(year)]
    months = sorted(list(set(e['date'][5:7] for e in filtered)))

    markup = types.InlineKeyboardMarkup(row_width=2)
    for m in months:
        markup.add(types.InlineKeyboardButton(MONTHS[m], callback_data=f"edt_month|{cat}|{year}|{m}"))
    markup.add(types.InlineKeyboardButton("⬅️ Назад", callback_data=f"edt_cat|{cat}"))
    try:
        bot.edit_message_text(f"3️⃣ {cat} за {year}. Выберите месяц:", call.message.chat.id, call.message.message_id,
                              reply_markup=markup)
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data.startswith('edt_month|'))
def edit_choose_day(call):
    parts = call.data.split('|')
    cat, year, month = parts[1], parts[2], parts[3]
    records = get_user_records(call)

    filtered = [(i, e) for i, e in enumerate(records) if
                e['category'] == cat and e['date'].startswith(f"{year}-{month}")]
    filtered.sort(key=lambda x: x[1]['date'])

    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, exp in filtered:
        btn_text = f"📅 {format_date(exp['date'])} — {exp['amount']} руб."
        markup.add(types.InlineKeyboardButton(text=btn_text, callback_data=f"edt_item|{idx}"))
    markup.add(types.InlineKeyboardButton("⬅️ Назад", callback_data=f"edt_year|{cat}|{year}"))
    try:
        bot.edit_message_text(f"4️⃣ Записи за {MONTHS[month]} {year} ({cat}):", call.message.chat.id,
                              call.message.message_id, reply_markup=markup)
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data.startswith('edt_item|'))
def edit_item_menu(call):
    idx = int(call.data.split('|')[1])
    records = get_user_records(call)
    if not (0 <= idx < len(records)): return bot.answer_callback_query(call.id, "Запись не найдена.")

    rec = records[idx]
    text = f"Выбрана запись:\n📅 {format_date(rec['date'])}\n💰 {rec['amount']} руб.\n📂 {rec['category']}\n\nЧто хотите изменить?"

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("💰 Сумму", callback_data=f"edt_field|{idx}|amount"),
        types.InlineKeyboardButton("📅 Дату", callback_data=f"edt_field|{idx}|date"),
        types.InlineKeyboardButton("⬅️ Отмена", callback_data="edt_cancel")
    )

    # Для доходов не предлагаем менять категорию
    if rec['category'] != "Доход":
        markup.add(types.InlineKeyboardButton("📂 Категорию", callback_data=f"edt_field|{idx}|category"))

    try:
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=markup)
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data.startswith('edt_field|'))
def edit_ask_value(call):
    parts = call.data.split('|')
    idx, field = int(parts[1]), parts[2]

    prompts = {
        "amount": "Введите новую сумму (например, 500):",
        "category": "Введите новую категорию (например, Еда):",
        "date": "Введите новую дату в формате ДД.ММ.ГГГГ (например, 01.12.2026):"
    }

    msg = bot.send_message(call.message.chat.id, prompts[field])
    bot.register_next_step_handler(msg, process_edit_value, idx, field)


def process_edit_value(message, idx, field):
    new_val = message.text.strip()
    records = get_user_records(message)
    rec = records[idx]

    try:
        if field == "amount":
            val = float(new_val)
            if val <= 0: raise ValueError
            rec['amount'] = val
        elif field == "category":
            if not new_val: raise ValueError
            rec['category'] = new_val
        elif field == "date":
            date_obj = datetime.strptime(new_val, "%d.%m.%Y")
            rec['date'] = date_obj.strftime("%Y-%m-%d")

        user_file = Path(f"data/expenses_{message.from_user.id}.json")
        update_record(idx, rec, user_file)

        bot.send_message(message.chat.id, "✅ Запись успешно изменена!", reply_markup=get_main_keyboard())
    except ValueError:
        msg = bot.send_message(message.chat.id, "❌ Неверный формат. Попробуйте снова.")
        bot.register_next_step_handler(msg, process_edit_value, idx, field)


@bot.callback_query_handler(func=lambda call: call.data == 'edt_main')
def back_to_edit_main(call):
    records = get_user_records(call)
    categories = sorted(list(set(exp["category"] for exp in records)))
    markup = types.InlineKeyboardMarkup(row_width=2)
    for cat in categories:
        markup.add(types.InlineKeyboardButton(text=cat, callback_data=f"edt_cat|{cat}"))
    markup.add(types.InlineKeyboardButton("⬅️ Отмена", callback_data="edt_cancel"))
    try:
        bot.edit_message_text("1️⃣ Выберите категорию:", call.message.chat.id, call.message.message_id,
                              reply_markup=markup)
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data == 'edt_cancel')
def edit_cancel(call):
    try:
        bot.edit_message_text("Редактирование отменено.", call.message.chat.id, call.message.message_id)
    except:
        pass


# ==========================================
# --- УДАЛЕНИЕ ---
# ==========================================
@bot.message_handler(func=lambda message: message.text == "🗑 Удалить")
def delete_menu(message):
    records = get_user_records(message)
    if not records:
        bot.send_message(message.chat.id, "📭 У вас нет записей.", reply_markup=get_main_keyboard())
        return

    categories = sorted(list(set(exp["category"] for exp in records)))
    markup = types.InlineKeyboardMarkup(row_width=2)
    for cat in categories:
        markup.add(types.InlineKeyboardButton(text=cat, callback_data=f"del_cat|{cat}"))
    markup.add(types.InlineKeyboardButton("⬅️ Отмена", callback_data="del_cancel"))
    bot.send_message(message.chat.id, "1️⃣ Выберите категорию для удаления:", reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data.startswith('del_cat|'))
def delete_choose_year(call):
    cat = call.data.split('|')[1]
    records = get_user_records(call)
    filtered = [e for e in records if e['category'] == cat]
    years = sorted(list(set(e['date'][:4] for e in filtered)), reverse=True)
    markup = types.InlineKeyboardMarkup(row_width=2)
    for y in years: markup.add(types.InlineKeyboardButton(f"{y} год", callback_data=f"del_year|{cat}|{y}"))
    markup.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="del_main"))
    try:
        bot.edit_message_text(f"2️⃣ <b>{cat}</b>. Выберите год:", call.message.chat.id, call.message.message_id,
                              parse_mode='HTML', reply_markup=markup)
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data.startswith('del_year|'))
def delete_choose_month(call):
    parts = call.data.split('|')
    cat, year = parts[1], parts[2]
    records = get_user_records(call)
    filtered = [e for e in records if e['category'] == cat and e['date'].startswith(year)]
    months = sorted(list(set(e['date'][5:7] for e in filtered)))
    markup = types.InlineKeyboardMarkup(row_width=2)
    for m in months: markup.add(types.InlineKeyboardButton(MONTHS[m], callback_data=f"del_month|{cat}|{year}|{m}"))
    markup.add(types.InlineKeyboardButton("⬅️ Назад", callback_data=f"del_cat|{cat}"))
    try:
        bot.edit_message_text(f"3️⃣ {cat} за {year}. Выберите месяц:", call.message.chat.id, call.message.message_id,
                              reply_markup=markup)
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data.startswith('del_month|'))
def delete_choose_day(call):
    parts = call.data.split('|')
    cat, year, month = parts[1], parts[2], parts[3]
    records = get_user_records(call)
    filtered = [(i, e) for i, e in enumerate(records) if
                e['category'] == cat and e['date'].startswith(f"{year}-{month}")]
    filtered.sort(key=lambda x: x[1]['date'])
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, exp in filtered:
        markup.add(types.InlineKeyboardButton(text=f"📅 {format_date(exp['date'])} — {exp['amount']} руб.",
                                              callback_data=f"del_ask|{idx}"))
    markup.add(types.InlineKeyboardButton("⬅️ Назад", callback_data=f"del_year|{cat}|{year}"))
    try:
        bot.edit_message_text(f"4️⃣ Траты на <b>{MONTHS[month]} {year}</b> ({cat}):", call.message.chat.id,
                              call.message.message_id, parse_mode='HTML', reply_markup=markup)
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data.startswith('del_ask|'))
def delete_confirm(call):
    idx = int(call.data.split('|')[1])
    records = get_user_records(call)
    if 0 <= idx < len(records):
        exp = records[idx]
        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.add(
            types.InlineKeyboardButton("✅ Да, удалить", callback_data=f"del_do|{idx}"),
            types.InlineKeyboardButton("⬅️ Отмена", callback_data="del_cancel")
        )
        text = f"Удалить?\n\n📅 {format_date(exp['date'])}\n💰 {exp['amount']} руб.\n📂 {exp['category']}"
        try:
            bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=markup)
        except:
            pass
    else:
        bot.answer_callback_query(call.id, "Не найдено.")


@bot.callback_query_handler(func=lambda call: call.data.startswith('del_do|'))
def delete_execute(call):
    idx = int(call.data.split('|')[1])
    user_file = Path(f"data/expenses_{call.from_user.id}.json")
    if delete_expense(idx, user_file):
        try:
            bot.edit_message_text("✅ Успешно удалено!", call.message.chat.id, call.message.message_id)
        except:
            pass
    else:
        try:
            bot.edit_message_text("❌ Ошибка.", call.message.chat.id, call.message.message_id)
        except:
            pass


@bot.callback_query_handler(func=lambda call: call.data == 'del_main')
def back_to_delete_main(call):
    records = get_user_records(call)
    categories = sorted(list(set(exp["category"] for exp in records)))
    markup = types.InlineKeyboardMarkup(row_width=2)
    for cat in categories: markup.add(types.InlineKeyboardButton(text=cat, callback_data=f"del_cat|{cat}"))
    markup.add(types.InlineKeyboardButton("⬅️ Отмена", callback_data="del_cancel"))
    try:
        bot.edit_message_text("1️⃣ Выберите категорию:", call.message.chat.id, call.message.message_id,
                              reply_markup=markup)
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data == 'del_cancel')
def delete_cancel(call):
    try:
        bot.edit_message_text("Удаление отменено.", call.message.chat.id, call.message.message_id)
    except:
        pass


# ==========================================
# --- КАТЕГОРИИ (Просмотр) ---
# ==========================================
@bot.message_handler(func=lambda message: message.text == "🔍 Мои категории")
def show_categories(message):
    records = get_user_records(message)
    if not records: return bot.send_message(message.chat.id, "📭 У вас пока нет записей.",
                                            reply_markup=get_main_keyboard())
    categories = list(set(exp["category"] for exp in records))
    markup = types.InlineKeyboardMarkup(row_width=2)
    for cat in categories: markup.add(types.InlineKeyboardButton(text=cat, callback_data=f"cat_{cat}"))
    bot.send_message(message.chat.id, "Выберите категорию:", reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data.startswith('cat_'))
def show_category_details(call):
    category = call.data.split('cat_', 1)[1]
    records = get_user_records(call)
    cat_expenses = [e for e in records if e["category"] == category]
    total_in_cat = sum(e["amount"] for e in cat_expenses)

    text = f"📂 <b>Категория: {category}</b>\n💰 <b>Всего:</b> {total_in_cat} руб.\n\n📝 <b>История:</b>\n"
    cat_expenses.sort(key=lambda x: x['date'])

    for e in cat_expenses:
        icon = "💵" if e.get("type") == "income" else "💸"
        text += f"{icon} {format_date(e['date'])} — {e['amount']} руб.\n"

    markup = types.InlineKeyboardMarkup().add(
        types.InlineKeyboardButton("⬅️ Назад к категориям", callback_data="back_to_categories"))
    try:
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode='HTML',
                              reply_markup=markup)
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data == 'back_to_categories')
def back_to_categories(call):
    records = get_user_records(call)
    categories = list(set(exp["category"] for exp in records))
    markup = types.InlineKeyboardMarkup(row_width=2)
    for cat in categories: markup.add(types.InlineKeyboardButton(text=cat, callback_data=f"cat_{cat}"))
    try:
        bot.edit_message_text("Выберите категорию:", call.message.chat.id, call.message.message_id, reply_markup=markup)
    except:
        pass


@bot.message_handler(func=lambda message: True)
def echo_all(message):
    bot.send_message(message.chat.id, "Пожалуйста, пользуйтесь кнопками ниже.", reply_markup=get_main_keyboard())


print("Бот запущен... Иди в Telegram и напиши ему /start")
bot.polling(none_stop=True)