import time
from datetime import datetime

import cv2

from .debug import info
from .settings import (
    TARGET_CLASSES, CONFIRM_HITS, COOLDOWN_SEC, IGNORE_IF_PERSON, SNAPSHOTS_DIR
)


class Guard:
    def __init__(self, zones, targets=TARGET_CLASSES):
        self.zones = zones
        self.targets = set(targets)
        self.hits = 0
        self.last_alarm = 0.0
        self.enabled = True

    def check(self, objects, frame):
        pet_zones = set()
        person_zones = set()

        for x1, y1, x2, y2, name, conf, contour in objects:
            zone = self.zones.find(x1, y1, x2, y2, contour)
            if zone is None:
                continue
            if name in self.targets:
                pet_zones.add(zone)
            if name == 'person':
                person_zones.add(zone)

        if IGNORE_IF_PERSON and 'person' not in self.targets:
            pet_zones -= person_zones

        if pet_zones:
            self.hits += 1
        else:
            self.hits = 0

        result = {'zones': sorted(pet_zones), 'alarm': False, 'snapshot': None}

        if not self.enabled or self.hits < CONFIRM_HITS:
            return result

        now = time.time()
        if now - self.last_alarm < COOLDOWN_SEC:
            return result

        self.last_alarm = now
        result['alarm'] = True
        result['snapshot'] = self.save_snapshot(frame)
        info('ТРЕВОГА: питомец в зоне', ', '.join(result['zones']), snapshot=str(result['snapshot']))
        return result

    def save_snapshot(self, frame):
        SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
        name = datetime.now().strftime('%Y-%m-%d_%H-%M-%S') + '.jpg'
        path = SNAPSHOTS_DIR / name

        ok, buffer = cv2.imencode('.jpg', frame)
        if ok:
            path.write_bytes(buffer.tobytes())
            return path
        info('Не удалось сохранить снимок')
        return None
