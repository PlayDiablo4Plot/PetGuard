class MetaRegisteredClasses:
    registered = {}

    @classmethod
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.registered[cls.__name__] = cls
