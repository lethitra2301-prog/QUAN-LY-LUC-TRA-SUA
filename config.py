import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
    DATABASE_URL = os.getenv("DATABASE_URL")
    SQLALCHEMY_DATABASE_URI = DATABASE_URL or "sqlite:///quan_luc_tra_sua.sqlite"
    AUTO_INIT_LOCAL_DATABASE = not DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
