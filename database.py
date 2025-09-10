import sqlite3
import datetime
from typing import List, Dict, Optional
from config import EXPENSE_CATEGORIES, INCOME_CATEGORIES

class BudgetDatabase:
    def __init__(self, db_name: str):
        self.db_name = db_name
        self.init_database()
    
    def init_database(self):
        """Инициализация базы данных и создание таблиц"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            
            # Таблица пользователей
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Таблица транзакций (доходы и расходы)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    type TEXT CHECK(type IN ('income', 'expense')),
                    amount REAL,
                    category TEXT,
                    description TEXT,
                    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            
            # Таблица бюджетов
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS budgets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    category TEXT,
                    amount REAL,
                    period TEXT DEFAULT 'monthly',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            
            conn.commit()
    
    def add_user(self, user_id: int, username: str = None, first_name: str = None):
        """Добавление нового пользователя"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR IGNORE INTO users (user_id, username, first_name)
                VALUES (?, ?, ?)
            ''', (user_id, username, first_name))
            conn.commit()
    
    def add_transaction(self, user_id: int, transaction_type: str, amount: float, 
                       category: str, description: str = ""):
        """Добавление новой транзакции (доход или расход) с валидацией категории"""
        valid_categories = INCOME_CATEGORIES if transaction_type == 'income' else EXPENSE_CATEGORIES
        if category not in valid_categories:
            category = "Другое"
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO transactions (user_id, type, amount, category, description)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, transaction_type, amount, category, description))
            conn.commit()
    
    def get_user_transactions(self, user_id: int, days: int = 30) -> List[Dict]:
        """Получение транзакций пользователя за последние N дней"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT type, amount, category, description, date
                FROM transactions
                WHERE user_id = ? AND date >= datetime('now', '-{} days')
                ORDER BY date DESC
            '''.format(days), (user_id,))
            
            transactions = []
            for row in cursor.fetchall():
                transactions.append({
                    'type': row[0],
                    'amount': row[1],
                    'category': row[2],
                    'description': row[3],
                    'date': row[4]
                })
            return transactions
    
    def get_weekly_summary(self, user_id: int) -> Dict:
        """Получение сводки за неделю"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            
            # Общий доход за неделю
            cursor.execute('''
                SELECT COALESCE(SUM(amount), 0)
                FROM transactions
                WHERE user_id = ? AND type = 'income' 
                AND date >= datetime('now', '-7 days')
            ''', (user_id,))
            total_income = cursor.fetchone()[0]
            
            # Общий расход за неделю
            cursor.execute('''
                SELECT COALESCE(SUM(amount), 0)
                FROM transactions
                WHERE user_id = ? AND type = 'expense' 
                AND date >= datetime('now', '-7 days')
            ''', (user_id,))
            total_expense = cursor.fetchone()[0]
            
            # Расходы по категориям
            cursor.execute('''
                SELECT category, SUM(amount)
                FROM transactions
                WHERE user_id = ? AND type = 'expense' 
                AND date >= datetime('now', '-7 days')
                GROUP BY category
                ORDER BY SUM(amount) DESC
            ''', (user_id,))
            expenses_by_category = dict(cursor.fetchall())
            
            return {
                'total_income': total_income,
                'total_expense': total_expense,
                'balance': total_income - total_expense,
                'expenses_by_category': expenses_by_category
            }
    
    def set_budget(self, user_id: int, category: str, amount: float):
        """Установка бюджета для категории с валидацией"""
        if category not in EXPENSE_CATEGORIES:
            category = "Другое"
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO budgets (user_id, category, amount)
                VALUES (?, ?, ?)
            ''', (user_id, category, amount))
            conn.commit()
    
    def get_budgets(self, user_id: int) -> Dict[str, float]:
        """Получение бюджетов пользователя"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT category, amount
                FROM budgets
                WHERE user_id = ?
            ''', (user_id,))
            return dict(cursor.fetchall())