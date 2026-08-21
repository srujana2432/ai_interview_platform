import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import { useAuth } from '../context/AuthContext';
import TopBar from '../components/TopBar';

export default function Login() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [form, setForm] = useState({ email: '', password: '' });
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
      const tokenResponse = await api.login(form);
      login(tokenResponse);
      navigate('/dashboard');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Sign in failed.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <TopBar />
      <div className="page-center">
        <div className="card card-narrow">
          <span className="eyebrow">Welcome back</span>
          <h1 className="title-lg">Sign in</h1>
          <p className="subtitle">Continue practicing for your next technical interview.</p>

          {error && <div className="banner banner-error">{error}</div>}

          <form onSubmit={handleSubmit}>
            <div className="field">
              <label htmlFor="email">Email</label>
              <input id="email" type="email" required value={form.email} onChange={(e) => update('email', e.target.value)} placeholder="you@gmail.com" />
            </div>
            <div className="field">
              <label htmlFor="password">Password</label>
              <input id="password" type="password" required value={form.password} onChange={(e) => update('password', e.target.value)} placeholder="Your password" />
            </div>
            <button className="btn btn-primary btn-block" disabled={loading}>
              {loading ? 'Signing in…' : 'Sign in'}
            </button>
          </form>

          <div className="link-row">
            <Link to="/login-otp" className="btn-link">Forgot password? Sign in with OTP</Link>
            <Link to="/register" className="btn-link">Create account</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
