"""
Скрипт для настройки учетных данных Google API
Создает файл token.json из переменных окружения
"""

import json
import os
from pathlib import Path
from dotenv import load_dotenv

def setup_credentials():
    """Создание файла token.json из переменных окружения"""
    
    # Загружаем переменные из .env файла
    load_dotenv()
    
    # Получаем данные из переменных окружения
    access_token = os.getenv('GOOGLE_ACCESS_TOKEN')
    refresh_token = os.getenv('GOOGLE_REFRESH_TOKEN')
    client_id = os.getenv('GOOGLE_CLIENT_ID')
    client_secret = os.getenv('GOOGLE_CLIENT_SECRET')
    
    # Проверяем, что все необходимые переменные заданы
    if not all([access_token, refresh_token, client_id, client_secret]):
        print("❌ ОШИБКА: Не все переменные окружения заданы!")
        print("   Создайте файл .env и укажите:")
        print("   - GOOGLE_ACCESS_TOKEN")
        print("   - GOOGLE_REFRESH_TOKEN") 
        print("   - GOOGLE_CLIENT_ID")
        print("   - GOOGLE_CLIENT_SECRET")
        print("   Используйте .env.example как шаблон")
        return False
    
    # Данные токена
    token_data = {
        "token": access_token,
        "refresh_token": refresh_token,
        "token_uri": "https://oauth2.googleapis.com/token",
        "client_id": client_id,
        "client_secret": client_secret,
        "scopes": ["https://www.googleapis.com/auth/drive"],
        "universe_domain": "googleapis.com",
        "account": "",
        "expiry": "2025-08-08T10:06:03Z"
    }
    
    # Путь к файлу токена
    credentials_dir = Path(__file__).parent / "credentials"
    credentials_dir.mkdir(exist_ok=True)
    
    token_path = credentials_dir / "token.json"
    
    # Сохраняем токен
    with open(token_path, 'w', encoding='utf-8') as f:
        json.dump(token_data, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Файл token.json создан: {token_path}")
    print("⚠️  ВНИМАНИЕ: Токен может быть истекшим, потребуется обновление при первом запуске")
    
    # Проверяем наличие credentials.json
    cred_path = credentials_dir / "credentials.json"
    if cred_path.exists():
        print(f"✅ Файл credentials.json найден: {cred_path}")
    else:
        print(f"❌ Файл credentials.json не найден: {cred_path}")
        print("   Создайте его вручную или примените предложенные изменения")
    
    return True

if __name__ == "__main__":
    setup_credentials()
