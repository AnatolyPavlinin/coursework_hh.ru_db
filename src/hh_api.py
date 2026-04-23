import os
from typing import Any, Dict, Optional

import requests

HEADERS = {"User-Agent": "Python-script/1.0 (rider3766@yandex.ru) hh-api-client"}


def get_access_token(client_id: str, client_secret: str) -> Optional[str]:
    """
    Получает временный ключ (токен) для доступа к API hh.ru.
    Использует метод client_credentials (по client_id и client_secret).
    """
    url = "https://hh.ru/oauth/token"
    data = {"grant_type": "client_credentials"}

    # Используем HTTP Basic Auth для передачи client_id и client_secret
    try:
        response = requests.post(url, data=data, auth=(client_id, client_secret), headers=HEADERS)
        response.raise_for_status()  # Проверка на ошибки

        return response.json().get("access_token")
    except requests.exceptions.RequestException as e:
        print(f"❌ Ошибка получения токена: {e}")
        if response:
            print(f"Ответ сервера: {response.text}")
    return None


def get_employer_info(hh_id: int, access_token: str) -> Optional[Dict[str, Any]]:
    """Получает информацию о компании по её ID."""
    url = f"https://api.hh.ru/employers/{hh_id}"
    headers = {"Authorization": f"Bearer {access_token}", **HEADERS}

    try:
        response = requests.get(url, headers=headers)

        if response.status_code == 401:
            print("⚠️ Токен истек или неверный. Нужно получить новый.")

        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"⚠️ Ошибка при получении инфо о компании {hh_id}: {e}")
    return None


def get_vacancies_by_employer(hh_id: int, access_token: str) -> Optional[Dict[str, Any]]:
    """Получает список вакансий компании."""
    url = "https://api.hh.ru/vacancies"
    params = {"employer_id": hh_id, "per_page": 100}
    headers = {"Authorization": f"Bearer {access_token}", **HEADERS}

    try:
        response = requests.get(url, params=params, headers=headers)

        if response.status_code == 401:
            print("⚠️ Токен истек или неверный при поиске вакансий.")

        response.raise_for_status()

        data = response.json()
        if "items" not in data:
            print(f"⚠️ Неожиданная структура ответа для компании {hh_id}.")
            return None

        return data

    except requests.exceptions.RequestException as e:
        print(f"⚠️ Ошибка при получении вакансий для компании {hh_id}: {e}")
    return None
