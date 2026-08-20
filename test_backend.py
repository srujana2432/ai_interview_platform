"""
End-to-end test script for the AI Interview Platform backend.

Run this against your locally running backend to verify every endpoint works,
in the correct order (auth -> onboarding -> skills -> interview -> feedback).

Usage:
    pip install requests
    python test_backend.py

By default it targets http://localhost:8000 - change BASE_URL below if your
server runs elsewhere. Since OTPs are printed to your server's terminal in
dev mode (no SMTP configured), this script will pause and ask you to paste
the OTP shown in your `uvicorn` terminal window.
"""
import requests
import time
import random

BASE_URL = "http://localhost:8000"


def step(title):
    print(f"\n{'=' * 60}\n{title}\n{'=' * 60}")


def ok(msg):
    print(f"  ✅ {msg}")


def fail(msg):
    print(f"  ❌ {msg}")
    raise SystemExit(1)


def main():
    email = f"testuser{random.randint(10000, 99999)}@gmail.com"
    password = "testpass123"

    # -------------------------------------------------------------------
    step("0. Health check")
    try:
        res = requests.get(f"{BASE_URL}/", timeout=5)
        res.raise_for_status()
        ok(f"Backend is reachable at {BASE_URL} -> {res.json()}")
    except requests.exceptions.ConnectionError:
        fail(f"Could not connect to {BASE_URL}. Is your backend server running? "
             f"(uvicorn app.main:app --reload --port 8000)")

    # -------------------------------------------------------------------
    step("1. Register")
    res = requests.post(f"{BASE_URL}/auth/register", json={
        "name": "Test User", "email": email, "password": password,
    })
    if res.status_code != 201:
        fail(f"Register failed: {res.status_code} {res.text}")
    ok(f"Registered {email}, OTP should now be visible in your server terminal")

    # -------------------------------------------------------------------
    step("2. Enter the OTP shown in your server terminal")
    otp = input("  Paste the 6-digit OTP here and press Enter: ").strip()

    res = requests.post(f"{BASE_URL}/auth/verify-otp", json={"email": email, "otp": otp})
    if res.status_code != 200:
        fail(f"OTP verification failed: {res.status_code} {res.text}")
    token = res.json()["access_token"]
    ok("OTP verified, JWT token received")
    headers = {"Authorization": f"Bearer {token}"}

    # -------------------------------------------------------------------
    step("3. Login with password (sanity check)")
    res = requests.post(f"{BASE_URL}/auth/login", json={"email": email, "password": password})
    if res.status_code != 200:
        fail(f"Login failed: {res.status_code} {res.text}")
    ok("Password login works")

    # -------------------------------------------------------------------
    step("4. Protected route check (/me)")
    res = requests.get(f"{BASE_URL}/me", headers=headers)
    if res.status_code != 200:
        fail(f"/me failed: {res.status_code} {res.text}")
    ok(f"/me returned: {res.json()}")

    # -------------------------------------------------------------------
    step("5. Set category + experience")
    res = requests.post(f"{BASE_URL}/profile/category-experience", headers=headers, json={
        "category": "python_developer", "years_experience": 2,
    })
    if res.status_code != 200:
        fail(f"Profile setup failed: {res.status_code} {res.text}")
    profile = res.json()
    ok(f"Profile saved: {profile['category_label']}, {profile['years_experience']} yrs -> {profile['level']}")
    assert profile["level"] == "junior", "Expected 2 years to map to 'junior'"
    ok("Experience-to-level mapping is correct")

    # -------------------------------------------------------------------
    step("6. Fetch skill taxonomy for this category")
    res = requests.get(f"{BASE_URL}/skills/taxonomy", headers=headers)
    if res.status_code != 200:
        fail(f"Taxonomy fetch failed: {res.status_code} {res.text}")
    sections = res.json()["sections"]
    ok(f"Got {len(sections)} skill sections: {list(sections.keys())}")

    # -------------------------------------------------------------------
    step("7. Save manually selected skills")
    res = requests.post(f"{BASE_URL}/skills/manual", headers=headers, json={
        "skills": ["Python", "FastAPI", "PostgreSQL", "Git"],
    })
    if res.status_code != 200:
        fail(f"Skill save failed: {res.status_code} {res.text}")
    ok(f"Skills saved: {res.json()['skills']}")

    # -------------------------------------------------------------------
    step("8. Create an interview session")
    res = requests.post(f"{BASE_URL}/interview/create", headers=headers, json={
        "duration_minutes": 15, "avatar_gender": "girl",
    })
    if res.status_code != 200:
        fail(f"Interview creation failed: {res.status_code} {res.text}")
    state = res.json()
    interview_id = state["interview_id"]
    ok(f"Interview created: {interview_id}")
    ok(f"First question ({state['current_question']['question_type']}): "
       f"{state['current_question']['question_text']}")

    # -------------------------------------------------------------------
    step("9. Answer the introduction question")
    res = requests.post(f"{BASE_URL}/interview/{interview_id}/answer", headers=headers, json={
        "question_id": state["current_question"]["question_id"],
        "transcript_text": "Hi, I'm a junior Python developer with 2 years of experience building REST APIs.",
    })
    if res.status_code != 200:
        fail(f"Answer submission failed: {res.status_code} {res.text}")
    state = res.json()
    ok(f"Next question: {state['current_question']['question_text']}")
    ok(f"Timer: {state['minutes_elapsed']} min elapsed, {state['minutes_remaining']} min remaining")

    # -------------------------------------------------------------------
    step("10. Answer a couple more questions to trigger a coding question")
    rounds = 0
    while not state["interview_complete"] and rounds < 5:
        q = state["current_question"]
        if q["question_type"] == "coding":
            res = requests.post(f"{BASE_URL}/interview/{interview_id}/code", headers=headers, json={
                "question_id": q["question_id"],
                "code_text": "def solve():\n    pass",
                "language": "python",
            })
            ok(f"Submitted code for: {q['question_text'][:60]}...")
        else:
            res = requests.post(f"{BASE_URL}/interview/{interview_id}/answer", headers=headers, json={
                "question_id": q["question_id"],
                "transcript_text": f"This is my answer number {rounds + 1}.",
            })
        state = res.json()
        rounds += 1
        if not state["interview_complete"]:
            ok(f"Next question ({state['current_question']['question_type']}): "
               f"{state['current_question']['question_text'][:70]}...")

    # -------------------------------------------------------------------
    step("11. End the interview and get feedback")
    res = requests.post(f"{BASE_URL}/interview/{interview_id}/end", headers=headers)
    if res.status_code != 200:
        fail(f"End interview failed: {res.status_code} {res.text}")
    feedback = res.json()
    ok(f"Rating: {feedback['rating']}/5")
    ok(f"Summary: {feedback['summary']}")
    ok(f"Strengths: {feedback['strengths']}")
    ok(f"Improvements: {feedback['improvements']}")

    # -------------------------------------------------------------------
    step("12. Fetch full transcript")
    res = requests.get(f"{BASE_URL}/interview/{interview_id}/summary", headers=headers)
    if res.status_code != 200:
        fail(f"Summary fetch failed: {res.status_code} {res.text}")
    transcript = res.json()["transcript"]
    ok(f"Transcript has {len(transcript)} question(s)")

    # -------------------------------------------------------------------
    step("13. Fetch dashboard history")
    res = requests.get(f"{BASE_URL}/interview/history/all", headers=headers)
    if res.status_code != 200:
        fail(f"History fetch failed: {res.status_code} {res.text}")
    history = res.json()
    ok(f"History has {len(history)} interview(s), most recent status: {history[0]['status']}")

    print(f"\n{'=' * 60}")
    print("🎉 ALL BACKEND TESTS PASSED")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
