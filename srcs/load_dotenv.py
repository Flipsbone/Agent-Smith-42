from os import environ
from dotenv import load_dotenv

load_dotenv()

config: dict[str, str | None] = {}

config.update({
        "MATRIX_MODE": environ.get('MATRIX_MODE'),
        "DATABASE_URL": environ.get('DATABASE_URL'),
        "API_KEY": environ.get('API_KEY'),
        "LOG_LEVEL": environ.get('LOG_LEVEL'),
        "ZION_ENDPOINT": environ.get('ZION_ENDPOINT')
    })

if None in config.values():
    for key, value in config.items():
        if value is None:
            print(f"[ERROR]: Missing '{key}' value.")
