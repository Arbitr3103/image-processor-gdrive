"""
Основной скрипт объединенной обработки изображений с загрузкой на Google Drive
Объединяет функциональность обработки изображений и автоматической загрузки в один процесс
"""

import sys
import time
import argparse
from pathlib import Path
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm

from config import PROCESSING_CONFIG, MESSAGES
from logger_config import get_logger, log_processing_progress
from excel_handler import create_excel_handler
from image_processor import create_processor
from google_drive_uploader import create_uploader


class ImageProcessingPipeline:
    """
    Основной класс для выполнения полного цикла обработки изображений
    """
    
    def __init__(self, excel_file_path: str):
        """
        Инициализация пайплайна обработки
        
        Args:
            excel_file_path: Путь к Excel файлу с исходными данными
        """
        self.logger = get_logger("main")
        self.excel_handler = None
        self.image_processor = None
        self.drive_uploader = None
        
        try:
            # Инициализация компонентов
            self.logger.info(MESSAGES["start_processing"])
            
            self.excel_handler = create_excel_handler(excel_file_path)
            self.image_processor = create_processor()
            self.drive_uploader = create_uploader()
            
            # Валидация Excel файла
            is_valid, errors = self.excel_handler.validate_excel_structure()
            if not is_valid:
                raise ValueError(f"Ошибки в структуре Excel файла: {'; '.join(errors)}")
            
            # Тестирование соединения с Google Drive
            if not self.drive_uploader.test_connection():
                raise ConnectionError("Не удалось подключиться к Google Drive API")
            
            self.logger.info("Все компоненты инициализированы успешно")
            
        except Exception as e:
            self.logger.error(f"{MESSAGES['error_occurred']} {e}")
            raise
    
    def process_all_images(self) -> Dict[str, Any]:
        """
        Обработка всех изображений из Excel файла
        
        Returns:
            Словарь с результатами обработки
        """
        try:
            # Получаем данные об изображениях
            image_data = self.excel_handler.get_image_data()
            
            if not image_data:
                self.logger.warning("Не найдено изображений для обработки")
                return {"success": False, "message": "Нет данных для обработки"}
            
            self.logger.info(f"Начинаю обработку {len(image_data)} изображений")
            
            # Статистика обработки
            results = {
                "total": len(image_data),
                "success": 0,
                "errors": 0,
                "processed_items": [],
                "error_items": []
            }
            
            # Обработка изображений с прогресс-баром
            with tqdm(total=len(image_data), desc="Обработка изображений") as pbar:
                
                # Используем пакетную обработку для оптимизации
                batch_size = PROCESSING_CONFIG["batch_size"]
                
                for i in range(0, len(image_data), batch_size):
                    batch = image_data[i:i + batch_size]
                    batch_results = self._process_batch(batch)
                    
                    # Обновляем статистику
                    for result in batch_results:
                        if result["success"]:
                            results["success"] += 1
                            results["processed_items"].append(result)
                        else:
                            results["errors"] += 1
                            results["error_items"].append(result)
                        
                        pbar.update(1)
                    
                    # Сохраняем промежуточные результаты
                    self.excel_handler.save_excel()
                    
                    # Небольшая пауза между пакетами для снижения нагрузки на API
                    if i + batch_size < len(image_data):
                        time.sleep(1)
            
            # Финальное сохранение
            output_file = self.excel_handler.save_excel()
            results["output_file"] = output_file
            
            # Логирование результатов
            self.logger.info(
                f"Обработка завершена: {results['success']} успешно, "
                f"{results['errors']} ошибок из {results['total']} изображений"
            )
            
            if results["errors"] > 0:
                self.logger.warning("Список ошибок:")
                for error_item in results["error_items"]:
                    self.logger.warning(f"  - Строка {error_item['row_number']}: {error_item['error']}")
            
            return results
            
        except Exception as e:
            self.logger.error(f"Критическая ошибка при обработке: {e}")
            return {"success": False, "error": str(e)}
    
    def _process_batch(self, batch: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Обработка пакета изображений с использованием многопоточности
        
        Args:
            batch: Список данных об изображениях для обработки
            
        Returns:
            Список результатов обработки
        """
        results = []
        
        # Используем ThreadPoolExecutor для параллельной загрузки на Google Drive
        max_workers = min(PROCESSING_CONFIG["concurrent_uploads"], len(batch))
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Запускаем обработку всех изображений в пакете
            future_to_item = {
                executor.submit(self._process_single_image, item): item 
                for item in batch
            }
            
            # Собираем результаты по мере завершения
            for future in as_completed(future_to_item):
                item = future_to_item[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    error_result = {
                        "success": False,
                        "row_number": item["row_number"],
                        "name": item["name"],
                        "url": item["url"],
                        "error": str(e)
                    }
                    results.append(error_result)
                    self.logger.error(f"Ошибка обработки {item['name']}: {e}")
        
        return results
    
    def _process_single_image(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """
        Обработка одного изображения: загрузка, обработка, загрузка на Google Drive
        
        Args:
            item: Данные об изображении
            
        Returns:
            Результат обработки
        """
        max_retries = PROCESSING_CONFIG["max_retries"]
        retry_delay = PROCESSING_CONFIG["retry_delay"]
        
        for attempt in range(max_retries):
            try:
                # Шаг 1: Загрузка и обработка изображения
                processed_data, mime_type, filename = self.image_processor.process_image_from_url(
                    item["url"], 
                    item["name"]
                )
                
                # Шаг 2: Загрузка на Google Drive
                file_id, public_url = self.drive_uploader.upload_image(
                    processed_data, 
                    filename, 
                    mime_type
                )
                
                # Шаг 3: Обновление Excel файла
                self.excel_handler.update_gdrive_url(
                    item["index"], 
                    public_url, 
                    "success"
                )
                
                self.logger.info(f"{MESSAGES['upload_success']} {filename}")
                
                return {
                    "success": True,
                    "row_number": item["row_number"],
                    "name": item["name"],
                    "original_url": item["url"],
                    "gdrive_url": public_url,
                    "file_id": file_id,
                    "filename": filename
                }
                
            except Exception as e:
                self.logger.warning(
                    f"Попытка {attempt + 1}/{max_retries} не удалась для {item['name']}: {e}"
                )
                
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                else:
                    # Последняя попытка не удалась - записываем ошибку
                    self.excel_handler.update_gdrive_url(
                        item["index"], 
                        f"ОШИБКА: {str(e)}", 
                        "error"
                    )
                    
                    self.logger.error(f"{MESSAGES['upload_failed']} {item['name']}: {e}")
                    
                    return {
                        "success": False,
                        "row_number": item["row_number"],
                        "name": item["name"],
                        "url": item["url"],
                        "error": str(e)
                    }
    
    def get_processing_summary(self) -> Dict[str, Any]:
        """
        Получение сводки по обработке
        
        Returns:
            Словарь с информацией о состоянии обработки
        """
        try:
            stats = self.excel_handler.get_processing_statistics()
            folder_info = self.drive_uploader.get_folder_info()
            
            return {
                "statistics": stats,
                "google_drive_folder": folder_info,
                "excel_file": str(self.excel_handler.file_path)
            }
            
        except Exception as e:
            self.logger.error(f"Ошибка получения сводки: {e}")
            return {"error": str(e)}


def main():
    """Основная функция запуска скрипта"""
    parser = argparse.ArgumentParser(
        description="Объединенный скрипт обработки изображений с загрузкой на Google Drive"
    )
    parser.add_argument(
        "excel_file", 
        help="Путь к Excel файлу с данными об изображениях"
    )
    parser.add_argument(
        "--output", 
        help="Путь для сохранения результирующего Excel файла (по умолчанию перезаписывает исходный)"
    )
    parser.add_argument(
        "--summary", 
        action="store_true", 
        help="Показать только сводку без обработки"
    )
    
    args = parser.parse_args()
    
    logger = get_logger("main")
    
    try:
        # Проверяем существование файла
        excel_path = Path(args.excel_file)
        if not excel_path.exists():
            logger.error(f"{MESSAGES['file_not_found']} {excel_path}")
            sys.exit(1)
        
        # Создаем пайплайн
        pipeline = ImageProcessingPipeline(str(excel_path))
        
        if args.summary:
            # Показываем только сводку
            summary = pipeline.get_processing_summary()
            print("\n=== СВОДКА ПО ОБРАБОТКЕ ===")
            print(f"Excel файл: {summary.get('excel_file', 'N/A')}")
            
            stats = summary.get('statistics', {})
            print(f"Всего строк: {stats.get('total', 0)}")
            print(f"Обработано: {stats.get('processed', 0)}")
            print(f"Успешно: {stats.get('success', 0)}")
            print(f"Ошибок: {stats.get('error', 0)}")
            print(f"Ожидает обработки: {stats.get('pending', 0)}")
            
            folder_info = summary.get('google_drive_folder', {})
            if 'error' not in folder_info:
                print(f"Папка Google Drive: {folder_info.get('name', 'N/A')}")
                print(f"Ссылка на папку: {folder_info.get('url', 'N/A')}")
        else:
            # Выполняем полную обработку
            results = pipeline.process_all_images()
            
            if results.get("success", True):
                logger.info(MESSAGES["processing_complete"])
                print(f"\n✅ {MESSAGES['processing_complete']}")
                print(f"Результат сохранен в: {results.get('output_file', args.excel_file)}")
                print(f"Обработано успешно: {results.get('success', 0)}")
                print(f"Ошибок: {results.get('errors', 0)}")
            else:
                logger.error(f"Обработка завершилась с ошибками: {results.get('error', 'Неизвестная ошибка')}")
                sys.exit(1)
    
    except KeyboardInterrupt:
        logger.info("Обработка прервана пользователем")
        print("\n⏹️ Обработка прервана пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        print(f"\n❌ Критическая ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
