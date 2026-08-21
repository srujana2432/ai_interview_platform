import { useState } from 'react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import { useAuth } from '../context/AuthContext';
import TopBar from '../components/TopBar';

export default function VerifyOtp() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuth();
  const email = location.state?.email;
  const purpose = location.state?.purpose || 'register'; // 'register' | 'login'

  const [otp, setOtp] = useState('');
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');
  const [loading, setLoading] = useState(false);
  const [resending, setResending] = useState(false);

  if (!email) {
    return (
      <div className="app-shell">
        <TopBar />
        <div className="page-center">
          <div className="card card-narrow">
            <p className="subtitle" style={{ marginBottom: 20 }}>
              We couldn't find an email to verify. Please start again.
            </p>
            <Link to="/register" className="btn btn-primary btn-block">Back to register</Link>
          </div>
        </div>
      </div>
    );
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const verifyFn = purpose === 'login' ? api.verifyLoginOtp : api.verifyOtp;
      const tokenResponse = await verifyFn({ email, otp });
      login(tokenResponse);
      navigate('/onboarding');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Verification failed.');
    } finally {
      setLoading(false);
    }
  }

  async function handleResend() {
    setError('');
    setInfo('');
    setResending(true);
    try {
      if (purpose === 'login') {
        await api.requestLoginOtp({ email });
      } else {
        await api.resendOtp({ email, purpose });
      }
      setInfo('A new OTP has been sent to your email.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not resend OTP.');
    } finally {
      setResending(false);
    }
  }

  return (
    <div className="app-shell">
      <TopBar />
      <div className="page-center">
        <div className="card card-narrow">
          <span className="eyebrow">Verify email</span>
          <h1 className="title-lg">Enter the OTP</h1>
          <p className="subtitle">We sent a 6-digit code to <strong style={{ color: 'var(--text)' }}>{email}</strong>.</p>

          {error && <div className="banner banner-error">{error}</div>}
          {info && <div className="banner banner-info">{info}</div>}

          <form onSubmit={handleSubmit}>
            <div className="field">
              <label htmlFor="otp">6-digit code</label>
              <input
                id="otp"
                className="otp-input"
                required
                maxLength={6}
                inputMode="numeric"
                value={otp}
                onChange={(e) => setOtp(e.target.value.replace(/\D/g, ''))}
                placeholder="000000"
              />
            </div>
            <button className="btn btn-primary btn-block" disabled={loading || otp.length !== 6}>
              {loading ? 'Verifying…' : 'Verify & continue'}
            </button>
          </form>

          <div className="link-row">
            <button className="btn-link" onClick={handleResend} disabled={resending}>
              {resending ? 'Resending…' : 'Resend OTP'}
            </button>
            <Link to="/register" className="btn-link">Use a different email</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
