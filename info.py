import psutil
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