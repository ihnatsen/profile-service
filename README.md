# Profile Service

## Overview
Profile Service is a FastAPI-based backend service responsible for user profile registration, authentication-related profile flows, password recovery, OTP verification, CAPTCHA validation, contact requests, and supporting integrations with PostgreSQL, Redis, Cognito, and email delivery.

> Important:
> Any changes to environment variables or runtime configuration must be introduced through a separate ticket to devops
> "https://jsupport.andersenlab.com/servicedesk/customer/portal/3/group/27".

## Responsibilities
The service is responsible for:

- creating temporary user profiles during sign-up
- storing and updating personal, contact, consent, and address data
- authenticating users and completing permanent password setup
- handling sign-out and temporary password resend flows
- managing forgot-password and password reset token flows
- generating and verifying OTP codes with Redis-backed storage
- validating CAPTCHA tokens
- exposing contact-us, city list, accounts, product, and health endpoints
- cleaning up expired temporary users on a scheduled basis

## Tech Stack
- Python
- FastAPI
- SQLAlchemy
- Alembic
- PostgreSQL
- Redis
- Cognito / AWS
- HTTPX
- aioboto3
- APScheduler
- Poetry
- Ruff
- MyPy
- Pytest
- Docker / Docker Compose

## Project Structure
```text
profile-service/
|-- alembic/
|-- app/
|   |-- api/
|   |   |-- endpoints/
|   |   |-- repository/
|   |   |-- routers/
|   |   |-- schemas/
|   |   |-- services/
|   |   |-- user/
|   |   `-- view/
|   |-- auth/
|   |   |-- helpers/
|   |   |-- models/
|   |   |-- schemas/
|   |   |-- services/
|   |   `-- views/
|   |-- captcha/
|   |-- contact_us/
|   |-- core/
|   |   |-- db/
|   |   |-- enums/
|   |   |-- error_handling/
|   |   |-- exceptions/
|   |   |-- mappers/
|   |   |-- tasks/
|   |   `-- utils/
|   |-- infrastructure/
|   |   |-- aws/
|   |   `-- redis/
|   |-- otp/
|   |   |-- helpers/
|   |   |-- schemas/
|   |   |-- services/
|   |   `-- views/
|   |-- profile/
|   |   |-- helpers/
|   |   |-- models/
|   |   |-- schemas/
|   |   |-- services/
|   |   `-- views/
|   |-- tasks/
|   |-- templates/
|   |-- tests/
|   `-- main.py
|-- .env.template
|-- alembic.ini
|-- docker-compose.yml
|-- Dockerfile
|-- poetry.lock
|-- pyproject.toml
`-- README.md
```

## Installation
1. Clone the repository:
   ```bash
   git clone https://git.andersenlab.com/Andersen/pretty_2.0/pretty-py/profile-service.git
   ```
   or pull the latest changes:
   ```bash
   git pull
   ```
2. Create and activate a virtual environment.
3. Install Poetry:
   ```bash
   pip install poetry
   ```
4. Install dependencies:
   ```bash
   poetry install
   ```
5. Create a local `.env` file based on `.env.template` and fill in the required values.

## Running Locally
You can start the service in one of the following ways.

### With Poetry
```bash
poetry run uvicorn app.main:app --reload --log-level debug --host 127.0.0.1 --port 8001
```

### With Docker Compose
```bash
docker compose up
```

## Local Endpoints
After startup, the following endpoints are available:

- Swagger UI: `/docs`
- OpenAPI schema: `/openapi.json`
- Health check: `/health`

## Service Endpoints
The service currently exposes these main endpoint groups:

- `GET /health`
- `POST /auth/sign-up`
- `POST /auth/send-temporary-password`
- `POST /auth/sign-in`
- `POST /auth/password/permanent`
- `POST /auth/sign-out`
- `POST /auth/password/recovery/initiate`
- `POST /auth/password/recovery/validate-token`
- `POST /auth/password/recovery/complete`
- `POST /otp/send`
- `POST /otp/verify`
- `POST /captcha/validate`
- `POST /registration/personal-info`
- `POST /registration/contact-info`
- `POST /registration/address`
- `GET /address/cities`
- `GET /products/`
- `GET /accounts`
- `GET /contact-us/ping`
- `POST /contact-us`

Hidden internal endpoint:

- `DELETE /internal/users/{email}` (requires `X-Admin-Api-Key`)

## Functional Areas
The service is organized around the following feature areas.

### Registration and Profile Data
- creates temporary profiles through sign-up
- stores personal information, contact information, consent data, and addresses
- supports staged registration endpoints under `/registration`

### Authentication and Password Flows
- signs users in with Cognito-backed authentication
- completes permanent password setup
- signs users out using access-token invalidation
- resends temporary passwords
- handles password recovery initiation, token validation, and reset completion

### OTP and CAPTCHA
- generates email OTP codes
- stores OTP state in Redis with TTL and lockout rules
- verifies OTP codes and tracks wrong attempts
- validates CAPTCHA tokens before protected flows

### Contact and Auxiliary Endpoints
- accepts contact-us inquiries and marketing preferences
- exposes city list data for addresses
- proxies or serves product and accounts-related support endpoints used by other flows

### Scheduled Maintenance
- runs cleanup of expired temporary users on a cron schedule
- starts an APScheduler job at service startup

## Authentication Context
The service integrates with Cognito and also uses internal authentication helpers for specific flows.

Runtime behavior includes:

- Cognito-backed sign-in, password setup, and sign-out
- JWT metadata derived from AWS region and user pool settings
- admin-protected internal delete endpoint via `X-Admin-Api-Key`

## Redis and Background Jobs
Redis is used for OTP and rate-limiting related flows.

Typical Redis-backed OTP state includes:

- `otp:<email>`
- `user:<email>:otp:wrong`
- `user:<email>:otp:lock`

The service also starts a scheduled cleanup job for expired temporary users during application lifespan startup.

## Database and Migrations
The service uses PostgreSQL with SQLAlchemy and Alembic migrations.

Current repository migration history includes profile and auth schema changes such as:

- profile, auth, consent, and address table creation
- UUID conversion migrations
- user personal field additions
- password reset token creation
- contact-us inquiry and marketing subscription tables
- `cognito_sub` support for users
- account linkage and postal code data migrations

Useful migration commands:

```bash
poetry run alembic upgrade head
poetry run alembic revision --autogenerate -m "your_migration_name"
```

## Required Environment Variables
Important runtime configuration includes:

### PostgreSQL
- `POSTGRES_HOST`
- `POSTGRES_PORT`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_DB`

### Redis
- `REDIS_HOST`
- `REDIS_PORT`
- `REDIS_DB`
- `REDIS_PASSWORD`

### AWS / Cognito
- `AWS_REGION`
- `AWS_USER_POOL_ID`
- `AWS_USER_POOL_CLIENT_ID`
- `AWS_USER_POOL_CLIENT_SECRET`

### Application
- `SECRET_KEY`
- `SESSION_EXPIRE_SECONDS`
- `DEFAULT_EMAIL_FROM`
- `CAPTCHA_SECRET`
- `EMAIL_SKIP_SEND`
- `PROD`
- `DEBUG`
- `ADMIN_API_SECRET`

Optional integration URLs:

- `ACCOUNTS_URL`
- `CARDS_URL`
- `PROCESSING_CENTER_URL`
- `PROFILE_SERVICE_URL`

## Code Quality Checks
Before pushing changes, run:

```bash
poetry run ruff check .
poetry run ruff format .
poetry run mypy .
poetry run pytest
```

## Branching Workflow
Before starting work:

```bash
git switch dev
git pull
```

Then create a feature branch from the latest `dev`, for example:

```bash
git checkout -b fix/PRETTY02-1234-short-task-name
```

Push your branch:

```bash
git push -u origin fix/PRETTY02-1234-short-task-name
```

## Notes
- This service is a FastAPI-based backend service, not a Django application.
- IDE files and cache directories such as `.idea`, `.mypy_cache`, `.pytest_cache`, and `.ruff_cache` are local artifacts and are not part of the documented project architecture.
