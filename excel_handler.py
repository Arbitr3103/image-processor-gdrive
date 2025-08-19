"""
Модуль для работы с Excel файлами
Обеспечивает чтение исходных данных и запись результатов обработки
"""

import pandas as pd
from typing import List, Dict, Tuple, Optional, Any
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

from config import EXCEL_CONFIG
from logger_config import LoggerMixin, log_function_call


class ExcelHandler(LoggerMixin):
    """
    Класс для работы с Excel файлами
    Обеспечивает чтение входных данных и запись результатов
    """
    
    def __init__(self, file_path: str):
        """
        Инициализация обработчика Excel
        
        Args:
            file_path: Путь к Excel файлу
        """
        self.file_path = Path(file_path)
        self.df = None
        self.workbook = None
        self.worksheet = None
        
        if not self.file_path.exists():
            raise FileNotFoundError(f"Excel файл не найден: {self.file_path}")
        
        self._load_excel()
    
    @log_function_call
    def _load_excel(self) -> None:
        """Загрузка Excel файла"""
        try:
            # Загружаем с помощью pandas для удобства работы с данными
            sheet_name = EXCEL_CONFIG["sheet_name"] or 0
            self.df = pd.read_excel(self.file_path, sheet_name=sheet_name)
            
            # Также загружаем с помощью openpyxl для форматирования
            self.workbook = openpyxl.load_workbook(self.file_path)
            if isinstance(sheet_name, str):
                self.worksheet = self.workbook[sheet_name]
            else:
                self.worksheet = self.workbook.active
            
            self.logger.info(f"Excel файл загружен: {len(self.df)} строк, {len(self.df.columns)} колонок")
            
        except Exception as e:
            self.logger.error(f"Ошибка загрузки Excel файла: {e}")
            raise
    
    @log_function_call
    def get_image_data(self) -> List[Dict[str, Any]]:
        """
        Получение данных об изображениях из Excel файла
        
        Returns:
            Список словарей с данными об изображениях
        """
        try:
            input_column = EXCEL_CONFIG["input_column"]
            name_column = EXCEL_CONFIG["name_column"]
            
            # Проверяем наличие необходимых колонок
            if input_column not in self.df.columns:
                raise ValueError(f"Колонка '{input_column}' не найдена в Excel файле")
            
            image_data = []
            
            for index, row in self.df.iterrows():
                url = row.get(input_column)
                name = row.get(name_column, f"image_{index + 1}")
                
                # Пропускаем пустые строки
                if pd.isna(url) or not str(url).strip():
                    continue
                
                image_data.append({
                    'index': index,
                    'url': str(url).strip(),
                    'name': str(name).strip() if not pd.isna(name) else f"image_{index + 1}",
                    'row_number': index + 2  # +2 потому что индекс с 0, а строки Excel с 1, плюс заголовок
                })
            
            self.logger.info(f"Найдено {len(image_data)} изображений для обработки")
            return image_data
            
        except Exception as e:
            self.logger.error(f"Ошибка получения данных об изображениях: {e}")
            raise
    
    @log_function_call
    def update_gdrive_url(self, row_index: int, gdrive_url: str, status: str = "success") -> None:
        """
        Обновление ссылки на Google Drive для конкретной строки
        
        Args:
            row_index: Индекс строки в DataFrame
            gdrive_url: Ссылка на Google Drive
            status: Статус обработки (success, error)
        """
        try:
            output_column = EXCEL_CONFIG["output_column"]
            
            # Добавляем колонку если её нет
            if output_column not in self.df.columns:
                self.df[output_column] = ""
            
            # Обновляем значение в DataFrame
            self.df.at[row_index, output_column] = gdrive_url
            
            # Также добавляем колонку статуса если её нет
            status_column = "processing_status"
            if status_column not in self.df.columns:
                self.df[status_column] = ""
            
            self.df.at[row_index, status_column] = status
            
            self.logger.debug(f"Обновлена строка {row_index + 2}: {gdrive_url}")
            
        except Exception as e:
            self.logger.error(f"Ошибка обновления строки {row_index}: {e}")
            raise
    
    @log_function_call
    def save_excel(self, output_path: str = None) -> str:
        """
        Сохранение обновленного Excel файла
        
        Args:
            output_path: Путь для сохранения (если None, перезаписывает исходный файл)
            
        Returns:
            Путь к сохраненному файлу
        """
        try:
            if output_path is None:
                # Создаем резервную копию
                backup_path = self.file_path.with_suffix('.backup.xlsx')
                if not backup_path.exists():
                    self.file_path.rename(backup_path)
                    self.logger.info(f"Создана резервная копия: {backup_path}")
                
                output_path = self.file_path
            else:
                output_path = Path(output_path)
            
            # Сохраняем с помощью pandas
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                self.df.to_excel(writer, index=False, sheet_name=self.worksheet.title)
                
                # Применяем форматирование
                self._apply_formatting(writer.sheets[self.worksheet.title])
            
            self.logger.info(f"Excel файл сохранен: {output_path}")
            return str(output_path)
            
        except Exception as e:
            self.logger.error(f"Ошибка сохранения Excel файла: {e}")
            raise
    
    def _apply_formatting(self, worksheet) -> None:
        """
        Применение форматирования к Excel листу
        
        Args:
            worksheet: Лист Excel для форматирования
        """
        try:
            # Форматирование заголовков
            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            header_alignment = Alignment(horizontal="center", vertical="center")
            
            for cell in worksheet[1]:  # Первая строка - заголовки
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
            
            # Автоматическая ширина колонок
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                
                adjusted_width = min(max_length + 2, 50)  # Максимум 50 символов
                worksheet.column_dimensions[column_letter].width = adjusted_width
            
            # Форматирование ссылок на Google Drive
            output_column = EXCEL_CONFIG["output_column"]
            if output_column in self.df.columns:
                col_index = list(self.df.columns).index(output_column) + 1
                col_letter = openpyxl.utils.get_column_letter(col_index)
                
                for row in range(2, len(self.df) + 2):  # Начинаем с 2 строки (после заголовка)
                    cell = worksheet[f"{col_letter}{row}"]
                    if cell.value and str(cell.value).startswith('http'):
                        cell.font = Font(color="0000FF", underline="single")
            
            # Форматирование статусов
            status_column = "processing_status"
            if status_column in self.df.columns:
                col_index = list(self.df.columns).index(status_column) + 1
                col_letter = openpyxl.utils.get_column_letter(col_index)
                
                for row in range(2, len(self.df) + 2):
                    cell = worksheet[f"{col_letter}{row}"]
                    if cell.value == "success":
                        cell.font = Font(color="008000")  # Зеленый
                        cell.fill = PatternFill(start_color="E6FFE6", end_color="E6FFE6", fill_type="solid")
                    elif cell.value == "error":
                        cell.font = Font(color="FF0000")  # Красный
                        cell.fill = PatternFill(start_color="FFE6E6", end_color="FFE6E6", fill_type="solid")
            
            self.logger.debug("Форматирование Excel файла применено")
            
        except Exception as e:
            self.logger.warning(f"Ошибка применения форматирования: {e}")
    
    def get_processing_statistics(self) -> Dict[str, int]:
        """
        Получение статистики обработки
        
        Returns:
            Словарь со статистикой
        """
        try:
            stats = {
                'total': len(self.df),
                'processed': 0,
                'success': 0,
                'error': 0,
                'pending': 0
            }
            
            output_column = EXCEL_CONFIG["output_column"]
            status_column = "processing_status"
            
            if output_column in self.df.columns:
                # Подсчитываем обработанные строки
                processed_mask = self.df[output_column].notna() & (self.df[output_column] != "")
                stats['processed'] = processed_mask.sum()
                
                if status_column in self.df.columns:
                    stats['success'] = (self.df[status_column] == "success").sum()
                    stats['error'] = (self.df[status_column] == "error").sum()
                
                stats['pending'] = stats['total'] - stats['processed']
            else:
                stats['pending'] = stats['total']
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Ошибка получения статистики: {e}")
            return {'error': str(e)}
    
    def validate_excel_structure(self) -> Tuple[bool, List[str]]:
        """
        Валидация структуры Excel файла
        
        Returns:
            Tuple[is_valid, error_messages]: Результат валидации и список ошибок
        """
        errors = []
        
        try:
            # Проверяем наличие обязательных колонок
            input_column = EXCEL_CONFIG["input_column"]
            if input_column not in self.df.columns:
                errors.append(f"Отсутствует обязательная колонка '{input_column}'")
            
            # Проверяем наличие данных
            if len(self.df) == 0:
                errors.append("Excel файл не содержит данных")
            
            # Проверяем наличие URL-ов в колонке изображений
            if input_column in self.df.columns:
                valid_urls = self.df[input_column].notna() & (self.df[input_column] != "")
                if valid_urls.sum() == 0:
                    errors.append(f"Колонка '{input_column}' не содержит валидных URL-ов")
            
            is_valid = len(errors) == 0
            
            if is_valid:
                self.logger.info("Структура Excel файла валидна")
            else:
                self.logger.error(f"Найдены ошибки в структуре Excel файла: {errors}")
            
            return is_valid, errors
            
        except Exception as e:
            error_msg = f"Ошибка валидации Excel файла: {e}"
            self.logger.error(error_msg)
            return False, [error_msg]


def create_excel_handler(file_path: str) -> ExcelHandler:
    """
    Фабричная функция для создания экземпляра обработчика Excel
    
    Args:
        file_path: Путь к Excel файлу
        
    Returns:
        Настроенный экземпляр ExcelHandler
    """
    return ExcelHandler(file_path)
