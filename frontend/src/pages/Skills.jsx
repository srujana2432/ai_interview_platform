import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import { useAuth } from '../context/AuthContext';
import TopBar from '../components/TopBar';

export default function Skills() {
  const navigate = useNavigate();
  const { token } = useAuth();
  const [tab, setTab] = useState('manual'); // 'manual' | 'resume'
  const [taxonomy, setTaxonomy] = useState(null);
  const [selected, setSelected] = useState(new Set());
  const [file, setFile] = useState(null);
  const [resumeResult, setResumeResult] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [loadingTaxonomy, setLoadingTaxonomy] = useState(true);

  useEffect(() => {
    api
      .getTaxonomy(token)
      .then(setTaxonomy)
      .catch((err) => setError(err instanceof ApiError ? err.message : 'Could not load skills.'))
      .finally(() => setLoadingTaxonomy(false));
  }, [token]);

  function toggleSkill(skill) {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(skill)) next.delete(skill);
      else next.add(skill);
      return next;
    });
  }

  async function handleManualContinue() {
    setError('');
    if (selected.size === 0) {
      setError('Please select at least one skill.');
      return;
    }
    setLoading(true);
    try {
      await api.saveManualSkills({ skills: Array.from(selected) }, token);
      navigate('/interview/new');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not save skills.');
    } finally {
      setLoading(false);
    }
  }

  async function handleResumeUpload() {
    setError('');
    if (!file) {
      setError('Please choose a .pdf or .docx resume first.');
      return;
    }
    setLoading(true);
    try {
      const result = await api.uploadResume(file, token);
      setResumeResult(result);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not process resume.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <TopBar />
      <div className="page-wide">
        <span className="eyebrow">Step 3 of 5</span>
        <h1 className="title-lg">Tell us your skills</h1>
        <p className="subtitle">Select your skills manually, or upload your resume and we'll detect them for you.</p>

        <div className="tab-row" style={{ maxWidth: 340 }}>
          <button className={`tab-btn ${tab === 'manual' ? 'active' : ''}`} onClick={() => setTab('manual')}>
            Select skills
          </button>
          <button className={`tab-btn ${tab === 'resume' ? 'active' : ''}`} onClick={() => setTab('resume')}>
            Upload resume
          </button>
        </div>

        {error && <div className="banner banner-error">{error}</div>}

        {tab === 'manual' && (
          <>
            {loadingTaxonomy && <p className="subtitle">Loading skills…</p>}
            {taxonomy &&
              Object.entries(taxonomy.sections).map(([section, skills]) => (
                <div key={section}>
                  <div className="section-label">{section}</div>
                  <div className="chip-grid">
                    {skills.map((skill) => (
                      <button
                        key={skill}
                        type="button"
                        className={`chip ${selected.has(skill) ? 'selected' : ''}`}
                        onClick={() => toggleSkill(skill)}
                      >
                        {skill}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            <div style={{ marginTop: 30, maxWidth: 280 }}>
              <button className="btn btn-primary btn-block" onClick={handleManualContinue} disabled={loading}>
                {loading ? 'Saving…' : `Continue with ${selected.size} skill${selected.size === 1 ? '' : 's'}`}
              </button>
            </div>
          </>
        )}

        {tab === 'resume' && (
          <div className="card" style={{ maxWidth: 520 }}>
            <label className="dropzone" htmlFor="resume-file">
              <input
                id="resume-file"
                type="file"
                accept=".pdf,.docx"
                onChange={(e) => {
                  setFile(e.target.files[0] || null);
                  setResumeResult(null);
                }}
              />
              {file ? (
                <span>📄 {file.name}</span>
              ) : (
                <span>Click to choose a .pdf or .docx resume (max 5 MB)</span>
              )}
            </label>

            <button className="btn btn-secondary btn-block" style={{ marginTop: 16 }} onClick={handleResumeUpload} disabled={loading}>
              {loading ? 'Analyzing resume…' : 'Analyze resume'}
            </button>

            {resumeResult && (
              <div style={{ marginTop: 22 }}>
                <div className="section-label" style={{ marginTop: 0 }}>Detected skills</div>
                <div className="chip-grid" style={{ marginBottom: 20 }}>
                  {resumeResult.skills.map((s) => (
                    <span key={s} className="chip selected">{s}</span>
                  ))}
                </div>
                {resumeResult.resume_summary && (
                  <>
                    <div className="section-label">Summary</div>
                    <p className="subtitle" style={{ marginBottom: 20 }}>{resumeResult.resume_summary}</p>
                  </>
                )}
                <button className="btn btn-primary btn-block" onClick={() => navigate('/interview/new')}>
                  Continue
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
