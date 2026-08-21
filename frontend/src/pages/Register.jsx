import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import TopBar from '../components/TopBar';

export default function Register() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: '', email: '', password: '' });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  function update(field, value) {
    setForm((f) => ({ ...f, [field]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await api.register(form);
      navigate('/verify-otp', { state: { email: form.email, purpose: 'register' } });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not register. Please try again.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <TopBar />
      <div className="page-center">
        <div className="card card-narrow">
          <span className="eyebrow">Step 1 of 5</span>
          <h1 className="title-lg">Create your account</h1>
          <p className="subtitle">Practice interviews with an AI interviewer, tuned to your role and experience.</p>

          {error && <div className="banner banner-error">{error}</div>}

          <form onSubmit={handleSubmit}>
            <div className="field">
              <label htmlFor="name">Full name</label>
              <input id="name" required value={form.name} onChange={(e) => update('name', e.target.value)} placeholder="Arjun Reddy" />
            </div>
            <div className="field">
              <label htmlFor="email">Email</label>
              <input
                id="email"
                type="email"
                required
                value={form.email}
                onChange={(e) => update('email', e.target.value)}
                placeholder="you@gmail.com"
              />
              <p className="field-hint">Only @gmail.com addresses are accepted.</p>
            </div>
            <div className="field">
              <label htmlFor="password">Password</label>
              <input
                id="password"
                type="password"
                required
                minLength={6}
                value={form.password}
                onChange={(e) => update('password', e.target.value)}
                placeholder="At least 6 characters"
              />
            </div>
            <button className="btn btn-primary btn-block" disabled={loading}>
              {loading ? 'Sending OTP…' : 'Create account'}
            </button>
          </form>

          <div className="link-row">
            <span>Already have an account?</span>
            <Link to="/login" className="btn-link">Sign in</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
