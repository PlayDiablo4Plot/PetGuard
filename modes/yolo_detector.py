import cv2
import numpy as np

from core import Detector, info
from core.settings import (
    NAMES_PATH, INPUT_SIZE, CONF_THRESHOLD, NMS_THRESHOLD, SHOW_CLASSES
)


class YoloDetector(Detector):
    def __init__(self, model_path):
        info('Загрузка YOLO', str(model_path))

        with open(NAMES_PATH, encoding='utf-8') as f:
            self.class_names = [line.strip() for line in f if line.strip()]

        self.allowed = np.array([i for i, name in enumerate(self.class_names) if name in SHOW_CLASSES])
        self.net = cv2.dnn.readNetFromONNX(str(model_path))

        info('YOLO загружена', classes=len(self.class_names))

    def detect(self, frame):
        # ---------- подготовка кадра ----------
        height, width = frame.shape[:2]

        side = max(width, height)
        square = np.zeros((side, side, 3), dtype=np.uint8)
        square[:height, :width] = frame

        blob = cv2.dnn.blobFromImage(
            square, 1 / 255, (INPUT_SIZE, INPUT_SIZE), swapRB=True, crop=False
        )

        # ---------- прогон через сеть ----------
        self.net.setInput(blob)
        output = self.net.forward()[0]

        # ---------- выбор класса и уверенности ----------
        scores = output[:, 5:] * output[:, 4:5]
        scores = scores[:, self.allowed]
        best = np.argmax(scores, axis=1)
        class_ids = self.allowed[best]
        confidences = scores[np.arange(len(scores)), best]

        # ---------- отсев слабых ----------
        keep = confidences >= CONF_THRESHOLD
        output = output[keep]
        class_ids = class_ids[keep]
        confidences = confidences[keep]

        # ---------- перевод рамок в размеры кадра ----------
        factor = side / INPUT_SIZE
        boxes = []
        for cx, cy, w, h in output[:, :4]:
            x = int((cx - w / 2) * factor)
            y = int((cy - h / 2) * factor)
            boxes.append([x, y, int(w * factor), int(h * factor)])

        # ---------- убираем дубли ----------
        indices = cv2.dnn.NMSBoxes(
            boxes, confidences.tolist(), CONF_THRESHOLD, NMS_THRESHOLD
        )

        # ---------- формируем ответ ----------
        objects = []
        for i in np.array(indices).flatten():
            x, y, w, h = boxes[i]

            x1, y1 = max(0, x), max(0, y)
            x2, y2 = min(width - 1, x + w), min(height - 1, y + h)

            name = self.class_names[int(class_ids[i])]
            objects.append((x1, y1, x2, y2, name, float(confidences[i]), None))

        return objects
