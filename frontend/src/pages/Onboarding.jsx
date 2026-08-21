import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import { useAuth } from '../context/AuthContext';
import TopBar from '../components/TopBar';

function levelFor(years) {
  if (years <= 0) return 'Fresher';
  if (years <= 3) return 'Junior';
  return 'Senior';
}

export default function Onboarding() {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [categories, setCategories] = useState([]);
  const [category, setCategory] = useState('');
  const [years, setYears] = useState(0);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.listCategories().then(setCategories).catch(() => {});
  }, []);

  async function handleContinue() {
    setError('');
    if (!category) {
      setError('Please select a category to continue.');
      return;
    }
    setLoading(true);
    try {
      await api.setProfile({ category, years_experience: years }, token);
      navigate('/skills');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not save your profile.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <TopBar />
      <div className="page-wide">
        <span className="eyebrow">Step 2 of 5</span>
        <h1 className="title-lg">What are you interviewing for?</h1>
        <p className="subtitle">This decides the topics, difficulty, and coding questions your AI interviewer will use.</p>

        {error && <div className="banner banner-error">{error}</div>}

        <div className="section-label">Category</div>
        <div className="option-grid cols-3">
          {categories.map((c) => (
            <button
              key={c.value}
              type="button"
              className={`option-card ${category === c.value ? 'selected' : ''}`}
              onClick={() => setCategory(c.value)}
            >
              <div className="opt-title">{c.label}</div>
            </button>
          ))}
        </div>

        <div className="section-label">Years of experience</div>
        <div className="card" style={{ padding: 24 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 20 }}>
            <input
              type="range"
              min={0}
              max={10}
              value={years}
              onChange={(e) => setYears(Number(e.target.value))}
              style={{ flex: 1, accentColor: 'var(--accent)' }}
            />
            <div className="mono" style={{ fontSize: 22, minWidth: 40, textAlign: 'right' }}>{years}{years === 10 ? '+' : ''}</div>
          </div>
          <p className="field-hint" style={{ marginTop: 14 }}>
            {years} year{years === 1 ? '' : 's'} → mapped to <strong style={{ color: 'var(--accent)' }}>{levelFor(years)}</strong> level questions
          </p>
        </div>

        <div style={{ marginTop: 28, maxWidth: 280 }}>
          <button className="btn btn-primary btn-block" onClick={handleContinue} disabled={loading}>
            {loading ? 'Saving…' : 'Continue'}
          </button>
        </div>
      </div>
    </div>
  );
}
