import React, { useState } from 'react';
import { BrowserRouter, Routes, Route, useLocation } from 'react-router-dom';
import { Menu } from 'lucide-react';
import Sidebar from './components/Sidebar';
import Dashboard from './pages/Dashboard';
import GoalCreation from './pages/GoalCreation';
import Applications from './pages/Applications';
import ResumeOptimizer from './pages/ResumeOptimizer';
import InterviewPrep from './pages/InterviewPrep';
import Analytics from './pages/Analytics';

const AppContent: React.FC = () => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const location = useLocation();

  return (
    <div className="app-layout">
      <Sidebar isOpen={sidebarOpen} onToggle={() => setSidebarOpen(v => !v)} />
      <main className="main-content">
        {/* Mobile hamburger */}
        <button
          className="menu-toggle"
          onClick={() => setSidebarOpen(v => !v)}
          style={{
            display: 'none',
            width: 40, height: 40,
            borderRadius: 10,
            border: '1px solid var(--border-subtle)',
            background: 'var(--bg-glass)',
            color: 'var(--text-secondary)',
            cursor: 'pointer',
            alignItems: 'center',
            justifyContent: 'center',
            marginBottom: 16,
          }}
        >
          <Menu size={20} />
        </button>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/goals/new" element={<GoalCreation />} />
          <Route path="/applications" element={<Applications />} />
          <Route path="/resume" element={<ResumeOptimizer />} />
          <Route path="/interview" element={<InterviewPrep />} />
          <Route path="/analytics" element={<Analytics />} />
        </Routes>
      </main>
    </div>
  );
};

const App: React.FC = () => {
  return (
    <BrowserRouter>
      <AppContent />
    </BrowserRouter>
  );
};

export default App;
