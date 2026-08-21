export default function Avatar({ gender = 'girl', speaking = false, size = 130 }) {
  const ringColor = gender === 'boy' ? 'var(--live)' : 'var(--accent)';

  return (
    <div
      className={`avatar-orb ${speaking ? 'speaking' : ''}`}
      style={{ width: size, height: size, borderColor: speaking ? ringColor : undefined }}
    >
      <svg width={size * 0.5} height={size * 0.5} viewBox="0 0 24 24" fill="none">
        <circle cx="12" cy="8" r="4" stroke={ringColor} strokeWidth="1.6" />
        <path
          d="M4 20c0-3.5 3.5-6 8-6s8 2.5 8 6"
          stroke={ringColor}
          strokeWidth="1.6"
          strokeLinecap="round"
        />
      </svg>
    </div>
  );
}
