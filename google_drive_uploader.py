"""
Модуль для работы с Google Drive API
Обеспечивает загрузку файлов и получение публичных ссылок
"""

import io
import os
from typing import Optional, Tuple, Dict, Any
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseUpload

from config import GOOGLE_DRIVE_CONFIG, PROCESSING_CONFIG
from logger_config import LoggerMixin, log_function_call


class GoogleDriveUploader(LoggerMixin):
    """
    Класс для работы с Google Drive API
    Обеспечивает аутентификацию, загрузку файлов и управление правами доступа
    """
    
    def __init__(self):
        """Инициализация загрузчика Google Drive"""
        self.service = None
        self.folder_id = None
        self._authenticate()
        self._setup_folder()
    
    @log_function_call
    def _authenticate(self) -> None:
        """
        Аутентификация в Google Drive API
        Использует OAuth 2.0 для получения доступа
        """
        creds = None
        token_file = GOOGLE_DRIVE_CONFIG["token_file"]
        credentials_file = GOOGLE_DRIVE_CONFIG["credentials_file"]
        
        # Проверяем существование файла токена
        if token_file.exists():
            creds = Credentials.from_authorized_user_file(str(token_file), GOOGLE_DRIVE_CONFIG["scopes"])
        
        # Если нет валидных учетных данных, запрашиваем авторизацию
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                    self.logger.info("Токен доступа обновлен")
                except Exception as e:
                    self.logger.warning(f"Не удалось обновить токен: {e}")
                    creds = None
            
            if not creds:
                if not credentials_file.exists():
                    raise FileNotFoundError(
                        f"Файл учетных данных не найден: {credentials_file}\n"
                        "Создайте проект в Google Cloud Console и скачайте credentials.json"
                    )
                
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(credentials_file), GOOGLE_DRIVE_CONFIG["scopes"]
                )
                creds = flow.run_local_server(port=0)
                self.logger.info("Получены новые учетные данные")
            
            # Сохраняем учетные данные для следующего запуска
            with open(token_file, 'w') as token:
                token.write(creds.to_json())
                self.logger.info(f"Токен сохранен в {token_file}")
        
        # Создаем сервис Google Drive
        try:
            self.service = build('drive', 'v3', credentials=creds)
            self.logger.info("Успешно подключен к Google Drive API")
        except Exception as e:
            self.logger.error(f"Ошибка создания сервиса Google Drive: {e}")
            raise
    
    @log_function_call
    def _setup_folder(self) -> None:
        """
        Настройка папки для загрузки файлов
        Создает папку если она не существует
        """
        if GOOGLE_DRIVE_CONFIG["folder_id"]:
            self.folder_id = GOOGLE_DRIVE_CONFIG["folder_id"]
            self.logger.info(f"Используется указанная папка: {self.folder_id}")
            return
        
        # Ищем папку по имени
        folder_name = GOOGLE_DRIVE_CONFIG["folder_name"]
        try:
            results = self.service.files().list(
                q=f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder'",
                fields="files(id, name)"
            ).execute()
            
            folders = results.get('files', [])
            
            if folders:
                self.folder_id = folders[0]['id']
                self.logger.info(f"Найдена существующая папка '{folder_name}': {self.folder_id}")
            else:
                # Создаем новую папку
                self.folder_id = self._create_folder(folder_name)
                self.logger.info(f"Создана новая папка '{folder_name}': {self.folder_id}")
                
        except HttpError as e:
            self.logger.error(f"Ошибка при работе с папкой: {e}")
            raise
    
    def _create_folder(self, folder_name: str) -> str:
        """
        Создание новой папки в Google Drive
        
        Args:
            folder_name: Имя папки
            
        Returns:
            ID созданной папки
        """
        folder_metadata = {
            'name': folder_name,
            'mimeType': 'application/vnd.google-apps.folder'
        }
        
        folder = self.service.files().create(
            body=folder_metadata,
            fields='id'
        ).execute()
        
        return folder.get('id')
    
    @log_function_call
    def upload_image(self, image_data: bytes, filename: str, mime_type: str = 'image/jpeg') -> Tuple[str, str]:
        """
        Загрузка изображения на Google Drive
        
        Args:
            image_data: Данные изображения в байтах
            filename: Имя файла
            mime_type: MIME тип файла
            
        Returns:
            Tuple[file_id, public_url]: ID файла и публичная ссылка
        """
        try:
            # Подготовка метаданных файла
            file_metadata = {
                'name': filename,
                'parents': [self.folder_id] if self.folder_id else []
            }
            
            # Создание медиа объекта из байтов
            media = MediaIoBaseUpload(
                io.BytesIO(image_data),
                mimetype=mime_type,
                resumable=True
            )
            
            # Загрузка файла
            file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id'
            ).execute()
            
            file_id = file.get('id')
            self.logger.info(f"Файл {filename} загружен с ID: {file_id}")
            
            # Получение публичной ссылки
            public_url = self._make_file_public(file_id)
            
            return file_id, public_url
            
        except HttpError as e:
            self.logger.error(f"Ошибка загрузки файла {filename}: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Неожиданная ошибка при загрузке {filename}: {e}")
            raise
    
    @log_function_call
    def _make_file_public(self, file_id: str) -> str:
        """
        Делает файл публично доступным и возвращает ссылку
        
        Args:
            file_id: ID файла в Google Drive
            
        Returns:
            Публичная ссылка на файл
        """
        try:
            # Устанавливаем права доступа для всех
            permission = {
                'type': 'anyone',
                'role': 'reader'
            }
            
            self.service.permissions().create(
                fileId=file_id,
                body=permission
            ).execute()
            
            # Получаем информацию о файле включая webViewLink
            file_info = self.service.files().get(
                fileId=file_id,
                fields='webViewLink, webContentLink'
            ).execute()
            
            # Возвращаем прямую ссылку на просмотр
            public_url = file_info.get('webViewLink')
            self.logger.debug(f"Файл {file_id} сделан публичным: {public_url}")
            
            return public_url
            
        except HttpError as e:
            self.logger.error(f"Ошибка при создании публичной ссылки для {file_id}: {e}")
            raise
    
    def get_folder_info(self) -> Dict[str, Any]:
        """
        Получение информации о папке для загрузки
        
        Returns:
            Словарь с информацией о папке
        """
        if not self.folder_id:
            return {"error": "Папка не настроена"}
        
        try:
            folder_info = self.service.files().get(
                fileId=self.folder_id,
                fields='id, name, webViewLink, createdTime'
            ).execute()
            
            return {
                "id": folder_info.get('id'),
                "name": folder_info.get('name'),
                "url": folder_info.get('webViewLink'),
                "created": folder_info.get('createdTime')
            }
        except HttpError as e:
            self.logger.error(f"Ошибка получения информации о папке: {e}")
            return {"error": str(e)}
    
    def test_connection(self) -> bool:
        """
        Тестирование соединения с Google Drive API
        
        Returns:
            True если соединение работает, False в противном случае
        """
        try:
            # Простой запрос для проверки соединения
            self.service.about().get(fields='user').execute()
            self.logger.info("Соединение с Google Drive API работает")
            return True
        except Exception as e:
            self.logger.error(f"Ошибка соединения с Google Drive API: {e}")
            return False


def create_uploader() -> GoogleDriveUploader:
    """
    Фабричная функция для создания экземпляра загрузчика
    
    Returns:
        Настроенный экземпляр GoogleDriveUploader
    """
    return GoogleDriveUploader()
