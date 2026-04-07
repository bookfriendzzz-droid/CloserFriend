from flask import Flask

from config import Config
from db import init_db
from Models import db
from routes.auth import auth_bp
from routes.companions import companions_bp
from routes.booking import booking_bp
from routes.contact import contact_bp
from routes.admin import admin_bp

def create_app():

    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)

    # Register Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(companions_bp)
    app.register_blueprint(booking_bp)
    app.register_blueprint(contact_bp)
    app.register_blueprint(admin_bp)

    # Init DB if debug
    if app.config['DEBUG']:
        init_db(app)   # ✅ FIXED

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=app.config['DEBUG'])