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

## Database — PostgreSQL setup (recommended)

By default this runs on SQLite with zero setup. To use PostgreSQL instead:

```bash
# 1. Create the database + user (run once, via psql)
psql -U postgres <<SQL
CREATE DATABASE ai_interview_db;
CREATE USER ai_interview_user WITH PASSWORD 'change_this_password';
GRANT ALL PRIVILEGES ON DATABASE ai_interview_db TO ai_interview_user;
SQL

# On Postgres 15+, also run this (schema ownership requirement):
psql -U postgres -d ai_interview_db -c "GRANT ALL ON SCHEMA public TO ai_interview_user;"
```

```bash
# 2. Copy the env template and set your DB URL
cp .env.example .env
```

In `.env`, set:
```
DATABASE_URL=postgresql://ai_interview_user:change_this_password@localhost:5432/ai_interview_db
```

**Database name**: `ai_interview_db`

The app auto-loads `.env` on startup (via `python-dotenv`), so no manual `export` needed.
Run the server as usual (`uvicorn app.main:app --reload --port 8000`) — tables are
created automatically in Postgres on first run, same as with SQLite.

*(This exact setup was tested end-to-end during development — register → OTP verify →
profile creation — and confirmed the data lands correctly in the Postgres tables.)*

## Database

Uses SQLite by default (`interview_platform.db`, auto-created on first run) — zero
config needed for local dev. See the PostgreSQL section above to switch.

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

# Phase 2: Onboarding Module (Category, Experience, Skills, Resume)

Everything below requires a valid JWT from Phase 1 (register/login), sent as
`Authorization: Bearer <token>`.

## What's included
- **Category selection**: `GET /profile/categories` returns the 5 options (Python
  Developer, Data Engineer, AI Engineer, Backend Developer, Full-Stack Python Developer)
- **Experience**: user submits years (0-50); backend auto-computes level:
  - `0` → Fresher
  - `1-3` → Junior
  - `4+` → Senior
- **Skills taxonomy**: `GET /skills/taxonomy` returns a category-specific checklist
  (languages, frameworks, databases, libraries, AI/ML concepts, Git/GitHub, etc. -
  editable in `app/skill_taxonomy.py`, single source of truth)
- **Manual skill selection**: `POST /skills/manual` saves the user's chosen skills
- **Resume upload** (alternative to manual selection): `POST /skills/resume` accepts a
  `.pdf` or `.docx` file, extracts text, auto-detects skills by matching against the
  same taxonomy, generates a short summary, and stores the file locally
  (`uploaded_resumes/` folder - swap `app/file_storage.py` for S3/GCS in production)

## New endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/profile/categories` | List category options |
| POST | `/profile/category-experience` | Save category + years → auto level |
| GET | `/profile/me` | Get current user's profile |
| GET | `/skills/taxonomy` | Get skill checklist for user's category |
| POST | `/skills/manual` | Save manually selected skills |
| POST | `/skills/resume` | Upload resume (multipart file) → auto-detected skills |
| GET | `/skills/me` | Get current user's saved skill profile |

## Resume parsing notes
- Works fully offline via keyword-matching against the skill taxonomy - no API key needed.
- `app/resume_utils.py` has a `summarize_resume_with_llm()` stub ready to wire up a real
  Claude API call (set `ANTHROPIC_API_KEY` env var) for a much richer summary once you
  want smarter resume understanding - the code comment shows exactly where that call goes.

## Tested flows (all passing)
1. Category + experience (e.g. 2 years, AI Engineer) → correctly mapped to "junior" ✅
2. Skill taxonomy returned matches the selected category (AI Engineer → ML frameworks, GenAI concepts, etc.) ✅
3. Manual skill selection saved and retrieved correctly ✅
4. Resume (.docx) uploaded → 16 relevant skills auto-detected + summary generated ✅
5. Wrong file type (.txt) upload → rejected with clear error ✅
6. Skills endpoints blocked until category/experience is set first ✅

---
**Next phase**: Interview setup (duration + avatar selection, camera/mic check) and the
AI question-engine (the core dynamic, non-repeating interview logic). Let me know when
you're ready to move to that.
