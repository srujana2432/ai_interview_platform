import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import { useAuth } from '../context/AuthContext';
import TopBar from '../components/TopBar';

const CATEGORY_LABELS = {
  python_developer: 'Python Developer',
  data_engineer: 'Data Engineer',
  ai_engineer: 'AI Engineer',
  backend_developer: 'Backend Developer',
  fullstack_python_developer: 'Full-Stack Python Developer',
};

function Stars({ rating }) {
  if (rating == null) return <span className="mono" style={{ fontSize: 12, color: 'var(--text-faint)' }}>—</span>;
  return (
    <span className="stars">
      {[1, 2, 3, 4, 5].map((i) => (
        <span key={i} className={i <= rating ? 'star-filled' : 'star-empty'}>★</span>
      ))}
    </span>
  );
}

export default function Dashboard() {
  const { token } = useAuth();
  const navigate = useNavigate();
  const [sessions, setSessions] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .getHistory(token)
      .then(setSessions)
      .catch((err) => setError(err instanceof ApiError ? err.message : 'Could not load your sessions.'));
  }, [token]);

  return (
    <div className="app-shell">
      <TopBar />
      <div className="page-wide">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', marginBottom: 28 }}>
          <div>
            <span className="eyebrow">Dashboard</span>
            <h1 className="title-lg">Your interview sessions</h1>
          </div>
          <button className="btn btn-primary" onClick={() => navigate('/interview/new')}>
            + New interview
          </button>
        </div>

        {error && <div className="banner banner-error">{error}</div>}

        {sessions === null && !error && <p className="subtitle">Loading…</p>}

        {sessions?.length === 0 && (
          <div className="empty-state card">
            <p style={{ marginBottom: 16 }}>No interviews yet. Start your first mock interview to see feedback here.</p>
            <button className="btn btn-primary" onClick={() => navigate('/interview/new')}>
              Start an interview
            </button>
          </div>
        )}

        {sessions?.map((s) => (
          <Link key={s.interview_id} to={`/interview/${s.interview_id}/result`} className="session-row" style={{ textDecoration: 'none' }}>
            <div className="session-meta">
              <span className="session-cat">{CATEGORY_LABELS[s.category] || s.category}</span>
              <span className="session-sub">
                {s.level} · {s.duration_minutes} min · {new Date(s.created_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}
              </span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
              <span className={`badge ${s.status}`}>{s.status.replace('_', ' ')}</span>
              <Stars rating={s.rating} />
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
