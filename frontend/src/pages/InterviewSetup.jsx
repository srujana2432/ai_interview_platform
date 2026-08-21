import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useCameraRecorder } from '../hooks/useCameraRecorder';
import TopBar from '../components/TopBar';

const DURATIONS = [15, 30, 45];
const AVATARS = [
  { value: 'girl', label: 'Girl', sub: 'Female voice' },
  { value: 'boy', label: 'Boy', sub: 'Male voice' },
];

export default function InterviewSetup() {
  const navigate = useNavigate();
  const [duration, setDuration] = useState(15);
  const [avatar, setAvatar] = useState('girl');
  const { videoRef, status, error, startCamera } = useCameraRecorder();

  useEffect(() => {
    startCamera();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const cameraReady = status === 'ready' || status === 'recording';

  function handleStart() {
    navigate(`/interview/room`, { state: { duration_minutes: duration, avatar_gender: avatar } });
  }

  return (
    <div className="app-shell">
      <TopBar />
      <div className="page-wide">
        <span className="eyebrow">Step 4 of 5</span>
        <h1 className="title-lg">Set up your interview</h1>
        <p className="subtitle">Choose your session length and interviewer, then confirm your camera and microphone.</p>

        <div className="section-label" style={{ marginTop: 0 }}>Duration</div>
        <div className="option-grid cols-3" style={{ maxWidth: 480 }}>
          {DURATIONS.map((d) => (
            <button
              key={d}
              className={`option-card ${duration === d ? 'selected' : ''}`}
              onClick={() => setDuration(d)}
            >
              <div className="opt-title mono">{d} min</div>
            </button>
          ))}
        </div>

        <div className="section-label">Interviewer</div>
        <div className="option-grid cols-2" style={{ maxWidth: 320 }}>
          {AVATARS.map((a) => (
            <button
              key={a.value}
              className={`option-card ${avatar === a.value ? 'selected' : ''}`}
              onClick={() => setAvatar(a.value)}
            >
              <div className="opt-title">{a.label}</div>
              <div className="opt-sub">{a.sub}</div>
            </button>
          ))}
        </div>

        <div className="section-label">Camera & microphone check</div>
        <div className="card" style={{ maxWidth: 480, padding: 0, overflow: 'hidden' }}>
          <div style={{ aspectRatio: '4/3', background: '#05070a', position: 'relative' }}>
            <video
              ref={videoRef}
              autoPlay
              muted
              playsInline
              style={{ width: '100%', height: '100%', objectFit: 'cover', transform: 'scaleX(-1)' }}
            />
            {!cameraReady && (
              <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                {status === 'requesting' && <div className="spinner" />}
                {status === 'denied' && (
                  <div style={{ textAlign: 'center', padding: 20 }}>
                    <p className="field-error">Camera/mic access was denied.</p>
                    <button className="btn btn-secondary" style={{ marginTop: 10 }} onClick={startCamera}>
                      Try again
                    </button>
                  </div>
                )}
              </div>
            )}
          </div>
          <div style={{ padding: '14px 16px', display: 'flex', alignItems: 'center', gap: 8 }}>
            <span className={`status-chip ${cameraReady ? 'live' : ''}`}>
              {cameraReady ? '● Camera & mic ready' : 'Waiting for permission…'}
            </span>
          </div>
        </div>

        {error && <p className="field-error" style={{ marginTop: 10 }}>{error}</p>}

        <div style={{ marginTop: 28, maxWidth: 280 }}>
          <button className="btn btn-primary btn-block" onClick={handleStart} disabled={!cameraReady}>
            I'm ready for the interview
          </button>
        </div>
      </div>
    </div>
  );
}
