# Prep Room — AI Interview Platform Frontend

A React (Vite) frontend implementing the full candidate journey: register → verify OTP →
onboarding (category + experience) → skills/resume → interview setup → the live AI
interview room → dashboard with feedback and recordings.

## Design

"Recording studio / on-air" visual identity — the candidate is being recorded and
evaluated, so the UI borrows a broadcast studio's vocabulary: a status strip, a pulsing
REC indicator, a waveform when the AI interviewer "speaks". Dark navy background, amber
accent, mint-cyan for live/success states. Space Grotesk (display) + Inter (body) +
JetBrains Mono (timer, code, data).

## Run it

```bash
npm install
cp .env.example .env   # adjust VITE_API_BASE_URL if your backend isn't on localhost:8000
npm run dev
```

Opens at http://localhost:5173. Make sure the backend (Phase 1-3) is running at the URL
in `.env` first.

**Use Google Chrome** — the interview room relies on the Web Speech API
(`SpeechRecognition`/`SpeechSynthesis`) for the AI's voice and the candidate's spoken
answers, which has the most complete support in Chrome. Firefox/Safari will still let
you use the rest of the app, but the interview room falls back to a text box for
answers if speech recognition isn't available (checked via `sttSupported` in
`useSpeechRecognition`).

## How the interview room works

- **AI voice**: the browser's built-in `SpeechSynthesis` reads each question aloud —
  no API key or cost, works offline. Voice pitch is nudged based on the chosen avatar
  (boy/girl).
- **Candidate's spoken answer**: the browser's built-in `SpeechRecognition` transcribes
  speech live (`en-IN` locale) while the candidate talks. Clicking **"I'm done
  answering"** stops listening and submits the transcript — this is the natural
  real-interview equivalent of finishing your point, not a "skip" button.
- **Coding questions**: swap to a lightweight custom code editor (line-number gutter,
  Tab-to-indent) instead of the mic.
- **Timer**: counts down locally in the UI, resynced from the backend's authoritative
  `minutes_remaining` after every answer — so the candidate can't game it by pausing
  their browser tab, since the backend independently checks elapsed time server-side.
- **Video recording**: `MediaRecorder` captures the candidate's camera+mic locally for
  the whole session. At the end it's offered as a downloadable `.webm` and played back
  on the results page. **Not yet uploaded to cloud storage** — the backend doesn't have
  an upload endpoint yet (see "Not yet built" below).
- **Non-repeating questions**: entirely a backend property (Phase 3) — the frontend just
  renders whatever `current_question` the API returns next.

## Verified (frontend ↔ backend contract)

Since this sandbox has no real browser to click through, I validated the integration by
running the frontend's exact API call sequence via two Node smoke-test scripts against
the live backend, asserting every response shape matches what each page destructures:

1. Register → OTP verify → token shape (`access_token`, `name`, `email`) ✅
2. Categories list shape (`{value, label}[]`) ✅
3. Category+experience → auto-level mapping (3 yrs → junior) ✅
4. Skill taxonomy shape (`{sections: {section: [skills]}}`) ✅
5. Manual skill save → response shape ✅
6. **Resume upload via real `multipart/form-data`** (same encoding the browser's
   `<input type="file">` produces) → 6 skills auto-detected from a generated `.docx` ✅
7. Interview create → first question is always `introduction` ✅
8. Answer submission → next question differs, `minutes_remaining` present for the timer ✅
9. **Coding question path**: verbal answers → coding question appears → code submission
   → next question is verbal again (never repeats the coding question) ✅
10. `/interview/{id}/end` → feedback shape (`rating`, `summary`, `strengths`,
    `improvements`) matches the Result page ✅
11. Transcript summary shape matches what the Result page renders ✅
12. `/interview/history/all` shape matches the Dashboard's session list ✅
13. CORS preflight from `localhost:5173` → `localhost:8000` succeeds ✅

Also ran `npm run build` (clean production build) and `oxlint` (0 errors) against the
actual React code.

**What this does NOT cover**: actual camera/mic permission prompts, live
speech-to-text accuracy, TTS voice quality, and visual/responsive polish — these need a
real browser and a person in front of a webcam to verify. Please run it locally and try
a full interview end-to-end; if anything looks or feels off, tell me what happened and
I'll fix it.

## Not yet built (noted here, not hidden)

- **Cloud video upload**: recordings stay in the browser as a local blob. Add a
  `POST /interview/{id}/recording` upload endpoint (S3/R2) on the backend, then call it
  from `stopRecording()` in `useCameraRecorder.js` instead of just creating a local URL.
- **Code execution**: coding answers are stored and AI-reviewed but not actually run.
  Wire a sandbox (Judge0/Piston) into the backend's `submit_code()` if you want the
  candidate's code to be executed against test cases.
- **Talking avatar video** (D-ID/HeyGen/Simli): currently a stylized orb + waveform, not
  a rendered face. This is a paid third-party integration - straightforward to swap in
  later since the avatar is an isolated component (`Avatar.jsx`).
- **Real LLM question generation**: works today via the offline fallback bank; set
  `ANTHROPIC_API_KEY` on the backend for genuinely dynamic, context-aware questions.

## Project structure

```
src/
  api/client.js          — fetch wrapper for every backend endpoint
  context/AuthContext.jsx — JWT + user, persisted to localStorage
  hooks/
    useSpeech.js          — TTS (SpeechSynthesis) + STT (SpeechRecognition)
    useCameraRecorder.js  — getUserMedia preview + MediaRecorder
  components/
    Avatar.jsx, Waveform.jsx, CodeEditor.jsx, TopBar.jsx, ProtectedRoute.jsx
  pages/
    Register, VerifyOtp, Login, LoginOtp
    Onboarding, Skills
    InterviewSetup, InterviewRoom
    Dashboard, InterviewResult
```
