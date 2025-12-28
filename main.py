import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import subprocess
import sys
import os
import threading

# Определяем путь к ffmpeg.exe (рядом с main.py или в .exe)
def get_ffmpeg_path():
    if getattr(sys, 'frozen', False):
        # Запущен как .exe (PyInstaller)
        return os.path.join(sys._MEIPASS, "ffmpeg.exe")
    else:
        # Запущен как .py
        return os.path.join(os.path.dirname(__file__), "ffmpeg.exe")

# Словарь настроек по уровням сжатия
COMPRESSION_PRESETS = {
    "1": {"crf": "18", "preset": "medium", "audio_bitrate": "128k", "scale": None, "desc": "Высокое качество"},
    "2": {"crf": "24", "preset": "fast", "audio_bitrate": "96k", "scale": None, "desc": "Сбалансированное"},
    "3": {"crf": "28", "preset": "slow", "audio_bitrate": "64k", "scale": None, "desc": "Макс. сжатие"},
}

class VideoCompressorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Сжатие видео")
        self.root.geometry("500x300")
        self.root.resizable(False, False)

        # Путь к видео
        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.compression_level = tk.StringVar(value="2")

        self.create_widgets()

    def create_widgets(self):
        # Выбор файла
        tk.Label(self.root, text="Исходное видео:").pack(pady=(10, 0))
        tk.Entry(self.root, textvariable=self.input_path, width=60, state="readonly").pack(pady=5)
        tk.Button(self.root, text="Выбрать файл...", command=self.select_input).pack()

        # Уровень сжатия
        tk.Label(self.root, text="Уровень сжатия:").pack(pady=(15, 0))
        radio_frame = tk.Frame(self.root)
        radio_frame.pack()
        tk.Radiobutton(radio_frame, text="1 — Высокое качество", variable=self.compression_level, value="1").pack(anchor="w")
        tk.Radiobutton(radio_frame, text="2 — Сбалансированное", variable=self.compression_level, value="2").pack(anchor="w")
        tk.Radiobutton(radio_frame, text="3 — Макс. сжатие", variable=self.compression_level, value="3").pack(anchor="w")

        # Кнопка сжатия
        self.compress_btn = tk.Button(self.root, text="Сжать видео", command=self.start_compression, bg="#4CAF50", fg="white", height=2)
        self.compress_btn.pack(pady=20)

        # Прогресс
        self.progress = ttk.Progressbar(self.root, mode="indeterminate")
        self.progress.pack(fill="x", padx=50)

    def select_input(self):
        path = filedialog.askopenfilename(
            title="Выберите видео",
            filetypes=[("Видеофайлы", "*.mp4 *.avi *.mov *.mkv"), ("Все файлы", "*.*")]
        )
        if path:
            self.input_path.set(path)
            # Автоматически задаём имя выходного файла
            base, ext = os.path.splitext(path)
            self.output_path.set(f"{base}_сжатое{ext}")

    def start_compression(self):
        if not self.input_path.get():
            messagebox.showerror("Ошибка", "Выберите исходное видео!")
            return

        # Отключаем кнопку и запускаем в фоне
        self.compress_btn.config(state="disabled")
        self.progress.start()
        threading.Thread(target=self.compress_video, daemon=True).start()

    def compress_video(self):
        try:
            input_file = self.input_path.get()
            output_file = self.output_path.get()
            level = self.compression_level.get()
            preset = COMPRESSION_PRESETS[level]

            # Формируем аргументы
            args = [
                get_ffmpeg_path(),
                "-i", input_file,
                "-c:v", "libx264",
                "-crf", preset["crf"],
                "-preset", preset["preset"],
                "-c:a", "aac",
                "-b:a", preset["audio_bitrate"]
            ]

            # Добавляем масштабирование, если нужно
            if preset["scale"]:
                args.extend(["-vf", f"scale={preset['scale']}"])

            args.append(output_file)

            # Запускаем FFmpeg
            result = subprocess.run(args, capture_output=True, text=True)

            # Возвращаемся в основной поток для обновления UI
            self.root.after(0, self.on_compression_done, result.returncode, output_file)

        except Exception as e:
            self.root.after(0, messagebox.showerror, "Ошибка", f"Не удалось запустить сжатие:\n{str(e)}")
            self.root.after(0, self.reset_ui)

    def on_compression_done(self, returncode, output_file):
        self.progress.stop()
        self.compress_btn.config(state="normal")
        if returncode == 0:
            messagebox.showinfo("Готово", f"Видео сжато!\nСохранено как:\n{output_file}")
        else:
            messagebox.showerror("Ошибка", "Сжатие завершилось с ошибкой. Проверьте лог.")

    def reset_ui(self):
        self.progress.stop()
        self.compress_btn.config(state="normal")

if __name__ == "__main__":
    root = tk.Tk()
    app = VideoCompressorApp(root)
    root.mainloop()