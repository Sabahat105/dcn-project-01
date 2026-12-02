import os
import re
import socket

import bcrypt
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///dev.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False, default="user")


def ok(data, status=200):
    return jsonify({"success": True, "data": data}), status


def fail(message, status):
    return jsonify({"success": False, "error": message}), status


def db_reachable():
    try:
        db.session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


@app.get("/api/v1/health")


def health():
    return ok({
        "hostname": socket.gethostname(),
        "ip": os.environ.get("LAB_IP", "127.0.0.1"),
        "db_reachable": db_reachable(),  
    })

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@app.post("/api/v1/auth/register")


def register():
    body = request.get_json(silent=True) or {}
    email = str(body.get("email", "")).strip().lower()
    password = str(body.get("password", ""))

    if not EMAIL_RE.match(email):
        return fail("Invalid email", 400)
    if len(password) < 8 or len(password.encode()) > 72:
        return fail("Password must be 8 to 72 characters", 400)
    if User.query.filter_by(email=email).first():
        return fail("Email already registered", 400)

    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    user = User(email=email, password_hash=hashed)
    db.session.add(user)
    db.session.commit()
    return ok({"email": user.email, "role": user.role}, 201)


with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True)