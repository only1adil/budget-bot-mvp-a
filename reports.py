from datetime import datetime, timedelta
from typing import Dict, List
from database import BudgetDatabase
from config import REPORT_DAYS
import logging

logger = logging.getLogger(__name__)

def format_currency(amount: float) -> str:
    """Форматирование валюты в казахстанском стиле (2 500,00)"""
    formatted = f"{amount:,.2f}"
    formatted = formatted.replace(",", " ")
    formatted = formatted.replace(".", ",")
    return formatted

def translate_category(category: str, cat_type: str, lang: str = 'ru') -> str:
    """Переводит категорию на казахский язык, если lang='kk'"""
    income_map = {
        'Зарплата': 'Жалақы',
        'Фриланс': 'Фриланс',
        'Инвестиции': 'Инвестициялар',
        'Подарки': 'Сыйлық/Көрімдік',
        'Другое': 'Басқа'
    }
    expense_map = {
        'Продукты': 'Азық-түлік',
        'Транспорт': 'Көлік',
        'Развлечения': 'Ойын-сауық',
        'Здоровье': 'Денсаулық',
        'Одежда': 'Киім',
        'Коммунальные услуги': 'Коммуналдық қызметтер',
        'Интернет/Телефон': 'Интернет/Телефон',
        'Другое': 'Басқа'
    }
    logger.debug(f"Translating category {category} for type {cat_type} and lang {lang}")
    if lang == 'kk':
        if cat_type == 'income':
            return income_map.get(category, category)
        else:
            return expense_map.get(category, category)
    return category

class ReportGenerator:
    def __init__(self, database: BudgetDatabase):
        self.db = database
    
    def generate_weekly_report(self, user_id: int, lang: str = 'ru') -> str:
        """Генерация еженедельного отчета с учетом языка"""
        summary = self.db.get_weekly_summary(user_id)
        
        messages = {
            'ru': {
                'title': "📊 *ЕЖЕНЕДЕЛЬНЫЙ ОТЧЕТ*",
                'income': "💰 *Доходы:* {amount} ₸",
                'expense': "💸 *Расходы:* {amount} ₸",
                'balance': "💵 *Баланс:* {amount} ₸",
                'balance_positive': "✅ Отличная работа! Вы в плюсе!",
                'balance_negative': "⚠️ Внимание! Расходы превышают доходы.",
                'balance_zero': "⚖️ Доходы равны расходам.",
                'expenses_by_category': "📈 *Расходы по категориям:*",
                'category_item': "• {category}: {amount} ₸ ({percentage:.1f}%)",
                'recommendations': "💡 *Рекомендации:*",
                'reduce_expenses': "• Попробуйте сократить расходы",
                'analyze_expenses': "• Проанализируйте крупные траты",
                'keep_going': "• Продолжайте в том же духе!",
                'consider_investments': "• Рассмотрите возможность инвестиций"
            },
            'kk': {
                'title': "📊 *АПТАЛЫҚ ЕСЕП*",
                'income': "💰 *Кірістер:* {amount} ₸",
                'expense': "💸 *Шығыстар:* {amount} ₸",
                'balance': "💵 *Баланс:* {amount} ₸",
                'balance_positive': "✅ Жақсы жұмыс! Сіз плюсқа шықтыңыз!",
                'balance_negative': "⚠️ Назар аударыңыз! Шығыстар кірістерден асып кетті.",
                'balance_zero': "⚖️ Кірістер шығыстарға тең.",
                'expenses_by_category': "📈 *Санаттар бойынша шығыстар:*",
                'category_item': "• {category}: {amount} ₸ ({percentage:.1f}%)",
                'recommendations': "💡 *Ұсыныстар:*",
                'reduce_expenses': "• Шығыстарды азайтуға тырысыңыз",
                'analyze_expenses': "• Ірі шығыстарды талдаңыз",
                'keep_going': "• Осылай жалғастырыңыз!",
                'consider_investments': "• Инвестиция мүмкіндіктерін қарастырыңыз"
            }
        }
        
        report = f"{messages[lang]['title']}\n\n"
        
        # Общая статистика
        report += messages[lang]['income'].format(amount=format_currency(summary['total_income'])) + "\n"
        report += messages[lang]['expense'].format(amount=format_currency(summary['total_expense'])) + "\n"
        report += messages[lang]['balance'].format(amount=format_currency(summary['balance'])) + "\n\n"
        
        # Анализ баланса
        if summary['balance'] > 0:
            report += f"{messages[lang]['balance_positive']}\n\n"
        elif summary['balance'] < 0:
            report += f"{messages[lang]['balance_negative']}\n\n"
        else:
            report += f"{messages[lang]['balance_zero']}\n\n"
        
        # Расходы по категориям
        if summary['expenses_by_category']:
            report += f"{messages[lang]['expenses_by_category']}\n"
            for category, amount in summary['expenses_by_category'].items():
                category_translated = translate_category(category, 'expense', lang)
                percentage = (amount / summary['total_expense'] * 100) if summary['total_expense'] > 0 else 0
                report += messages[lang]['category_item'].format(
                    category=category_translated,
                    amount=format_currency(amount),
                    percentage=percentage
                ) + "\n"
        
        # Рекомендации
        report += f"\n{messages[lang]['recommendations']}\n"
        if summary['total_expense'] > summary['total_income']:
            report += f"{messages[lang]['reduce_expenses']}\n"
            report += f"{messages[lang]['analyze_expenses']}\n"
        else:
            report += f"{messages[lang]['keep_going']}\n"
            report += f"{messages[lang]['consider_investments']}\n"
        
        return report
    
    def generate_monthly_report(self, user_id: int, lang: str = 'ru') -> str:
        """Генерация месячного отчета"""
        return self.generate_weekly_report(user_id, lang=lang)
    
    def check_budget_limits(self, user_id: int, lang: str = 'ru') -> List[str]:
        """Проверка превышения бюджетных лимитов с учетом языка"""
        warnings = []
        budgets = self.db.get_budgets(user_id)
        
        if not budgets:
            return warnings
        
        # Получаем расходы за текущий месяц
        transactions = self.db.get_user_transactions(user_id, days=30)
        expenses_by_category = {}
        
        for transaction in transactions:
            if transaction['type'] == 'expense':
                category = transaction['category']
                amount = transaction['amount']
                expenses_by_category[category] = expenses_by_category.get(category, 0) + amount
        
        # Проверяем превышение бюджетов
        messages = {
            'ru': "⚠️ {category}: превышен бюджет на {percentage:.1f}% ({spent} ₸ из {budget} ₸)",
            'kk': "⚠️ {category}: бюджет {percentage:.1f}%-ға асып кетті ({spent} ₸ / {budget} ₸)"
        }
        
        for category, budget_amount in budgets.items():
            if category in expenses_by_category:
                spent = expenses_by_category[category]
                if spent > budget_amount:
                    percentage = ((spent - budget_amount) / budget_amount * 100) if budget_amount > 0 else 0
                    category_translated = translate_category(category, 'expense', lang)
                    warnings.append(messages[lang].format(
                        category=category_translated,
                        percentage=percentage,
                        spent=format_currency(spent),
                        budget=format_currency(budget_amount)
                    ))
        
        return warnings
    
    def format_transaction_list(self, transactions: List[Dict], limit: int = 10, lang: str = 'ru') -> str:
        """Форматирование списка транзакций с учетом языка"""
        if not transactions:
            messages = {
                'ru': "📝 Транзакций не найдено.",
                'kk': "📝 Транзакциялар табылмады."
            }
            return messages[lang]
        
        messages = {
            'ru': "📝 *Последние {limit} транзакций:*\n\n",
            'kk': "📝 *Соңғы {limit} транзакциялар:*\n\n"
        }
        result = messages[lang].format(limit=min(len(transactions), limit))
        
        for i, transaction in enumerate(transactions[:limit]):
            emoji = "💰" if transaction['type'] == 'income' else "💸"
            date = datetime.fromisoformat(transaction['date'].replace('Z', '+00:00'))
            day_name = REPORT_DAYS[lang][date.weekday()]
            formatted_date = f"{date.strftime('%d.%m')} {day_name} {date.strftime('%H:%M')}"
            category_translated = translate_category(transaction['category'], transaction['type'], lang)
            
            result += f"{emoji} {category_translated}\n"
            result += f"   {format_currency(transaction['amount'])} ₸ - {transaction['description']}\n"
            result += f"   📅 {formatted_date}\n\n"
        
        return result