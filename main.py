import requests
import psycopg2
import os
from dotenv import load_dotenv

# --- 1. Загрузка переменных окружения ---
# Создай файл .env в той же папке, что и main.py, и впиши туда:
# DB_NAME=hh_data
# DB_USER=твой_пользователь
# DB_PASSWORD=твой_пароль
load_dotenv()
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASSWORD = os.getenv('DB_PASSWORD')


# --- 2. Класс для работы с БД ---
class DBManager:
    def __init__(self):
        self.connection = psycopg2.connect(
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            host='localhost'
        )
        self.cursor = self.connection.cursor()
        print("✅ Подключение к БД установлено.")

    def update_company_name(self, hh_id, new_name):
        """Обновляет название компании по её hh_id."""
        query = "UPDATE organizations SET name = %s WHERE hh_id = %s;"
        self.cursor.execute(query, (new_name, hh_id))
        self.connection.commit()

    def insert_vacancy(self, vacancy_data):
        """
        Вставляет одну вакансию в БД, если её там еще нет.
        vacancy_data - это словарь с данными вакансии.
        """
        try:
            query = """
                INSERT INTO vacancies 
                (hh_id, organization_id, name, salary_from, salary_to, currency, url) 
                VALUES (%s, %s, %s, %s, %s, %s, %s);
            """
            self.cursor.execute(query, (
                vacancy_data['vacancy_hh_id'],
                vacancy_data['organization_id'],
                vacancy_data['name'],
                vacancy_data.get('salary_from'),
                vacancy_data.get('salary_to'),
                vacancy_data.get('currency'),
                vacancy_data.get('url')
            ))
            self.connection.commit()
        except psycopg2.errors.UniqueViolation:
            # Если вакансия уже есть в базе (по уникальному hh_id), просто игнорируем ошибку
            self.connection.rollback()

    def get_all_companies(self):
        """Получает список всех компаний (hh_id) из нашей базы."""
        self.cursor.execute("SELECT hh_id FROM organizations;")
        # fetchall() возвращает список кортежей, [(561525,), (132175592,), ...]
        # Мы преобразуем его в простой список [561525, 132175592, ...]
        return [row[0] for row in self.cursor.fetchall()]

    def get_company_org_id(self, hh_company_id):
        """Получает внутренний id (PK) компании из таблицы organizations."""
        self.cursor.execute("SELECT id FROM organizations WHERE hh_id = %s", (hh_company_id,))
        result = self.cursor.fetchone()
        return result[0] if result else None


# --- 3. Функции для работы с API hh.ru ---

def get_employer_info(hh_id):
    """Получает информацию о компании по её ID."""
    url = f"https://api.hh.ru/employers/{hh_id}"
    response = requests.get(url)
    if response.status_code == 200:
        return response.json()
    return None


def get_vacancies_by_employer(hh_id, page=0):
    """Получает список вакансий компании."""
    url = "https://api.hh.ru/vacancies"
    params = {
        'employer_id': hh_id,
        'page': page,
        'per_page': 100  # Максимальное количество вакансий за один запрос
    }
    response = requests.get(url, params=params)
    if response.status_code == 200:
        return response.json()
    return None


# --- 4. Главный скрипт ---

def main():
    db = DBManager()

    # Получаем список ID компаний из нашей базы
    companies_hh_ids = db.get_all_companies()

    for company_hh_id in companies_hh_ids:
        print(f"\n🚀 Обрабатываем компанию с ID: {company_hh_id}")

        # --- Шаг А: Получаем и обновляем название компании ---
        employer_info = get_employer_info(company_hh_id)

        if employer_info and 'name' in employer_info:
            company_name = employer_info['name']
            print(f"   Нашли реальное название: {company_name}")
            db.update_company_name(company_hh_id, company_name)

            # Получаем внутренний PK (id) компании для вакансий
            org_internal_id = db.get_company_org_id(company_hh_id)

            # --- Шаг Б: Получаем вакансии этой компании ---
            vacancies_response = get_vacancies_by_employer(company_hh_id)

            if vacancies_response and 'items' in vacancies_response:
                vacancies_list = vacancies_response['items']
                print(f"   Найдено вакансий: {len(vacancies_list)}")

                for vacancy in vacancies_list:
                    # Собираем данные о зарплате
                    salary = vacancy.get('salary', {})
                    vacancy_data = {
                        'vacancy_hh_id': vacancy['id'],
                        'organization_id': org_internal_id,
                        'name': vacancy['name'],
                        'salary_from': salary.get('from'),
                        'salary_to': salary.get('to'),
                        'currency': salary.get('currency'),
                        'url': vacancy.get('alternate_url')
                    }
                    # Сохраняем вакансию в БД
                    db.insert_vacancy(vacancy_data)
            else:
                print("   Не удалось получить список вакансий.")
        else:
            print(f"   ⚠️  Не удалось найти информацию о компании с ID {company_hh_id}.")

    print("\n✅ Сбор данных завершен!")


if __name__ == "__main__":
    main()