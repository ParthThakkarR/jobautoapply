import React, { useEffect, useState, useRef } from 'react';
import {
  Search, FileText, BarChart3, Cpu, Send, Clock,
  AlertTriangle, CheckCircle2, Loader, RefreshCw,
} from 'lucide-react';
import type { AgentState, AgentLog } from '../types';

const STAGE_CONFIG: { key: string; label: string; icon: React.ReactNode; color: string }[] = [
  { key: 'discover', label: 'Discovery', icon: <Search size={16} />, color: '#6366f1' },
  { key: 'enrich', label: 'Enrichment', icon: <FileText size={16} />, color: '#8b5cf6' },
  { key: 'score', label: 'Scoring', icon: <BarChart3 size={16} />, color: '#f59e0b' },
  { key: 'tailor', label: 'Tailoring', icon: <Cpu size={16} />, color: '#3b82f6' },
  { key: 'apply', label: 'Applying', icon: <Send size={16} />, color: '#22c55e' },
];

const AGENT_TO_STAGE: Record<string, string> = {
  search_agent: 'discover',
  resume_agent: 'enrich',
  matching_agent: 'score',
  tailoring_agent: 'tailor',
  interview_agent: 'apply',
  followup_agent: 'apply',
};

function getCurrentStage(agents: AgentState[], currentAgent?: string | null): string {
  if (currentAgent && AGENT_TO_STAGE[currentAgent]) {
    return AGENT_TO_STAGE[currentAgent];
  }
  for (const a of agents) {
    if (a.status !== 'idle' && AGENT_TO_STAGE[a.agent_name]) {
      return AGENT_TO_STAGE[a.agent_name];
    }
  }
  return 'discover';
}

function formatElapsed(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return m > 0 ? `${m}m ${s}s` : `${s}s`;
}

interface Props {
  agents: AgentState[];
  currentAgent?: string | null;
  iteration: number;
  isRunning: boolean;
  logs: AgentLog[];
  lastDecision?: string | null;
}

const PipelineProgress: React.FC<Props> = ({
  agents, currentAgent, iteration, isRunning, logs, lastDecision,
}) => {
  const [elapsed, setElapsed] = useState(0);
  const [startTime] = useState(Date.now());
  const [stuckWarning, setStuckWarning] = useState(false);
  const logsEndRef = useRef<HTMLDivElement>(null);
  const prevLogsLen = useRef(0);

  const currentStage = getCurrentStage(agents, currentAgent);
  const stageIdx = STAGE_CONFIG.findIndex(s => s.key === currentStage);

  useEffect(() => {
    if (!isRunning) {
      setElapsed(0);
      setStuckWarning(false);
      return;
    }
    const timer = setInterval(() => {
      setElapsed(Math.floor((Date.now() - startTime) / 1000));
    }, 1000);
    return () => clearInterval(timer);
  }, [isRunning, startTime]);

  useEffect(() => {
    if (!isRunning) { setStuckWarning(false); return; }
    const timer = setInterval(() => {
      const now = Date.now();
      const recent = logs.some(l => now - new Date(l.created_at || now).getTime() < 30000);
      setStuckWarning(!recent && elapsed > 30);
    }, 5000);
    return () => clearInterval(timer);
  }, [isRunning, logs, elapsed]);

  useEffect(() => {
    if (logs.length > prevLogsLen.current) {
      logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
    prevLogsLen.current = logs.length;
  }, [logs.length]);

  const activeAgent = agents.find(a => a.agent_name === currentAgent);

  return (
    <div className="glass-card" style={{ padding: 20, marginBottom: 24 }}>
      {/* Header */}
      <div style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        marginBottom: 16, flexWrap: 'wrap', gap: 8,
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div style={{
            width: 10, height: 10, borderRadius: '50%',
            background: isRunning ? '#22c55e' : 'var(--text-muted)',
            boxShadow: isRunning ? '0 0 12px rgba(34,197,94,0.6)' : 'none',
            animation: isRunning ? 'pulse 1.5s ease-in-out infinite' : 'none',
          }} />
          <h3 style={{ fontSize: 15, fontWeight: 700 }}>
            {isRunning ? 'Pipeline Running' : 'Pipeline Idle'}
          </h3>
        </div>
        {isRunning && (
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <span style={{
              display: 'flex', alignItems: 'center', gap: 4,
              fontSize: 12, color: 'var(--text-muted)',
            }}>
              <Clock size={13} /> {formatElapsed(elapsed)}
            </span>
            <span style={{
              display: 'flex', alignItems: 'center', gap: 4,
              fontSize: 12, color: 'var(--color-primary-light)',
            }}>
              <RefreshCw size={13} className={isRunning ? 'animate-spin' : ''} />
              Loop {iteration}
            </span>
          </div>
        )}
      </div>

      {/* Stage progress bar */}
      <div style={{
        display: 'flex', alignItems: 'center', gap: 4,
        marginBottom: 20, overflowX: 'auto', scrollbarWidth: 'none',
      }} className="no-scrollbar">
        {STAGE_CONFIG.map((stage, idx) => {
          const isActive = idx === stageIdx && isRunning;
          const isPast = idx < stageIdx;
          return (
            <React.Fragment key={stage.key}>
              <div style={{
                display: 'flex', alignItems: 'center', gap: 8,
                padding: '6px 12px',
                borderRadius: 20,
                background: isActive
                  ? `${stage.color}20`
                  : isPast
                    ? `${stage.color}15`
                    : 'var(--bg-glass)',
                border: `1px solid ${isActive ? stage.color : isPast ? `${stage.color}40` : 'var(--border-subtle)'}`,
                whiteSpace: 'nowrap',
                transition: 'all 300ms ease',
              }}>
                <span style={{ color: isActive || isPast ? stage.color : 'var(--text-muted)' }}>
                  {isPast ? <CheckCircle2 size={14} /> : isActive ? <Loader size={14} className="animate-spin" /> : stage.icon}
                </span>
                <span style={{
                  fontSize: 12, fontWeight: 600,
                  color: isActive ? stage.color : isPast ? 'var(--text-primary)' : 'var(--text-muted)',
                }}>
                  {stage.label}
                </span>
              </div>
              {idx < STAGE_CONFIG.length - 1 && (
                <div style={{
                  flex: 1, height: 2, minWidth: 16,
                  background: isPast ? stage.color : 'var(--border-subtle)',
                  borderRadius: 1,
                }} />
              )}
            </React.Fragment>
          );
        })}
      </div>

      {/* Stuck warning */}
      {stuckWarning && (
        <div style={{
          display: 'flex', alignItems: 'center', gap: 8,
          padding: '8px 14px', marginBottom: 12,
          borderRadius: 'var(--radius-sm)',
          background: 'rgba(245,158,11,0.1)',
          border: '1px solid rgba(245,158,11,0.2)',
          fontSize: 12, color: '#fbbf24',
        }}>
          <AlertTriangle size={14} />
          No activity in 30s — may be rate-limited or waiting on API
        </div>
      )}

      {/* Current thought */}
      {activeAgent?.current_thought && (
        <div style={{
          padding: '10px 14px', marginBottom: 12,
          borderRadius: 'var(--radius-sm)',
          background: 'rgba(99,102,241,0.06)',
          border: '1px solid rgba(99,102,241,0.1)',
          fontSize: 13, color: 'var(--text-secondary)',
          lineHeight: 1.6,
        }}>
          <span style={{ fontWeight: 600, color: 'var(--color-primary-light)' }}>
            {currentAgent?.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}:
          </span>{' '}
          {activeAgent.current_thought}
        </div>
      )}

      {/* Last decision */}
      {lastDecision && (
        <div style={{
          padding: '8px 12px', marginBottom: 12,
          borderRadius: 'var(--radius-sm)',
          background: 'rgba(168,85,247,0.06)',
          border: '1px solid rgba(168,85,247,0.1)',
          fontSize: 12, color: 'var(--text-secondary)',
        }}>
          🧠 {lastDecision}
        </div>
      )}

      {/* Live log feed */}
      {logs.length > 0 && (
        <div style={{
          maxHeight: 200, overflowY: 'auto',
          borderRadius: 'var(--radius-sm)',
          background: 'rgba(0,0,0,0.2)',
          fontSize: 12,
          fontFamily: 'monospace',
          lineHeight: 1.7,
        }}>
          {logs.slice(-20).map((log, i) => (
            <div key={log.id || i} style={{
              padding: '4px 12px',
              borderBottom: '1px solid rgba(255,255,255,0.03)',
              color: log.status === 'error' ? '#f87171'
                : log.status === 'success' ? '#4ade80'
                : 'var(--text-secondary)',
              display: 'flex', gap: 8,
            }}>
              <span style={{ color: 'var(--text-muted)', flexShrink: 0 }}>
                {new Date(log.created_at || Date.now()).toLocaleTimeString()}
              </span>
              <span style={{ color: '#818cf8', flexShrink: 0 }}>
                [{log.agent_name?.replace(/_/g, ' ')}]
              </span>
              <span>{log.observation || log.action || log.status}</span>
            </div>
          ))}
          <div ref={logsEndRef} />
        </div>
      )}

      {!isRunning && logs.length === 0 && (
        <div style={{ textAlign: 'center', padding: '16px 0', color: 'var(--text-muted)', fontSize: 13 }}>
          Start a goal to see live pipeline progress
        </div>
      )}
    </div>
  );
};

export default PipelineProgress;