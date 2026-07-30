import React from 'react';
import { Search, Target, FileText, Send, MessageSquare, Trophy } from 'lucide-react';

interface Props {
  jobsFound: number;
  jobsMatched?: number;
  applicationsSent: number;
  interviewsScheduled: number;
  offersReceived: number;
  progressPercent: number;
}

const stages = [
  { key: 'search', label: 'Discovery', icon: Search, color: '#6366f1' },
  { key: 'match', label: 'Matching', icon: Target, color: '#8b5cf6' },
  { key: 'tailor', label: 'Tailoring', icon: FileText, color: '#a855f7' },
  { key: 'apply', label: 'Applied', icon: Send, color: '#3b82f6' },
  { key: 'interview', label: 'Interview', icon: MessageSquare, color: '#f59e0b' },
  { key: 'offer', label: 'Offer', icon: Trophy, color: '#22c55e' },
];

const ProgressTracker: React.FC<Props> = ({
  jobsFound, jobsMatched, applicationsSent, interviewsScheduled, offersReceived, progressPercent,
}) => {
  const stageValues = [
    jobsFound > 0,
    (jobsMatched || 0) > 0,
    applicationsSent > 0,
    applicationsSent > 0, // Same as applied
    interviewsScheduled > 0,
    offersReceived > 0,
  ];

  const stageNumbers = [
    jobsFound,
    jobsMatched || 0,
    applicationsSent,
    applicationsSent,
    interviewsScheduled,
    offersReceived,
  ];

  return (
    <div className="glass-card" style={{ padding: 20 }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
        <h3 style={{ fontSize: 15, fontWeight: 700, color: 'var(--text-primary)' }}>
          Placement Progress
        </h3>
        <span style={{
          fontSize: 13,
          fontWeight: 700,
          color: 'var(--color-primary-light)',
        }}>
          {progressPercent}%
        </span>
      </div>

      {/* Progress bar */}
      <div className="progress-bar" style={{ marginBottom: 20, height: 6 }}>
        <div className="progress-fill" style={{ width: `${progressPercent}%` }} />
      </div>

      {/* Stage indicators */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        position: 'relative',
        overflowX: 'auto',
        scrollbarWidth: 'none',
        paddingBottom: 4,
      }} className="no-scrollbar">
        {/* Connecting line */}
        <div style={{
          position: 'absolute',
          top: 20,
          left: 20,
          right: 20,
          height: 2,
          background: 'var(--border-subtle)',
          zIndex: 0,
        }} />

        {stages.map((stage, idx) => {
          const Icon = stage.icon;
          const isCompleted = stageValues[idx];
          const count = stageNumbers[idx];

          return (
            <div
              key={stage.key}
              style={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                gap: 6,
                zIndex: 1,
              }}
            >
              <div style={{
                width: 40,
                height: 40,
                borderRadius: '50%',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                background: isCompleted
                  ? `${stage.color}20`
                  : 'var(--bg-secondary)',
                border: `2px solid ${isCompleted ? stage.color : 'var(--border-medium)'}`,
                color: isCompleted ? stage.color : 'var(--text-muted)',
                transition: 'all 400ms ease',
                boxShadow: isCompleted ? `0 0 12px ${stage.color}30` : 'none',
              }}>
                <Icon size={16} />
              </div>
              <span style={{
                fontSize: 10,
                fontWeight: 600,
                color: isCompleted ? 'var(--text-primary)' : 'var(--text-muted)',
                textTransform: 'uppercase',
                letterSpacing: '0.3px',
              }}>
                {stage.label}
              </span>
              {count > 0 && (
                <span style={{
                  fontSize: 11,
                  fontWeight: 700,
                  color: stage.color,
                }}>
                  {count}
                </span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default ProgressTracker;
