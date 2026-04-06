from flask import Flask
from config import SECRET_KEY
from app.db import init_db
from app.routes import main_bp


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = SECRET_KEY
    init_db()
    app.register_blueprint(main_bp)
    return app
