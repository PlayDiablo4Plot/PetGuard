from .factory import MetaRegisteredClasses


class Detector(MetaRegisteredClasses):
    def detect(self, frame):
        raise NotImplementedError('Детектор должен реализовать метод detect()')
