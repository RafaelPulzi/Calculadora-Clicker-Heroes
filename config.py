"""Configurações da aplicação."""
import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    SAVE_HISTORY_FOLDER = "save_history"
    EXPORTED_FOLDER = "exported_saves"
    DECODED_FOLDER = "decoded_saves"
    LOCAL_SAVE_FOLDER = "game_saves"
    JSON_SORT_KEYS = False

    #: Pasta de export do jogo. Pode ser sobrescrita pela variável de
    #: ambiente CH_SAVE_FOLDER.
    GAME_SAVE_FOLDER = os.environ.get(
        "CH_SAVE_FOLDER",
        os.path.expanduser(
            r"~\AppData\LocalLow\Playsaurus\Clicker Heroes\export"
        ),
    )


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
