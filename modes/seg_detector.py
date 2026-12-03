import numpy as np

from core import Detector, info
from core.settings import SEG_INPUT_SIZE, CONF_THRESHOLD, SHOW_CLASSES


class SegDetector(Detector):
    def __init__(self, model_path):
        from ultralytics import YOLO
        info('Загрузка сегментации', str(model_path))
        self.model = YOLO(str(model_path))
        self.class_ids = [i for i, name in self.model.names.items() if name in SHOW_CLASSES]
        info('Сегментация загружена', classes=len(self.model.names))

    def detect(self, frame):
        results = self.model(frame, imgsz=SEG_INPUT_SIZE, conf=CONF_THRESHOLD, classes=self.class_ids, verbose=False)
        r = results[0]

        objects = []
        if r.boxes is None or len(r.boxes) == 0:
            return objects

        if r.masks is not None:
            polygons = r.masks.xy
        else:
            polygons = [None] * len(r.boxes)

        boxes = r.boxes.xyxy.tolist()
        classes = r.boxes.cls.tolist()
        confidences = r.boxes.conf.tolist()

        for box, cls, conf, polygon in zip(boxes, classes, confidences, polygons):
            x1, y1, x2, y2 = map(int, box)
            name = self.model.names[int(cls)]

            if polygon is not None and len(polygon) >= 3:
                contour = polygon.astype(np.int32)
            else:
                contour = None

            objects.append((x1, y1, x2, y2, name, float(conf), contour))

        return objects
