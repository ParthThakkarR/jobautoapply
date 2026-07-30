import React, { useEffect, useState } from 'react';
import {
  Briefcase, ExternalLink, Star, Clock, CheckCircle2,
  XCircle, MessageSquare, Filter,
} from 'lucide-react';
import { listApplications, listGoals, listJobsForGoal, updateApplication } from '../api/client';
import type { Application, Goal, Job } from '../types';

const statusConfig: Record<string, { color: string; bg: string; label: string }> = {
  pending: { color: '#f59e0b', bg: 'rgba(245,158,11,0.1)', label: 'Pending' },
  ready_to_apply: { color: '#6366f1', bg: 'rgba(99,102,241,0.1)', label: 'Ready to Apply' },
  submitted: { color: '#3b82f6', bg: 'rgba(59,130,246,0.1)', label: 'Submitted' },
  viewed: { color: '#8b5cf6', bg: 'rgba(139,92,246,0.1)', label: 'Viewed' },
  rejected: { color: '#ef4444', bg: 'rgba(239,68,68,0.1)', label: 'Rejected' },
  interview_scheduled: { color: '#f59e0b', bg: 'rgba(245,158,11,0.1)', label: 'Interview' },
  offer: { color: '#22c55e', bg: 'rgba(34,197,94,0.1)', label: 'Offer!' },
};

const SOURCE_CONFIG: Record<string, { label: string; color: string; bg: string }> = {
  linkedin: { label: 'LinkedIn', color: '#0a66c2', bg: 'rgba(10,102,194,0.1)' },
  indeed: { label: 'Indeed', color: '#2164f3', bg: 'rgba(33,100,243,0.1)' },
  naukri: { label: 'Naukri', color: '#f05a28', bg: 'rgba(240,90,40,0.1)' },
  glassdoor: { label: 'Glassdoor', color: '#0caa41', bg: 'rgba(12,170,65,0.1)' },
  wellfound: { label: 'Wellfound', color: '#6366f1', bg: 'rgba(99,102,241,0.1)' },
  internshala: { label: 'Internshala', color: '#e91e63', bg: 'rgba(233,30,99,0.1)' },
};

const Applications: React.FC = () => {
  const [applications, setApplications] = useState<Application[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [goals, setGoals] = useState<Goal[]>([]);
  const [selectedGoal, setSelectedGoal] = useState<string>('');
  const [filter, setFilter] = useState<string>('all');
  const [view, setView] = useState<'applications' | 'jobs'>('applications');

  // Auto-switch to Jobs view when there are jobs but no applications
  useEffect(() => {
    if (view === 'applications' && applications.length === 0 && jobs.length > 0) {
      setView('jobs');
    }
  }, [applications.length, jobs.length]);
  const [loading, setLoading] = useState(true);

  const fetchData = async () => {
    try {
      const g = await listGoals();
      setGoals(g);
      if (g.length > 0 && !selectedGoal) {
        setSelectedGoal(g[0].id);
      }
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => { fetchData(); }, []);

  useEffect(() => {
    if (!selectedGoal) return;
    setLoading(true);
    Promise.all([
      listApplications(selectedGoal),
      listJobsForGoal(selectedGoal),
    ]).then(([apps, j]) => {
      setApplications(apps);
      setJobs(j);
    }).catch(console.error).finally(() => setLoading(false));
  }, [selectedGoal]);

  const filteredApps = filter === 'all'
    ? applications
    : applications.filter(a => a.status === filter);

  const filteredJobs = filter === 'all'
    ? jobs
    : jobs.filter(j => j.status === filter);

  return (
    <div>
      {/* Header */}
      <div style={{
        display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between',
        marginBottom: 24, flexWrap: 'wrap', gap: 12,
      }}>
        <div>
          <h2 style={{ fontSize: 24, fontWeight: 800, letterSpacing: '-0.5px' }}>
            {view === 'applications' ? 'Applications' : 'All Jobs'}
          </h2>
          <p style={{ fontSize: 14, color: 'var(--text-secondary)', marginTop: 4 }}>
            {view === 'applications'
              ? `${filteredApps.length} applications${jobs.length > 0 ? ` · ${jobs.length} jobs discovered` : ''}`
              : `${filteredJobs.length} of ${jobs.length} jobs`
            }
          </p>
        </div>

        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <button
            className={`btn btn-sm ${view === 'applications' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setView('applications')}
          >
            Applications
          </button>
          <button
            className={`btn btn-sm ${view === 'jobs' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setView('jobs')}
          >
            All Jobs
          </button>
        </div>
      </div>

      {/* Goal selector + filters */}
      <div style={{ display: 'flex', gap: 12, marginBottom: 20, flexWrap: 'wrap' }}>
        {goals.length > 1 && (
          <select
            className="input-field"
            style={{ maxWidth: 250 }}
            value={selectedGoal}
            onChange={e => setSelectedGoal(e.target.value)}
          >
            {goals.map(g => (
              <option key={g.id} value={g.id}>
                {g.target_role || g.description}
              </option>
            ))}
          </select>
        )}
        <div style={{
          display: 'flex', gap: 6, flexWrap: 'wrap',
          overflowX: 'auto', flex: 1,
          scrollbarWidth: 'none',
        }} className="no-scrollbar">
          {['all', 'ready_to_apply', 'pending', 'submitted', 'interview_scheduled', 'offer', 'rejected'].map(f => (
            <button
              key={f}
              className={`btn btn-sm ${filter === f ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setFilter(f)}
            >
              {f === 'all' ? 'All' : f.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
            </button>
          ))}
        </div>
      </div>

      {/* Content */}
      {loading ? (
        <div style={{ textAlign: 'center', padding: 60, color: 'var(--text-muted)' }}>
          Loading...
        </div>
      ) : view === 'applications' ? (
        <div className="stagger-children" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {filteredApps.length === 0 ? (
            <div className="glass-card" style={{ textAlign: 'center', padding: 48 }}>
              <Briefcase size={36} style={{ color: 'var(--text-muted)', marginBottom: 12 }} />
              <p style={{ fontSize: 14, color: 'var(--text-muted)' }}>
                {jobs.length > 0
                  ? `No applications yet — ${jobs.length} jobs discovered and being processed. Switch to "All Jobs" view above to see them.`
                  : 'No applications yet. Start your agents to begin applying!'}
              </p>
              {jobs.length > 0 && (
                <button
                  className="btn btn-primary"
                  style={{ marginTop: 16 }}
                  onClick={() => setView('jobs')}
                >
                  View {jobs.length} Jobs
                </button>
              )}
            </div>
          ) : (
            filteredApps.map(app => {
              const sc = statusConfig[app.status] || statusConfig.pending;
              return (
                <div key={app.id} className="glass-card" style={{
                  padding: 16, display: 'flex', alignItems: 'center', gap: 12,
                  flexWrap: 'wrap',
                }}>
                  <div style={{
                    width: 44, height: 44, borderRadius: 10,
                    background: sc.bg, border: `1px solid ${sc.color}25`,
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    color: sc.color, flexShrink: 0,
                  }}>
                    <Briefcase size={20} />
                  </div>

                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontSize: 15, fontWeight: 700 }}>
                      {app.job_title || 'Job Application'}
                    </div>
                    <div style={{ fontSize: 13, color: 'var(--text-secondary)', marginTop: 2 }}>
                      {app.company || 'Company'}
                      {app.match_score && (
                        <span style={{ marginLeft: 8 }}>
                          <Star size={12} style={{ display: 'inline', color: '#f59e0b' }} />
                          {' '}{app.match_score}% match
                        </span>
                      )}
                    </div>
                  </div>

                  <span className="badge" style={{
                    background: sc.bg, color: sc.color,
                    border: `1px solid ${sc.color}30`,
                  }}>
                    {sc.label}
                  </span>
                  
                  {app.status === 'ready_to_apply' && (
                    <>
                      <a
                        href={`http://localhost:8000/api/applications/${app.id}/resume/pdf`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="btn btn-secondary btn-sm"
                        title="Download tailored resume (A4 PDF)"
                      >
                        PDF Resume
                      </a>
                      <button
                        className="btn btn-primary btn-sm"
                        onClick={async () => {
                          try {
                            await updateApplication(app.id, { status: 'submitted' as any });
                            const apps = await listApplications(selectedGoal);
                            setApplications(apps);
                          } catch (e) {
                            console.error('Failed to mark as submitted:', e);
                          }
                        }}
                      >
                        Mark Submitted
                      </button>
                    </>
                  )}

                  <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>
                    {app.created_at ? new Date(app.created_at).toLocaleDateString() : ''}
                  </span>
                </div>
              );
            })
          )}
        </div>
      ) : (
        /* Jobs View */
        <div className="stagger-children" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          {filteredJobs.length === 0 ? (
            <div className="glass-card" style={{ textAlign: 'center', padding: 48 }}>
              <p style={{ fontSize: 14, color: 'var(--text-muted)' }}>
                {jobs.length > 0
                  ? `No jobs match the "${filter}" filter.`
                  : 'No jobs discovered yet. Start your agents to search!'}
              </p>
            </div>
          ) : (
            (() => {
              // Group jobs by (title, company) to show sources together
              const groups = new Map<string, typeof filteredJobs>();
              for (const job of filteredJobs) {
                const key = `${job.title}||${job.company}`;
                if (!groups.has(key)) groups.set(key, []);
                groups.get(key)!.push(job);
              }
              return Array.from(groups.entries()).map(([key, group]) => {
                const job = group[0]; // first job for metadata
                const uniqueSources = new Set(group.map(j => j.source?.toLowerCase()).filter(Boolean));
                return (
                <div key={key} className="glass-card" style={{
                  padding: 16, display: 'flex', alignItems: 'center', gap: 12,
                  flexWrap: 'wrap',
                }}>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                      <span style={{ fontSize: 14, fontWeight: 700 }}>{job.title}</span>
                      <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>@ {job.company}</span>
                    </div>
                    <div style={{ display: 'flex', gap: 6, marginTop: 6, flexWrap: 'wrap', alignItems: 'center' }}>
                      {job.tech_stack?.slice(0, 4).map(t => (
                        <span key={t} className="skill-tag" style={{ fontSize: 11 }}>{t}</span>
                      ))}
                      {job.location && (
                        <span className="badge badge-info" style={{ fontSize: 11 }}>{job.location}</span>
                      )}
                      <div style={{ display: 'flex', gap: 4, marginLeft: 4, flexWrap: 'wrap' }}>
                        {group.map(j => {
                          const sc = SOURCE_CONFIG[j.source?.toLowerCase() || ''];
                          return (
                            <a
                              key={j.id}
                              href={j.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="badge"
                              style={{
                                background: sc?.bg || 'var(--bg-glass)',
                                color: sc?.color || 'var(--text-secondary)',
                                border: `1px solid ${sc?.color || 'var(--border-subtle)'}30`,
                                fontSize: 10,
                                cursor: 'pointer',
                                textDecoration: 'none',
                              }}
                            >
                              {sc?.label || j.source || 'Link'} <ExternalLink size={10} />
                            </a>
                          );
                        })}
                      </div>
                    </div>
                  </div>
                  {job.match_score !== null && job.match_score !== undefined && (
                    <div style={{
                      textAlign: 'center', padding: '4px 12px',
                      borderRadius: 'var(--radius-sm)',
                      background: job.match_score >= 70 ? 'rgba(34,197,94,0.1)' :
                        job.match_score >= 50 ? 'rgba(245,158,11,0.1)' : 'rgba(239,68,68,0.1)',
                      border: `1px solid ${job.match_score >= 70 ? 'rgba(34,197,94,0.2)' :
                        job.match_score >= 50 ? 'rgba(245,158,11,0.2)' : 'rgba(239,68,68,0.2)'}`,
                    }}>
                      <div style={{
                        fontSize: 16, fontWeight: 800,
                        color: job.match_score >= 70 ? '#4ade80' :
                          job.match_score >= 50 ? '#fbbf24' : '#f87171',
                      }}>
                        {job.match_score}%
                      </div>
                      <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>match</div>
                    </div>
                  )}
                  <span className={`badge ${
                    job.status === 'matched' ? 'badge-primary' :
                    job.status === 'tailored' ? 'badge-success' :
                    job.status === 'applied' ? 'badge-info' : 'badge-warning'
                  }`}>
                    {job.status}
                  </span>
                </div>
                );
              });
            })()
          )}
        </div>
      )}
    </div>
  );
};

export default Applications;
