"""
Конфигурационные настройки для объединенного скрипта обработки изображений
"""

import os
from pathlib import Path

# Базовые пути проекта
PROJECT_ROOT = Path(__file__).parent
CREDENTIALS_DIR = PROJECT_ROOT / "credentials"
LOGS_DIR = PROJECT_ROOT / "logs"
TEMP_DIR = PROJECT_ROOT / "temp"
EXAMPLES_DIR = PROJECT_ROOT / "examples"

# Создание необходимых директорий
for directory in [CREDENTIALS_DIR, LOGS_DIR, TEMP_DIR, EXAMPLES_DIR]:
    directory.mkdir(exist_ok=True)

# Настройки Google Drive API
GOOGLE_DRIVE_CONFIG = {
    "credentials_file": CREDENTIALS_DIR / "credentials.json",
    "token_file": CREDENTIALS_DIR / "token.json",
    "scopes": ["https://www.googleapis.com/auth/drive.file"],
    "folder_id": None,  # ID папки Google Drive для загрузки (нужно указать)
    "folder_name": "ProcessedImages",  # Имя папки, если folder_id не указан
}

# Настройки обработки изображений
IMAGE_PROCESSING_CONFIG = {
    "max_width": 1920,
    "max_height": 1080,
    "quality": 85,
    "format": "JPEG",
    "optimize": True,
    "progressive": True,
    "background_color": (255, 255, 255),  # Белый фон для PNG с прозрачностью
}

# Настройки Excel файлов
EXCEL_CONFIG = {
    "input_column": "image_url",  # Колонка с исходными ссылками на изображения
    "output_column": "gdrive_url",  # Колонка для записи ссылок на Google Drive
    "name_column": "name",  # Колонка с названиями изображений
    "sheet_name": None,  # Имя листа (None = первый лист)
}

# Настройки логирования
LOGGING_CONFIG = {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file_format": "%(asctime)s - %(levelname)s - %(message)s",
    "console_colors": True,
    "max_log_size": 10 * 1024 * 1024,  # 10 MB
    "backup_count": 5,
}

# Настройки загрузки и обработки
PROCESSING_CONFIG = {
    "batch_size": 10,  # Количество изображений для обработки за раз
    "max_retries": 3,  # Максимальное количество попыток загрузки
    "retry_delay": 5,  # Задержка между попытками (секунды)
    "timeout": 30,  # Таймаут для HTTP запросов (секунды)
    "concurrent_uploads": 3,  # Количество одновременных загрузок на Google Drive
}

# Настройки валидации
VALIDATION_CONFIG = {
    "allowed_extensions": [".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"],
    "max_file_size": 50 * 1024 * 1024,  # 50 MB
    "min_image_size": (100, 100),  # Минимальный размер изображения (ширина, высота)
}

# Сообщения для пользователя
MESSAGES = {
    "start_processing": "🚀 Начинаю обработку изображений...",
    "processing_complete": "✅ Обработка завершена успешно!",
    "error_occurred": "❌ Произошла ошибка:",
    "file_not_found": "📁 Файл не найден:",
    "invalid_format": "⚠️ Неподдерживаемый формат файла:",
    "upload_success": "📤 Успешно загружено на Google Drive:",
    "upload_failed": "💥 Ошибка загрузки на Google Drive:",
}
