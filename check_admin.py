# check_admin.py

from app import app
from models import User

with app.app_context():
    user = User.query.filter_by(username="admin").first()

    print("Username:", user.username)
    print("Full name:", user.full_name)