# API Contract

Hospital Management System

Base path: `/api/v1`

Authentication: a JWT is sent in an HttpOnly cookie. The frontend never sees or stores the token.

## Response format (same for every route)

Success:

```json
{"success": true, "data": {}}
```

Error:

```json
{"success": false, "error": "reason here"}
```

## Routes

| Route | Who can use it | Request body | Success response |
|---|---|---|---|
| GET /health | anyone | none | 200 |
| POST /auth/register | anyone | email, password | 201 |
| POST /auth/login | anyone | email, password | 200 + cookie |
| POST /auth/logout | logged-in user | none | 200 |
| GET /auth/me | logged-in user | none | 200 |
| POST /auth/change-password | logged-in user | old_password, new_password | 200 |
| GET /patients | logged-in user | none | 200 |
| POST /patients | logged-in user | full_name, age, phone, department | 201 |
| PUT /patients/{id} | logged-in user | full_name, age, phone, department | 200 |
| DELETE /patients/{id} | logged-in user | none | 200 |
| GET /admin/users | admin only | none | 200 |

## Examples

### Login

Request: `POST /api/v1/auth/login`

```json
{"email": "ali@itu.edu.pk", "password": "abc12345"}
```

Response 200:

```json
{"success": true, "data": {"email": "ali@itu.edu.pk", "role": "user"}}
```

Wrong password, response 401:

```json
{"success": false, "error": "Invalid credentials"}
```

### Current user

Request: `GET /api/v1/auth/me`

Response 200:

```json
{"success": true, "data": {"email": "ali@itu.edu.pk", "role": "user"}}
```

Not logged in: response 401.

### Health

Request: `GET /api/v1/health`

Response 200:

```json
{"success": true, "data": {"hostname": "bscs25105-api", "ip": "192.168.5.20", "db_reachable": true}}
```

### Create a patient

Request: `POST /api/v1/patients`

```json
{"full_name": "Ali Khan", "age": 45, "phone": "03001234567", "department": "Cardiology"}
```

Response 201:

```json
{"success": true, "data": {"id": 1, "full_name": "Ali Khan", "age": 45, "phone": "03001234567", "department": "Cardiology"}}
```

### List patients

Request: `GET /api/v1/patients`

Response 200:

```json
{"success": true, "data": [{"id": 1, "full_name": "Ali Khan", "age": 45, "phone": "03001234567", "department": "Cardiology"}]}
```

## Status codes

| Code | Meaning |
|---|---|
| 200 | OK |
| 201 | Created |
| 400 | Bad request (invalid input) |
| 401 | Not logged in |
| 403 | Logged in but not allowed (for example, a user calling an admin route) |
| 404 | Not found |
| 429 | Too many login attempts (returned by Nginx) |
| 500 | Server error |

## Rules

- The frontend uses relative URLs only (`/api/v1/...`), never a full address.
- The phone number is sent as plain text by the frontend. The backend encrypts it before storing it and decrypts it when reading.
- A password is never returned in any response.