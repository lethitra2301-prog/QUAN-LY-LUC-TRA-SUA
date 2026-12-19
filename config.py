
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get(
        "SECRET_KEY",
        "milk-tea-management-dev-key"
    )

    DATABASE = os.path.join(BASE_DIR, "milk_tea.db")
    TESTING = False
