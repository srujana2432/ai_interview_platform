export default function Waveform({ active }) {
  return (
    <div className={`waveform ${active ? 'active' : ''}`}>
      <span />
      <span />
      <span />
      <span />
      <span />
    </div>
  );
}
