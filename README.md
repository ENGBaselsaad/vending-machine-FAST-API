# Vending Machine API

A vending machine backend built with FastAPI, SQLAlchemy, and PostgreSQL.

## Features

- User registration and authentication
- JWT authentication and session management
- Role-based access control
- Product and inventory management
- Multi-item orders
- Coin deposits and payment processing
- Exact change calculation
- Order checkout, cancellation, and refunds
- Transaction management and concurrency control
- Request and response validation
- Centralized error handling
- Interactive API documentation

## Tech Stack

- Python 3.13
- FastAPI
- PostgreSQL
- SQLAlchemy
- Psycopg
- Alembic
- Pydantic
- PyJWT
- pwdlib
- Uvicorn
- pytest

## Local Setup

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Create the environment configuration file:

```powershell
Copy-Item .env.example .env
```

Create the development and test databases in PostgreSQL and update `.env` with your database credentials.

Generate a secure JWT secret:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Set the generated value as `JWT_SECRET` in `.env`.

## Database Migrations

Initialize the development database:

```powershell
python -m alembic upgrade head
```

Initialize the test database:

```powershell
python -m alembic -x db=test upgrade head
```

## Create an Administrator

```powershell
python create_admin.py
```

## Run the Application

```powershell
python -m uvicorn app.main:app --reload
```

- Health check: http://127.0.0.1:8000/health
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## Run Tests

```powershell
python -m pytest -v
```

## Project Structure

```text
app/
├── api/
├── core/
├── db/
├── models/
├── repositories/
├── schemas/
├── services/
└── main.py

alembic/
tests/
create_admin.py
requirements.txt
.env.example
```

## Project Status

The initial backend implementation is complete and ready for code review. Further testing, improvements, and frontend development are planned.