import React, { useEffect, useState, useRef } from 'react';
import {
  Briefcase, Search, Target, FileText, Users, Trophy,
  TrendingUp, Activity, Play, Pause, Zap,
} from 'lucide-react';
import StatsCard from '../components/StatsCard';
import AgentStatus from '../components/AgentStatus';
import ProgressTracker from '../components/ProgressTracker';
import PipelineProgress from '../components/PipelineProgress';
import { getDashboardStats, getAgentStatus, getAgentLogs, listGoals, startGoal, stopGoal } from '../api/client';
import type { DashboardStats, Goal, AgentState, AgentLog } from '../types';

const Dashboard: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [goals, setGoals] = useState<Goal[]>([]);
  const [agentStates, setAgentStates] = useState<AgentState[]>([]);
  const [currentAgent, setCurrentAgent] = useState<string | null>(null);
  const [iteration, setIteration] = useState(0);
  const [lastDecision, setLastDecision] = useState<string | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [loading, setLoading] = useState(true);
  const [logs, setLogs] = useState<AgentLog[]>([]);
  const prevGoalId = useRef<string | null>(null);

  const fetchData = async () => {
    try {
      const [s, g, a] = await Promise.all([
        getDashboardStats().catch(() => null),
        listGoals().catch(() => []),
        getAgentStatus().catch(() => null),
      ]);
      if (s) setStats(s);
      setGoals(g);
      if (a) {
        setAgentStates(a.agents || []);
        setCurrentAgent(a.current_agent || null);
        setIteration(a.iteration || 0);
        setLastDecision(a.last_decision || null);
        setIsRunning(a.is_running || false);
      }
    } catch (e) {
      console.error('Failed to fetch dashboard data:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 5000);
    return () => clearInterval(interval);
  }, []);

  const activeGoal = goals.find(g => g.status === 'active');

  // Fetch logs when goal changes or is running
  useEffect(() => {
    if (!activeGoal) return;
    const id = activeGoal.id;
    if (id !== prevGoalId.current) {
      prevGoalId.current = id;
    }
    const fetchLogs = async () => {
      try {
        const l = await getAgentLogs(id, 50);
        setLogs(l);
      } catch {}
    };
    fetchLogs();
    const interval = setInterval(fetchLogs, 4000);
    return () => clearInterval(interval);
  }, [activeGoal?.id]);

  const handleToggleGoal = async () => {
    if (!activeGoal) return;
    try {
      if (isRunning) {
        await stopGoal(activeGoal.id);
        setIsRunning(false);
      } else {
        await startGoal(activeGoal.id);
        setIsRunning(true);
      }
    } catch (e) {
      console.error('Failed to toggle goal:', e);
    }
  };

  if (loading) {
    return (
      <div style={{
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        minHeight: '60vh', color: 'var(--text-muted)',
      }}>
        <div style={{ textAlign: 'center' }}>
          <Zap size={40} style={{ color: 'var(--color-primary)', marginBottom: 12, animation: 'pulse 2s ease-in-out infinite' }} />
          <p style={{ fontSize: 14 }}>Loading PlacementFlow...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="stagger-children">
      {/* Header */}
      <div style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        marginBottom: 28, flexWrap: 'wrap', gap: 12,
      }}>
        <div>
          <h2 style={{ fontSize: 24, fontWeight: 800, color: 'var(--text-primary)', letterSpacing: '-0.5px' }}>
            Dashboard
          </h2>
          <p style={{ fontSize: 14, color: 'var(--text-secondary)', marginTop: 4 }}>
            {activeGoal
              ? `Active: ${activeGoal.target_role || activeGoal.description}`
              : 'Create a goal to get started'
            }
          </p>
        </div>
        {activeGoal && (
          <button
            className={`btn ${isRunning ? 'btn-danger' : 'btn-primary'}`}
            onClick={handleToggleGoal}
          >
            {isRunning ? <><Pause size={16} /> Pause Agents</> : <><Play size={16} /> Start Agents</>}
          </button>
        )}
      </div>

      {/* Pipeline Progress (live) */}
      <PipelineProgress
        agents={agentStates}
        currentAgent={currentAgent}
        iteration={iteration}
        isRunning={isRunning}
        logs={logs}
        lastDecision={lastDecision}
      />

      {/* Stats Grid */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
        gap: 16,
        marginBottom: 24,
      }}>
        <StatsCard
          title="Jobs Found"
          value={stats?.total_jobs_found ?? 0}
          icon={Search}
          color="#6366f1"
          subtitle="across all boards"
        />
        <StatsCard
          title="Applications"
          value={stats?.total_applications ?? 0}
          icon={Briefcase}
          color="#8b5cf6"
          subtitle="sent automatically"
        />
        <StatsCard
          title="Interviews"
          value={stats?.total_interviews ?? 0}
          icon={Target}
          color="#f59e0b"
          subtitle="scheduled"
        />
        <StatsCard
          title="Offers"
          value={stats?.total_offers ?? 0}
          icon={Trophy}
          color="#22c55e"
          subtitle="received"
        />
        <StatsCard
          title="Match Score"
          value={`${stats?.avg_match_score ?? 0}%`}
          icon={TrendingUp}
          color="#3b82f6"
          subtitle="average fit"
        />
        <StatsCard
          title="Response Rate"
          value={`${stats?.response_rate ?? 0}%`}
          icon={Activity}
          color="#ec4899"
          subtitle="from companies"
        />
      </div>

      {/* Progress + Agent Status */}
      <div className="resp-grid-sidebar" style={{ marginBottom: 24 }}>
        {/* Left: Progress */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          <ProgressTracker
            jobsFound={stats?.total_jobs_found ?? 0}
            applicationsSent={stats?.total_applications ?? 0}
            interviewsScheduled={stats?.total_interviews ?? 0}
            offersReceived={stats?.total_offers ?? 0}
            progressPercent={activeGoal ? Math.min(
              ((stats?.total_jobs_found ?? 0) > 0 ? 20 : 0) +
              ((stats?.total_applications ?? 0) > 0 ? 25 : 0) +
              ((stats?.total_interviews ?? 0) > 0 ? 25 : 0) +
              ((stats?.total_offers ?? 0) > 0 ? 30 : 0), 100
            ) : 0}
          />

          {/* Active Goals */}
          <div className="glass-card" style={{ padding: 20 }}>
            <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 16 }}>
              Active Goals
            </h3>
            {goals.length === 0 ? (
              <div style={{
                textAlign: 'center', padding: '32px 0',
                color: 'var(--text-muted)', fontSize: 14,
              }}>
                <Target size={32} style={{ marginBottom: 8, opacity: 0.5 }} />
                <p>No goals yet. Create one to get started!</p>
                <a href="/goals/new" className="btn btn-primary" style={{ marginTop: 12 }}>
                  Create Goal
                </a>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {goals.map(goal => (
                  <div key={goal.id} style={{
                    display: 'flex', alignItems: 'center', gap: 12,
                    padding: '12px 14px',
                    borderRadius: 'var(--radius-sm)',
                    background: 'var(--bg-glass)',
                    border: '1px solid var(--border-subtle)',
                  }}>
                    <div style={{
                      width: 8, height: 8, borderRadius: '50%',
                      background: goal.status === 'active' ? '#22c55e' : '#64748b',
                      boxShadow: goal.status === 'active' ? '0 0 8px rgba(34,197,94,0.5)' : 'none',
                    }} />
                    <div style={{ flex: 1 }}>
                      <div style={{ fontSize: 13, fontWeight: 600 }}>
                        {goal.target_role || goal.description}
                      </div>
                      <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 2 }}>
                        {goal.total_jobs_found} jobs · {goal.total_applications} apps · Loop {goal.loop_count}
                      </div>
                    </div>
                    <span className={`badge ${goal.status === 'active' ? 'badge-success' : 'badge-info'}`}>
                      {goal.status}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Recent Activity */}
          <div className="glass-card" style={{ padding: 20 }}>
            <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 16 }}>
              Recent Agent Activity
            </h3>
            {(stats?.recent_logs?.length ?? 0) === 0 ? (
              <p style={{ fontSize: 13, color: 'var(--text-muted)', textAlign: 'center', padding: 16 }}>
                No agent activity yet. Start a goal to see agents in action.
              </p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {stats?.recent_logs?.slice(0, 5).map((log, i) => (
                  <div key={log.id || i} style={{
                    display: 'flex', alignItems: 'flex-start', gap: 10,
                    padding: '8px 0',
                    borderBottom: '1px solid var(--border-subtle)',
                  }}>
                    <div style={{
                      width: 6, height: 6, borderRadius: '50%', marginTop: 6,
                      background: log.status === 'success' ? '#22c55e' : '#ef4444',
                      flexShrink: 0,
                    }} />
                    <div style={{ flex: 1 }}>
                      <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-primary)' }}>
                        {log.agent_name?.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                      </div>
                      <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 2 }}>
                        {log.observation || log.action || 'Completed'}
                      </div>
                    </div>
                    {log.duration_ms && (
                      <span style={{ fontSize: 10, color: 'var(--text-muted)', flexShrink: 0 }}>
                        {(log.duration_ms / 1000).toFixed(1)}s
                      </span>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right: Agent Status */}
        <div>
          <AgentStatus
            agents={agentStates}
            currentAgent={currentAgent}
            iteration={iteration}
            lastDecision={lastDecision}
            isRunning={isRunning}
          />
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
