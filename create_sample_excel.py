"""
Скрипт для создания примера входного Excel файла
"""

import pandas as pd
from pathlib import Path

def create_sample_excel():
    """Создание примера Excel файла с тестовыми данными"""
    
    # Создаем пример данных
    sample_data = {
        'name': [
            'Товар 1',
            'Товар 2', 
            'Товар 3',
            'Товар 4',
            'Товар 5'
        ],
        'image_url': [
            'https://picsum.photos/800/600?random=1',
            'https://picsum.photos/800/600?random=2',
            'https://picsum.photos/800/600?random=3',
            'https://picsum.photos/800/600?random=4',
            'https://picsum.photos/800/600?random=5'
        ],
        'description': [
            'Описание товара 1',
            'Описание товара 2',
            'Описание товара 3', 
            'Описание товара 4',
            'Описание товара 5'
        ]
    }
    
    # Создаем DataFrame
    df = pd.DataFrame(sample_data)
    
    # Определяем путь для сохранения
    current_dir = Path(__file__).parent
    examples_dir = current_dir / 'examples'
    examples_dir.mkdir(exist_ok=True)
    
    output_path = examples_dir / 'sample_input.xlsx'
    
    # Сохраняем в Excel файл
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Товары')
    
    print(f"✅ Пример Excel файла создан: {output_path}")
    print("\nСтруктура файла:")
    print("- name: Название товара")
    print("- image_url: Ссылка на исходное изображение")
    print("- description: Описание товара")
    print("\nПосле обработки будут добавлены колонки:")
    print("- gdrive_url: Ссылка на обработанное изображение в Google Drive")
    print("- processing_status: Статус обработки (success/error)")

if __name__ == "__main__":
    create_sample_excel()
