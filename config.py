import os
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    """Захардкодил пока что для демонстрации, потом вынесу в .env"""
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "instance", "supervisors.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
