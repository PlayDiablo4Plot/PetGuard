from .factory import MetaRegisteredClasses


class Deterrent(MetaRegisteredClasses):
    def fire(self):
        raise NotImplementedError('Отпугиватель должен реализовать метод fire()')
