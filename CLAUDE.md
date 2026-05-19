# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install dependencies
poetry install

# Run the service locally
uvicorn app.main:app --reload --port 8001

# Run all tests
pytest

# Run a single test file
pytest app/tests/personal_info_test.py

# Run a single test by name
pytest app/tests/personal_info_test.py::test_input_personal_info_success

# Lint
ruff check .

# Format
ruff format .

# Type check
mypy app/

# Database migrations
alembic upgrade head
alembic revision --autogenerate -m "description"
alembic downgrade -1
```

## Environment Setup

Copy `.env.template` to `.env`. Key variable groups (use `_` as nested delimiter, e.g. `POSTGRES_HOST`):

- `POSTGRES_*` — host, port, user, password, db
- `REDIS_*` — host, port, db, password
- `AWS_*` — region, user_pool_id, user_pool_client_id, user_pool_client_secret
- `SECRET_KEY`, `SESSION_EXPIRE_SECONDS`, `DEFAULT_EMAIL_FROM`
- `PROD=false`, `DEBUG=true`

Settings are loaded via Pydantic `BaseSettings` in `app/core/config.py` using `env_nested_delimiter="_"`.

## Architecture

FastAPI async microservice for user profile management in the Pretty e-commerce platform. Runs on port 8001 via Gunicorn + Uvicorn workers in production.

**Module layout:**

- `app/profile/` — Registration flow: personal info, contact info, address, consent agreements. Each step has its own view, schema, service, and validator.
- `app/auth/` — Password management (forgot password, temporary passwords) with AWS Cognito integration.
- `app/api/` — Health check endpoint (checks DB + Redis), card router, auth router.
- `app/core/` — Shared infrastructure: async SQLAlchemy engine, Redis client, custom exceptions, enums, validators, settings.
- `app/infrastructure/` — AWS Cognito client, email service, S3/aioboto3 wrappers.

**Key patterns:**

- All database models extend `BaseModel` (UUID primary key, `created_at`, `updated_at`).
- Request/response schemas use `CamelModel` (camelCase field names via Pydantic alias generator).
- Authentication uses JWT tokens validated against AWS Cognito JWKS endpoint; sessions stored in Redis.
- Errors use a structured format: `{category, field, reason, messageKey}` where `messageKey` follows `validation.fieldName.reason` convention.
- Successful POST endpoints return HTTP 201.

**Database models:** `User`, `AuthCredential`, `Address`, `Consent` — all in `app/profile/models/`.

**Registration flow:** Multi-step process — personal info → contact info (phone/email) → address → agreement consent. Each step is a separate POST endpoint under `/registration/`.
# CLAUDE.md

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.
