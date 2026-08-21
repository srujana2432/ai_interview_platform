import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import TopBar from '../components/TopBar';

export default function LoginOtp() {
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await api.requestLoginOtp({ email });
      navigate('/verify-otp', { state: { email, purpose: 'login' } });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not send OTP.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <TopBar />
      <div className="page-center">
        <div className="card card-narrow">
          <span className="eyebrow">Forgot password</span>
          <h1 className="title-lg">Sign in with OTP</h1>
          <p className="subtitle">Enter your registered email and we'll send a one-time code to sign you in.</p>

          {error && <div className="banner banner-error">{error}</div>}

          <form onSubmit={handleSubmit}>
            <div className="field">
              <label htmlFor="email">Email</label>
              <input id="email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@gmail.com" />
            </div>
            <button className="btn btn-primary btn-block" disabled={loading}>
              {loading ? 'Sending…' : 'Send OTP'}
            </button>
          </form>

          <div className="link-row">
            <Link to="/login" className="btn-link">Back to password sign in</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
