
# Weight Bridge Management System
[![CI](https://github.com/PruthvirajSatheOfficial/Weight-Bridge-Web/actions/workflows/ci.yml/badge.svg)](https://github.com/PruthvirajSatheOfficial/Weight-Bridge-Web/actions/workflows/ci.yml)

A backend application for managing weighbridge operations using FastAPI, SQLAlchemy, and SQLite.

## Features

- User authentication with password hashing
- Signed bearer access tokens
- Admin and Operator roles
- Product management
- Supplier management
- Two-stage weighment workflow
- Automatic net weight calculation
- Unique weighment ticket numbers
- Pending and completed record tracking
- Weighment history and ticket lookup
- Dashboard statistics
- Interactive API documentation
- Automated tests and GitHub Actions CI

## Technology Stack

- Python
- FastAPI
- SQLAlchemy
- SQLite
- Pydantic
- Pytest
- GitHub Actions

## Project Structure

```text
Weight-Bridge-Web/
├── main.py
├── api.py
├── database.py
├── models.py
├── requirements.txt
├── .env.example
├── security/
│   ├── __init__.py
│   └── authentication.py
├── tests/
│   ├── __init__.py
│   └── test_api.py
└── .github/
    └── workflows/
        └── ci.yml
```

## Installation

Clone the repository:

```bash
git clone https://github.com/PruthvirajSatheOfficial/Weight-Bridge-Web.git
cd Weight-Bridge-Web
```

Create a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
pip install pytest httpx
```

Create your environment file:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set a strong secret key and administrator password.

## Run the Application

```bash
uvicorn main:app --reload
```

The API will be available at:

- API: http://127.0.0.1:8000
- Swagger documentation: http://127.0.0.1:8000/docs
- ReDoc documentation: http://127.0.0.1:8000/redoc
- Health check: http://127.0.0.1:8000/health

## Authentication

The first administrator is created automatically when the application starts if `ADMIN_USERNAME` and `ADMIN_PASSWORD` are configured and that username does not already exist.

Use:

```http
POST /auth/login
```

Example:

```json
{
  "username": "admin",
  "password": "your-admin-password"
}
```

Copy the returned access token into Swagger UI's Authorize dialog:

```text
Bearer YOUR_ACCESS_TOKEN
```

## Main API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/auth/login` | Login |
| GET | `/auth/me` | Current user |
| POST | `/users` | Create user (Admin) |
| GET | `/users` | List users (Admin) |
| DELETE | `/users/{user_id}` | Delete user (Admin) |
| POST | `/products` | Add product (Admin) |
| GET | `/products` | List products |
| PUT | `/products/{product_id}` | Update product (Admin) |
| DELETE | `/products/{product_id}` | Delete product (Admin) |
| POST | `/suppliers` | Add supplier (Admin) |
| GET | `/suppliers` | List suppliers |
| PUT | `/suppliers/{supplier_id}` | Update supplier (Admin) |
| DELETE | `/suppliers/{supplier_id}` | Delete supplier (Admin) |
| POST | `/records/first-weight` | Register first weight |
| PUT | `/records/{ticket_number}/second-weight` | Complete second weight |
| GET | `/records` | List weighment records |
| GET | `/records/{ticket_number}` | Get a ticket |
| GET | `/dashboard` | Dashboard statistics |

## Weighment Workflow

The system uses a two-stage process.

### Stage 1: First Weighment

The empty vehicle is weighed and its tare weight is recorded.

```json
{
  "supplier_id": "SUP001",
  "product_id": 1,
  "tare_weight": 5000
}
```

The system generates a unique ticket number and marks the record as `PENDING`.

### Stage 2: Second Weighment

The loaded vehicle is weighed using the same ticket number.

```json
{
  "gross_weight": 12000
}
```

The system calculates:

```text
Net Weight = Gross Weight - Tare Weight

Net Weight = 12000 - 5000

Net Weight = 7000
```

The ticket status becomes `COMPLETED`.

## Run Tests

```bash
pytest -v
```

## Security Notes

- Passwords are hashed using PBKDF2-HMAC-SHA256.
- API access uses signed bearer tokens.
- Administrator endpoints require the ADMIN role.
- Secrets are stored in environment variables.
- Never commit `.env` or production credentials.

The included token implementation is a lightweight project-level authentication mechanism. For production deployment, use a maintained authentication library, HTTPS, token revocation/rotation, database migrations, and stronger operational security controls.

## Future Improvements

- Frontend dashboard
- PostgreSQL deployment
- Database migrations with Alembic
- Refresh tokens and account lockout
- Printable weighment receipts
- Export reports to Excel and PDF
- Audit logging
- Pagination and advanced record filters
- Docker deployment

## License

This project is available under the MIT License.
