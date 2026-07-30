import React from 'react';
import type { AgentState } from '../types';
import { Brain, Search, FileText, Target, Briefcase, Clock, Cpu } from 'lucide-react';

const agentIcons: Record<string, React.ReactNode> = {
  resume_agent: <FileText size={16} />,
  search_agent: <Search size={16} />,
  matching_agent: <Target size={16} />,
  tailoring_agent: <Cpu size={16} />,
  interview_agent: <Brain size={16} />,
  followup_agent: <Clock size={16} />,
};

const agentLabels: Record<string, string> = {
  resume_agent: 'Resume Agent',
  search_agent: 'Search Agent',
  matching_agent: 'Matching Agent',
  tailoring_agent: 'Tailoring Agent',
  interview_agent: 'Interview Agent',
  followup_agent: 'Follow-up Agent',
};

const statusColors: Record<string, string> = {
  idle: 'var(--text-muted)',
  thinking: '#f59e0b',
  acting: '#6366f1',
  observing: '#3b82f6',
  error: '#ef4444',
};

interface Props {
  agents: AgentState[];
  currentAgent?: string | null;
  iteration?: number;
  lastDecision?: string | null;
  isRunning?: boolean;
}

const AgentStatus: React.FC<Props> = ({
  agents, currentAgent, iteration = 0, lastDecision, isRunning
}) => {
  return (
    <div className="glass-card" style={{ padding: 20 }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
        <h3 style={{ fontSize: 15, fontWeight: 700, color: 'var(--text-primary)' }}>
          Agent Pipeline
        </h3>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <div style={{
            width: 8,
            height: 8,
            borderRadius: '50%',
            background: isRunning ? '#22c55e' : 'var(--text-muted)',
            boxShadow: isRunning ? '0 0 8px rgba(34,197,94,0.5)' : 'none',
            animation: isRunning ? 'pulse 1.5s ease-in-out infinite' : 'none',
          }} />
          <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
            {isRunning ? `Iteration ${iteration}` : 'Idle'}
          </span>
        </div>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
        {Object.keys(agentLabels).map(name => {
          const agentState = agents.find(a => a.agent_name === name);
          const status = agentState?.status || 'idle';
          const isActive = currentAgent === name;

          return (
            <div
              key={name}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 12,
                padding: '10px 12px',
                borderRadius: 'var(--radius-sm)',
                background: isActive
                  ? 'rgba(99,102,241,0.15)'
                  : 'var(--bg-glass)',
                border: `1px solid ${isActive ? 'rgba(99,102,241,0.4)' : 'var(--border-subtle)'}`,
                boxShadow: isActive ? '0 0 12px rgba(99,102,241,0.15)' : 'none',
                transition: 'all 250ms ease',
              }}
            >
              <div style={{
                width: 32,
                height: 32,
                borderRadius: 8,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                background: isActive
                  ? 'linear-gradient(135deg, var(--color-primary), var(--color-accent))'
                  : 'rgba(255,255,255,0.05)',
                color: isActive ? 'white' : 'var(--text-secondary)',
                transition: 'all 250ms ease',
              }}>
                {agentIcons[name] || <Briefcase size={16} />}
              </div>

              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{
                  fontSize: 13,
                  fontWeight: 600,
                  color: isActive ? 'var(--text-primary)' : 'var(--text-secondary)',
                }}>
                  {agentLabels[name] || name}
                </div>
                {isActive && agentState?.current_thought && (
                  <div style={{
                    fontSize: 11,
                    color: 'var(--text-muted)',
                    marginTop: 2,
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                  }}>
                    💭 {agentState.current_thought}
                  </div>
                )}
                {!isActive && agentState?.last_observation && (
                  <div style={{
                    fontSize: 11,
                    color: 'var(--text-muted)',
                    marginTop: 2,
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                  }}>
                    {agentState.last_observation}
                  </div>
                )}
              </div>

              <div style={{
                width: 8,
                height: 8,
                borderRadius: '50%',
                background: statusColors[status] || 'var(--text-muted)',
                boxShadow: status !== 'idle'
                  ? `0 0 8px ${statusColors[status]}40`
                  : 'none',
                animation: isActive ? 'pulse 1.5s ease-in-out infinite' : 'none',
                flexShrink: 0,
              }} />
            </div>
          );
        })}
      </div>

      {lastDecision && (
        <div style={{
          marginTop: 12,
          padding: '8px 12px',
          borderRadius: 'var(--radius-sm)',
          background: 'rgba(99,102,241,0.06)',
          border: '1px solid rgba(99,102,241,0.1)',
          fontSize: 12,
          color: 'var(--text-secondary)',
        }}>
          🧠 {lastDecision}
        </div>
      )}
    </div>
  );
};

export default AgentStatus;
