# Testing the AI Interview Platform Backend

Three ways to test, from easiest to most thorough. Your backend must be running first:

```bash
cd ai-interview-backend
venv\Scripts\activate          # or: source venv/bin/activate (Mac/Linux)
uvicorn app.main:app --reload --port 8000
```

## Option 1: Swagger UI (easiest, no setup, in your browser)

Open **http://localhost:8000/docs**

Every endpoint is listed and clickable. Order matters (each step needs the previous
one's output):

1. `POST /auth/register` → click "Try it out", fill in a `@gmail.com` email, Execute
2. Check your **uvicorn terminal window** — the OTP is printed there (dev mode, no real email sent unless you configured SMTP)
3. `POST /auth/verify-otp` → paste the email + OTP → Execute → copy the `access_token` from the response
4. Click the **🔒 Authorize** button at the top of the page → paste the token → Authorize
   (now every subsequent request in the docs UI automatically includes it)
5. `POST /profile/category-experience` → pick a category, e.g. `python_developer`, years e.g. `2`
6. `GET /skills/taxonomy` → see the skill checklist for that category
7. `POST /skills/manual` → pick a few skills from what you saw
8. `POST /interview/create` → duration `15`, avatar `girl` or `boy` → copy the `interview_id` and the `question_id` from the response
9. `POST /interview/{interview_id}/answer` → paste the `question_id`, write any `transcript_text` → repeat with each new `question_id` you get back
10. `POST /interview/{interview_id}/end` → see your feedback (rating, summary, strengths, improvements)
11. `GET /interview/history/all` → see it listed on your "dashboard"

## Option 2: Automated Python script (fastest, one command)

```bash
pip install requests
python test_backend.py
```

This runs the entire flow above automatically — register, OTP verify, login, profile,
skills, a full interview (including a coding question), feedback, and dashboard history
— with pass/fail checks printed at each step. It'll pause once and ask you to paste the
OTP from your server terminal (since real OTP delivery needs SMTP configured).

Edit `BASE_URL` at the top of the script if your backend isn't on `localhost:8000`.

## Option 3: Postman collection (if you prefer a GUI + saved requests)

Import `AI_Interview_Platform.postman_collection.json` into Postman
(File → Import). It's pre-organized into Auth → Onboarding → Interview folders, with
a `token` variable that auto-fills after you run "Verify OTP" or "Login" — you won't
need to manually copy the token between requests. You will still need to manually copy
`question_id` values from responses into the next request's body, same as in Swagger.

## What "working correctly" looks like

- Non-`@gmail.com` emails get rejected at registration
- Wrong OTP is rejected; correct OTP returns a token
- 2 years experience → `"level": "junior"` (0 → fresher, 1-3 → junior, 4+ → senior)
- Every interview question is different from the last (no repeats in one session)
- After a few verbal answers, one coding question appears (never more than one)
- `POST .../end` always returns a rating out of 5 with written feedback
- `GET /interview/history/all` shows every interview you've done, newest first

If anything doesn't match this, that's a bug — tell me what you did and what happened
instead, and I'll fix it.
