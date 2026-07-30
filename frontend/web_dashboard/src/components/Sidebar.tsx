import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  LayoutDashboard, Target, FileText, Briefcase,
  Brain, BarChart3, MessageSquare, Settings, Zap, X,
} from 'lucide-react';

const navItems = [
  { path: '/', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/goals/new', label: 'New Goal', icon: Target },
  { path: '/applications', label: 'Applications', icon: Briefcase },
  { path: '/resume', label: 'Resume', icon: FileText },
  { path: '/interview', label: 'Interview Prep', icon: Brain },
  { path: '/analytics', label: 'Analytics', icon: BarChart3 },
];

interface Props {
  isOpen: boolean;
  onToggle: () => void;
}

const Sidebar: React.FC<Props> = ({ isOpen, onToggle }) => {
  const location = useLocation();

  return (
    <>
      {/* Overlay for mobile */}
      <div
        className={`sidebar-overlay${isOpen ? '' : ''}`}
        onClick={onToggle}
        style={{ display: isOpen ? 'block' : 'none' }}
      />

      <aside className={`sidebar${isOpen ? ' open' : ''}`} style={{
        position: 'fixed',
        top: 0,
        left: 0,
        width: 280,
        height: '100vh',
        background: 'rgba(15, 15, 35, 0.95)',
        backdropFilter: 'blur(20px)',
        borderRight: '1px solid var(--border-subtle)',
        display: 'flex',
        flexDirection: 'column',
        zIndex: 50,
        padding: '24px 16px',
      }}>
      {/* Logo */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        gap: 12,
        padding: '0 8px 24px',
        borderBottom: '1px solid var(--border-subtle)',
        marginBottom: 24,
      }}>
        <div style={{
          width: 40,
          height: 40,
          borderRadius: 12,
          background: 'linear-gradient(135deg, var(--color-primary), var(--color-accent))',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          boxShadow: '0 0 20px var(--color-primary-glow)',
        }}>
          <Zap size={22} color="white" />
        </div>
        <div style={{ flex: 1 }}>
          <h1 style={{
            fontSize: 18,
            fontWeight: 800,
            background: 'linear-gradient(135deg, var(--color-primary-light), var(--color-accent))',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
            letterSpacing: '-0.5px',
          }}>
            PlacementFlow
          </h1>
          <p style={{ fontSize: 11, color: 'var(--text-muted)', fontWeight: 500 }}>
            Autonomous Agent System
          </p>
        </div>
        <button
          className="menu-toggle"
          onClick={onToggle}
          style={{
            display: 'none',
            width: 32, height: 32,
            borderRadius: 8,
            border: 'none',
            background: 'var(--bg-glass)',
            color: 'var(--text-secondary)',
            cursor: 'pointer',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <X size={18} />
        </button>
      </div>

      {/* Navigation */}
      <nav style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 4 }}>
        {navItems.map(item => {
          const Icon = item.icon;
          const isActive = location.pathname === item.path;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 12,
                padding: '10px 12px',
                borderRadius: 'var(--radius-sm)',
                textDecoration: 'none',
                fontSize: 14,
                fontWeight: isActive ? 600 : 500,
                color: isActive ? 'var(--text-primary)' : 'var(--text-secondary)',
                background: isActive
                  ? 'linear-gradient(135deg, rgba(99,102,241,0.15), rgba(168,85,247,0.1))'
                  : 'transparent',
                border: isActive ? '1px solid rgba(99,102,241,0.2)' : '1px solid transparent',
                transition: 'all 150ms ease',
              }}
              onMouseEnter={e => {
                if (!isActive) {
                  (e.currentTarget as HTMLElement).style.background = 'var(--bg-glass-hover)';
                  (e.currentTarget as HTMLElement).style.color = 'var(--text-primary)';
                }
              }}
              onMouseLeave={e => {
                if (!isActive) {
                  (e.currentTarget as HTMLElement).style.background = 'transparent';
                  (e.currentTarget as HTMLElement).style.color = 'var(--text-secondary)';
                }
              }}
            >
              <Icon size={18} style={{
                color: isActive ? 'var(--color-primary-light)' : 'inherit',
              }} />
              {item.label}
              {isActive && (
                <div style={{
                  marginLeft: 'auto',
                  width: 6,
                  height: 6,
                  borderRadius: '50%',
                  background: 'var(--color-primary)',
                  boxShadow: '0 0 8px var(--color-primary-glow)',
                }} />
              )}
            </NavLink>
          );
        })}
      </nav>

      {/* Footer */}
      <div style={{
        padding: '16px 8px',
        borderTop: '1px solid var(--border-subtle)',
        marginTop: 'auto',
      }}>
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: 8,
          padding: '8px',
          borderRadius: 'var(--radius-sm)',
          background: 'var(--bg-glass)',
          border: '1px solid var(--border-subtle)',
        }}>
          <div style={{
            width: 8,
            height: 8,
            borderRadius: '50%',
            background: 'var(--color-success)',
            boxShadow: '0 0 8px rgba(34, 197, 94, 0.5)',
          }} />
          <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
            System Online
          </span>
          <span style={{
            marginLeft: 'auto',
            fontSize: 10,
            color: 'var(--text-muted)',
          }}>
            v0.1.0
          </span>
        </div>
      </div>
    </aside>
    </>
  );
};

export default Sidebar;
