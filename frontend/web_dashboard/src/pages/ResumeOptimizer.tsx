import React, { useEffect, useState } from 'react';
import {
  FileText, Upload, Sparkles, CheckCircle2, AlertTriangle,
  TrendingUp, Lightbulb, Award,
} from 'lucide-react';
import { uploadResume, listStudents, getStudent } from '../api/client';
import type { Student, ResumeAnalysis } from '../types';

const ResumeOptimizer: React.FC = () => {
  const [students, setStudents] = useState<Student[]>([]);
  const [selectedStudent, setSelectedStudent] = useState<Student | null>(null);
  const [analysis, setAnalysis] = useState<ResumeAnalysis | null>(null);
  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [initialLoading, setInitialLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listStudents().then(s => {
      setStudents(s);
      if (s.length > 0) {
        setSelectedStudent(s[0]);
      }
    }).catch(console.error).finally(() => setInitialLoading(false));
  }, []);

  const handleUpload = async () => {
    if (!resumeFile) return;
    setLoading(true);
    try {
      setError(null);
      const result = await uploadResume(
        resumeFile,
        selectedStudent?.id,
        selectedStudent?.full_name || 'Student',
        selectedStudent?.email || 'student@example.com',
      );
      if (result.student) setSelectedStudent(result.student);
      setAnalysis(result.analysis);
    } catch (e: any) {
      setError(e.response?.data?.detail || 'Upload failed');
    } finally {
      setLoading(false);
    }
  };

  const atsColor = (score: number) =>
    score >= 80 ? '#22c55e' : score >= 60 ? '#f59e0b' : '#ef4444';

  if (initialLoading) {
    return <div style={{ padding: 40, textAlign: 'center', color: 'var(--text-muted)' }}>Loading...</div>;
  }

  return (
    <div>
      {/* Header */}
      <div style={{ marginBottom: 28 }}>
        <h2 style={{ fontSize: 24, fontWeight: 800, letterSpacing: '-0.5px' }}>
          Resume Optimizer
        </h2>
        <p style={{ fontSize: 14, color: 'var(--text-secondary)', marginTop: 4 }}>
          AI-powered resume analysis and optimization
        </p>
      </div>

      <div className="resp-grid-2">
        {/* Left: Upload & Skills */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          {/* Upload Card */}
          <div className="glass-card" style={{ padding: 24 }}>
            <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 16 }}>Upload Resume</h3>

            {students.length > 1 && (
              <div style={{ marginBottom: 16 }}>
                <label className="input-label">Student Profile</label>
                <select
                  className="input-field"
                  value={selectedStudent?.id || ''}
                  onChange={e => {
                    const s = students.find(st => st.id === e.target.value);
                    if (s) setSelectedStudent(s);
                  }}
                >
                  {students.map(s => (
                    <option key={s.id} value={s.id}>{s.full_name}</option>
                  ))}
                </select>
              </div>
            )}

            <div
              style={{
                border: '2px dashed var(--border-medium)',
                borderRadius: 'var(--radius-md)',
                padding: resumeFile ? '14px 16px' : '32px 16px',
                textAlign: 'center',
                cursor: 'pointer',
                marginBottom: 16,
              }}
              onClick={() => document.getElementById('resume-upload')?.click()}
            >
              <input
                id="resume-upload"
                type="file"
                accept=".pdf,.docx,.txt"
                style={{ display: 'none' }}
                onChange={e => setResumeFile(e.target.files?.[0] || null)}
              />
              {resumeFile ? (
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, justifyContent: 'center' }}>
                  <CheckCircle2 size={16} style={{ color: 'var(--color-success)' }} />
                  <span style={{ fontSize: 13, fontWeight: 600 }}>{resumeFile.name}</span>
                </div>
              ) : (
                <>
                  <Upload size={24} style={{ color: 'var(--text-muted)', marginBottom: 8 }} />
                  <p style={{ fontSize: 13, color: 'var(--text-secondary)' }}>Drop resume or click to browse</p>
                </>
              )}
            </div>

            {error && (
              <div style={{
                color: '#ef4444', fontSize: 13, marginBottom: 16, textAlign: 'center',
                background: 'rgba(239,68,68,0.1)', padding: '10px 14px', borderRadius: 'var(--radius-sm)',
                display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6
              }}>
                <AlertTriangle size={16} />
                {error}
              </div>
            )}

            <button
              className="btn btn-primary"
              style={{ width: '100%' }}
              onClick={handleUpload}
              disabled={loading || !resumeFile}
            >
              {loading ? '⟳ Analyzing...' : <><Sparkles size={16} /> Analyze Resume</>}
            </button>
          </div>

          {/* Skills */}
          {selectedStudent && selectedStudent.skills?.length > 0 && (
            <div className="glass-card" style={{ padding: 24 }}>
              <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 16 }}>
                Extracted Skills ({selectedStudent.skills.length})
              </h3>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                {selectedStudent.skills.map(skill => (
                  <span key={skill} className="skill-tag">{skill}</span>
                ))}
              </div>
              <div style={{
                marginTop: 16, padding: '10px 14px',
                background: 'var(--bg-glass)', borderRadius: 'var(--radius-sm)',
                border: '1px solid var(--border-subtle)',
                fontSize: 13, color: 'var(--text-secondary)',
              }}>
                📊 {selectedStudent.experience_years} years experience
                {selectedStudent.education?.degree && (
                  <> · 🎓 {selectedStudent.education.degree}</>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Right: Analysis Results */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          {analysis ? (
            <>
              {/* ATS Score */}
              <div className="glass-card" style={{ padding: 24 }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
                  <h3 style={{ fontSize: 15, fontWeight: 700 }}>ATS Score</h3>
                  <Award size={20} style={{ color: atsColor(analysis.ats_score) }} />
                </div>
                <div style={{
                  fontSize: 48, fontWeight: 800, color: atsColor(analysis.ats_score),
                  textAlign: 'center', marginBottom: 8,
                }}>
                  {analysis.ats_score}
                  <span style={{ fontSize: 20, color: 'var(--text-muted)' }}>/100</span>
                </div>
                <div className="progress-bar" style={{ height: 8 }}>
                  <div className="progress-fill" style={{
                    width: `${analysis.ats_score}%`,
                    background: `linear-gradient(90deg, ${atsColor(analysis.ats_score)}, ${atsColor(analysis.ats_score)}80)`,
                  }} />
                </div>
                <p style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 8, textAlign: 'center' }}>
                  {analysis.ats_score >= 80 ? 'Excellent! Your resume passes most ATS systems.' :
                   analysis.ats_score >= 60 ? 'Good, but there\'s room for improvement.' :
                   'Needs work. Follow the suggestions below.'}
                </p>
              </div>

              {/* Summary */}
              {analysis.summary && (
                <div className="glass-card" style={{ padding: 24 }}>
                  <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 12 }}>
                    <FileText size={16} style={{ display: 'inline', marginRight: 6 }} />
                    Summary
                  </h3>
                  <p style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.7 }}>
                    {analysis.summary}
                  </p>
                </div>
              )}

              {/* Strengths */}
              {analysis.strengths?.length > 0 && (
                <div className="glass-card" style={{ padding: 24 }}>
                  <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 12, color: '#4ade80' }}>
                    <TrendingUp size={16} style={{ display: 'inline', marginRight: 6 }} />
                    Strengths
                  </h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    {analysis.strengths.map((s, i) => (
                      <div key={i} style={{
                        display: 'flex', alignItems: 'flex-start', gap: 8,
                        fontSize: 13, color: 'var(--text-secondary)',
                      }}>
                        <CheckCircle2 size={14} style={{ color: '#22c55e', marginTop: 2, flexShrink: 0 }} />
                        {s}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Suggestions */}
              {analysis.suggestions?.length > 0 && (
                <div className="glass-card" style={{ padding: 24 }}>
                  <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 12, color: '#fbbf24' }}>
                    <Lightbulb size={16} style={{ display: 'inline', marginRight: 6 }} />
                    Suggestions ({analysis.suggestions.length})
                  </h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    {analysis.suggestions.map((s, i) => (
                      <div key={i} style={{
                        display: 'flex', alignItems: 'flex-start', gap: 8,
                        padding: '8px 12px',
                        background: 'rgba(245,158,11,0.05)',
                        borderRadius: 'var(--radius-sm)',
                        border: '1px solid rgba(245,158,11,0.1)',
                        fontSize: 13, color: 'var(--text-secondary)',
                      }}>
                        <AlertTriangle size={14} style={{ color: '#f59e0b', marginTop: 2, flexShrink: 0 }} />
                        {s}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Weaknesses */}
              {analysis.weaknesses?.length > 0 && (
                <div className="glass-card" style={{ padding: 24 }}>
                  <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 12, color: '#f87171' }}>
                    Areas to Improve
                  </h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                    {analysis.weaknesses.map((w, i) => (
                      <div key={i} style={{ fontSize: 13, color: 'var(--text-secondary)', display: 'flex', gap: 8 }}>
                        <span style={{ color: '#ef4444' }}>•</span> {w}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="glass-card" style={{ padding: 48, textAlign: 'center' }}>
              <FileText size={40} style={{ color: 'var(--text-muted)', marginBottom: 12 }} />
              <p style={{ fontSize: 14, color: 'var(--text-muted)' }}>
                Upload your resume to get AI-powered analysis
              </p>
              <p style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>
                ATS score, skill extraction, and improvement suggestions
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default ResumeOptimizer;
