# -*- coding: utf-8 -*-
"""Calculadora Clicker Heroes — fábrica da aplicação Flask."""
import logging
import os

from flask import Flask

__version__ = "1.0.0"

_BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def create_app(config_object: str = "config.DevelopmentConfig") -> Flask:
    app = Flask(
        __name__,
        template_folder=os.path.join(_BASE_DIR, "templates"),
        static_folder=os.path.join(_BASE_DIR, "static"),
    )
    app.config.from_object(config_object)
    app.config["VERSION"] = __version__

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    for key in (
        "SAVE_HISTORY_FOLDER",
        "EXPORTED_FOLDER",
        "DECODED_FOLDER",
        "LOCAL_SAVE_FOLDER",
    ):
        os.makedirs(app.config[key], exist_ok=True)

    from app.routes.api import api_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.editor import editor_bp
    from app.routes.export import export_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(editor_bp, url_prefix="/edit")
    app.register_blueprint(export_bp, url_prefix="/export")
    app.register_blueprint(api_bp, url_prefix="/api")

    @app.context_processor
    def inject_version():
        return {"app_version": __version__}

    return app
