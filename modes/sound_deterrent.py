import threading

from core import Deterrent, info

try:
    import winsound
except ImportError:
    winsound = None


class SoundDeterrent(Deterrent):
    PATTERN = [(1500, 150), (2500, 150)] * 3

    def fire(self):
        info('Отпугиватель: звук')
        threading.Thread(target=self.play, daemon=True).start()

    def play(self):
        if winsound is None:
            print('\a')
            return
        for freq, duration in self.PATTERN:
            winsound.Beep(freq, duration)
