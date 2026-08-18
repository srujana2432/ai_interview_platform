# AI Interview Platform — Auth Module (Phase 1)

Fully working, tested FastAPI backend for Register / OTP-verify / Login / OTP-login (forgot password).

## What's included
- Register with **name, email (must be @gmail.com), password**
- OTP sent to email on registration (6-digit, 5-min expiry)
- Verify OTP → activates account → returns JWT
- Login with email + password
- **Forgot password flow**: login via OTP instead of password
  - `POST /auth/login/otp/request` → sends OTP to the registered email
  - `POST /auth/login/otp/verify` → verify OTP → returns JWT
- Resend OTP endpoint
- Protected route example (`GET /me`) using the JWT

## Run it locally

```bash
cd ai-interview-backend
python3 -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Server runs at http://localhost:8000
Interactive API docs (Swagger UI) at **http://localhost:8000/docs** — you can test every
endpoint from the browser without writing any curl commands.

## Email / OTP behavior

By default, no SMTP credentials are configured, so OTP codes are **printed to the
terminal/console** (clearly marked `[DEV MODE]`) instead of emailed — this lets you test
the entire flow immediately with zero setup.

To send real emails, set these environment variables before starting the server
(Gmail example, using an [App Password](https://myaccount.google.com/apppasswords)):

```bash
export SMTP_HOST=smtp.gmail.com
export SMTP_PORT=587
export SMTP_USER=youraddress@gmail.com
export SMTP_PASSWORD=your-16-char-app-password
export SMTP_FROM=youraddress@gmail.com
```

## Database

Uses SQLite by default (`interview_platform.db`, auto-created on first run) — zero
config needed for local dev. For production, set:

```bash
export DATABASE_URL=postgresql://user:password@host:5432/dbname
```

No code changes needed — SQLAlchemy handles both.

## Security notes for production
- Change `JWT_SECRET_KEY` env var to a long random secret.
- Restrict CORS `allow_origins` in `app/main.py` to your actual frontend domain.
- Put this behind HTTPS.
- Consider rate-limiting `/auth/register`, `/auth/login`, and OTP endpoints to prevent abuse.

## Endpoints reference

| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/register` | Create account, sends OTP |
| POST | `/auth/verify-otp` | Verify registration OTP → returns JWT |
| POST | `/auth/resend-otp` | Resend OTP (`purpose`: `register` or `login`) |
| POST | `/auth/login` | Email + password login |
| POST | `/auth/login/otp/request` | Request OTP for OTP-based login |
| POST | `/auth/login/otp/verify` | Verify OTP → returns JWT |
| GET | `/me` | Example protected route (requires `Authorization: Bearer <token>`) |

## Tested flows (all passing)
1. Register with valid `@gmail.com` → OTP issued ✅
2. Register with non-gmail email → rejected with clear error ✅
3. Verify with wrong OTP → rejected ✅
4. Verify with correct OTP → account activated, JWT returned ✅
5. Login with correct password → JWT returned ✅
6. Login with wrong password → rejected ✅
7. Forgot-password OTP login (request → verify) → JWT returned ✅
8. Protected `/me` route with JWT → returns user profile ✅

---
**Next phase**: Onboarding module — category selection, experience-level auto-mapping,
skills taxonomy / resume upload. Let me know when you're ready to move to that.
