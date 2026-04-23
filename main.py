import os
from dotenv import load_dotenv

from src.DBManager import DBManager
from src.hh_api import get_access_token, get_employer_info, get_vacancies_by_employer


def main():
    print("🚀 Запуск скрипта сбора данных...")

    load_dotenv()


    DB_NAME = os.getenv('DB_NAME')
    DB_USER = os.getenv('DB_USER')
    DB_PASSWORD = os.getenv('DB_PASSWORD')

    HH_CLIENT_ID = os.getenv('HH_CLIENT_ID')
    HH_CLIENT_SECRET = os.getenv('HH_CLIENT_SECRET')

    # --- Проверка наличия ключей ---
    if not HH_CLIENT_ID or not HH_CLIENT_SECRET:
        print("❌ В .env файле не найдены ключи HH_CLIENT_ID и HH_CLIENT_SECRET.")
        print("Обратитесь к преподавателю за получением доступа к API.")
        return


    try:
        db = DBManager(
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        print("✅ Подключение к БД установлено.")
    except Exception as e:
        print(f"❌ Критическая ошибка при подключении к БД: {e}")
        return


    print("🔑 Получаем ключ доступа к API...")
    access_token = get_access_token(HH_CLIENT_ID, HH_CLIENT_SECRET)

    if not access_token:
        print("❌ Не удалось получить токен. Проверь ключи в .env файле.")
        return


    companies_hh_ids = db.get_all_companies()

    if not companies_hh_ids:
        print("ℹ️ В базе данных нет компаний для обработки.")
        return

    for company_hh_id in companies_hh_ids:
        print(f"\n🚀 Обрабатываем компанию с ID: {company_hh_id}")

        employer_info = get_employer_info(company_hh_id, access_token)

        if employer_info and 'name' in employer_info:
            company_name = employer_info['name']
            print(f"   Нашли реальное название: {company_name}")
            db.update_company_name(company_hh_id, company_name)

            org_internal_id = db.get_company_org_id(company_hh_id)

            vacancies_response = get_vacancies_by_employer(company_hh_id, access_token)

            if vacancies_response and 'items' in vacancies_response and vacancies_response['items']:
                vacancies_list = vacancies_response['items']
                print(f"   Найдено вакансий: {len(vacancies_list)}")

                for vacancy in vacancies_list:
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
                    db.insert_vacancy(vacancy_data)
            else:
                print("   Вакансии не найдены или ошибка при запросе.")
        else:
            print(f"   ⚠️ Не удалось найти информацию о компании с ID {company_hh_id}.")

    print("\n✅ Сбор данных завершен!")


if __name__ == "__main__":
    main()