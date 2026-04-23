from typing import Any, Dict, List, Optional, Tuple, Union

import psycopg2


class DBManager:
    def __init__(self, dbname: str, user: str, password: str, host: str = "localhost", port: int = 5432) -> None:
        """
        Инициализация подключения к БД.
        """
        self.connection = psycopg2.connect(dbname=dbname, user=user, password=password, host=host, port=port)
        self.cursor = self.connection.cursor()

    def __del__(self) -> None:
        """Закрываем соединение при удалении объекта."""
        self.connection.close()

    def update_company_name(self, hh_id: int, new_name: str) -> None:
        """Обновляет название компании по её hh_id."""
        query = "UPDATE organizations SET name = %s WHERE hh_id = %s;"
        self.cursor.execute(query, (new_name, hh_id))
        self.connection.commit()

    def insert_vacancy(self, vacancy_data: Dict[str, Any]) -> None:
        """
        Вставляет одну вакансию в БД.
        """
        try:
            query = """
                INSERT INTO vacancies 
                (hh_id, organization_id, name, salary_from, salary_to, currency, url) 
                VALUES (%s, %s, %s, %s, %s, %s, %s);
            """
            self.cursor.execute(
                query,
                (
                    vacancy_data["vacancy_hh_id"],
                    vacancy_data["organization_id"],
                    vacancy_data["name"],
                    vacancy_data.get("salary_from"),
                    vacancy_data.get("salary_to"),
                    vacancy_data.get("currency"),
                    vacancy_data.get("url"),
                ),
            )
            self.connection.commit()
        except psycopg2.errors.UniqueViolation:
            self.connection.rollback()

    def get_all_companies(self) -> List[int]:
        """Получает список всех компаний (hh_id) из нашей базы."""
        self.cursor.execute("SELECT hh_id FROM organizations;")
        return [row[0] for row in self.cursor.fetchall()]

    def get_company_org_id(self, hh_company_id: int) -> Optional[int]:
        """Получает внутренний id (PK) компании из таблицы organizations."""
        self.cursor.execute("SELECT id FROM organizations WHERE hh_id = %s", (hh_company_id,))
        result = self.cursor.fetchone()
        return result[0] if result else None

    def get_companies_and_vacancies_count(self) -> List[Tuple[str, int]]:
        """Получает список всех компаний и количество вакансий у каждой."""
        query = """
            SELECT o.name AS company_name, COUNT(v.id) AS vacancies_count
            FROM organizations 
            LEFT JOIN vacancies  ON o.id = v.organization_id
            GROUP BY o.name;
        """
        self.cursor.execute(query)
        return self.cursor.fetchall()

    def get_all_vacancies(self) -> List[Tuple[str, str, Union[int, None], Union[int, None], str, str]]:
        """Получает список всех вакансий с деталями."""
        query = """
            SELECT o.name AS company_name, v.name AS vacancy_name, 
                   v.salary_from, v.salary_to, v.currency, v.url
            FROM vacancies 
            JOIN organizations o ON v.organization_id = o.id;
        """
        self.cursor.execute(query)
        return self.cursor.fetchall()

    def get_avg_salary(self) -> Optional[float]:
        """Получает среднюю зарплату по всем вакансиям."""
        query = """
            SELECT AVG((v.salary_from + v.salary_to) / 2.0) AS avg_salary
            FROM vacancies 
            WHERE v.salary_from IS NOT NULL AND v.salary_to IS NOT NULL;
        """
        self.cursor.execute(query)
        result = self.cursor.fetchone()
        return result[0] if result else None

    def get_vacancies_with_higher_salary(self) -> List[Tuple[str, str, Union[int, None], Union[int, None], str]]:
        """Получает вакансии с зарплатой выше средней."""

        avg_salary = self.get_avg_salary()

        if avg_salary is None:
            return []

        query = """
            SELECT o.name AS company_name, v.name AS vacancy_name, 
                   v.salary_from, v.salary_to, v.currency
            FROM vacancies 
            JOIN organizations  ON v.organization_id = o.id
            WHERE (v.salary_from + v.salary_to) / 2.0 > %s;
         """
        self.cursor.execute(query, (avg_salary,))
        return self.cursor.fetchall()

    def get_vacancies_with_keyword(self, keyword: str) -> List[Tuple[str, str]]:
        """
        Получает вакансии с ключевым словом в названии.
        :param keyword: Строка для поиска (например, 'python')
        """
        query = """
             SELECT o.name AS company_name, v.name AS vacancy_name
             FROM vacancies 
             JOIN organizations  ON v.organization_id = o.id
             WHERE LOWER(v.name) LIKE LOWER(%s);
         """
        search_pattern = f"%{keyword}%"
        self.cursor.execute(query, (search_pattern,))
        return self.cursor.fetchall()
