import csv
from datetime import datetime

from .debug import info

COLUMNS = ['Дата', 'Время', 'Зона', 'Снимок']


class Journal:
    def __init__(self, path):
        self.path = path
        self.records = []
        self.load()

    def add(self, zones, snapshot):
        now = datetime.now()
        record = {
            'Дата': now.strftime('%d.%m.%Y'),
            'Время': now.strftime('%H:%M:%S'),
            'Зона': ', '.join(zones),
            'Снимок': snapshot.name if snapshot else '',
        }
        self.records.append(record)

        new_file = not self.path.exists()
        with open(self.path, 'a', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=COLUMNS, delimiter=';')
            if new_file:
                writer.writeheader()
            writer.writerow(record)
        return record

    def load(self):
        try:
            with open(self.path, encoding='utf-8-sig', newline='') as f:
                self.records = list(csv.DictReader(f, delimiter=';'))
        except FileNotFoundError:
            self.records = []
        info('Журнал загружен', count=len(self.records))

    def clear(self):
        self.records = []
        if self.path.exists():
            self.path.unlink()
        info('Журнал очищен')
