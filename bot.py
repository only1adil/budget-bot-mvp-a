import logging
from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from telegram.constants import ParseMode
from telegram.error import TelegramError

from config import BOT_TOKEN, DATABASE_NAME, EXPENSE_CATEGORIES, INCOME_CATEGORIES, WEBHOOK_URL, WEBHOOK_PATH, WEBHOOK_SECRET, PORT
from database import BudgetDatabase
from reports import ReportGenerator, translate_category

def format_currency(amount): 
    """Форматирование валюты в казахстанском стиле (2 500,00)"""
    formatted = f"{amount:,.2f}"
    formatted = formatted.replace(",", " ")
    formatted = formatted.replace(".", ",")
    return formatted

# Мультиязычный словарь сообщений
MESSAGES = {
    'ru': {
        'start': """👋 Привет, {name}!

Я твой персональный помощник по управлению бюджетом! 💰

Что я умею:
• 📝 Записывать доходы и расходы
• 📊 Генерировать отчеты
• 💡 Давать рекомендации
• ⚠️ Следить за бюджетными лимитами

Используй /menu для доступа к основным функциям или /help для справки.
""",
        'choose_language': 'Выберите язык / Тілді таңдаңыз:',
        'main_menu': '🎯 *ГЛАВНОЕ МЕНЮ*\n\nВыберите действие:',
        'income': '💰 Добавить доход',
        'expense': '💸 Добавить расход',
        'report': '📊 Отчет',
        'transactions': '📝 История',
        'budget': '⚙️ Бюджет',
        'help': '❓ Помощь',
        'help_text': 'Справка по использованию бота...',
        'income_prompt': 'Введите сумму дохода:',
        'expense_prompt': 'Введите сумму расхода:',
        'income_added': '✅ Доход {amount} ₸ добавлен!',
        'expense_added': '✅ Расход {amount} ₸ добавлен!',
        'enter_valid_amount': '❌ Введите корректную сумму.',
        'format_error': '❌ Ошибка в формате. Попробуйте еще раз.',
        'unknown_format': '❓ Не понимаю формат. Используйте:\n• "500 продукты" - расход\n• "+1000 зарплата" - доход\n• /menu - меню',
        'budget_manage': '⚙️ УПРАВЛЕНИЕ БЮДЖЕТОМ...\n\nУ вас пока не настроены бюджетные лимиты.\nИспользуйте кнопки ниже:',
        'budget_set': "✅ Бюджет для '{category}' установлен: {amount} ₸",
        'your_budgets': '⚙️ ВАШИ БЮДЖЕТЫ:',
        'no_transactions': '📝 У вас пока нет транзакций.',
        'last_transactions': 'Последние {n} транзакций:',
        'weekly_report': 'Еженедельный отчет:',
        'enter_income_desc': 'Введите описание дохода:',
        'enter_expense_desc': 'Введите описание расхода:',
        'choose_language_error': 'Пожалуйста, выберите язык из предложенных вариантов.',
        'lang_switched_ru': 'Язык успешно переключен на русский 🇷🇺',
        'lang_switched_kk': 'Язык успешно переключен на казахский 🇰🇿',
        'choose_category': 'Выберите категорию:',
        'category': 'Категория',
        'description': 'Описание',
        'back_button': '🔙 Назад',
        'error': '❌ Произошла ошибка, попробуйте позже.'
    },
    'kk': {
        'start': """👋 Сәлем, {name}!

Мен сіздің жеке бюджеттік көмекшіңізбін! 💰

Міне, мен не істей алам:
• 📝 Кірістер мен шығыстарды жазу
• 📊 Есеп беру
• 💡 Ұсыныстар беру
• ⚠️ Бюджет шегін бақылау

Негізгі функцияларды /menu арқылы көріңіз немесе /help арқылы көмек алыңыз.
""",
        'choose_language': 'Выберите язык / Тілді таңдаңыз:',
        'main_menu': '🎯 *БАСТЫ МЕНЮ*\n\nНе істегіңіз келеді?',
        'income': '💰 Кіріс қосу',
        'expense': '💸 Шығыс қосу',
        'report': '📊 Есеп беру',
        'transactions': '📝 Транзакциялар тарихы',
        'budget': '⚙️ Бюджет',
        'help': '❓ Көмек',
        'help_text': 'Ботты қалай пайдалану керектігі туралы ақпарат...',
        'income_prompt': 'Кіріс сомасын енгізіңіз:',
        'expense_prompt': 'Шығыс сомасын енгізіңіз:',
        'income_added': '✅ {amount} ₸ кіріс қосылды!',
        'expense_added': '✅ {amount} ₸ шығыс қосылды!',
        'enter_valid_amount': '❌ Қате сома. Дұрыс соманы енгізіңіз.',
        'format_error': '❌ Формат дұрыс емес. Қайта енгізіп көріңіз.',
        'unknown_format': '❓ Енгізген форматты түсінбедім. Мысалы:\n• "500 азық-түлік" - шығыс\n• "+1000 жалақы" - кіріс\n• /menu - меню',
        'budget_manage': '⚙️ БЮДЖЕТТІ БАСҚАРУ...\n\nСізде әлі бюджет шектері орнатылмаған.\nТөмендегі батырмалар арқылы орнатыңыз:',
        'budget_set': "✅ '{category}' санаты үшін бюджет орнатылды: {amount} ₸",
        'your_budgets': '⚙️ СІЗДІҢ БЮДЖЕТТЕРІҢІЗ:',
        'no_transactions': '📝 Сізде әлі кіріс немесе шығыс транзакциялары жоқ.',
        'last_transactions': 'Соңғы {n} транзакциялар:',
        'weekly_report': 'Апталық есеп беру:',
        'enter_income_desc': 'Кіріс сипаттамасын енгізіңіз:',
        'enter_expense_desc': 'Шығыс сипаттамасын енгізіңіз:',
        'choose_language_error': 'Тізімнен тілді таңдап көріңіз.',
        'lang_switched_ru': 'Тіл сәтті орысшаға ауыстырылды 🇷🇺',
        'lang_switched_kk': 'Тіл сәтті қазақшаға ауыстырылды 🇰🇿',
        'choose_category': 'Санатты таңдаңыз:',
        'category': 'Санат',
        'description': 'Сипаттама',
        'back_button': '🔙 Артқа',
        'error': '❌ Бірдеңе дұрыс болмады. Кейінірек қайталап көріңіз.'
    }
}

user_states = {}
user_languages = {}  # user_id: 'ru' или 'kk'

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Инициализация базы данных и генератора отчетов
try:
    db = BudgetDatabase(DATABASE_NAME)
    report_generator = ReportGenerator(db)
except Exception as e:
    logger.error(f"Ошибка инициализации базы данных: {e}")
    raise

class BudgetBot:
    def __init__(self):
        self.application = Application.builder().token(BOT_TOKEN).build()
        self.setup_handlers()

    def setup_handlers(self):
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("menu", self.show_main_menu))
        self.application.add_handler(CommandHandler("language", self.language_command))
        self.application.add_handler(CommandHandler("income", self.add_income))
        self.application.add_handler(CommandHandler("expense", self.add_expense))
        self.application.add_handler(CommandHandler("report", self.show_report))
        self.application.add_handler(CommandHandler("transactions", self.show_transactions))
        self.application.add_handler(CommandHandler("budget", self.manage_budget))
        self.application.add_handler(CallbackQueryHandler(self.button_callback))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_text))

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            user = update.effective_user
            db.add_user(user.id, user.username, user.first_name)

            # Если язык не выбран — показать выбор на языке системы Telegram или нейтральный
            lang = user_languages.get(user.id)
            if not lang:
                system_lang = 'kk' if update.effective_user.language_code == 'kk' else 'ru'
                keyboard = ReplyKeyboardMarkup([["Русский", "Қазақша"]], one_time_keyboard=True, resize_keyboard=True)
                await update.message.reply_text(
                    MESSAGES[system_lang]['choose_language'],
                    reply_markup=keyboard
                )
                user_states[user.id] = 'choose_language'
                return

            welcome_text = MESSAGES[lang]['start'].format(name=user.first_name)
            await update.message.reply_text(welcome_text, parse_mode=ParseMode.MARKDOWN)
            await self.show_main_menu(update, context)
        except TelegramError as e:
            logger.error(f"Ошибка в start_command: {e}")
            lang = user_languages.get(update.effective_user.id, 'ru')
            await update.message.reply_text(MESSAGES[lang]['error'])

    async def language_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            user_id = update.effective_user.id
            system_lang = 'kk' if update.effective_user.language_code == 'kk' else 'ru'
            keyboard = ReplyKeyboardMarkup([["Русский", "Қазақша"]], one_time_keyboard=True, resize_keyboard=True)
            await update.message.reply_text(
                MESSAGES[system_lang]['choose_language'],
                reply_markup=keyboard
            )
            user_states[user_id] = 'choose_language'
        except TelegramError as e:
            logger.error(f"Ошибка в language_command: {e}")
            lang = user_languages.get(update.effective_user.id, 'ru')
            await update.message.reply_text(MESSAGES[lang]['error'])

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            user_id = update.effective_user.id
            lang = user_languages.get(user_id, 'ru')
            help_text = MESSAGES[lang]['help_text']
            await update.message.reply_text(help_text, parse_mode=ParseMode.MARKDOWN)
        except TelegramError as e:
            logger.error(f"Ошибка в help_command: {e}")
            lang = user_languages.get(update.effective_user.id, 'ru')
            await update.message.reply_text(MESSAGES[lang]['error'])

    async def show_main_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            user_id = update.effective_user.id
            lang = user_languages.get(user_id, 'ru')
            keyboard = [
                [
                    InlineKeyboardButton(MESSAGES[lang]['income'], callback_data="add_income"),
                    InlineKeyboardButton(MESSAGES[lang]['expense'], callback_data="add_expense")
                ],
                [
                    InlineKeyboardButton(MESSAGES[lang]['report'], callback_data="show_report"),
                    InlineKeyboardButton(MESSAGES[lang]['transactions'], callback_data="show_transactions")
                ],
                [
                    InlineKeyboardButton(MESSAGES[lang]['budget'], callback_data="manage_budget"),
                    InlineKeyboardButton(MESSAGES[lang]['help'], callback_data="help")
                ],
                [
                    InlineKeyboardButton("Русский", callback_data="set_lang_ru"),
                    InlineKeyboardButton("Қазақша", callback_data="set_lang_kk")
                ]
            ]

            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(
                MESSAGES[lang]['main_menu'],
                reply_markup=reply_markup,
                parse_mode=ParseMode.MARKDOWN
            )
        except TelegramError as e:
            logger.error(f"Ошибка в show_main_menu: {e}")
            lang = user_languages.get(update.effective_user.id, 'ru')
            await update.message.reply_text(MESSAGES[lang]['error'])

    async def add_income(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            user_id = update.effective_user.id
            lang = user_languages.get(user_id, 'ru')
            user_states[user_id] = "waiting_income_amount"
            await update.message.reply_text(
                f"💰 *{MESSAGES[lang]['income']}*\n\n{MESSAGES[lang]['income_prompt']}",
                parse_mode=ParseMode.MARKDOWN
            )
        except TelegramError as e:
            logger.error(f"Ошибка в add_income: {e}")
            lang = user_languages.get(update.effective_user.id, 'ru')
            await update.message.reply_text(MESSAGES[lang]['error'])

    async def add_expense(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            user_id = update.effective_user.id
            lang = user_languages.get(user_id, 'ru')
            user_states[user_id] = "waiting_expense_amount"
            await update.message.reply_text(
                f"💸 *{MESSAGES[lang]['expense']}*\n\n{MESSAGES[lang]['expense_prompt']}",
                parse_mode=ParseMode.MARKDOWN
            )
        except TelegramError as e:
            logger.error(f"Ошибка в add_expense: {e}")
            lang = user_languages.get(update.effective_user.id, 'ru')
            await update.message.reply_text(MESSAGES[lang]['error'])

    async def show_report(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            user_id = update.effective_user.id
            lang = user_languages.get(user_id, 'ru')
            report = report_generator.generate_weekly_report(user_id, lang=lang)
            warnings = report_generator.check_budget_limits(user_id, lang=lang)
            if warnings:
                report += "\n" + "\n".join(warnings)
            await update.message.reply_text(
                f"{MESSAGES[lang]['weekly_report']}\n\n{report}",
                parse_mode=ParseMode.MARKDOWN
            )
        except TelegramError as e:
            logger.error(f"Ошибка в show_report: {e}")
            lang = user_languages.get(update.effective_user.id, 'ru')
            await update.message.reply_text(MESSAGES[lang]['error'])

    async def show_transactions(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            user_id = update.effective_user.id
            lang = user_languages.get(user_id, 'ru')
            transactions = db.get_user_transactions(user_id, days=30)
            if not transactions:
                await update.message.reply_text(MESSAGES[lang]['no_transactions'])
                return
            transactions_text = report_generator.format_transaction_list(transactions, lang=lang)
            await update.message.reply_text(
                f"{MESSAGES[lang]['last_transactions'].format(n=min(len(transactions), 10))}\n\n{transactions_text}",
                parse_mode=ParseMode.MARKDOWN
            )
        except TelegramError as e:
            logger.error(f"Ошибка в show_transactions: {e}")
            lang = user_languages.get(update.effective_user.id, 'ru')
            await update.message.reply_text(MESSAGES[lang]['error'])

    async def manage_budget(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            user_id = update.effective_user.id
            lang = user_languages.get(user_id, 'ru')
            budgets = db.get_budgets(user_id)

            if budgets:
                budget_text = f"{MESSAGES[lang]['your_budgets']}\n\n"
                for category, amount in budgets.items():
                    cat_name = translate_category(category, 'expense', lang)
                    budget_text += f"• {cat_name}: {format_currency(amount)} ₸\n"
                await update.message.reply_text(budget_text, parse_mode=ParseMode.MARKDOWN)
            else:
                await update.message.reply_text(
                    MESSAGES[lang]['budget_manage'],
                    parse_mode=ParseMode.MARKDOWN
                )

            # Показать кнопки для настройки бюджетов
            keyboard = []
            for category in EXPENSE_CATEGORIES:
                cat_name = translate_category(category, 'expense', lang)
                keyboard.append([InlineKeyboardButton(f"📝 {cat_name}", callback_data=f"budget_{category}")])

            keyboard.append([InlineKeyboardButton(MESSAGES[lang]['back_button'], callback_data="main_menu")])
            reply_markup = InlineKeyboardMarkup(keyboard)

            await update.message.reply_text(
                MESSAGES[lang]['choose_category'],
                reply_markup=reply_markup
            )
        except TelegramError as e:
            logger.error(f"Ошибка в manage_budget: {e}")
            lang = user_languages.get(update.effective_user.id, 'ru')
            await update.message.reply_text(MESSAGES[lang]['error'])

    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            query = update.callback_query
            await query.answer()
            user_id = query.from_user.id
            lang = user_languages.get(user_id, 'ru')

            if query.data == "add_income":
                user_states[user_id] = "waiting_income_amount"
                await query.edit_message_text(
                    MESSAGES[lang]['income'] + "\n\n" + MESSAGES[lang]['income_prompt']
                )

            elif query.data == "add_expense":
                user_states[user_id] = "waiting_expense_amount"
                await query.edit_message_text(
                    MESSAGES[lang]['expense'] + "\n\n" + MESSAGES[lang]['expense_prompt']
                )

            elif query.data == "show_report":
                report = report_generator.generate_weekly_report(user_id, lang=lang)
                await query.edit_message_text(report, parse_mode=ParseMode.MARKDOWN)

            elif query.data == "show_transactions":
                transactions = db.get_user_transactions(user_id, days=30)
                transactions_text = report_generator.format_transaction_list(transactions, lang=lang)
                await query.edit_message_text(transactions_text, parse_mode=ParseMode.MARKDOWN)

            elif query.data == "manage_budget":
                await self.manage_budget(update, context)

            elif query.data == "help":
                await self.help_command(update, context)

            elif query.data == "main_menu":
                await self.show_main_menu(update, context)

            elif query.data == "set_lang_ru":
                user_languages[user_id] = 'ru'
                await query.edit_message_text(MESSAGES['ru']['lang_switched_ru'])
                await self.show_main_menu(update, context)
            elif query.data == "set_lang_kk":
                user_languages[user_id] = 'kk'
                await query.edit_message_text(MESSAGES['kk']['lang_switched_kk'])
                await self.show_main_menu(update, context)

            elif query.data.startswith("budget_"):
                category = query.data.replace("budget_", "")
                user_states[user_id] = f"waiting_budget_{category}"
                cat_name = translate_category(category, 'expense', lang)
                # Исправляем замену текста для бюджета с учетом языка
                prompt = MESSAGES[lang]['income_prompt']
                if lang == 'ru':
                    prompt = prompt.replace('дохода', 'бюджета')
                else:
                    prompt = prompt.replace('Кіріс', 'Бюджет')
                await query.edit_message_text(
                    f"📝 {prompt} для категории '{cat_name}':"
                )

            elif query.data.startswith("income_cat_"):
                category = query.data.replace("income_cat_", "")
                amount = user_states.get(f"{user_id}_amount", 0)
                user_states[user_id] = "waiting_income_description"
                user_states[f"{user_id}_category"] = category
                cat_name = translate_category(category, 'income', lang)
                await query.edit_message_text(
                    f"💰 Сумма: {format_currency(amount)} ₸\n"
                    f"📂 {MESSAGES[lang]['category']}: {cat_name}\n\n"
                    + MESSAGES[lang]['enter_income_desc']
                )

            elif query.data.startswith("expense_cat_"):
                category = query.data.replace("expense_cat_", "")
                amount = user_states.get(f"{user_id}_amount", 0)
                user_states[user_id] = "waiting_expense_description"
                user_states[f"{user_id}_category"] = category
                cat_name = translate_category(category, 'expense', lang)
                await query.edit_message_text(
                    f"💸 Сумма: {format_currency(amount)} ₸\n"
                    f"📂 {MESSAGES[lang]['category']}: {cat_name}\n\n"
                    + MESSAGES[lang]['enter_expense_desc']
                )
        except TelegramError as e:
            logger.error(f"Ошибка в button_callback: {e}")
            lang = user_languages.get(query.from_user.id, 'ru')
            await query.edit_message_text(MESSAGES[lang]['error'])

    async def handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            user_id = update.effective_user.id
            text = update.message.text.strip()

            # Выбор языка
            if user_states.get(user_id) == 'choose_language':
                if text == 'Русский':
                    user_languages[user_id] = 'ru'
                    lang = 'ru'
                elif text == 'Қазақша':
                    user_languages[user_id] = 'kk'
                    lang = 'kk'
                else:
                    lang = 'kk' if update.effective_user.language_code == 'kk' else 'ru'
                    await update.message.reply_text(MESSAGES[lang]['choose_language_error'])
                    return
                del user_states[user_id]
                welcome_text = MESSAGES[lang]['start'].format(name=update.effective_user.first_name)
                await update.message.reply_text(welcome_text, parse_mode=ParseMode.MARKDOWN)
                await self.show_main_menu(update, context)
                return

            # Проверяем состояние пользователя
            if user_id not in user_states:
                # Попытка быстрого добавления транзакции
                await self.handle_quick_transaction(update, text)
                return

            state = user_states[user_id]

            if state == "waiting_income_amount":
                await self.handle_income_amount(update, text)

            elif state == "waiting_expense_amount":
                await self.handle_expense_amount(update, text)

            elif state.startswith("waiting_budget_"):
                category = state.replace("waiting_budget_", "")
                await self.handle_budget_amount(update, text, category)

            elif state == "waiting_income_description":
                await self.handle_income_description(update, text)

            elif state == "waiting_expense_description":
                await self.handle_expense_description(update, text)
        except TelegramError as e:
            logger.error(f"Ошибка в handle_text: {e}")
            lang = user_languages.get(update.effective_user.id, 'ru')
            await update.message.reply_text(MESSAGES[lang]['error'])

    async def handle_quick_transaction(self, update: Update, text: str):
        try:
            user_id = update.effective_user.id
            lang = user_languages.get(user_id, 'ru')
            if text.startswith('+'):
                # Доход
                parts = text[1:].split(' ', 1)
                amount = float(parts[0].replace(',', '.'))
                description = parts[1] if len(parts) > 1 else MESSAGES[lang]['income']
                category = "Другое"
                db.add_transaction(user_id, "income", amount, category, description)
                await update.message.reply_text(MESSAGES[lang]['income_added'].format(amount=format_currency(amount)))
            elif text.replace('.', '').replace(',', '').isdigit() or \
                 (text.split()[0].replace('.', '').replace(',', '').isdigit()):
                # Расход
                parts = text.split(' ', 1)
                amount = float(parts[0].replace(',', '.'))
                description = parts[1] if len(parts) > 1 else MESSAGES[lang]['expense']
                category = "Другое"
                db.add_transaction(user_id, "expense", amount, category, description)
                await update.message.reply_text(MESSAGES[lang]['expense_added'].format(amount=format_currency(amount)))
            else:
                await update.message.reply_text(MESSAGES[lang]['unknown_format'])
        except (ValueError, IndexError, TelegramError) as e:
            logger.error(f"Ошибка в handle_quick_transaction: {e}")
            lang = user_languages.get(update.effective_user.id, 'ru')
            await update.message.reply_text(MESSAGES[lang]['format_error'])

    async def handle_income_amount(self, update: Update, text: str):
        try:
            user_id = update.effective_user.id
            lang = user_languages.get(user_id, 'ru')
            amount = float(text.replace(',', '.'))
            user_states[user_id] = "waiting_income_category"
            user_states[f"{user_id}_amount"] = amount

            # Показать категории доходов
            keyboard = []
            for category in INCOME_CATEGORIES:
                cat_name = translate_category(category, 'income', lang)
                keyboard.append([InlineKeyboardButton(cat_name, callback_data=f"income_cat_{category}")])

            keyboard.append([InlineKeyboardButton(MESSAGES[lang]['back_button'], callback_data="main_menu")])
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(
                f"💰 Сумма: {format_currency(amount)} ₸\n\n{MESSAGES[lang]['choose_category']}",
                reply_markup=reply_markup
            )
        except (ValueError, TelegramError) as e:
            logger.error(f"Ошибка в handle_income_amount: {e}")
            lang = user_languages.get(update.effective_user.id, 'ru')
            await update.message.reply_text(MESSAGES[lang]['enter_valid_amount'])

    async def handle_expense_amount(self, update: Update, text: str):
        try:
            user_id = update.effective_user.id
            lang = user_languages.get(user_id, 'ru')
            amount = float(text.replace(',', '.'))
            user_states[user_id] = "waiting_expense_category"
            user_states[f"{user_id}_amount"] = amount

            # Показать категории расходов
            keyboard = []
            for category in EXPENSE_CATEGORIES:
                cat_name = translate_category(category, 'expense', lang)
                keyboard.append([InlineKeyboardButton(cat_name, callback_data=f"expense_cat_{category}")])

            keyboard.append([InlineKeyboardButton(MESSAGES[lang]['back_button'], callback_data="main_menu")])
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(
                f"💸 Сумма: {format_currency(amount)} ₸\n\n{MESSAGES[lang]['choose_category']}",
                reply_markup=reply_markup
            )
        except (ValueError, TelegramError) as e:
            logger.error(f"Ошибка в handle_expense_amount: {e}")
            lang = user_languages.get(update.effective_user.id, 'ru')
            await update.message.reply_text(MESSAGES[lang]['enter_valid_amount'])

    async def handle_budget_amount(self, update: Update, text: str, category: str):
        try:
            user_id = update.effective_user.id
            lang = user_languages.get(user_id, 'ru')
            amount = float(text.replace(',', '.'))
            db.set_budget(user_id, category, amount)
            del user_states[user_id]
            cat_name = translate_category(category, 'expense', lang)
            await update.message.reply_text(
                MESSAGES[lang]['budget_set'].format(category=cat_name, amount=format_currency(amount))
            )
        except (ValueError, TelegramError) as e:
            logger.error(f"Ошибка в handle_budget_amount: {e}")
            lang = user_languages.get(update.effective_user.id, 'ru')
            await update.message.reply_text(MESSAGES[lang]['enter_valid_amount'])

    async def handle_income_description(self, update: Update, text: str):
        try:
            user_id = update.effective_user.id
            lang = user_languages.get(user_id, 'ru')
            amount = user_states.get(f"{user_id}_amount", 0)
            category = user_states.get(f"{user_id}_category", "Другое")
            description = text.strip()

            db.add_transaction(user_id, "income", amount, category, description)

            del user_states[user_id]
            if f"{user_id}_amount" in user_states:
                del user_states[f"{user_id}_amount"]
            if f"{user_id}_category" in user_states:
                del user_states[f"{user_id}_category"]

            cat_name = translate_category(category, 'income', lang)
            await update.message.reply_text(
                f"{MESSAGES[lang]['income_added'].format(amount=format_currency(amount))}\n"
                f"📂 {MESSAGES[lang]['category']}: {cat_name}\n"
                f"📝 {MESSAGES[lang]['description']}: {description}"
            )
        except TelegramError as e:
            logger.error(f"Ошибка в handle_income_description: {e}")
            lang = user_languages.get(update.effective_user.id, 'ru')
            await update.message.reply_text(MESSAGES[lang]['error'])

    async def handle_expense_description(self, update: Update, text: str):
        try:
            user_id = update.effective_user.id
            lang = user_languages.get(user_id, 'ru')
            amount = user_states.get(f"{user_id}_amount", 0)
            category = user_states.get(f"{user_id}_category", "Другое")
            description = text.strip()

            db.add_transaction(user_id, "expense", amount, category, description)

            del user_states[user_id]
            if f"{user_id}_amount" in user_states:
                del user_states[f"{user_id}_amount"]
            if f"{user_id}_category" in user_states:
                del user_states[f"{user_id}_category"]

            cat_name = translate_category(category, 'expense', lang)
            await update.message.reply_text(
                f"{MESSAGES[lang]['expense_added'].format(amount=format_currency(amount))}\n"
                f"📂 {MESSAGES[lang]['category']}: {cat_name}\n"
                f"📝 {MESSAGES[lang]['description']}: {description}"
            )
        except TelegramError as e:
            logger.error(f"Ошибка в handle_expense_description: {e}")
            lang = user_languages.get(update.effective_user.id, 'ru')
            await update.message.reply_text(MESSAGES[lang]['error'])

    async def set_webhook(self):
        try:
            webhook_url = f"{WEBHOOK_URL}{WEBHOOK_PATH}"
            await self.application.bot.set_webhook(
                url=webhook_url,
                secret_token=WEBHOOK_SECRET if WEBHOOK_SECRET != 'your-secret-token' else None
            )
            logger.info(f"Webhook установлен: {webhook_url}")
            return True
        except Exception as e:
            logger.error(f"Ошибка при установке webhook: {e}")
            return False

    async def delete_webhook(self):
        try:
            await self.application.bot.delete_webhook()
            logger.info("Webhook удален")
            return True
        except Exception as e:
            logger.error(f"Ошибка при удалении webhook: {e}")
            return False

    def run_polling(self):
        logger.info("Запуск бота в режиме polling...")
        self.application.run_polling()

    def run_webhook(self):
        logger.info("Запуск бота в режиме webhook...")
        if self.set_webhook():
            self.application.run_webhook(
                listen='0.0.0.0',
                port=PORT,
                url_path=WEBHOOK_PATH,
                webhook_url=f"{WEBHOOK_URL}{WEBHOOK_PATH}",
                secret_token=WEBHOOK_SECRET if WEBHOOK_SECRET != 'your-secret-token' else None
            )
        else:
            logger.error("Не удалось установить webhook, запуск в режиме polling...")
            self.run_polling()

    def run(self):
        self.run_webhook()  # Для тестов. Для сервера смените на self.run_webhook()

if __name__ == "__main__":
    bot = BudgetBot()
    bot.run()