import psutil
import time
from datetime import datetime

# --- Функции для получения информации ---

def get_cpu_info():
    """
    Собирает информацию о загрузке CPU.

    Возвращает:
        dict: Словарь с текущей загрузкой CPU и средними значениями за 1/5/15 минут (если доступно).
    """
    # Текущая загрузка CPU за 1 секунду
    current_cpu = psutil.cpu_percent(interval=1)

    # Попытка получить среднюю загрузку за последние 1, 5 и 15 минут
    # Доступно только на Unix‑системах (Linux, macOS)
    try:
        load_avg = psutil.getloadavg()
        avg1, avg5, avg15 = load_avg
    except AttributeError:
        # На Windows метод getloadavg отсутствует — устанавливаем значения как "N/A"
        avg1 = avg5 = avg15 = "N/A"

    return {
        'current': current_cpu,  # Текущая загрузка в %
        'avg1': avg1,          # Средняя загрузка за 1 минуту
        'avg5': avg5,          # Средняя загрузка за 5 минут
        'avg15': avg15         # Средняя загрузка за 15 минут
    }


def get_memory_info():
    """
    Собирает информацию об использовании памяти (RAM).

    Возвращает:
        dict: Словарь с объёмом памяти в ГБ и процентом использования.
    """
    memory = psutil.virtual_memory()

    # Конвертируем байты в гигабайты
    total_gb = memory.total / (1024 ** 3)
    available_gb = memory.available / (1024 ** 3)
    used_gb = memory.used / (1024 ** 3)

    return {
        'total': round(total_gb, 2),        # Всего физической памяти, ГБ
        'available': round(available_gb, 2), # Доступно памяти, ГБ
        'used': round(used_gb, 2),       # Использовано памяти, ГБ
        'percent': round(memory.percent, 1)  # Процент использования
    }

def get_disk_info(path="/"):
    """
    Собирает информацию об использовании диска.

    Аргументы:
        path (str): Путь к разделу для мониторинга (по умолчанию — корневой раздел).

    Возвращает:
        dict: Словарь с информацией о диске в ГБ и проценте использования.
    """
    try:
        disk_usage = psutil.disk_usage(path)

        # Конвертируем байты в гигабайты
        total_gb = disk_usage.total / (1024 ** 3)
        free_gb = disk_usage.free / (1024 ** 3)
        used_gb = disk_usage.used / (1024 ** 3)

        return {
            'path': path,                   # Путь к разделу
            'total': round(total_gb, 2),   # Общий объём, ГБ
            'free': round(free_gb, 2),     # Свободное место, ГБ
            'used': round(used_gb, 2),    # Занятое место, ГБ
            'percent': round(disk_usage.percent, 1)  # Процент использования
        }
    except PermissionError:
        # Если нет доступа к разделу, возвращаем заглушку
        return {
            'path': path,
            'total': 'N/A',
            'free': 'N/A',
            'used': 'N/A',
            'percent': 'N/A'
        }

def get_network_info():
    """
    Собирает информацию об использовании сети.

    Возвращает:
        dict: Словарь с общим объёмом переданных и полученных данных в ГБ.
    """
    net_io = psutil.net_io_counters()

    # Конвертируем байты в гигабайты
    sent_gb = net_io.bytes_sent / (1024 ** 3)
    recv_gb = net_io.bytes_recv / (1024 ** 3)

    return {
        'sent': round(sent_gb, 2),      # Отправлено данных с момента загрузки, ГБ
        'received': round(recv_gb, 2) # Получено данных с момента загрузки, ГБ
    }

# --- Функция для печати информации ---

def print_system_info():
    """
    Печатает собранную информацию о системе в структурированном виде.
    Использует форматированные строки для красивого отображения данных.
    """
    # Получаем текущее время для отметки в выводе
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Заголовок с разделителем
    print("--- Мониторинг Ресурсов ---")
    print(f"Время: {timestamp}\n")

    # Получаем данные о CPU
    cpu_data = get_cpu_info()
    print("CPU:")
    if cpu_data['avg1'] != "N/A":
        print(f"- Загрузка (1/5/15 мин): {cpu_data['avg1']}%, {cpu_data['avg5']}%, {cpu_data['avg15']}%")
    else:
        print("- Загрузка (1/5/15 мин): N/A")
    print(f"- Текущая загрузка: {cpu_data['current']}%\n")

    # Получаем данные о памяти
    mem_data = get_memory_info()
    print("Память (RAM):")
    print(f"- Всего: {mem_data['total']} GB")
    print(f"- Доступно: {mem_data['available']} GB")
    print(f"- Использовано: {mem_data['used']} GB")
    print(f"- Использование: {mem_data['percent']}%\n")

    # Определяем путь к диску в зависимости от ОС
    disk_path_to_monitor = "/" if psutil.LINUX else "C:\\"
    disk_data = get_disk_info(disk_path_to_monitor)
    print(f"Диск ({disk_data['path']}):")

    # Проверяем, что данные диска доступны (не 'N/A')
    if disk_data['total'] != 'N/A':
        print(f"- Всего: {disk_data['total']} GB")
        print(f"- Свободно: {disk_data['free']} GB")
        print(f"- Занято: {disk_data['used']} GB")
        print(f"- Использование: {disk_data['percent']}%")
    else:
        print("- Ошибка доступа к разделу: данные недоступны")
    print()  # Пустая строка для разделения блоков

    # Получаем данные о сети
    net_data = get_network_info()
    print("Сеть:")
    print(f"- Получено: {net_data['received']} GB")
    print(f"- Отправлено: {net_data['sent']} GB\n")

# --- Основная часть программы ---

if __name__ == "__main__":
    # Устанавливаем интервал обновления (в секундах)
    update_interval = 2

    print("Запуск мониторинга системы...")
    print(f"Обновление каждые {update_interval} секунды. Для остановки нажмите Ctrl+C.\n")

    try:
        # Бесконечный цикл мониторинга
        while True:
            print_system_info()
            # Пауза на заданный интервал
            time.sleep(update_interval)
    except KeyboardInterrupt:
        # Обработка прерывания по Ctrl+C
        print("\nПрограмма завершена пользователем.")
        print("Мониторинг остановлен.")