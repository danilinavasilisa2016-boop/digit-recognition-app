import os
import json
import pickle
import numpy as np
from PIL import Image, ImageDraw
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import accuracy_score


class DigitLogic:
    def __init__(self, canvas_size=280, model_path="digit_model.pkl", stats_path="stats.json"):
        self.canvas_size = canvas_size
        self.model_path = model_path
        self.stats_path = stats_path

        # Внутреннее изображение для синхронного рисования с холстом Tkinter
        self.image = Image.new("L", (self.canvas_size, self.canvas_size), color=255)
        self.draw = ImageDraw.Draw(self.image)

        self.model = None
        self.test_accuracy = 0.0
        self.correct_count = 0
        self.wrong_count = 0
        self.history = []

        self.load_stats()
        self.load_or_train_model()

    def load_or_train_model(self):
        """Загружает сохранённую модель или обучает новую на датасете load_digits."""
        if os.path.exists(self.model_path):
            with open(self.model_path, "rb") as f:
                data = pickle.load(f)
                self.model = data["model"]
                self.test_accuracy = data["accuracy"]
        else:
            digits = load_digits()
            X_train, X_test, y_train, y_test = train_test_split(
                digits.data, digits.target, test_size=0.2, random_state=42
            )

            self.model = MLPClassifier(
                hidden_layer_sizes=(128, 64),
                max_iter=500,
                random_state=42
            )
            self.model.fit(X_train, y_train)

            y_pred = self.model.predict(X_test)
            self.test_accuracy = round(accuracy_score(y_test, y_pred) * 100, 2)

            with open(self.model_path, "wb") as f:
                pickle.dump(
                    {"model": self.model, "accuracy": self.test_accuracy},
                    f
                )

    def load_stats(self):
        """Загружает статистику угаданных и ошибочных распознаваний из JSON."""
        if os.path.exists(self.stats_path):
            try:
                with open(self.stats_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.correct_count = data.get("correct", 0)
                    self.wrong_count = data.get("wrong", 0)
                    self.history = data.get("history", [])
            except (json.JSONDecodeError, IOError):
                pass

    def save_stats(self):
        """Сохраняет статистику в файл."""
        data = {
            "correct": self.correct_count,
            "wrong": self.wrong_count,
            "history": self.history
        }
        with open(self.stats_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

    def draw_line(self, x1, y1, x2, y2, brush_size):
        """Рисует линию на внутреннем изображении (вызывается из DrawScreen.draw)."""
        if x1 is None or y1 is None:
            return
        self.draw.line([x1, y1, x2, y2], fill=0, width=brush_size)
        r = brush_size // 2
        self.draw.ellipse([x1 - r, y1 - r, x1 + r, y1 + r], fill=0)
        self.draw.ellipse([x2 - r, y2 - r, x2 + r, y2 + r], fill=0)

    def clear(self):
        """Очищает внутреннее изображение холста."""
        self.image = Image.new("L", (self.canvas_size, self.canvas_size), color=255)
        self.draw = ImageDraw.Draw(self.image)

    def _preprocess_image(self):
        """Подготавливает изображение под формат датасета sklearn load_digits (8x8, шкала 0..16)."""
        img_array = np.array(self.image)
        # Инвертируем цвета: фон становится 0, цифра — до 255
        inv = 255 - img_array

        # Проверяем, пустой ли холст
        if np.max(inv) < 20:
            return None

        # Обрезаем пустые поля вокруг цифры для центрирования
        coords = np.argwhere(inv > 20)
        y0, x0 = coords.min(axis=0)
        y1, x1 = coords.max(axis=0) + 1
        cropped = inv[y0:y1, x0:x1]

        # Добавляем квадратные отступы, чтобы не искажать пропорции цифры
        h, w = cropped.shape
        max_side = max(h, w)
        pad = int(max_side * 0.25)
        padded_size = max_side + 2 * pad
        square = np.zeros((padded_size, padded_size), dtype=np.uint8)

        offset_y = (padded_size - h) // 2
        offset_x = (padded_size - w) // 2
        square[offset_y:offset_y + h, offset_x:offset_x + w] = cropped

        # Масштабируем до 8x8 и приводим яркость к диапазону [0, 16]
        pil_small = Image.fromarray(square).resize((8, 8), Image.Resampling.LANCZOS)
        arr_8x8 = np.array(pil_small, dtype=np.float64)
        if arr_8x8.max() > 0:
            arr_8x8 = (arr_8x8 / arr_8x8.max()) * 16.0

        return arr_8x8.reshape(1, -1)

    def recognize(self):
        """Возвращает (предсказанная_цифра, список_процентов_для_0_9) или None, если холст пуст."""
        features = self._preprocess_image()
        if features is None:
            return None

        probs = self.model.predict_proba(features)[0]
        percentages = [round(float(p) * 100, 1) for p in probs]
        predicted_digit = int(np.argmax(probs))

        self.last_prediction = predicted_digit
        return predicted_digit, percentages

    def record_correct(self):
        """Фиксирует верное распознавание в статистике."""
        self.correct_count += 1
        self.history.append({
            "predicted": getattr(self, "last_prediction", None),
            "actual": getattr(self, "last_prediction", None),
            "is_correct": True
        })
        self.save_stats()

    def record_wrong(self, actual_digit):
        """Фиксирует ошибку и правильную цифру в статистике."""
        self.wrong_count += 1
        self.history.append({
            "predicted": getattr(self, "last_prediction", None),
            "actual": int(actual_digit),
            "is_correct": False
        })
        self.save_stats()

    def get_stats(self):
        """Возвращает словарь с метриками для экрана статистики."""
        return {
            "test_accuracy": self.test_accuracy,
            "correct": self.correct_count,
            "wrong": self.wrong_count
        }