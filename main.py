from core import info, MetaRegisteredClasses
import modes


info('PetGuard запускается')
info('Зарегистрированные классы:', list(MetaRegisteredClasses.registered))

App = MetaRegisteredClasses.registered['App']

app = App()
app.run()
