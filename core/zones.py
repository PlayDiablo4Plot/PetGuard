import json

from .zone import Zone
from .debug import info

COLORS = [
    (0, 200, 0), (255, 160, 0), (200, 0, 200), (0, 220, 220), (200, 200, 0),
]


class ZoneSet:
    def __init__(self, path):
        self.path = path
        self.zones = []
        self.current = None
        self.load()

    # ---------- рисование зон мышкой ----------

    def next_name(self):
        number = 1
        names = {zone.name for zone in self.zones}
        while f'Зона {number}' in names:
            number += 1
        return f'Зона {number}'

    def add_point(self, x, y):
        if self.current is None:
            self.current = Zone(self.next_name())
        self.current.add_point(x, y)

    def finish(self):
        if self.current is None:
            return False
        if not self.current.is_ready():
            info('Зона не создана: нужно минимум 3 точки')
            self.current = None
            return False
        self.zones.append(self.current)
        info('Зона создана', self.current.name, points=len(self.current.points))
        self.current = None
        return True

    def cancel(self):
        self.current = None

    def remove_last(self):
        if self.zones:
            zone = self.zones.pop()
            info('Зона удалена', zone.name)

    def clear(self):
        self.zones = []
        self.current = None
        info('Все зоны очищены')

    # ---------- проверки ----------

    def find(self, x1, y1, x2, y2, contour):
        for zone in self.zones:
            if zone.contains_object(x1, y1, x2, y2, contour):
                return zone.name
        return None

    def is_ready(self):
        return len(self.zones) > 0

    # ---------- рисование на кадре ----------

    def draw(self, frame, alarm_zones=()):
        for index, zone in enumerate(self.zones):
            color = COLORS[index % len(COLORS)]
            zone.draw(frame, color, str(index + 1), alarm=zone.name in alarm_zones)

        if self.current is not None:
            self.current.draw(frame, (255, 255, 255), str(len(self.zones) + 1), editing=True)
        return frame

    # ---------- файл ----------

    def save(self):
        with open(self.path, 'w', encoding='utf-8') as f:
            json.dump([zone.to_dict() for zone in self.zones], f, ensure_ascii=False, indent=2)
        info('Зоны сохранены', count=len(self.zones))

    def load(self):
        try:
            with open(self.path, encoding='utf-8') as f:
                data = json.load(f)
        except FileNotFoundError:
            info('Файл зон не найден, зон пока нет')
            return

        if data and isinstance(data[0], list):
            data = [{'name': 'Зона 1', 'points': data}]

        self.zones = [Zone(item['name'], item['points']) for item in data]
        info('Зоны загружены', count=len(self.zones))
