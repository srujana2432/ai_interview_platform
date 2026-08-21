import { useEffect, useState } from 'react';
import { useParams, useLocation, Link } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import { useAuth } from '../context/AuthContext';
import TopBar from '../components/TopBar';

function Stars({ rating }) {
  return (
    <span className="rating-stars-lg">
      {[1, 2, 3, 4, 5].map((i) => (
        <span key={i} className={i <= rating ? 'star-filled' : 'star-empty'}>★</span>
      ))}
    </span>
  );
}

export default function InterviewResult() {
  const { interviewId } = useParams();
  const location = useLocation();
  const { token } = useAuth();
  const recordingUrl = location.state?.recordingUrl;

  const [feedback, setFeedback] = useState(null);
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([api.getFeedback(interviewId, token), api.getInterviewSummary(interviewId, token)])
      .then(([fb, sm]) => {
        setFeedback(fb);
        setSummary(sm);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : 'Could not load results.'));
  }, [interviewId, token]);

  return (
    <div className="app-shell">
      <TopBar />
      <div className="page-wide" style={{ maxWidth: 780 }}>
        <span className="eyebrow">Interview results</span>
        <h1 className="title-lg" style={{ marginBottom: 24 }}>Your feedback</h1>

        {error && <div className="banner banner-error">{error}</div>}

        {!feedback && !error && <p className="subtitle">Loading feedback…</p>}

        {feedback && (
          <div className="card">
            <div className="rating-hero">
              <span className="eyebrow">Overall rating</span>
              <Stars rating={feedback.rating} />
              <p className="mono" style={{ color: 'var(--text-muted)', fontSize: 13 }}>{feedback.rating} / 5</p>
            </div>

            <div className="feedback-block">
              <h4>Summary</h4>
              <p>{feedback.summary}</p>
            </div>
            <div className="feedback-block">
              <h4>Strengths</h4>
              <p>{feedback.strengths}</p>
            </div>
            <div className="feedback-block">
              <h4>Areas to improve</h4>
              <p>{feedback.improvements}</p>
            </div>

            {recordingUrl && (
              <div className="feedback-block">
                <h4>Your recording</h4>
                <video src={recordingUrl} controls style={{ width: '100%', borderRadius: 10, border: '1px solid var(--border-soft)' }} />
                <a href={recordingUrl} download={`interview-${interviewId}.webm`} className="btn-link" style={{ display: 'inline-block', marginTop: 10 }}>
                  Download recording
                </a>
              </div>
            )}
          </div>
        )}

        {summary && (
          <div className="card" style={{ marginTop: 20 }}>
            <span className="eyebrow">Transcript</span>
            <h3 style={{ marginBottom: 6 }}>{summary.transcript.length} question{summary.transcript.length === 1 ? '' : 's'}</h3>
            <div style={{ marginTop: 16 }}>
              {summary.transcript.map((item) => (
                <div key={item.order_index} className="transcript-item">
                  <p className="transcript-q">{item.question_text}</p>
                  {item.code_text ? (
                    <p className="transcript-a code">{item.code_text}</p>
                  ) : (
                    <p className="transcript-a">{item.answer_text || '(no answer submitted)'}</p>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        <div style={{ marginTop: 24 }}>
          <Link to="/dashboard" className="btn-link">← Back to dashboard</Link>
        </div>
      </div>
    </div>
  );
}
