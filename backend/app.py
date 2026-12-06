import datetime
import os
import re
import socket
from functools import wraps

import bcrypt
import jwt
from dotenv import load_dotenv
from flask import Flask, g, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text

load_dotenv()

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///dev.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)
JWT_SECRET = os.environ["JWT_SECRET"]
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "1") == "1"

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False, default="user")


def ok(data, status=200):
    return jsonify({"success": True, "data": data}), status


def fail(message, status):
    return jsonify({"success": False, "error": message}), status

def make_token(user):
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "iat": now,
        "exp": now + datetime.timedelta(minutes=30),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def current_user():
    token = request.cookies.get("token")
    if not token:
        return None
    try:
        data = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.InvalidTokenError:
        return None
    return db.session.get(User, int(data["sub"]))


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        user = current_user()
        if user is None:
            return fail("Not logged in", 401)
        g.user = user
        return view(*args, **kwargs)
    return wrapper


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


@app.post("/api/v1/auth/login")
def login():
    body = request.get_json(silent=True) or {}
    email = str(body.get("email", "")).strip().lower()
    password = str(body.get("password", ""))

    user = User.query.filter_by(email=email).first()
    if (
        user is None
        or len(password.encode()) > 72
        or not bcrypt.checkpw(password.encode(), user.password_hash.encode())
    ):
        return fail("Invalid credentials", 401)

    response, status = ok({"email": user.email, "role": user.role})
    response.set_cookie(
        "token",
        make_token(user),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="Strict",
        max_age=30 * 60,
    )
    return response, status


@app.get("/api/v1/auth/me")
@login_required
def me():
    return ok({"email": g.user.email, "role": g.user.role})


@app.post("/api/v1/auth/logout")
@login_required
def logout():
    response, status = ok({"message": "Logged out"})
    response.delete_cookie("token")
    return response, status

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True)