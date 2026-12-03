import logging
import os

from dotenv import load_dotenv
from flask import Flask, jsonify
from werkzeug.security import generate_password_hash

from app.config import CONFIG_MAP
from app.db import init_db
from app.routes import main_bp


def create_app(config_name: str | None = None, initialize_db: bool = True) -> Flask:
    """Application factory creating and configuring the Flask instance."""
    load_dotenv()

    app = Flask(__name__)
    env_name = (config_name or os.getenv("FLASK_ENV", "development")).lower()
    config_cls = CONFIG_MAP.get(env_name, CONFIG_MAP["development"])
    app.config.from_object(config_cls)
    app.config["ADMIN_PASSWORD_HASH"] = generate_password_hash(app.config["ADMIN_PASSWORD"])

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    app.register_blueprint(main_bp)
    register_error_handlers(app)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    if initialize_db:
        with app.app_context():
            init_db(app)

    return app


def register_error_handlers(app: Flask) -> None:
    """Register clean JSON error responses for unexpected HTTP failures."""

    @app.errorhandler(404)
    def handle_404(_err):
        return jsonify({"error": "Requested resource was not found."}), 404

    @app.errorhandler(405)
    def handle_405(_err):
        return jsonify({"error": "HTTP method not allowed for this endpoint."}), 405

    @app.errorhandler(413)
    def handle_413(_err):
        return jsonify({"error": "Uploaded image exceeds the 2 MB size limit."}), 413

    @app.errorhandler(500)
    def handle_500(_err):
        return jsonify({"error": "An internal server error occurred."}), 500
