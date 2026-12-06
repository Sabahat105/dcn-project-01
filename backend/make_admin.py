import sys

from app import app, db, User

with app.app_context():
    user = User.query.filter_by(email=sys.argv[1].strip().lower()).first()
    if user is None:
        print("User not found")
    else:
        user.role = "admin"
        db.session.commit()
        print("Now admin:", user.email)