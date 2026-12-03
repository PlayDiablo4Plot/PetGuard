import cv2
import numpy as np

from .settings import ZONE_SHARE


class Zone:
    def __init__(self, name, points=None):
        self.name = name
        self.points = [tuple(p) for p in (points or [])]

    def add_point(self, x, y):
        self.points.append((int(x), int(y)))

    def is_ready(self):
        return len(self.points) >= 3

    def polygon(self):
        return np.array(self.points, dtype=np.int32)

    def contains(self, x, y):
        if not self.is_ready():
            return False
        return cv2.pointPolygonTest(self.polygon(), (float(x), float(y)), False) >= 0

    def contains_box(self, x1, y1, x2, y2):
        foot_x = (x1 + x2) // 2
        foot_y = y2
        return self.contains(foot_x, foot_y)

    def overlap_share(self, contour):
        if not self.is_ready() or contour is None or len(contour) < 3:
            return 0.0

        x, y, w, h = cv2.boundingRect(contour)
        offset = np.array([x, y], dtype=np.int32)

        body = np.zeros((h, w), dtype=np.uint8)
        cv2.fillPoly(body, [contour - offset], 1)

        area = np.zeros((h, w), dtype=np.uint8)
        cv2.fillPoly(area, [self.polygon() - offset], 1)

        total = np.count_nonzero(body)
        if total == 0:
            return 0.0
        inside = np.count_nonzero(body & area)
        return inside / total

    def contains_object(self, x1, y1, x2, y2, contour):
        if contour is None:
            return self.contains_box(x1, y1, x2, y2)
        return self.overlap_share(contour) >= ZONE_SHARE

    def draw(self, frame, color, label, alarm=False, editing=False):
        if not self.points:
            return frame

        if alarm:
            color = (0, 0, 255)
        polygon = self.polygon()

        if self.is_ready() and not editing:
            overlay = frame.copy()
            cv2.fillPoly(overlay, [polygon], color)
            cv2.addWeighted(overlay, 0.25, frame, 0.75, 0, frame)
            cv2.polylines(frame, [polygon], True, color, 2)
        else:
            cv2.polylines(frame, [polygon], False, color, 1)

        for x, y in self.points:
            cv2.circle(frame, (x, y), 4, color, -1)

        x, y = self.points[0]
        cv2.putText(frame, label, (x + 6, max(15, y - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        return frame

    def to_dict(self):
        return {'name': self.name, 'points': [list(p) for p in self.points]}
