"""
Настройка системы логирования для проекта обработки изображений
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from config import LOGGING_CONFIG, LOGS_DIR

try:
    import colorlog
    COLORLOG_AVAILABLE = True
except ImportError:
    COLORLOG_AVAILABLE = False


def setup_logger(name: str = "image_processor") -> logging.Logger:
    """
    Настройка логгера с цветным выводом в консоль и записью в файл
    
    Args:
        name: Имя логгера
        
    Returns:
        Настроенный логгер
    """
    logger = logging.getLogger(name)
    
    # Избегаем дублирования обработчиков
    if logger.handlers:
        return logger
    
    logger.setLevel(getattr(logging, LOGGING_CONFIG["level"]))
    
    # Настройка форматирования
    file_formatter = logging.Formatter(LOGGING_CONFIG["file_format"])
    
    # Обработчик для файла с ротацией
    log_file = LOGS_DIR / f"{name}.log"
    file_handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=LOGGING_CONFIG["max_log_size"],
        backupCount=LOGGING_CONFIG["backup_count"],
        encoding='utf-8'
    )
    file_handler.setFormatter(file_formatter)
    file_handler.setLevel(logging.DEBUG)
    logger.addHandler(file_handler)
    
    # Обработчик для консоли
    console_handler = logging.StreamHandler(sys.stdout)
    
    if COLORLOG_AVAILABLE and LOGGING_CONFIG["console_colors"]:
        # Цветной форматтер для консоли
        color_formatter = colorlog.ColoredFormatter(
            "%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%H:%M:%S",
            log_colors={
                'DEBUG': 'cyan',
                'INFO': 'green',
                'WARNING': 'yellow',
                'ERROR': 'red',
                'CRITICAL': 'red,bg_white',
            }
        )
        console_handler.setFormatter(color_formatter)
    else:
        # Обычный форматтер
        console_formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%H:%M:%S"
        )
        console_handler.setFormatter(console_formatter)
    
    console_handler.setLevel(getattr(logging, LOGGING_CONFIG["level"]))
    logger.addHandler(console_handler)
    
    return logger


def get_logger(name: str = None) -> logging.Logger:
    """
    Получение логгера по имени
    
    Args:
        name: Имя логгера (если None, используется имя модуля)
        
    Returns:
        Логгер
    """
    if name is None:
        # Получаем имя вызывающего модуля
        import inspect
        frame = inspect.currentframe().f_back
        name = frame.f_globals.get('__name__', 'image_processor')
    
    return setup_logger(name)


# Создание основного логгера проекта
main_logger = setup_logger("image_processor")


class LoggerMixin:
    """
    Миксин для добавления логирования в классы
    """
    
    @property
    def logger(self) -> logging.Logger:
        """Получение логгера для текущего класса"""
        class_name = self.__class__.__name__
        return setup_logger(f"image_processor.{class_name}")


def log_function_call(func):
    """
    Декоратор для логирования вызовов функций
    
    Args:
        func: Функция для декорирования
        
    Returns:
        Декорированная функция
    """
    def wrapper(*args, **kwargs):
        logger = get_logger(func.__module__)
        logger.debug(f"Вызов функции {func.__name__} с аргументами: args={args}, kwargs={kwargs}")
        
        try:
            result = func(*args, **kwargs)
            logger.debug(f"Функция {func.__name__} выполнена успешно")
            return result
        except Exception as e:
            logger.error(f"Ошибка в функции {func.__name__}: {str(e)}")
            raise
    
    return wrapper


def log_processing_progress(current: int, total: int, item_name: str = "элемент"):
    """
    Логирование прогресса обработки
    
    Args:
        current: Текущий номер элемента
        total: Общее количество элементов
        item_name: Название обрабатываемого элемента
    """
    logger = get_logger()
    percentage = (current / total) * 100 if total > 0 else 0
    logger.info(f"Обработка: {current}/{total} ({percentage:.1f}%) - {item_name}")


# Настройка логирования для внешних библиотек
def configure_external_loggers():
    """Настройка уровня логирования для внешних библиотек"""
    
    # Уменьшаем уровень логирования для Google API
    logging.getLogger('googleapiclient.discovery').setLevel(logging.WARNING)
    logging.getLogger('google.auth.transport.requests').setLevel(logging.WARNING)
    logging.getLogger('urllib3.connectionpool').setLevel(logging.WARNING)
    
    # Уменьшаем уровень для requests
    logging.getLogger('requests.packages.urllib3').setLevel(logging.WARNING)
    
    main_logger.debug("Настройка логирования внешних библиотек завершена")


# Автоматическая настройка при импорте модуля
configure_external_loggers()
