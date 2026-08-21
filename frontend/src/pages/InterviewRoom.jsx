import { useEffect, useRef, useState, useCallback } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useCameraRecorder } from '../hooks/useCameraRecorder';
import { useTextToSpeech, useSpeechRecognition } from '../hooks/useSpeech';
import Avatar from '../components/Avatar';
import Waveform from '../components/Waveform';
import CodeEditor from '../components/CodeEditor';
import TopBar from '../components/TopBar';

const PHASE = {
  INIT: 'init',
  ASKING: 'asking', // AI is speaking the question
  LISTENING: 'listening', // candidate is answering (verbal)
  CODING: 'coding', // candidate is writing code
  SUBMITTING: 'submitting', // waiting on backend for next question
  WRAPPING_UP: 'wrapping_up', // time up / ended, generating feedback
  ERROR: 'error',
};

function formatTime(totalSeconds) {
  const m = Math.floor(totalSeconds / 60);
  const s = Math.floor(totalSeconds % 60);
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

export default function InterviewRoom() {
  const navigate = useNavigate();
  const location = useLocation();
  const { token } = useAuth();

  const durationMinutes = location.state?.duration_minutes;
  const avatarGender = location.state?.avatar_gender || 'girl';

  const [phase, setPhase] = useState(PHASE.INIT);
  const [interviewId, setInterviewId] = useState(null);
  const [question, setQuestion] = useState(null);
  const [secondsRemaining, setSecondsRemaining] = useState((durationMinutes || 15) * 60);
  const [code, setCode] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  const [manualAnswer, setManualAnswer] = useState('');
  const { videoRef, startCamera, startRecording, stopRecording, stopCamera } = useCameraRecorder();
  const { speak, speaking } = useTextToSpeech();
  const { start: startListening, stop: stopListening, listening, transcript, supported: sttSupported } = useSpeechRecognition();

  const finalizingRef = useRef(false);
  const questionHandledRef = useRef(null);

  // Guard: must arrive here via the setup page with duration/avatar chosen.
  useEffect(() => {
    if (!durationMinutes) {
      navigate('/interview/new', { replace: true });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Boot the session: camera + create interview.
  useEffect(() => {
    if (!durationMinutes) return;

    (async () => {
      const camOk = await startCamera();
      if (camOk) startRecording();

      try {
        const state = await api.createInterview(
          { duration_minutes: durationMinutes, avatar_gender: avatarGender },
          token
        );
        setInterviewId(state.interview_id);
        setSecondsRemaining(Math.round(state.minutes_remaining * 60));
        setQuestion(state.current_question);
        setPhase(PHASE.ASKING);
      } catch (err) {
        setErrorMsg(err instanceof ApiError ? err.message : 'Could not start the interview.');
        setPhase(PHASE.ERROR);
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [durationMinutes]);

  const finalizeInterview = useCallback(
    async (id) => {
      if (finalizingRef.current) return;
      finalizingRef.current = true;
      setPhase(PHASE.WRAPPING_UP);
      stopListening();
      const recordingUrl = await stopRecording();
      stopCamera();
      try {
        await api.endInterview(id, token);
      } catch {
        // feedback generation might already be done - proceed regardless
      }
      navigate(`/interview/${id}/result`, { state: { recordingUrl } });
    },
    [navigate, stopCamera, stopListening, stopRecording, token]
  );

  // Local countdown clock, resynced from server on every response.
  useEffect(() => {
    if (phase === PHASE.INIT || phase === PHASE.WRAPPING_UP || phase === PHASE.ERROR) return;
    const tick = setInterval(() => {
      setSecondsRemaining((s) => {
        if (s <= 1) {
          clearInterval(tick);
          if (interviewId) finalizeInterview(interviewId);
          return 0;
        }
        return s - 1;
      });
    }, 1000);
    return () => clearInterval(tick);
  }, [phase, interviewId, finalizeInterview]);

  // When a new question arrives: speak it, then move to the right input mode.
  useEffect(() => {
    if (!question || questionHandledRef.current === question.question_id) return;
    questionHandledRef.current = question.question_id;

    (async () => {
      setPhase(PHASE.ASKING);
      await speak(question.question_text, avatarGender);
      if (question.question_type === 'coding') {
        setCode('');
        setPhase(PHASE.CODING);
      } else {
        setPhase(PHASE.LISTENING);
        if (sttSupported) startListening();
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [question]);

  async function handleSubmitAnswer(textOverride) {
    const answerText = (textOverride ?? transcript).trim();
    if (!answerText || !interviewId) return;
    stopListening();
    setPhase(PHASE.SUBMITTING);
    try {
      const state = await api.submitAnswer(interviewId, { question_id: question.question_id, transcript_text: answerText }, token);
      handleNextState(state);
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : 'Could not submit your answer.');
      setPhase(PHASE.ERROR);
    }
  }

  async function handleSubmitCode() {
    if (!code.trim() || !interviewId) return;
    setPhase(PHASE.SUBMITTING);
    try {
      const state = await api.submitCode(interviewId, { question_id: question.question_id, code_text: code, language: 'python' }, token);
      handleNextState(state);
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : 'Could not submit your code.');
      setPhase(PHASE.ERROR);
    }
  }

  function handleNextState(state) {
    setSecondsRemaining(Math.round(state.minutes_remaining * 60));
    if (state.interview_complete) {
      finalizeInterview(interviewId);
    } else {
      setQuestion(state.current_question);
    }
  }

  function handleEndEarly() {
    if (interviewId) finalizeInterview(interviewId);
  }

  const critical = secondsRemaining <= 60;

  if (phase === PHASE.ERROR) {
    return (
      <div className="app-shell">
        <TopBar />
        <div className="page-center">
          <div className="card card-narrow">
            <p className="field-error" style={{ marginBottom: 16 }}>{errorMsg}</p>
            <button className="btn btn-primary btn-block" onClick={() => navigate('/dashboard')}>Back to dashboard</button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <TopBar
        status={{
          rec: phase !== PHASE.INIT && phase !== PHASE.WRAPPING_UP,
          live: true,
          text: phase === PHASE.INIT || phase === PHASE.WRAPPING_UP ? 'Connecting…' : 'Live interview',
        }}
      />

      {phase === PHASE.INIT && (
        <div className="page-center">
          <div className="center-loading">
            <div className="spinner" />
            <p>Setting up your interview room…</p>
          </div>
        </div>
      )}

      {phase === PHASE.WRAPPING_UP && (
        <div className="page-center">
          <div className="center-loading">
            <div className="spinner" />
            <p>Wrapping up and preparing your feedback…</p>
          </div>
        </div>
      )}

      {phase !== PHASE.INIT && phase !== PHASE.WRAPPING_UP && (
        <>
          <div className="room-grid">
            <div className="room-panel">
              <div className="panel-label">
                <span>AI Interviewer</span>
                <span className="timer-pill mono" style={{ borderColor: critical ? 'var(--danger)' : undefined }}>
                  <span className={critical ? 'field-error' : 'timer-digits'}>{formatTime(secondsRemaining)}</span>
                </span>
              </div>
              <div className="avatar-stage">
                <Avatar gender={avatarGender} speaking={speaking} />
                <Waveform active={speaking} />
                {question && <p className="question-text">{question.question_text}</p>}
              </div>
            </div>

            <div className="room-panel">
              <div className="panel-label">
                <span>You</span>
                {question?.question_type === 'coding' && <span className="mono">Coding question</span>}
              </div>

              {question?.question_type === 'coding' ? (
                <>
                  <div className="code-editor">
                    <CodeEditor value={code} onChange={setCode} placeholder="# Write your solution here" />
                  </div>
                </>
              ) : (
                <>
                  <div className="candidate-video">
                    <video ref={videoRef} autoPlay muted playsInline />
                    <div className="mic-indicator">
                      {listening ? <Waveform active /> : <span className="mono">Mic idle</span>}
                    </div>
                  </div>
                  <div className={`transcript-bar ${transcript ? 'live' : ''}`}>
                    {transcript || (phase === PHASE.LISTENING ? 'Listening for your answer…' : ' ')}
                  </div>
                  {!sttSupported && (
                    <div style={{ padding: '0 16px 12px' }}>
                      <textarea
                        className="code-textarea"
                        style={{ background: 'var(--surface-raised)', borderRadius: 8, minHeight: 70 }}
                        placeholder="Speech recognition isn't supported in this browser — type your answer instead."
                        onChange={(e) => (questionHandledRef.textFallback = e.target.value)}
                      />
                    </div>
                  )}
                </>
              )}
            </div>
          </div>

          <div className="room-controls">
            {question?.question_type === 'coding' ? (
              <button className="btn btn-primary" onClick={handleSubmitCode} disabled={phase !== PHASE.CODING || !code.trim()}>
                Submit code
              </button>
            ) : (
              <button
                className="btn btn-primary"
                onClick={() => handleSubmitAnswer(sttSupported ? transcript : questionHandledRef.textFallback)}
                disabled={phase === PHASE.ASKING || phase === PHASE.SUBMITTING || (!transcript && !questionHandledRef.textFallback)}
              >
                {phase === PHASE.SUBMITTING ? 'Submitting…' : "I'm done answering"}
              </button>
            )}
            <button className="btn btn-danger" onClick={handleEndEarly}>End interview</button>
          </div>
        </>
      )}
    </div>
  );
}
