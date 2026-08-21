AI Interview Platform

An AI-powered mock interview platform. A candidate registers, verifies via OTP, picks a job category and experience level, selects skills (or uploads a resume), then goes through a live, timed, AI-conducted mock interview with camera + voice — including coding questions — and gets feedback with a star rating afterward.

ai_interview_platform/
├── app/            ← Backend (FastAPI + PostgreSQL)
├── frontend/        ← Frontend (React + Vite)
├── requirements.txt ← Backend Python dependencies
└── README.md        ← this file
1. Prerequisites
Tool	Used for	Check you have it
Python 3.11+	Backend	python --version
PostgreSQL	Database	psql --version
Node.js 18+	Frontend	node --version
2. Backend setup
powershell
cd ai_interview_platform
python -m venv venv
venv\Scripts\activate          # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
Configure .env

Create a .env file in the project root (same folder as requirements.txt):

DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/ai_interview_db
JWT_SECRET_KEY=change-this-to-a-long-random-string

Make sure the database exists first:

powershell
psql -U postgres -c "CREATE DATABASE ai_interview_db;"
Run it
powershell
uvicorn app.main:app --reload --port 8000

Tables are created automatically on first run — no manual migration needed. Visit http://localhost:8000/docs to see and test every endpoint interactively.

Email / OTP

By default, no SMTP is configured, so OTP codes print to this terminal window instead of being emailed — this lets you test the whole app with zero setup. Look for:

[DEV MODE] OTP email to you@gmail.com
OTP CODE: 482197

To send real emails instead, add to .env (using a Gmail App Password):

SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=youraddress@gmail.com
SMTP_PASSWORD=your-16-char-app-password
SMTP_FROM=youraddress@gmail.com
Optional: real AI question generation

Without any extra setup, the interview engine uses a built-in offline question bank (category + experience aware, no repeats). For genuinely dynamic, context-aware questions generated live by Claude, add to .env:

ANTHROPIC_API_KEY=your-key-here
3. Frontend setup

Open a second terminal (keep the backend running in the first one):

powershell
cd ai_interview_platform\frontend
npm install
copy .env.example .env
npm run dev

Visit http://localhost:5173 — use Google Chrome (the interview room uses the browser's built-in speech recognition/synthesis, which Chrome supports best).

If your backend isn't on localhost:8000, edit frontend/.env:

VITE_API_BASE_URL=http://localhost:8000
4. Testing the backend independently

A test kit (Python script + Postman collection) is available separately for exercising every endpoint without the frontend — ask if you'd like it re-shared.

Quick manual check: http://localhost:8000/docs → Register → copy OTP from the backend terminal → Verify → Authorize (paste the token) → try any endpoint.

5. What each part does
Backend (app/)
Module	Responsibility
routers/auth.py	Register, OTP verify, login (password + OTP-based)
routers/profile.py	Category selection, experience → level mapping
routers/skills.py	Skill taxonomy, manual skill selection, resume upload+parsing
routers/interview.py	The live interview loop, coding questions, feedback, history
question_engine.py	Generates each next question (LLM mode or offline fallback)
models.py	Database tables (SQLAlchemy)
schemas.py	Request/response validation (Pydantic)
Frontend (frontend/src/)
Folder	Responsibility
pages/	Register, Login, Onboarding, Skills, Interview Setup/Room, Dashboard, Result
api/client.js	All calls to the backend
hooks/useSpeech.js	AI voice (text-to-speech) + candidate voice capture (speech-to-text)
hooks/useCameraRecorder.js	Camera preview + local video recording
context/AuthContext.jsx	Stores the login token
6. Known limitations (not yet built)
Video recordings stay in the browser as a local download — not yet uploaded to cloud storage (needs a new backend upload endpoint).
Coding answers are stored and AI-reviewed, but not actually executed against test cases (needs a sandbox like Judge0/Piston).
AI avatar is a stylized animated orb, not a rendered talking face (a real one needs a paid third-party service like D-ID/HeyGen).
7. Troubleshooting
Problem	Fix
Could not connect to http://localhost:8000	Backend isn't running — start it in its own terminal and leave that window open
node/npm not recognized	Node.js isn't installed or isn't in PATH — reinstall from nodejs.org, then open a new terminal
OTP doesn't arrive by email	Expected without SMTP configured — check the backend terminal window for OTP CODE: ...
psql: could not connect to server	PostgreSQL isn't running — start the PostgreSQL service
404 on /interview/history/all	Your app/routers/interview.py is missing that endpoint — make sure you're on the latest code