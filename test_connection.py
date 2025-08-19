"""
Скрипт для тестирования соединения с Google Drive API
Помогает диагностировать проблемы с аутентификацией
"""

import sys
import traceback
from pathlib import Path

def test_imports():
    """Тестирование импорта всех необходимых модулей"""
    print("🔍 Проверка импортов...")
    
    try:
        import config
        print("✅ config.py - OK")
    except Exception as e:
        print(f"❌ config.py - ОШИБКА: {e}")
        return False
    
    try:
        from logger_config import get_logger
        print("✅ logger_config.py - OK")
    except Exception as e:
        print(f"❌ logger_config.py - ОШИБКА: {e}")
        return False
    
    try:
        from google_drive_uploader import create_uploader
        print("✅ google_drive_uploader.py - OK")
    except Exception as e:
        print(f"❌ google_drive_uploader.py - ОШИБКА: {e}")
        return False
    
    try:
        from excel_handler import create_excel_handler
        print("✅ excel_handler.py - OK")
    except Exception as e:
        print(f"❌ excel_handler.py - ОШИБКА: {e}")
        return False
    
    try:
        from image_processor import create_processor
        print("✅ image_processor.py - OK")
    except Exception as e:
        print(f"❌ image_processor.py - ОШИБКА: {e}")
        return False
    
    return True

def check_credentials():
    """Проверка наличия файлов учетных данных"""
    print("\n🔍 Проверка учетных данных...")
    
    cred_dir = Path(__file__).parent / "credentials"
    cred_file = cred_dir / "credentials.json"
    token_file = cred_dir / "token.json"
    
    if not cred_dir.exists():
        print(f"❌ Папка credentials не существует: {cred_dir}")
        return False
    
    if not cred_file.exists():
        print(f"❌ Файл credentials.json не найден: {cred_file}")
        print("   Запустите: python setup_credentials.py")
        return False
    else:
        print(f"✅ credentials.json найден: {cred_file}")
    
    if not token_file.exists():
        print(f"⚠️  Файл token.json не найден: {token_file}")
        print("   Запустите: python setup_credentials.py")
        return False
    else:
        print(f"✅ token.json найден: {token_file}")
    
    return True

def test_google_drive_connection():
    """Тестирование соединения с Google Drive API"""
    print("\n🔍 Тестирование Google Drive API...")
    
    try:
        from google_drive_uploader import create_uploader
        
        print("   Создание экземпляра загрузчика...")
        uploader = create_uploader()
        
        print("   Тестирование соединения...")
        if uploader.test_connection():
            print("✅ Соединение с Google Drive API работает!")
            
            # Получаем информацию о папке
            folder_info = uploader.get_folder_info()
            if 'error' not in folder_info:
                print(f"✅ Папка Google Drive: {folder_info.get('name', 'N/A')}")
                print(f"   ID папки: {folder_info.get('id', 'N/A')}")
                print(f"   Ссылка: {folder_info.get('url', 'N/A')}")
            else:
                print(f"⚠️  Проблема с папкой: {folder_info['error']}")
            
            return True
        else:
            print("❌ Не удалось подключиться к Google Drive API")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка при тестировании Google Drive API:")
        print(f"   {type(e).__name__}: {e}")
        print("\nПодробная информация об ошибке:")
        traceback.print_exc()
        return False

def test_excel_handler():
    """Тестирование обработчика Excel с примером файла"""
    print("\n🔍 Тестирование Excel обработчика...")
    
    try:
        # Сначала создаем пример файла
        print("   Создание примера Excel файла...")
        import subprocess
        result = subprocess.run([sys.executable, "create_sample_excel.py"], 
                              capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"❌ Ошибка создания примера: {result.stderr}")
            return False
        
        # Тестируем обработчик
        from excel_handler import create_excel_handler
        
        example_file = Path(__file__).parent / "examples" / "sample_input.xlsx"
        if not example_file.exists():
            print(f"❌ Пример файла не найден: {example_file}")
            return False
        
        print(f"   Загрузка файла: {example_file}")
        handler = create_excel_handler(str(example_file))
        
        # Валидация структуры
        is_valid, errors = handler.validate_excel_structure()
        if is_valid:
            print("✅ Структура Excel файла валидна")
            
            # Получаем данные
            image_data = handler.get_image_data()
            print(f"✅ Найдено {len(image_data)} изображений для обработки")
            
            return True
        else:
            print(f"❌ Ошибки в структуре Excel: {'; '.join(errors)}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка при тестировании Excel обработчика:")
        print(f"   {type(e).__name__}: {e}")
        traceback.print_exc()
        return False

def test_image_processor():
    """Тестирование процессора изображений"""
    print("\n🔍 Тестирование процессора изображений...")
    
    try:
        from image_processor import create_processor
        
        processor = create_processor()
        print("✅ Процессор изображений создан успешно")
        
        # Тестируем загрузку тестового изображения
        test_url = "https://picsum.photos/200/300"
        print(f"   Тестирование загрузки изображения: {test_url}")
        
        image_data = processor.download_image(test_url)
        print(f"✅ Изображение загружено: {len(image_data)} байт")
        
        # Тестируем обработку
        processed_data, mime_type = processor.process_image(image_data)
        print(f"✅ Изображение обработано: {len(processed_data)} байт, тип: {mime_type}")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка при тестировании процессора изображений:")
        print(f"   {type(e).__name__}: {e}")
        traceback.print_exc()
        return False

def main():
    """Основная функция тестирования"""
    print("🚀 Диагностика проекта image-processor-gdrive")
    print("=" * 50)
    
    # Проверяем все компоненты
    tests = [
        ("Импорты модулей", test_imports),
        ("Учетные данные", check_credentials),
        ("Google Drive API", test_google_drive_connection),
        ("Excel обработчик", test_excel_handler),
        ("Процессор изображений", test_image_processor),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n{'=' * 20} {test_name} {'=' * 20}")
        try:
            results[test_name] = test_func()
        except KeyboardInterrupt:
            print("\n⏹️ Тестирование прервано пользователем")
            break
        except Exception as e:
            print(f"❌ Критическая ошибка в тесте '{test_name}':")
            print(f"   {type(e).__name__}: {e}")
            traceback.print_exc()
            results[test_name] = False
    
    # Итоговый отчет
    print(f"\n{'=' * 50}")
    print("📊 ИТОГОВЫЙ ОТЧЕТ")
    print("=" * 50)
    
    passed = sum(1 for result in results.values() if result)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ ПРОЙДЕН" if result else "❌ ПРОВАЛЕН"
        print(f"{test_name:.<30} {status}")
    
    print(f"\nРезультат: {passed}/{total} тестов пройдено")
    
    if passed == total:
        print("\n🎉 Все тесты пройдены! Проект готов к использованию.")
        print("\nДля запуска обработки используйте:")
        print("python main.py examples/sample_input.xlsx")
    else:
        print(f"\n⚠️  Обнаружены проблемы. Исправьте ошибки перед использованием.")
        
        if not results.get("Учетные данные", True):
            print("\n🔧 Для исправления проблем с учетными данными:")
            print("1. python setup_credentials.py")
            print("2. Убедитесь, что файлы credentials.json и token.json созданы")
        
        if not results.get("Google Drive API", True):
            print("\n🔧 Для исправления проблем с Google Drive API:")
            print("1. Проверьте интернет-соединение")
            print("2. Убедитесь, что токен не истек")
            print("3. Проверьте права доступа к Google Drive")

if __name__ == "__main__":
    main()
