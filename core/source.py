import cv2

from .debug import info
from .settings import CAMERA_API

APIS = {
    'auto': cv2.CAP_ANY,
    'dshow': cv2.CAP_DSHOW,
    'msmf': cv2.CAP_MSMF,
}


class VideoSource:
    def __init__(self, source):
        self.source = source

        if isinstance(source, int):
            self.cap = cv2.VideoCapture(source, APIS[CAMERA_API])
        else:
            self.cap = cv2.VideoCapture(source)

        if not self.cap.isOpened():
            raise RuntimeError(f'Не удалось открыть источник видео: {source}')

        fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.fps = fps if fps and fps > 0 else 25.0
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        info('Источник открыт', source, api=CAMERA_API, size=f'{self.width}x{self.height}', fps=self.fps)

    def read(self):
        ok, frame = self.cap.read()
        if not ok:
            return None
        return frame

    def release(self):
        self.cap.release()
        info('Источник закрыт', self.source)
