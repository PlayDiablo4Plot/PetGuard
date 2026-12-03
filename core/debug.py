from datetime import datetime
from .settings import DEBUG, LOG_PATH


def info(text, *args, **kwargs):
    context = f'{datetime.now().strftime("%d-%m-%Y %H:%M:%S")} ' \
              f'{text} {args = } {kwargs = }'
    if DEBUG:
        print(context)

    with open(LOG_PATH, 'a', encoding='utf-8') as f:
        f.write(context + '\n')
