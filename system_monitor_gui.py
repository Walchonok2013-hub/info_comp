import psutil
import time
from datetime import datetime
import tkinter as tk
from tkinter import ttk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from collections import deque
import threading

# --- Настройки ---
HISTORY_LENGTH = 60          # Количество точек на графике (60 секунд)
UPDATE_INTERVAL = 1          # Интервал обновления в секундах


class SystemMonitorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Мониторинг системы с графиками")
        
        # ВАЖНО: Не задаем жесткий размер, чтобы избежать проблем при разворачивании.
        # Вместо этого задаем минимальный размер, ниже которого окно не сожмется.
        self.root.minsize(900, 700) 

        # Инициализация истории данных
        self.cpu_history = deque(maxlen=HISTORY_LENGTH)
        self.ram_history = deque(maxlen=HISTORY_LENGTH)
        self.time_history = deque(maxlen=HISTORY_LENGTH)
        
        # История для сети (МБ/с)
        self.net_sent_history = deque(maxlen=HISTORY_LENGTH)
        self.net_recv_history = deque(maxlen=HISTORY_LENGTH)

        # Переменные для расчета скорости сети
        self.last_net_counters = None
        self.last_net_time = None

        # Основной фрейм
        main_frame = ttk.Frame(root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Растягиваем main_frame на всё окно
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        
        # КРИТИЧНО: Указываем, что строка с графиками (row 1) должна растягиваться.
        # Строка с кнопками (row 2) имеет weight=0 (по умолчанию), поэтому она не будет расти,
        # а останется компактной внизу.
        main_frame.rowconfigure(1, weight=1) 

        # 1. Фрейм для текстовых данных
        text_frame = ttk.LabelFrame(main_frame, text="Текущие показатели", padding="10")
        text_frame.grid(row=0, column=0, padx=5, pady=5, sticky=(tk.W, tk.E))
        text_frame.columnconfigure(0, weight=1)
        text_frame.rowconfigure(0, weight=1)

        self.text_output = tk.Text(text_frame, height=12, width=60, state='disabled')
        self.text_output.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 2. Фрейм для графиков
        graph_frame = ttk.LabelFrame(main_frame, text="Графики загрузки", padding="10")
        graph_frame.grid(row=1, column=0, padx=5, pady=5, sticky=(tk.W, tk.E, tk.N, tk.S))
        graph_frame.columnconfigure(0, weight=1)
        graph_frame.rowconfigure(0, weight=1)

        # Создаем 3 подграфика. Уменьшили figsize до (10, 6), чтобы не было переполнения.
        # Matplotlib сам подстроится под размер canvas благодаря sticky=NSEW.
        self.figure, (self.cpu_ax, self.ram_ax, self.net_ax) = plt.subplots(3, 1, figsize=(10, 6))
        
        self.canvas = FigureCanvasTkAgg(self.figure, graph_frame)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 3. Кнопки управления
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=2, column=0, pady=15, sticky=(tk.W, tk.E))
        
        # Разрешаем растягивание колонок равномерно
        button_frame.columnconfigure(0, weight=1)
        button_frame.columnconfigure(1, weight=1)
        button_frame.columnconfigure(2, weight=1)

        self.btn_start = ttk.Button(button_frame, text="Старт", command=self.start_monitoring)
        self.btn_start.grid(row=0, column=0, padx=10, pady=5, sticky=(tk.W, tk.E))

        self.btn_stop = ttk.Button(button_frame, text="Стоп", command=self.stop_monitoring, state='disabled')
        self.btn_stop.grid(row=0, column=1, padx=10, pady=5, sticky=(tk.W, tk.E))

        btn_exit = ttk.Button(button_frame, text="Выход", command=self.root.quit)
        btn_exit.grid(row=0, column=2, padx=10, pady=5, sticky=(tk.W, tk.E))

        # Флаг и поток
        self.monitoring_active = False
        self.monitoring_thread = None


    def get_cpu_info(self):
        """Собирает информацию о загрузке CPU."""
        current_cpu = psutil.cpu_percent(interval=0.5)
        try:
            load_avg = psutil.getloadavg()
            avg1, avg5, avg15 = load_avg
        except AttributeError:
            avg1 = avg5 = avg15 = "N/A"
        return {
            'current': current_cpu,
            'avg1': avg1,
            'avg5': avg5,
            'avg15': avg15
        }

    def get_memory_info(self):
        """Собирает информацию об использовании памяти (RAM)."""
        memory = psutil.virtual_memory()
        total_gb = memory.total / (1024 ** 3)
        available_gb = memory.available / (1024 ** 3)
        used_gb = memory.used / (1024 ** 3)
        return {
            'total': round(total_gb, 2),
            'available': round(available_gb, 2),
            'used': round(used_gb, 2),
            'percent': round(memory.percent, 1)
        }

    def get_network_info(self):
        """Вычисляет скорость сети (МБ/с) на основе разницы замеров."""
        current_counters = psutil.net_io_counters()
        current_time = time.time()

        sent_speed = 0.0
        recv_speed = 0.0

        if self.last_net_counters is not None:
            time_diff = current_time - self.last_net_time
            if time_diff > 0:
                bytes_sent = current_counters.bytes_sent - self.last_net_counters.bytes_sent
                bytes_recv = current_counters.bytes_recv - self.last_net_counters.bytes_recv
                
                # Переводим байты в мегабайты и делим на время
                sent_speed = (bytes_sent / (1024 ** 2)) / time_diff
                recv_speed = (bytes_recv / (1024 ** 2)) / time_diff

        # Сохраняем данные для следующего замера
        self.last_net_counters = current_counters
        self.last_net_time = current_time

        return {
            'sent_mbps': round(sent_speed, 2),
            'recv_mbps': round(recv_speed, 2)
        }

    def print_system_info(self):
        """Обновляет текстовую область с информацией о системе."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cpu_data = self.get_cpu_info()
        mem_data = self.get_memory_info()
        net_data = self.get_network_info()

        self.text_output.config(state='normal')
        self.text_output.delete(1.0, tk.END)
        
        self.text_output.insert(tk.END, f"--- Мониторинг Ресурсов ---\n")
        self.text_output.insert(tk.END, f"Время: {timestamp}\n\n")

        self.text_output.insert(tk.END, "CPU:\n")
        if cpu_data['avg1'] != "N/A":
            self.text_output.insert(tk.END, f"- Загрузка (1/5/15 мин): {cpu_data['avg1']}%, {cpu_data['avg5']}%, {cpu_data['avg15']}%\n")
        else:
            self.text_output.insert(tk.END, "- Загрузка (1/5/15 мин): N/A\n")
        self.text_output.insert(tk.END, f"- Текущая загрузка: {cpu_data['current']}%\n\n")

        self.text_output.insert(tk.END, "Память (RAM):\n")
        self.text_output.insert(tk.END, f"- Всего: {mem_data['total']} GB\n")
        self.text_output.insert(tk.END, f"- Доступно: {mem_data['available']} GB\n")
        self.text_output.insert(tk.END, f"- Использовано: {mem_data['used']} GB\n")
        self.text_output.insert(tk.END, f"- Использование: {mem_data['percent']}%\n\n")
        
        self.text_output.insert(tk.END, "Сеть:\n")
        self.text_output.insert(tk.END, f"- Скорость отдачи (Upload): {net_data['sent_mbps']} МБ/с\n")
        self.text_output.insert(tk.END, f"- Скорость загрузки (Download): {net_data['recv_mbps']} МБ/с\n")
        
        self.text_output.config(state='disabled')

    def update_graphs(self):
        """Обновляет графики с текущими данными."""
        cpu_data = self.get_cpu_info()
        mem_data = self.get_memory_info()
        net_data = self.get_network_info()

        # Добавляем в историю
        current_time = time.time()
        self.cpu_history.append(cpu_data['current'])
        self.ram_history.append(mem_data['percent'])
        self.time_history.append(current_time)
        
        # Добавляем историю сети
        self.net_sent_history.append(net_data['sent_mbps'])
        self.net_recv_history.append(net_data['recv_mbps'])

        # Очищаем оси
        self.cpu_ax.clear()
        self.ram_ax.clear()
        self.net_ax.clear()

        times = list(self.time_history)
        if times:
            # ИСПРАВЛЕНИЕ ОШИБКИ: берем первое значение списка
            start_time = times[0]
            x_data = [t - start_time for t in times]

            y_cpu = list(self.cpu_history)
            y_ram = list(self.ram_history)
            y_sent = list(self.net_sent_history)
            y_recv = list(self.net_recv_history)

            # Рисуем график CPU
            self.cpu_ax.plot(x_data, y_cpu, 'b-', linewidth=2, label='CPU %')
            self.cpu_ax.set_title('Загрузка CPU')
            self.cpu_ax.set_ylabel('Процент')
            self.cpu_ax.set_ylim(0, 100)
            self.cpu_ax.grid(True, linestyle='--', alpha=0.5)
            self.cpu_ax.legend(loc='upper right')

            # Рисуем график RAM
            self.ram_ax.plot(x_data, y_ram, 'r-', linewidth=2, label='RAM %')
            self.ram_ax.set_title('Использование RAM')
            self.ram_ax.set_ylabel('Процент')
            self.ram_ax.set_ylim(0, 100)
            self.ram_ax.grid(True, linestyle='--', alpha=0.5)
            self.ram_ax.legend(loc='upper right')

            # Рисуем график Сети
            self.net_ax.plot(x_data, y_sent, 'g--', linewidth=2, label='Upload (MB/s)')
            self.net_ax.plot(x_data, y_recv, 'm-.', linewidth=2, label='Download (MB/s)')
            self.net_ax.set_title('Сетевая активность')
            self.net_ax.set_xlabel('Время (сек)')
            self.net_ax.set_ylabel('МБ/с')
            # Динамический лимит по Y для сети
            max_net = max(y_sent + y_recv) if (y_sent or y_recv) else 10
            self.net_ax.set_ylim(0, max(10, max_net * 1.2)) 
            self.net_ax.grid(True, linestyle='--', alpha=0.5)
            self.net_ax.legend(loc='upper right')

        self.canvas.draw()

    def monitoring_loop(self):
        """Основной цикл мониторинга (работает в отдельном потоке)."""
        while self.monitoring_active:
            self.print_system_info()
            self.update_graphs()
            time.sleep(UPDATE_INTERVAL)

    def start_monitoring(self):
        """Запускает мониторинг в отдельном потоке."""
        if not self.monitoring_active:
            self.monitoring_active = True
            self.btn_start.config(state='disabled')
            self.btn_stop.config(state='normal')
            
            self.monitoring_thread = threading.Thread(target=self.monitoring_loop, daemon=True)
            self.monitoring_thread.start()

    def stop_monitoring(self):
        """Останавливает мониторинг."""
        self.monitoring_active = False
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=1.0)
        
        self.btn_start.config(state='normal')
        self.btn_stop.config(state='disabled')


def main():
    root = tk.Tk()
    app = SystemMonitorApp(root)

    def on_closing():
        app.stop_monitoring()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()

