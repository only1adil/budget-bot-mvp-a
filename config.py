import os
from dotenv import load_dotenv

# Загружаем переменные окружения из файла .env
load_dotenv()

# Токен бота
BOT_TOKEN = os.getenv('BOT_TOKEN', "8012100360:AAEPA5-JUWdSribAvnhHxQeTyZoO5RJTIYA")

# Настройки webhook'а
WEBHOOK_URL = os.getenv('WEBHOOK_URL', 'https://your-domain.com')
WEBHOOK_PATH = '/webhook'
WEBHOOK_SECRET = os.getenv('WEBHOOK_SECRET', 'your-secret-token')
PORT = int(os.getenv('PORT', 10000))

# Настройки базы данных
DATABASE_NAME = 'budget_bot.db'

# Настройки отчетов
REPORT_DAYS = {
    'ru': ['понедельник', 'вторник', 'среда', 'четверг', 'пятница', 'суббота', 'воскресенье'],
    'kk': ['дүйсенбі', 'сейсенбі', 'сәрсенбі', 'бейсенбі', 'жұма', 'сенбі', 'жексенбі']
}
REPORT_TIME = '09:00'  # Время отправки еженедельного отчета

# Категории расходов
EXPENSE_CATEGORIES = [
    'Продукты',
    'Транспорт',
    'Развлечения',
    'Здоровье',
    'Одежда',
    'Коммунальные услуги',
    'Интернет/Телефон',
    'Другое'
]

# Категории доходов
INCOME_CATEGORIES = [
    'Зарплата',
    'Фриланс',
    'Инвестиции',
    'Подарки',
    'Другое'
]