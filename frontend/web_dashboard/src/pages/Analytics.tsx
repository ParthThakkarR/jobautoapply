import React, { useEffect, useState } from 'react';
import {
  BarChart3, TrendingUp, Target, ArrowDown,
  Briefcase, Trophy, Search, Activity,
} from 'lucide-react';
import { getAnalytics, getDashboardStats } from '../api/client';
import type { DashboardStats, FunnelStage } from '../types';

const Analytics: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [funnel, setFunnel] = useState<FunnelStage[]>([]);
  const [conversions, setConversions] = useState<Record<string, number>>({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      getDashboardStats().catch(() => null),
      getAnalytics().catch(() => null),
    ]).then(([s, a]) => {
      if (s) setStats(s);
      if (a) {
        setFunnel(a.funnel || []);
        setConversions(a.conversions || {});
      }
    }).finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div style={{ padding: 60, textAlign: 'center', color: 'var(--text-muted)' }}>
        <BarChart3 size={36} className="animate-pulse" style={{ marginBottom: 12 }} />
        <p>Loading analytics...</p>
      </div>
    );
  }

  const maxFunnel = Math.max(...funnel.map(f => f.count), 1);

  return (
    <div>
      {/* Header */}
      <div style={{ marginBottom: 28 }}>
        <h2 style={{ fontSize: 24, fontWeight: 800, letterSpacing: '-0.5px' }}>
          Analytics
        </h2>
        <p style={{ fontSize: 14, color: 'var(--text-secondary)', marginTop: 4 }}>
          Track your placement journey metrics
        </p>
      </div>

      {/* Quick Stats */}
      <div className="resp-grid-4" style={{ marginBottom: 24 }}>
        {[
          { label: 'Jobs Discovered', value: stats?.total_jobs_found ?? 0, icon: Search, color: '#6366f1' },
          { label: 'Applications', value: stats?.total_applications ?? 0, icon: Briefcase, color: '#8b5cf6' },
          { label: 'Interviews', value: stats?.total_interviews ?? 0, icon: Target, color: '#f59e0b' },
          { label: 'Offers', value: stats?.total_offers ?? 0, icon: Trophy, color: '#22c55e' },
        ].map(item => {
          const Icon = item.icon;
          return (
            <div key={item.label} className="glass-card" style={{
              padding: 20, textAlign: 'center',
            }}>
              <Icon size={24} style={{ color: item.color, marginBottom: 8 }} />
              <div style={{ fontSize: 28, fontWeight: 800, color: 'var(--text-primary)' }}>
                {item.value}
              </div>
              <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>
                {item.label}
              </div>
            </div>
          );
        })}
      </div>

      <div className="resp-grid-2">
        {/* Placement Funnel */}
        <div className="glass-card" style={{ padding: 24 }}>
          <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 20 }}>
            <TrendingUp size={16} style={{ display: 'inline', marginRight: 6 }} />
            Placement Funnel
          </h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            {funnel.map((stage, idx) => (
              <div key={stage.stage}>
                <div style={{
                  display: 'flex', justifyContent: 'space-between', marginBottom: 6,
                }}>
                  <span style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-secondary)' }}>
                    {stage.stage}
                  </span>
                  <span style={{ fontSize: 13, fontWeight: 700, color: stage.color }}>
                    {stage.count}
                  </span>
                </div>
                <div style={{
                  width: '100%', height: 28, borderRadius: 6,
                  background: 'var(--bg-glass)',
                  overflow: 'hidden',
                  position: 'relative',
                }}>
                  <div style={{
                    height: '100%',
                    width: `${Math.max((stage.count / maxFunnel) * 100, 2)}%`,
                    background: `linear-gradient(90deg, ${stage.color}, ${stage.color}80)`,
                    borderRadius: 6,
                    transition: 'width 600ms ease',
                    display: 'flex',
                    alignItems: 'center',
                    paddingLeft: 8,
                  }}>
                    {stage.count > 0 && (
                      <span style={{ fontSize: 11, fontWeight: 700, color: 'white' }}>
                        {stage.count}
                      </span>
                    )}
                  </div>
                </div>
                {idx < funnel.length - 1 && (
                  <div style={{
                    display: 'flex', justifyContent: 'center', margin: '4px 0',
                  }}>
                    <ArrowDown size={14} style={{ color: 'var(--text-muted)' }} />
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Conversion Rates */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          <div className="glass-card" style={{ padding: 24 }}>
            <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 20 }}>
              <Activity size={16} style={{ display: 'inline', marginRight: 6 }} />
              Conversion Rates
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              {[
                { key: 'discovery_to_application', label: 'Discovery → Application', color: '#6366f1' },
                { key: 'application_to_interview', label: 'Application → Interview', color: '#f59e0b' },
                { key: 'interview_to_offer', label: 'Interview → Offer', color: '#22c55e' },
              ].map(item => {
                const rate = conversions[item.key] || 0;
                return (
                  <div key={item.key}>
                    <div style={{
                      display: 'flex', justifyContent: 'space-between', marginBottom: 6,
                    }}>
                      <span style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
                        {item.label}
                      </span>
                      <span style={{ fontSize: 14, fontWeight: 700, color: item.color }}>
                        {rate}%
                      </span>
                    </div>
                    <div className="progress-bar" style={{ height: 6 }}>
                      <div style={{
                        height: '100%',
                        width: `${rate}%`,
                        borderRadius: 999,
                        background: `linear-gradient(90deg, ${item.color}, ${item.color}80)`,
                        transition: 'width 600ms ease',
                      }} />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Key Metrics */}
          <div className="glass-card" style={{ padding: 24 }}>
            <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 16 }}>
              Key Metrics
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {[
                { label: 'Average Match Score', value: `${stats?.avg_match_score ?? 0}%`, color: '#3b82f6' },
                { label: 'Response Rate', value: `${stats?.response_rate ?? 0}%`, color: '#8b5cf6' },
                { label: 'Active Goals', value: stats?.active_goals ?? 0, color: '#6366f1' },
                { label: 'Total Students', value: stats?.total_students ?? 0, color: '#ec4899' },
              ].map(item => (
                <div key={item.label} style={{
                  display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                  padding: '10px 14px',
                  background: 'var(--bg-glass)',
                  borderRadius: 'var(--radius-sm)',
                  border: '1px solid var(--border-subtle)',
                }}>
                  <span style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
                    {item.label}
                  </span>
                  <span style={{ fontSize: 16, fontWeight: 800, color: item.color }}>
                    {item.value}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Analytics;
