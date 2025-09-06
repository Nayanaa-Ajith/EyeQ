from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from dotenv import load_dotenv
import os

# Load environment variables from .env
load_dotenv(dotenv_path=r"D:\EyeQ\.env")

# Set environment variables if needed
os.environ.setdefault('DB_USER', 'root')
os.environ.setdefault('DB_PASSWORD', '280204')
os.environ.setdefault('DB_HOST', 'localhost')
os.environ.setdefault('DB_NAME', 'eyeq')
os.environ.setdefault('SECRET_KEY', 'Anuya@25')

# Initialize DB and Login Manager
db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'


def create_app():
    app = Flask(__name__)

    # App Configuration
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'Anuya@25')
    app.config['SQLALCHEMY_DATABASE_URI'] = (
        f"mysql+pymysql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
        f"@{os.getenv('DB_HOST')}/{os.getenv('DB_NAME')}"
    )
    app.config['UPLOAD_FOLDER'] = 'app/static/uploads'

    db.init_app(app)
    login_manager.init_app(app)

    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Import Blueprints
    from .routes.auth import auth_bp
    from .routes.clinician import clinician_bp
    from .routes.doctor import doctor_bp
    from .routes.main import main_bp
    from .routes.user import user_bp  # ✅ NEW LINE

    # Register Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(clinician_bp)
    app.register_blueprint(doctor_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(user_bp)  # ✅ NEW LINE

    # Create database tables
    with app.app_context():
        db.create_all()

    return app
