import os
import tkinter as tk
from tkinter import ttk, simpledialog, messagebox
from PIL import Image, ImageDraw, ImageTk
from logic import DigitLogic

APP_NAME = "Распознавание рукописных цифр"
LOGO_PATH = "logo.png"   # Имя файла вашей картинки
BG_DARK = "#f4f3f8"      # Основной светлый фон
BG_CARD = "#E26E6E"      # Коралловый фон кнопок и шкал
ACCENT = "#e44eb9"       # Ярко-розовый акцент
SUCCESS = "#10B981"      # Зеленый (Верно)
DANGER = "#EF4444"       # Красный (Неверно / Выход)
TEXT_MAIN = "#000000"    # Чёрный текст
TEXT_MUTED = "#333333"   # Тёмно-серый подзаголовок


class AppUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("780x580")
        self.configure(bg=BG_DARK)
        self.resizable(False, False)
        self.create_icon()
        self.setup_styles()

        # Контейнер для всех экранов
        self.container = tk.Frame(self, bg=BG_DARK)
        self.container.pack(fill="both", expand=True)
        self.logic = DigitLogic(canvas_size=280)

        self.screens = {}
        for ScreenClass in (MainMenuScreen, DrawScreen, AccuracyScreen):
            screen = ScreenClass(parent=self.container, controller=self)
            self.screens[ScreenClass] = screen
            screen.place(relwidth=1, relheight=1)

        self.show_screen(MainMenuScreen)

    def create_icon(self):
        if os.path.exists(LOGO_PATH):
            img = Image.open(LOGO_PATH).resize((64, 64), Image.Resampling.LANCZOS)
        else:
            # Запасная иконка, если файл logo.png ещё не добавлен в папку
            img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            draw.rounded_rectangle([4, 4, 60, 60], radius=14, fill=ACCENT)
            draw.text((24, 18), "7", fill="#FFFFFF")

        self.icon_photo = ImageTk.PhotoImage(img)
        self.iconphoto(False, self.icon_photo)

    def setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Bar.Horizontal.TProgressbar",
            troughcolor="#E2E0EC",
            background=ACCENT,
            bordercolor=BG_DARK,
            thickness=16
        )

    def show_screen(self, screen_class):
        screen = self.screens[screen_class]
        if hasattr(screen, "refresh"):
            screen.refresh()
        screen.tkraise()


class MainMenuScreen(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=BG_DARK)

        # Картинка по центру главного меню
        if os.path.exists(LOGO_PATH):
            logo_img = Image.open(LOGO_PATH).resize((110, 110), Image.Resampling.LANCZOS)
            self.logo_photo = ImageTk.PhotoImage(logo_img)
            tk.Label(self, image=self.logo_photo, bg=BG_DARK).pack(pady=(35, 10))
        else:
            # Отступ сверху, если картинки пока нет
            tk.Frame(self, height=50, bg=BG_DARK).pack()

        tk.Label(
            self, text=APP_NAME, font=("Segoe UI", 26, "bold"),
            fg=ACCENT, bg=BG_DARK
        ).pack(pady=(5, 5))

        tk.Label(
            self, text="Нейросетевой классификатор цифр (0–9)",
            font=("Segoe UI", 12), fg=TEXT_MUTED, bg=BG_DARK
        ).pack(pady=(0, 30))

        btn_style = {
            "font": ("Segoe UI", 13, "bold"),
            "width": 22, "pady": 10, "bd": 0, "cursor": "hand2"
        }

        tk.Button(
            self, text="Рисовать", bg=ACCENT, fg="#FFFFFF",
            command=lambda: controller.show_screen(DrawScreen), **btn_style
        ).pack(pady=8)

        tk.Button(
            self, text="Точность модели", bg=BG_CARD, fg=TEXT_MAIN,
            command=lambda: controller.show_screen(AccuracyScreen), **btn_style
        ).pack(pady=8)

        tk.Button(
            self, text="Выход", bg=DANGER, fg="#FFFFFF",
            command=controller.destroy, **btn_style
        ).pack(pady=8)


class DrawScreen(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=BG_DARK)
        self.brush_size = 18
        self.last_x, self.last_y = None, None
        self.controller = controller

        # Верхняя панель с кнопкой Назад
        top_bar = tk.Frame(self, bg=BG_DARK)
        top_bar.pack(fill="x", padx=20, pady=15)
        tk.Button(
            top_bar, text="← Назад", font=("Segoe UI", 11, "bold"),
            bg=BG_CARD, fg=TEXT_MAIN, bd=0, padx=15, pady=6, cursor="hand2",
            command=lambda: controller.show_screen(MainMenuScreen)
        ).pack(side="left")

        content = tk.Frame(self, bg=BG_DARK)
        content.pack(fill="both", expand=True, padx=30)

        # Левая колонка: Холст и управление
        left_col = tk.Frame(content, bg=BG_DARK)
        left_col.pack(side="left", anchor="n")

        self.canvas = tk.Canvas(
            left_col, width=280, height=280, bg="white",
            highlightthickness=3, highlightbackground=ACCENT, cursor="cross"
        )
        self.canvas.pack()

        self.canvas.bind("<Button-1>", self.start_draw)
        self.canvas.bind("<B1-Motion>", self.draw)
        self.canvas.bind("<ButtonRelease-1>", self.stop_draw)

        tk.Label(
            left_col, text="Толщина кисти:", font=("Segoe UI", 10, "bold"),
            fg=TEXT_MUTED, bg=BG_DARK
        ).pack(pady=(12, 0))

        self.slider = tk.Scale(
            left_col, from_=8, to=36, orient="horizontal",
            bg=BG_DARK, fg=TEXT_MAIN, highlightthickness=0, troughcolor="#E2E0EC",
            activebackground=ACCENT, length=280, command=self.set_brush
        )
        self.slider.set(self.brush_size)
        self.slider.pack()

        btn_row = tk.Frame(left_col, bg=BG_DARK)
        btn_row.pack(pady=12)

        tk.Button(
            btn_row, text="Очистить", font=("Segoe UI", 11, "bold"),
            bg=BG_CARD, fg=TEXT_MAIN, bd=0, padx=20, pady=8, cursor="hand2",
            command=self.clear_canvas
        ).pack(side="left", padx=5)

        tk.Button(
            btn_row, text="Распознать", font=("Segoe UI", 11, "bold"),
            bg=ACCENT, fg="#FFFFFF", bd=0, padx=20, pady=8, cursor="hand2",
            command=self.on_recognize_click
        ).pack(side="left", padx=5)

        # Кнопки обратной связи (появляются после распознавания)
        self.fb_frame = tk.Frame(left_col, bg=BG_DARK)
        tk.Label(
            self.fb_frame, text="Угадала?", font=("Segoe UI", 10, "bold"),
            fg=TEXT_MAIN, bg=BG_DARK
        ).pack(pady=(0, 5))

        fb_btns = tk.Frame(self.fb_frame, bg=BG_DARK)
        fb_btns.pack()

        tk.Button(
            fb_btns, text="Верно", font=("Segoe UI", 10, "bold"),
            bg=SUCCESS, fg="#FFFFFF", bd=0, padx=20, pady=6, cursor="hand2",
            command=self.on_correct_click
        ).pack(side="left", padx=5)

        tk.Button(
            fb_btns, text="Неверно", font=("Segoe UI", 10, "bold"),
            bg=DANGER, fg="#FFFFFF", bd=0, padx=20, pady=6, cursor="hand2",
            command=self.on_wrong_click
        ).pack(side="left", padx=5)

        # Правая колонка: Результат и 10 шкал уверенности
        right_col = tk.Frame(content, bg=BG_DARK)
        right_col.pack(side="right", fill="both", expand=True, padx=(35, 0))

        self.result_label = tk.Label(
            right_col, text="Результат: ?", font=("Segoe UI", 24, "bold"),
            fg=ACCENT, bg=BG_DARK
        )
        self.result_label.pack(pady=(0, 15))

        self.bars = []
        self.pct_labels = []
        for digit in range(10):
            row = tk.Frame(right_col, bg=BG_DARK)
            row.pack(fill="x", pady=3)

            tk.Label(
                row, text=f"Цифра {digit}:", font=("Segoe UI", 10, "bold"),
                fg=TEXT_MAIN, bg=BG_DARK, width=8, anchor="w"
            ).pack(side="left")

            bar = ttk.Progressbar(
                row, style="Bar.Horizontal.TProgressbar",
                orient="horizontal", length=210, mode="determinate", maximum=100
            )
            bar.pack(side="left", padx=5)

            pct = tk.Label(
                row, text="0%", font=("Segoe UI", 10, "bold"),
                fg=TEXT_MUTED, bg=BG_DARK, width=5, anchor="e"
            )
            pct.pack(side="left")

            self.bars.append(bar)
            self.pct_labels.append(pct)

    def set_brush(self, val):
        self.brush_size = int(val)

    def start_draw(self, event):
        self.last_x, self.last_y = event.x, event.y

    def draw(self, event):
        if self.last_x is not None and self.last_y is not None:
            self.canvas.create_line(
                self.last_x, self.last_y, event.x, event.y,
                width=self.brush_size, fill="black", capstyle=tk.ROUND, smooth=True
            )
            self.controller.logic.draw_line(
                self.last_x, self.last_y, event.x, event.y, self.brush_size
            )
            self.last_x, self.last_y = event.x, event.y

    def stop_draw(self, event):
        self.last_x, self.last_y = None, None

    def clear_canvas(self):
        self.canvas.delete("all")
        self.controller.logic.clear()
        self.result_label.config(text="Результат: ?")
        self.fb_frame.pack_forget()
        for bar, lbl in zip(self.bars, self.pct_labels):
            bar["value"] = 0
            lbl.config(text="0%")

    def on_recognize_click(self):
        result = self.controller.logic.recognize()
        if result is None:
            messagebox.showwarning("Пустой холст", "Сначала нарисуйте цифру!")
            return

        pred, percentages = result
        self.result_label.config(text=f"Результат: {pred}")
        for i, pct in enumerate(percentages):
            self.bars[i]["value"] = pct
            self.pct_labels[i].config(text=f"{pct}%")
        self.fb_frame.pack(pady=5)

    def on_correct_click(self):
        self.controller.logic.record_correct()
        self.fb_frame.pack_forget()
        messagebox.showinfo("Сохранено", "Ответ «Верно» записан в статистику.")

    def on_wrong_click(self):
        digit = simpledialog.askinteger(
            "Ввод", "Введите правильную цифру (0–9):", minvalue=0, maxvalue=9, parent=self
        )
        if digit is not None:
            self.controller.logic.record_wrong(digit)
            self.fb_frame.pack_forget()
            messagebox.showinfo("Сохранено", f"Ошибка записана. Правильная цифра: {digit}.")


class AccuracyScreen(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=BG_DARK)
        self.controller = controller

        top_bar = tk.Frame(self, bg=BG_DARK)
        top_bar.pack(fill="x", padx=20, pady=15)
        tk.Button(
            top_bar, text="← Назад", font=("Segoe UI", 11, "bold"),
            bg=BG_CARD, fg=TEXT_MAIN, bd=0, padx=15, pady=6, cursor="hand2",
            command=lambda: controller.show_screen(MainMenuScreen)
        ).pack(side="left")

        tk.Label(
            self, text="Точность модели и статистика",
            font=("Segoe UI", 22, "bold"), fg=ACCENT, bg=BG_DARK
        ).pack(pady=(50, 20))

        self.test_acc_label = tk.Label(
            self, text="Точность на тестовой выборке: 0.0%",
            font=("Segoe UI", 14, "bold"), fg=TEXT_MAIN, bg=BG_DARK
        )
        self.test_acc_label.pack(pady=10)

        self.stats_label = tk.Label(
            self, text="Угадано: 0\nОшибок: 0",
            font=("Segoe UI", 14), fg=TEXT_MUTED, bg=BG_DARK
        )
        self.stats_label.pack(pady=20)

    def refresh(self):
        stats = self.controller.logic.get_stats()
        self.test_acc_label.config(
            text=f"Точность на тестовой выборке: {stats['test_accuracy']}%"
        )
        self.stats_label.config(
            text=f"Угадано: {stats['correct']}\nОшибок: {stats['wrong']}"
        )


if __name__ == "__main__":
    app = AppUI()
    app.mainloop()