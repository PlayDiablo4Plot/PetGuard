import os
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox

import cv2
import numpy as np
from PIL import Image, ImageTk

from .factory import MetaRegisteredClasses
from .settings import (
    WINDOW_TITLE, WINDOW_WIDTH, WINDOW_HEIGHT, SOURCE,
    ZONE_PATH, TARGET_CLASSES, CONFIRM_HITS, DETERRENT,
    MODELS, DEFAULT_MODEL, PRELOAD_MODELS, IGNORE_IF_PERSON,
    JOURNAL_PATH, SNAPSHOTS_DIR
)
from .source import VideoSource
from .zones import ZoneSet, COLORS
from .guard import Guard
from .journal import Journal
from .theme import (
    apply_theme, PANEL, FIELD, HOVER, TEXT, MUTED, ACCENT, DANGER, WARNING, OFF, FONT
)
from .debug import info

SNAP = 15


def bgr_to_hex(color):
    b, g, r = color
    return f'#{r:02x}{g:02x}{b:02x}'


def open_path(path):
    try:
        os.startfile(path)
    except Exception as error:
        info('Не удалось открыть', str(path), error=str(error))


class App(MetaRegisteredClasses):
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(WINDOW_TITLE)
        self.root.geometry(f'{WINDOW_WIDTH}x{WINDOW_HEIGHT}')
        self.root.minsize(900, 600)
        apply_theme(self.root)

        self.source = VideoSource(SOURCE)
        self.model_name = DEFAULT_MODEL
        self.detector = self.create_detector(DEFAULT_MODEL)
        self.detector.detect(np.zeros((self.source.height, self.source.width, 3), dtype=np.uint8))
        self.detectors = {DEFAULT_MODEL: self.detector}

        if PRELOAD_MODELS:
            self.preload_models()

        self.loading_model = None
        self.deterrent = MetaRegisteredClasses.registered[DETERRENT]()
        self.zones = ZoneSet(ZONE_PATH)
        self.guard = Guard(self.zones)
        self.journal = Journal(JOURNAL_PATH)

        self.build_ui()

        self.photo = None
        self.running = True

        self.lock = threading.Lock()
        self.last_frame = None
        self.objects = []
        self.detect_ms = 0

        self.alarm_zones = []
        self.alarms = 0
        self.alarm_until = 0.0
        self.last_alarm_zones = []
        self.new_alarms = []
        self.zones_shown = None

        self.detect_thread = threading.Thread(target=self.detect_loop, daemon=True)

        self.root.protocol('WM_DELETE_WINDOW', self.on_close)

    # ---------- оформление окна ----------

    def card(self, parent, title):
        frame = ttk.Frame(parent, style='Card.TFrame', padding=12)
        frame.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(frame, text=title.upper(), style='Section.TLabel').pack(anchor='w', pady=(0, 8))
        return frame

    def build_ui(self):
        # ---------- шапка: название и «табло» состояния ----------
        header = ttk.Frame(self.root, padding=(16, 12, 16, 8))
        header.pack(side=tk.TOP, fill=tk.X)
        ttk.Label(header, text='🐾 Котонадзор', style='Title.TLabel').pack(side=tk.LEFT)
        self.badge = tk.Label(header, text='', fg='white', bg=ACCENT, font=(FONT, 11, 'bold'), padx=14, pady=4)
        self.badge.pack(side=tk.RIGHT)

        # ---------- строка статуса внизу ----------
        self.status = ttk.Label(self.root, text='Запуск...', style='Status.TLabel', anchor='w')
        self.status.pack(side=tk.BOTTOM, fill=tk.X)

        # ---------- боковая панель справа ----------
        side = ttk.Frame(self.root, padding=(0, 0, 16, 10), width=340)
        side.pack(side=tk.RIGHT, fill=tk.Y)
        side.pack_propagate(False)

        # ---------- карточка «Охрана» ----------
        guard_card = self.card(side, 'Охрана')
        self.guard_button = ttk.Button(guard_card, text='Охрана включена', style='Accent.TButton',
                                       command=self.toggle_guard)
        self.guard_button.pack(fill=tk.X)
        self.test_mode = tk.BooleanVar(value=False)
        ttk.Checkbutton(guard_card, text='Тест на человеке (нарушитель — person)', variable=self.test_mode,
                        command=self.toggle_test_mode, style='Card.TCheckbutton').pack(anchor='w', pady=(8, 2))
        self.intruder_label = ttk.Label(guard_card, text='Нарушитель: нет', style='Card.TLabel')
        self.intruder_label.pack(anchor='w')

        # ---------- карточка «Модель» ----------
        model_card = self.card(side, 'Модель')
        self.model_box = ttk.Combobox(model_card, values=list(MODELS), state='readonly')
        self.model_box.set(DEFAULT_MODEL)
        self.model_box.pack(fill=tk.X)
        self.model_box.bind('<<ComboboxSelected>>', self.on_model_selected)
        self.speed_label = ttk.Label(model_card, text='', style='Muted.TLabel')
        self.speed_label.pack(anchor='w', pady=(6, 0))

        # ---------- карточка «Зоны» ----------
        zones_card = self.card(side, 'Зоны')
        self.zones_list = tk.Listbox(zones_card, height=5, bg=FIELD, fg=TEXT, bd=0, highlightthickness=0,
                                     selectbackground=HOVER, activestyle='none', font=(FONT, 10))
        self.zones_list.pack(fill=tk.X)
        buttons = ttk.Frame(zones_card, style='Card.TFrame')
        buttons.pack(fill=tk.X, pady=(8, 0))
        buttons.columnconfigure((0, 1), weight=1)
        ttk.Button(buttons, text='Готово', command=self.finish_zone).grid(row=0, column=0, sticky='ew', padx=(0, 3))
        ttk.Button(buttons, text='Сохранить', command=self.save_zones).grid(row=0, column=1, sticky='ew', padx=(3, 0))
        ttk.Button(buttons, text='Удалить последнюю', command=self.remove_last_zone).grid(
            row=1, column=0, sticky='ew', padx=(0, 3), pady=(6, 0))
        ttk.Button(buttons, text='Очистить все', style='Danger.TButton', command=self.clear_zones).grid(
            row=1, column=1, sticky='ew', padx=(3, 0), pady=(6, 0))
        ttk.Label(zones_card, text='ЛКМ по видео — точка зоны · Enter — готово · ПКМ — отмена',
                  style='Muted.TLabel', wraplength=290).pack(anchor='w', pady=(8, 0))

        # ---------- видео слева ----------
        video_area = ttk.Frame(self.root, padding=(16, 0, 16, 10))
        video_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.video_border = tk.Frame(video_area, bg=PANEL, padx=3, pady=3)
        self.video_border.pack(anchor='nw')
        self.video = tk.Label(self.video_border, bg='black', bd=0)
        self.video.pack()
        self.video.bind('<Button-1>', self.on_left_click)
        self.video.bind('<Button-3>', self.on_right_click)

        # ---------- журнал проникновений — под видео, занимает всё оставшееся место ----------
        journal_card = ttk.Frame(video_area, style='Card.TFrame', padding=(12, 8, 12, 12))
        journal_card.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        title_row = ttk.Frame(journal_card, style='Card.TFrame')
        title_row.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(title_row, text='ЖУРНАЛ ПРОНИКНОВЕНИЙ', style='Section.TLabel').pack(side=tk.LEFT)
        ttk.Button(title_row, text='Очистить', style='Danger.TButton',
                   command=self.clear_journal).pack(side=tk.RIGHT)
        ttk.Button(title_row, text='Папка снимков',
                   command=lambda: open_path(SNAPSHOTS_DIR)).pack(side=tk.RIGHT, padx=6)

        table = ttk.Frame(journal_card, style='Card.TFrame')
        table.pack(fill=tk.BOTH, expand=True)
        columns = ('date', 'time', 'zone', 'snapshot')
        self.journal_view = ttk.Treeview(table, columns=columns, show='headings', selectmode='browse', height=4)
        for column, title, width in zip(columns, ('Дата', 'Время', 'Зона', 'Снимок (двойной щелчок)'), (90, 80, 160, 260)):
            self.journal_view.heading(column, text=title, anchor='w')
            self.journal_view.column(column, width=width, anchor='w')
        scroll = ttk.Scrollbar(table, orient=tk.VERTICAL, command=self.journal_view.yview)
        self.journal_view.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.journal_view.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.journal_view.bind('<Double-1>', self.open_snapshot)
        self.snapshot_of = {}
        for record in self.journal.records:
            self.show_record(record)

        self.root.bind('<Return>', lambda event: self.finish_zone())

    # ---------- журнал ----------

    def show_record(self, record):
        row = self.journal_view.insert('', 0, values=(record['Дата'], record['Время'], record['Зона'], record['Снимок']))
        self.snapshot_of[row] = record['Снимок']

    def open_snapshot(self, event):
        row = self.journal_view.focus()
        name = self.snapshot_of.get(row)
        if name:
            open_path(SNAPSHOTS_DIR / name)

    def clear_journal(self):
        if messagebox.askyesno('Журнал', 'Очистить журнал проникновений?\nСнимки в папке останутся.'):
            self.journal.clear()
            self.journal_view.delete(*self.journal_view.get_children())
            self.snapshot_of = {}

    # ---------- модели ----------

    def create_detector(self, name):
        class_name, model_path = MODELS[name]
        detector_class = MetaRegisteredClasses.registered[class_name]
        return detector_class(model_path)

    def on_model_selected(self, event):
        name = self.model_box.get()
        if name == self.model_name or self.loading_model:
            return
        self.loading_model = name
        info('Смена модели', name)
        threading.Thread(target=self.load_model, args=(name,), daemon=True).start()

    def preload_models(self):
        blank = np.zeros((self.source.height, self.source.width, 3), dtype=np.uint8)
        for name in MODELS:
            if name in self.detectors:
                continue
            try:
                detector = self.create_detector(name)
                detector.detect(blank)
                self.detectors[name] = detector
                info('Модель загружена заранее', name)
            except Exception as error:
                info('Не удалось загрузить заранее', name, error=str(error))

    def load_model(self, name):
        try:
            detector = self.detectors.get(name)
            if detector is None:
                detector = self.create_detector(name)
                blank = np.zeros((self.source.height, self.source.width, 3), dtype=np.uint8)
                detector.detect(blank)
                self.detectors[name] = detector
        except Exception as error:
            info('Не удалось загрузить модель', name, error=str(error))
            self.loading_model = None
            return

        with self.lock:
            self.detector = detector
            self.model_name = name
            self.objects = []
            self.guard.hits = 0
        self.loading_model = None
        info('Модель включена', name)

    # ---------- кнопки и мышь ----------

    def toggle_guard(self):
        self.guard.enabled = not self.guard.enabled
        if self.guard.enabled:
            self.guard_button.configure(text='Охрана включена', style='Accent.TButton')
        else:
            self.guard_button.configure(text='Охрана выключена', style='Off.TButton')
        info('Охрана', enabled=self.guard.enabled)

    def toggle_test_mode(self):
        with self.lock:
            if self.test_mode.get():
                self.guard.targets = {'person'}
            else:
                self.guard.targets = set(TARGET_CLASSES)
            self.guard.hits = 0
        info('Нарушители', targets=sorted(self.guard.targets))

    def finish_zone(self):
        with self.lock:
            self.zones.finish()

    def remove_last_zone(self):
        with self.lock:
            self.zones.remove_last()

    def clear_zones(self):
        if not messagebox.askyesno('Зоны', 'Удалить все зоны?'):
            return
        with self.lock:
            self.zones.clear()

    def save_zones(self):
        with self.lock:
            self.zones.finish()
            self.zones.save()

    def snap(self, value, size):
        if value < SNAP:
            return 0
        if value > size - 1 - SNAP:
            return size - 1
        return value

    def on_left_click(self, event):
        x = self.snap(event.x, self.source.width)
        y = self.snap(event.y, self.source.height)
        with self.lock:
            self.zones.add_point(x, y)

    def on_right_click(self, event):
        with self.lock:
            self.zones.cancel()

    # ---------- фоновый поток ----------

    def detect_loop(self):
        while self.running:
            if self.loading_model:
                time.sleep(0.05)
                continue

            with self.lock:
                frame = None if self.last_frame is None else self.last_frame.copy()
                detector = self.detector

            if frame is None:
                time.sleep(0.01)
                continue

            start = time.time()
            objects = detector.detect(frame)
            self.detect_ms = int((time.time() - start) * 1000)

            with self.lock:
                if detector is not self.detector:
                    continue
                self.objects = objects
                result = self.guard.check(objects, frame)

                self.alarm_zones = result['zones']
                if result['alarm']:
                    self.alarms += 1
                    self.alarm_until = time.time() + 3
                    self.last_alarm_zones = result['zones']
                    self.new_alarms.append((result['zones'], result['snapshot']))
                    self.deterrent.fire()

    # ---------- рисование и показ ----------

    def draw_objects(self, frame):
        with self.lock:
            objects = list(self.objects)
            targets = set(self.guard.targets)

            person_zones = set()
            if IGNORE_IF_PERSON and 'person' not in targets:
                for x1, y1, x2, y2, name, conf, contour in objects:
                    if name == 'person':
                        person_zones.add(self.zones.find(x1, y1, x2, y2, contour))

            overlay = frame.copy()

            for x1, y1, x2, y2, name, conf, contour in objects:
                zone = self.zones.find(x1, y1, x2, y2, contour) if name in targets else None
                if zone is not None and zone in person_zones:
                    color = (255, 120, 0)
                elif zone is not None:
                    color = (0, 0, 255)
                elif name in targets:
                    color = (0, 200, 255)
                else:
                    color = (0, 200, 0)

                if contour is not None:
                    cv2.fillPoly(overlay, [contour], color)
                    cv2.polylines(frame, [contour], True, color, 2)
                else:
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                    if name in targets:
                        cv2.circle(frame, ((x1 + x2) // 2, y2), 6, color, -1)

                cv2.putText(frame, f'{name} {conf:.2f}', (x1, max(15, y1 - 5)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

            cv2.addWeighted(overlay, 0.25, frame, 0.75, 0, frame)

            self.zones.draw(frame, alarm_zones=self.alarm_zones)

    def update_journal(self):
        with self.lock:
            alarms, self.new_alarms = self.new_alarms, []
        for zones, snapshot in alarms:
            record = self.journal.add(zones, snapshot)
            self.show_record(record)

    def update_zones_list(self):
        with self.lock:
            names = [zone.name for zone in self.zones.zones]
            drawing = self.zones.current.name if self.zones.current else None
        shown = (tuple(names), drawing)
        if shown == self.zones_shown:
            return
        self.zones_shown = shown

        self.zones_list.delete(0, tk.END)
        for index, name in enumerate(names):
            self.zones_list.insert(tk.END, f'  ■  {name}')
            self.zones_list.itemconfig(index, fg=bgr_to_hex(COLORS[index % len(COLORS)]))
        if drawing:
            self.zones_list.insert(tk.END, f'  ✎  {drawing} (рисуется)')
        if not names and not drawing:
            self.zones_list.insert(tk.END, '  Зон нет — обведите стол на видео')
            self.zones_list.itemconfig(0, fg=MUTED)

    def update_status(self):
        alarm_now = time.time() < self.alarm_until

        if alarm_now:
            self.badge.configure(text=f'⚠  ТРЕВОГА: {", ".join(self.last_alarm_zones)}', bg=DANGER)
        elif self.loading_model:
            self.badge.configure(text='⏳  Загрузка модели…', bg=WARNING)
        elif not self.guard.enabled:
            self.badge.configure(text='○  Охрана выключена', bg=OFF)
        elif not self.zones.is_ready():
            self.badge.configure(text='●  Нет зон', bg=WARNING)
        else:
            self.badge.configure(text='●  Охрана включена', bg=ACCENT)
        self.video_border.configure(bg=DANGER if alarm_now else PANEL)

        if self.alarm_zones:
            self.intruder_label.configure(
                text=f'Нарушитель: {", ".join(self.alarm_zones)} ({min(self.guard.hits, CONFIRM_HITS)}/{CONFIRM_HITS})', foreground=DANGER)
        else:
            self.intruder_label.configure(text='Нарушитель: нет', foreground=TEXT)

        if self.loading_model:
            self.speed_label.configure(text=f'Загрузка: {self.loading_model}…')
        else:
            rate = 1000 // self.detect_ms if self.detect_ms else 0
            self.speed_label.configure(text=f'Распознавание: {self.detect_ms} мс  ·  {rate} раз/с')
            if self.model_box.get() != self.model_name:
                self.model_box.set(self.model_name)

        self.status.configure(text=f'Камера {self.source.width}×{self.source.height}   ·   '
                                   f'Зон: {len(self.zones.zones)}   ·   '
                                   f'Тревог за запуск: {self.alarms}   ·   '
                                   f'Всего в журнале: {len(self.journal.records)}')

    def update_frame(self):
        if not self.running:
            return

        frame = self.source.read()
        if frame is not None:
            with self.lock:
                self.last_frame = frame

            display = frame.copy()
            self.draw_objects(display)

            rgb = cv2.cvtColor(display, cv2.COLOR_BGR2RGB)
            self.photo = ImageTk.PhotoImage(Image.fromarray(rgb))
            self.video.configure(image=self.photo)

        self.update_journal()
        self.update_zones_list()
        self.update_status()
        self.root.after(15, self.update_frame)

    # ---------- запуск и закрытие ----------

    def on_close(self):
        self.running = False
        self.detect_thread.join(timeout=2)
        self.source.release()
        self.root.destroy()
        info('Приложение закрыто')

    def run(self):
        info('Приложение запущено')
        self.detect_thread.start()
        self.update_frame()
        self.root.mainloop()
