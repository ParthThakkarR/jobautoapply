import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Target, Upload, Sparkles, ArrowRight, CheckCircle2,
  MapPin, DollarSign, Code, Building, AlertTriangle
} from 'lucide-react';
import { uploadResume, createGoal, listStudents } from '../api/client';
import type { Student, ResumeAnalysis } from '../types';

const GoalCreation: React.FC = () => {
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Student info
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [student, setStudent] = useState<Student | null>(null);
  const [analysis, setAnalysis] = useState<ResumeAnalysis | null>(null);
  const [resumeFile, setResumeFile] = useState<File | null>(null);

  // Goal info
  const [description, setDescription] = useState('');
  const [targetRole, setTargetRole] = useState('');
  const [techStack, setTechStack] = useState('');
  const [location, setLocation] = useState('');
  const [remotePref, setRemotePref] = useState('any');
  const [minSalary, setMinSalary] = useState('');
  const [maxSalary, setMaxSalary] = useState('');
  const [parsedGoal, setParsedGoal] = useState<Record<string, any> | null>(null);

  // Check existing students
  const [existingStudents, setExistingStudents] = useState<Student[]>([]);
  useEffect(() => {
    listStudents().then(setExistingStudents).catch(() => {});
  }, []);

  const handleResumeUpload = async () => {
    if (!resumeFile) return;
    setLoading(true);
    try {
      setError(null);
      const result = await uploadResume(resumeFile, student?.id, fullName, email);
      setStudent(result.student);
      setAnalysis(result.analysis);
      setStep(2);
    } catch (e: any) {
      setError(e.response?.data?.detail || 'Upload failed');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateGoal = async () => {
    if (!student) return;
    setLoading(true);
    try {
      setError(null);
      const goal = await createGoal({
        student_id: student.id,
        description: description || `${targetRole} role`,
        target_role: targetRole,
        tech_stack: techStack ? techStack.split(',').map(s => s.trim()).filter(Boolean) : [],
        location_preference: location,
        remote_preference: remotePref as any,
        min_salary: minSalary ? parseInt(minSalary) : undefined,
        max_salary: maxSalary ? parseInt(maxSalary) : undefined,
      });
      setParsedGoal(goal.parsed || null);
      setStep(3);
    } catch (e: any) {
      setError(e.response?.data?.detail || 'Failed to create goal');
    } finally {
      setLoading(false);
    }
  };

  const selectExistingStudent = (s: Student) => {
    setStudent(s);
    setFullName(s.full_name);
    setEmail(s.email);
    if (s.skills?.length) {
      setTechStack(s.skills.join(', '));
    }
    setStep(2);
  };

  return (
    <div style={{ maxWidth: 720, margin: '0 auto' }}>
      {/* Header */}
      <div style={{ marginBottom: 32 }}>
        <h2 style={{ fontSize: 24, fontWeight: 800, letterSpacing: '-0.5px' }}>
          <span className="text-gradient">Create Placement Goal</span>
        </h2>
        <p style={{ fontSize: 14, color: 'var(--text-secondary)', marginTop: 4 }}>
          Set up your profile and let AI agents handle the rest
        </p>
      </div>

      {/* Step Indicator */}
      <div style={{
        display: 'flex', alignItems: 'center', gap: 8, marginBottom: 32,
      }}>
        {[1, 2, 3].map(s => (
          <React.Fragment key={s}>
            <div style={{
              width: 32, height: 32, borderRadius: '50%',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              fontSize: 13, fontWeight: 700,
              background: step >= s
                ? 'linear-gradient(135deg, var(--color-primary), var(--color-accent))'
                : 'var(--bg-glass)',
              color: step >= s ? 'white' : 'var(--text-muted)',
              border: `1px solid ${step >= s ? 'transparent' : 'var(--border-medium)'}`,
              transition: 'all 300ms ease',
            }}>
              {step > s ? <CheckCircle2 size={16} /> : s}
            </div>
            {s < 3 && (
              <div style={{
                flex: 1, height: 2,
                background: step > s
                  ? 'linear-gradient(90deg, var(--color-primary), var(--color-accent))'
                  : 'var(--border-subtle)',
                transition: 'background 300ms ease',
              }} />
            )}
          </React.Fragment>
        ))}
      </div>

      {/* Step 1: Profile & Resume */}
      {step === 1 && (
        <div className="glass-card animate-fade-in" style={{ padding: 28 }}>
          <h3 style={{ fontSize: 18, fontWeight: 700, marginBottom: 6 }}>
            Step 1: Your Profile
          </h3>
          <p style={{ fontSize: 13, color: 'var(--text-secondary)', marginBottom: 24 }}>
            Upload your resume and we'll extract your skills automatically
          </p>

          {/* Existing students */}
          {existingStudents.length > 0 && !student && (
            <div style={{ marginBottom: 24 }}>
              <label className="input-label">Or select existing profile:</label>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {existingStudents.map(s => (
                  <button
                    key={s.id}
                    onClick={() => selectExistingStudent(s)}
                    style={{
                      display: 'flex', alignItems: 'center', gap: 12,
                      padding: '10px 14px',
                      background: 'var(--bg-glass)', border: '1px solid var(--border-medium)',
                      borderRadius: 'var(--radius-sm)', cursor: 'pointer',
                      color: 'var(--text-primary)', textAlign: 'left',
                      transition: 'all 150ms ease',
                    }}
                    onMouseEnter={e => (e.currentTarget.style.borderColor = 'var(--color-primary)')}
                    onMouseLeave={e => (e.currentTarget.style.borderColor = 'var(--border-medium)')}
                  >
                    <div style={{ flex: 1 }}>
                      <div style={{ fontWeight: 600, fontSize: 14 }}>{s.full_name}</div>
                      <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>
                        {s.email} · {s.skills?.length || 0} skills
                      </div>
                    </div>
                    <ArrowRight size={16} style={{ color: 'var(--text-muted)' }} />
                  </button>
                ))}
              </div>
              <div style={{
                display: 'flex', alignItems: 'center', gap: 12,
                margin: '16px 0', color: 'var(--text-muted)', fontSize: 12,
              }}>
                <div style={{ flex: 1, height: 1, background: 'var(--border-subtle)' }} />
                OR
                <div style={{ flex: 1, height: 1, background: 'var(--border-subtle)' }} />
              </div>
            </div>
          )}

          <div className="resp-grid-2" style={{ gap: 16, marginBottom: 20 }}>
            <div>
              <label className="input-label">Full Name</label>
              <input
                className="input-field"
                placeholder="Parth Thakkar"
                value={fullName}
                onChange={e => setFullName(e.target.value)}
              />
            </div>
            <div>
              <label className="input-label">Email</label>
              <input
                className="input-field"
                type="email"
                placeholder="parth@example.com"
                value={email}
                onChange={e => setEmail(e.target.value)}
              />
            </div>
          </div>

          <div style={{ marginBottom: 20 }}>
            <label className="input-label">Resume (PDF, DOCX, or TXT)</label>
            <div
              style={{
                border: '2px dashed var(--border-medium)',
                borderRadius: 'var(--radius-md)',
                padding: resumeFile ? '16px 20px' : '40px 20px',
                textAlign: 'center',
                cursor: 'pointer',
                transition: 'all 200ms ease',
                background: resumeFile ? 'rgba(99,102,241,0.05)' : 'transparent',
              }}
              onClick={() => document.getElementById('resume-input')?.click()}
              onDragOver={e => { e.preventDefault(); e.currentTarget.style.borderColor = 'var(--color-primary)'; }}
              onDragLeave={e => { e.currentTarget.style.borderColor = 'var(--border-medium)'; }}
              onDrop={e => {
                e.preventDefault();
                const file = e.dataTransfer.files[0];
                if (file) setResumeFile(file);
              }}
            >
              <input
                id="resume-input"
                type="file"
                accept=".pdf,.docx,.doc,.txt"
                style={{ display: 'none' }}
                onChange={e => setResumeFile(e.target.files?.[0] || null)}
              />
              {resumeFile ? (
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, justifyContent: 'center' }}>
                  <CheckCircle2 size={18} style={{ color: 'var(--color-success)' }} />
                  <span style={{ fontSize: 14, fontWeight: 600 }}>{resumeFile.name}</span>
                </div>
              ) : (
                <>
                  <Upload size={28} style={{ color: 'var(--text-muted)', marginBottom: 8 }} />
                  <p style={{ fontSize: 14, color: 'var(--text-secondary)' }}>
                    Drop your resume here or click to browse
                  </p>
                  <p style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>
                    PDF, DOCX, or TXT · Max 10MB
                  </p>
                </>
              )}
            </div>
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
            className="btn btn-primary btn-lg"
            style={{ width: '100%' }}
            onClick={handleResumeUpload}
            disabled={loading || (!resumeFile && !student) || !fullName || !email}
          >
            {loading ? (
              <span className="animate-spin" style={{ display: 'inline-block' }}>⟳</span>
            ) : (
              <><Sparkles size={18} /> Analyze Resume & Continue</>
            )}
          </button>
        </div>
      )}

      {/* Step 2: Goal Configuration */}
      {step === 2 && (
        <div className="glass-card animate-fade-in" style={{ padding: 28 }}>
          <h3 style={{ fontSize: 18, fontWeight: 700, marginBottom: 6 }}>
            Step 2: Define Your Goal
          </h3>
          <p style={{ fontSize: 13, color: 'var(--text-secondary)', marginBottom: 24 }}>
            Tell us what kind of role you're looking for
          </p>

          {/* Resume Analysis Summary */}
          {analysis && (
            <div style={{
              padding: 16, borderRadius: 'var(--radius-md)',
              background: 'rgba(34,197,94,0.06)', border: '1px solid rgba(34,197,94,0.15)',
              marginBottom: 24,
            }}>
              <div style={{ fontSize: 13, fontWeight: 700, color: '#4ade80', marginBottom: 8 }}>
                ✅ Resume Analyzed — ATS Score: {analysis.ats_score}/100
              </div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                {analysis.skills_extracted.slice(0, 10).map(skill => (
                  <span key={skill} className="skill-tag">{skill}</span>
                ))}
                {analysis.skills_extracted.length > 10 && (
                  <span className="skill-tag">+{analysis.skills_extracted.length - 10} more</span>
                )}
              </div>
            </div>
          )}

          <div style={{ marginBottom: 16 }}>
            <label className="input-label">What role are you targeting?</label>
            <input
              className="input-field"
              placeholder="e.g., Full Stack Developer, ML Engineer, SDE Intern"
              value={targetRole}
              onChange={e => setTargetRole(e.target.value)}
            />
          </div>

          <div style={{ marginBottom: 16 }}>
            <label className="input-label">Describe your goal (optional)</label>
            <textarea
              className="input-field"
              placeholder="e.g., FSD role at a Series B startup with good culture, remote-friendly"
              value={description}
              onChange={e => setDescription(e.target.value)}
              rows={3}
            />
          </div>

          <div className="resp-grid-2" style={{ gap: 16, marginBottom: 16 }}>
            <div>
              <label className="input-label"><Code size={12} style={{ display: 'inline', marginRight: 4 }} />Tech Stack</label>
              <input
                className="input-field"
                placeholder="React, Node.js, Python"
                value={techStack}
                onChange={e => setTechStack(e.target.value)}
              />
            </div>
            <div>
              <label className="input-label"><MapPin size={12} style={{ display: 'inline', marginRight: 4 }} />Location</label>
              <input
                className="input-field"
                placeholder="Bangalore, Remote, etc."
                value={location}
                onChange={e => setLocation(e.target.value)}
              />
            </div>
          </div>

          <div className="resp-grid-3" style={{ gap: 16, marginBottom: 24 }}>
            <div>
              <label className="input-label"><Building size={12} style={{ display: 'inline', marginRight: 4 }} />Work Type</label>
              <select
                className="input-field"
                value={remotePref}
                onChange={e => setRemotePref(e.target.value)}
              >
                <option value="any">Any</option>
                <option value="remote">Remote</option>
                <option value="hybrid">Hybrid</option>
                <option value="onsite">Onsite</option>
              </select>
            </div>
            <div>
              <label className="input-label"><DollarSign size={12} style={{ display: 'inline', marginRight: 4 }} />Min Salary (LPA)</label>
              <input
                className="input-field"
                type="number"
                placeholder="6"
                value={minSalary}
                onChange={e => setMinSalary(e.target.value)}
              />
            </div>
            <div>
              <label className="input-label"><DollarSign size={12} style={{ display: 'inline', marginRight: 4 }} />Max Salary (LPA)</label>
              <input
                className="input-field"
                type="number"
                placeholder="15"
                value={maxSalary}
                onChange={e => setMaxSalary(e.target.value)}
              />
            </div>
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

          <div style={{ display: 'flex', gap: 12 }}>
            <button className="btn btn-secondary" onClick={() => setStep(1)}>
              Back
            </button>
            <button
              className="btn btn-primary btn-lg"
              style={{ flex: 1 }}
              onClick={handleCreateGoal}
              disabled={loading || !targetRole}
            >
              {loading ? (
                <span className="animate-spin" style={{ display: 'inline-block' }}>⟳</span>
              ) : (
                <><Target size={18} /> Create Goal & Launch Agents</>
              )}
            </button>
          </div>
        </div>
      )}

      {/* Step 3: Success */}
      {step === 3 && (
        <div className="glass-card animate-fade-in" style={{
          padding: 48, textAlign: 'center',
        }}>
          <div style={{
            width: 64, height: 64, borderRadius: '50%',
            background: 'linear-gradient(135deg, var(--color-success), #16a34a)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            margin: '0 auto 20px',
            boxShadow: '0 0 30px rgba(34,197,94,0.3)',
          }}>
            <CheckCircle2 size={32} color="white" />
          </div>
          <h3 style={{ fontSize: 22, fontWeight: 800, marginBottom: 8 }}>
            Goal Created!
          </h3>
          <p style={{ fontSize: 14, color: 'var(--text-secondary)', marginBottom: 24 }}>
            Your AI agents are ready to search for jobs.
          </p>

          {parsedGoal && (
            <div style={{
              textAlign: 'left', marginBottom: 24,
              padding: 16, borderRadius: 'var(--radius-md)',
              background: 'var(--bg-glass)', border: '1px solid var(--border-subtle)',
            }}>
              <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 12 }}>
                Goal Summary
              </div>
              {parsedGoal.target_role && (
                <div style={{ fontSize: 13, marginBottom: 6 }}>
                  <strong>Role:</strong> {parsedGoal.target_role}
                </div>
              )}
              {parsedGoal.tech_stack?.length > 0 && (
                <div style={{ fontSize: 13, marginBottom: 6 }}>
                  <strong>Tech Stack:</strong> {parsedGoal.tech_stack.join(', ')}
                </div>
              )}
              {parsedGoal.location && (
                <div style={{ fontSize: 13 }}>
                  <strong>Location:</strong> {parsedGoal.location}
                </div>
              )}
            </div>
          )}

          <div style={{ display: 'flex', gap: 12, justifyContent: 'center' }}>
            <a href="/" className="btn btn-primary btn-lg">
              Go to Dashboard
            </a>
            <a href="/applications" className="btn btn-secondary btn-lg">
              View Applications
            </a>
          </div>
        </div>
      )}
    </div>
  );
};

export default GoalCreation;
