# dcn-project-01
# computer network
## Hospital Management System

Three-tier web application: React frontend, Flask REST API, SQL database.

### Backend (Flask)

```
cd backend
python -m venv venv
venv\Scripts\activate        # Linux: source venv/bin/activate
pip install -r requirements.txt
```

Create `backend/.env` from `backend/.env.example` and fill in the values, then run:

```
python app.py                              # development (127.0.0.1:8000)
gunicorn -b <LAB_IP>:8000 app:app          # VM / production
```

### Frontend (React + Vite)

```
cd frontend
npm install
npm run dev        # development at http://localhost:5173
npm run build      # production build in frontend/dist
```

The frontend only calls relative URLs (`/api/v1/...`). In development Vite proxies `/api`
to the backend; on the VM Nginx does the same.

### Roles

- `user`: can add, list and edit patients
- `admin`: everything a user can do, plus deleting patients and listing users

New accounts are always `user`. To promote an account:

```
python make_admin.py <email>
```

### Security notes

- Passwords are hashed with bcrypt.
- Patient phone numbers are encrypted with Fernet before they are stored.
- The JWT is sent in an HttpOnly cookie and is never visible to the frontend.
- Secrets are read from environment variables only and are never committed.