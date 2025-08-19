"""
Модуль обработки изображений
Обеспечивает загрузку, изменение размера и оптимизацию изображений
"""

import io
import requests
from typing import Tuple, Optional, Union
from pathlib import Path
from PIL import Image, ImageOps
import numpy as np

from config import IMAGE_PROCESSING_CONFIG, PROCESSING_CONFIG, VALIDATION_CONFIG
from logger_config import LoggerMixin, log_function_call


class ImageProcessor(LoggerMixin):
    """
    Класс для обработки изображений
    Включает загрузку по URL, изменение размера, оптимизацию и валидацию
    """
    
    def __init__(self):
        """Инициализация процессора изображений"""
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    @log_function_call
    def download_image(self, url: str) -> bytes:
        """
        Загрузка изображения по URL
        
        Args:
            url: URL изображения
            
        Returns:
            Данные изображения в байтах
            
        Raises:
            requests.RequestException: Ошибка при загрузке
            ValueError: Неподдерживаемый формат или размер файла
        """
        try:
            response = self.session.get(
                url, 
                timeout=PROCESSING_CONFIG["timeout"],
                stream=True
            )
            response.raise_for_status()
            
            # Проверяем размер файла
            content_length = response.headers.get('content-length')
            if content_length and int(content_length) > VALIDATION_CONFIG["max_file_size"]:
                raise ValueError(f"Файл слишком большой: {content_length} байт")
            
            # Загружаем данные
            image_data = response.content
            
            # Дополнительная проверка размера
            if len(image_data) > VALIDATION_CONFIG["max_file_size"]:
                raise ValueError(f"Файл слишком большой: {len(image_data)} байт")
            
            self.logger.debug(f"Загружено {len(image_data)} байт с URL: {url}")
            return image_data
            
        except requests.RequestException as e:
            self.logger.error(f"Ошибка загрузки изображения с {url}: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Неожиданная ошибка при загрузке {url}: {e}")
            raise
    
    @log_function_call
    def validate_image(self, image_data: bytes) -> bool:
        """
        Валидация изображения
        
        Args:
            image_data: Данные изображения
            
        Returns:
            True если изображение валидно
            
        Raises:
            ValueError: Если изображение не валидно
        """
        try:
            with Image.open(io.BytesIO(image_data)) as img:
                # Проверяем формат
                if img.format.lower() not in [ext.replace('.', '') for ext in VALIDATION_CONFIG["allowed_extensions"]]:
                    raise ValueError(f"Неподдерживаемый формат: {img.format}")
                
                # Проверяем размер
                width, height = img.size
                min_width, min_height = VALIDATION_CONFIG["min_image_size"]
                
                if width < min_width or height < min_height:
                    raise ValueError(f"Изображение слишком маленькое: {width}x{height}")
                
                self.logger.debug(f"Изображение валидно: {width}x{height}, формат {img.format}")
                return True
                
        except Exception as e:
            self.logger.error(f"Ошибка валидации изображения: {e}")
            raise
    
    @log_function_call
    def process_image(self, image_data: bytes, filename: str = None) -> Tuple[bytes, str]:
        """
        Обработка изображения: изменение размера, оптимизация, конвертация
        
        Args:
            image_data: Исходные данные изображения
            filename: Имя файла (для определения расширения)
            
        Returns:
            Tuple[processed_data, mime_type]: Обработанные данные и MIME тип
        """
        try:
            # Валидация входного изображения
            self.validate_image(image_data)
            
            with Image.open(io.BytesIO(image_data)) as img:
                # Конвертируем в RGB если необходимо
                if img.mode in ('RGBA', 'LA', 'P'):
                    # Создаем белый фон для прозрачных изображений
                    background = Image.new('RGB', img.size, IMAGE_PROCESSING_CONFIG["background_color"])
                    if img.mode == 'P':
                        img = img.convert('RGBA')
                    background.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
                    img = background
                elif img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # Исправляем ориентацию на основе EXIF данных
                img = ImageOps.exif_transpose(img)
                
                # Изменяем размер если необходимо
                img = self._resize_image(img)
                
                # Сохраняем в буфер с оптимизацией
                output_buffer = io.BytesIO()
                
                save_kwargs = {
                    'format': IMAGE_PROCESSING_CONFIG["format"],
                    'quality': IMAGE_PROCESSING_CONFIG["quality"],
                    'optimize': IMAGE_PROCESSING_CONFIG["optimize"],
                }
                
                if IMAGE_PROCESSING_CONFIG["format"] == 'JPEG':
                    save_kwargs['progressive'] = IMAGE_PROCESSING_CONFIG["progressive"]
                
                img.save(output_buffer, **save_kwargs)
                
                processed_data = output_buffer.getvalue()
                mime_type = f'image/{IMAGE_PROCESSING_CONFIG["format"].lower()}'
                
                # Логируем результат обработки
                original_size = len(image_data)
                processed_size = len(processed_data)
                compression_ratio = (1 - processed_size / original_size) * 100
                
                self.logger.info(
                    f"Изображение обработано: {original_size} -> {processed_size} байт "
                    f"(сжатие: {compression_ratio:.1f}%)"
                )
                
                return processed_data, mime_type
                
        except Exception as e:
            self.logger.error(f"Ошибка обработки изображения: {e}")
            raise
    
    def _resize_image(self, img: Image.Image) -> Image.Image:
        """
        Изменение размера изображения с сохранением пропорций
        
        Args:
            img: Объект изображения PIL
            
        Returns:
            Изображение с измененным размером
        """
        max_width = IMAGE_PROCESSING_CONFIG["max_width"]
        max_height = IMAGE_PROCESSING_CONFIG["max_height"]
        
        width, height = img.size
        
        # Проверяем, нужно ли изменять размер
        if width <= max_width and height <= max_height:
            return img
        
        # Вычисляем новые размеры с сохранением пропорций
        ratio = min(max_width / width, max_height / height)
        new_width = int(width * ratio)
        new_height = int(height * ratio)
        
        # Используем высококачественный алгоритм изменения размера
        resized_img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        self.logger.debug(f"Размер изменен: {width}x{height} -> {new_width}x{new_height}")
        return resized_img
    
    @log_function_call
    def process_image_from_url(self, url: str, filename: str = None) -> Tuple[bytes, str, str]:
        """
        Полная обработка изображения: загрузка по URL и обработка
        
        Args:
            url: URL изображения
            filename: Предпочитаемое имя файла
            
        Returns:
            Tuple[processed_data, mime_type, suggested_filename]: 
            Обработанные данные, MIME тип и предлагаемое имя файла
        """
        try:
            # Загружаем изображение
            image_data = self.download_image(url)
            
            # Обрабатываем изображение
            processed_data, mime_type = self.process_image(image_data, filename)
            
            # Генерируем имя файла если не указано
            if not filename:
                filename = self._generate_filename_from_url(url)
            
            # Убеждаемся, что расширение соответствует формату
            suggested_filename = self._ensure_correct_extension(filename, mime_type)
            
            return processed_data, mime_type, suggested_filename
            
        except Exception as e:
            self.logger.error(f"Ошибка полной обработки изображения с {url}: {e}")
            raise
    
    def _generate_filename_from_url(self, url: str) -> str:
        """
        Генерация имени файла на основе URL
        
        Args:
            url: URL изображения
            
        Returns:
            Сгенерированное имя файла
        """
        try:
            # Извлекаем имя файла из URL
            path = Path(url.split('?')[0])  # Убираем параметры запроса
            filename = path.name
            
            if not filename or '.' not in filename:
                # Генерируем имя на основе хеша URL
                import hashlib
                hash_obj = hashlib.md5(url.encode())
                filename = f"image_{hash_obj.hexdigest()[:8]}"
            
            return filename
            
        except Exception:
            # Fallback имя файла
            import time
            return f"image_{int(time.time())}"
    
    def _ensure_correct_extension(self, filename: str, mime_type: str) -> str:
        """
        Обеспечивает правильное расширение файла
        
        Args:
            filename: Исходное имя файла
            mime_type: MIME тип файла
            
        Returns:
            Имя файла с правильным расширением
        """
        # Определяем правильное расширение по MIME типу
        mime_to_ext = {
            'image/jpeg': '.jpg',
            'image/png': '.png',
            'image/webp': '.webp',
            'image/bmp': '.bmp',
            'image/tiff': '.tiff'
        }
        
        correct_ext = mime_to_ext.get(mime_type, '.jpg')
        
        # Убираем существующее расширение и добавляем правильное
        name_without_ext = Path(filename).stem
        return f"{name_without_ext}{correct_ext}"
    
    def get_image_info(self, image_data: bytes) -> dict:
        """
        Получение информации об изображении
        
        Args:
            image_data: Данные изображения
            
        Returns:
            Словарь с информацией об изображении
        """
        try:
            with Image.open(io.BytesIO(image_data)) as img:
                return {
                    'format': img.format,
                    'mode': img.mode,
                    'size': img.size,
                    'width': img.width,
                    'height': img.height,
                    'has_transparency': img.mode in ('RGBA', 'LA', 'P'),
                    'file_size': len(image_data)
                }
        except Exception as e:
            self.logger.error(f"Ошибка получения информации об изображении: {e}")
            return {'error': str(e)}


def create_processor() -> ImageProcessor:
    """
    Фабричная функция для создания экземпляра процессора
    
    Returns:
        Настроенный экземпляр ImageProcessor
    """
    return ImageProcessor()
