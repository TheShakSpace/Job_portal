from flask import Flask, render_template
from flask_login import LoginManager
from app.models import db, User
from app.routes import register_routes


def create_app():
    app = Flask(__name__)

    # Config
    app.config["SECRET_KEY"] = "mysecretkey"
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///jobportal.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Init DB
    db.init_app(app)

    # Login Manager
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = "login"

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register all routes
    register_routes(app)

    # Landing page route (NEW UI)
    @app.route("/")
    def home():
        return render_template("landing.html")

    # Create tables
    with app.app_context():
        db.create_all()

    return app
