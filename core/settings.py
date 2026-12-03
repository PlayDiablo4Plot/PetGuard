import sys
from pathlib import Path

# ---------- Пути ----------
if getattr(sys, 'frozen', False):
    APP_DIR = Path(sys.executable).parent
    RES_DIR = Path(sys._MEIPASS)
else:
    APP_DIR = Path(__file__).resolve().parent.parent
    RES_DIR = APP_DIR

# ---------- Лог ----------
DEBUG: bool = True
LOG_PATH = APP_DIR / 'logs_info.log'

# ---------- Окно ----------
WINDOW_TITLE: str = 'Котонадзор'
WINDOW_WIDTH: int = 1060
WINDOW_HEIGHT: int = 760

# ---------- Модели ----------
MODELS_DIR = RES_DIR / 'models'
NAMES_PATH = MODELS_DIR / 'yolo' / 'coco.names'
PRELOAD_MODELS: bool = True

MODELS = {
    'YOLOv5n — рамки (быстро)': ('YoloDetector', MODELS_DIR / 'yolo' / 'yolov5n.onnx'),
    'YOLOv5s — рамки (точнее)': ('YoloDetector', MODELS_DIR / 'yolo' / 'yolov5s.onnx'),
    'YOLO26n-seg — контуры':    ('SegDetector',  MODELS_DIR / 'seg' / 'yolo26n-seg.pt'),
    'YOLO26n-seg OpenVINO — контуры (быстрее)': ('SegDetector', MODELS_DIR / 'seg' / 'yolo26n-seg_openvino_model'),
}
DEFAULT_MODEL: str = 'YOLO26n-seg OpenVINO — контуры (быстрее)'

# ---------- Распознавание ----------
INPUT_SIZE: int = 640
SEG_INPUT_SIZE: int = 640
CONF_THRESHOLD: float = 0.4
NMS_THRESHOLD: float = 0.45
TARGET_CLASSES = {'cat', 'dog'}
SHOW_CLASSES = {'person', 'cat', 'dog'}

# ---------- Источник видео ----------
SOURCE = 0
CAMERA_API: str = 'dshow'

# ---------- Зона ----------
ZONE_PATH = APP_DIR / 'zone.json'
ZONE_SHARE: float = 0.3

# ---------- Охрана ----------
CONFIRM_HITS: int = 3
COOLDOWN_SEC: int = 30
IGNORE_IF_PERSON: bool = True
SNAPSHOTS_DIR = APP_DIR / 'snapshots'
JOURNAL_PATH = APP_DIR / 'journal.csv'

# ---------- Отпугиватель ----------
DETERRENT: str = 'SoundDeterrent'
