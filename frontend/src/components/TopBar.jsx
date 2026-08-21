import { useAuth } from '../context/AuthContext';

export default function TopBar({ status }) {
  const { user, logout, isAuthenticated } = useAuth();

  return (
    <div className="studio-strip">
      <div className="brand">
        <span className="brand-dot" />
        Prep Room
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
        {status && (
          <span className={`status-chip ${status.live ? 'live' : ''}`}>
            {status.rec && <span className="rec-dot" />}
            {status.text}
          </span>
        )}
        {isAuthenticated && (
          <>
            <span className="mono" style={{ fontSize: 12.5, color: 'var(--text-muted)' }}>
              {user?.name}
            </span>
            <button className="btn-link" onClick={logout}>
              Sign out
            </button>
          </>
        )}
      </div>
    </div>
  );
}
