import datetime
import os
import re
import socket
from functools import wraps

import bcrypt
import jwt
from cryptography.fernet import Fernet
from dotenv import load_dotenv
from flask import Flask, g, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from werkzeug.middleware.proxy_fix import ProxyFix

load_dotenv()

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL") or "sqlite:///dev.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

JWT_SECRET = os.environ["JWT_SECRET"]
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "1") == "1"
fernet = Fernet(os.environ["ENCRYPTION_KEY"].encode())

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False, default="user")


class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    phone_encrypted = db.Column(db.Text, nullable=False)
    department = db.Column(db.String(50), nullable=False)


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


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapper(*args, **kwargs):
        if g.user.role != "admin":
            return fail("Admins only", 403)
        return view(*args, **kwargs)
    return wrapper


def encrypt_text(plain):
    return fernet.encrypt(plain.encode()).decode()


def decrypt_text(token):
    return fernet.decrypt(token.encode()).decode()


def patient_json(p):
    return {
        "id": p.id,
        "full_name": p.full_name,
        "age": p.age,
        "phone": decrypt_text(p.phone_encrypted),
        "department": p.department,
    }


def read_patient_body():
    body = request.get_json(silent=True) or {}
    full_name = str(body.get("full_name", "")).strip()
    department = str(body.get("department", "")).strip()
    phone = str(body.get("phone", "")).strip()
    age = body.get("age")

    if not 1 <= len(full_name) <= 100:
        return None, "Full name must be 1 to 100 characters"
    if not 1 <= len(department) <= 50:
        return None, "Department must be 1 to 50 characters"
    if not re.fullmatch(r"\+?\d{7,15}", phone):
        return None, "Phone must be 7 to 15 digits"
    if not isinstance(age, int) or isinstance(age, bool) or not 0 <= age <= 150:
        return None, "Age must be a whole number from 0 to 150"
    return {"full_name": full_name, "age": age, "phone": phone, "department": department}, None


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


@app.post("/api/v1/auth/change-password")
@login_required
def change_password():
    body = request.get_json(silent=True) or {}
    old_password = str(body.get("old_password", ""))
    new_password = str(body.get("new_password", ""))

    if len(old_password.encode()) > 72 or not bcrypt.checkpw(
        old_password.encode(), g.user.password_hash.encode()
    ):
        return fail("Old password is incorrect", 400)
    if len(new_password) < 8 or len(new_password.encode()) > 72:
        return fail("Password must be 8 to 72 characters", 400)
    if new_password == old_password:
        return fail("New password must be different", 400)

    g.user.password_hash = bcrypt.hashpw(new_password.encode(), bcrypt.gensalt()).decode()
    db.session.commit()
    return ok({"message": "Password changed"})

    
@app.get("/api/v1/patients")
@login_required
def list_patients():
    patients = Patient.query.order_by(Patient.id).all()
    return ok([patient_json(p) for p in patients])


@app.post("/api/v1/patients")
@login_required
def create_patient():
    data, error = read_patient_body()
    if error:
        return fail(error, 400)
    patient = Patient(
        full_name=data["full_name"],
        age=data["age"],
        phone_encrypted=encrypt_text(data["phone"]),
        department=data["department"],
    )
    db.session.add(patient)
    db.session.commit()
    return ok(patient_json(patient), 201)


@app.put("/api/v1/patients/<int:patient_id>")
@login_required
def update_patient(patient_id):
    patient = db.session.get(Patient, patient_id)
    if patient is None:
        return fail("Patient not found", 404)
    data, error = read_patient_body()
    if error:
        return fail(error, 400)
    patient.full_name = data["full_name"]
    patient.age = data["age"]
    patient.phone_encrypted = encrypt_text(data["phone"])
    patient.department = data["department"]
    db.session.commit()
    return ok(patient_json(patient))


@app.delete("/api/v1/patients/<int:patient_id>")
@admin_required
def delete_patient(patient_id):
    patient = db.session.get(Patient, patient_id)
    if patient is None:
        return fail("Patient not found", 404)
    db.session.delete(patient)
    db.session.commit()
    return ok({"message": "Patient deleted"})


@app.get("/api/v1/admin/users")
@admin_required
def list_users():
    users = User.query.order_by(User.id).all()
    return ok([{"id": u.id, "email": u.email, "role": u.role} for u in users])


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=os.environ.get("FLASK_DEBUG") == "1")