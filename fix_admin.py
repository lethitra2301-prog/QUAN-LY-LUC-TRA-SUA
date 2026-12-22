from app import app
from extensions import db
from models import User

with app.app_context():
    user = User.query.filter_by(username="admin").first()

    user.full_name = "Quản trị viên"
    db.session.commit()

print("DONE")