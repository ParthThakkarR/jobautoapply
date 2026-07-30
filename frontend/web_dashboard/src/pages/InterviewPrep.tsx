import React, { useEffect, useState } from 'react';
import {
  Brain, BookOpen, MessageSquare, Lightbulb,
  AlertTriangle, HelpCircle, Send, ChevronDown, ChevronRight,
} from 'lucide-react';
import { chatWithAgent, listGoals, getAgentLogs } from '../api/client';
import type { Goal, AgentLog, ChatMessage } from '../types';

const InterviewPrep: React.FC = () => {
  const [goals, setGoals] = useState<Goal[]>([]);
  const [selectedGoal, setSelectedGoal] = useState<string>('');
  const [logs, setLogs] = useState<AgentLog[]>([]);
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  const [expandedPrep, setExpandedPrep] = useState<string | null>(null);

  useEffect(() => {
    listGoals().then(g => {
      setGoals(g);
      if (g.length > 0) setSelectedGoal(g[0].id);
    }).catch(console.error);
  }, []);

  useEffect(() => {
    if (!selectedGoal) return;
    getAgentLogs(selectedGoal, 20, 'interview_agent')
      .then(setLogs)
      .catch(console.error);
  }, [selectedGoal]);

  const handleChat = async () => {
    if (!chatInput.trim()) return;
    const userMsg: ChatMessage = {
      role: 'user',
      content: chatInput,
      timestamp: new Date().toISOString(),
    };
    setChatMessages(prev => [...prev, userMsg]);
    setChatInput('');
    setChatLoading(true);
    try {
      const resp = await chatWithAgent(chatInput, selectedGoal || undefined);
      const assistantMsg: ChatMessage = {
        role: 'assistant',
        content: resp.reply,
        agent_name: resp.agent_name,
        timestamp: new Date().toISOString(),
      };
      setChatMessages(prev => [...prev, assistantMsg]);
    } catch (e) {
      setChatMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Sorry, I couldn\'t process that. Make sure the backend is running.',
        timestamp: new Date().toISOString(),
      }]);
    } finally {
      setChatLoading(false);
    }
  };

  // Mock interview prep data (from agent logs observation)
  const prepSuggestions = [
    {
      id: '1',
      title: 'Common Technical Questions',
      icon: <Brain size={18} />,
      color: '#6366f1',
      items: [
        'Explain the difference between REST and GraphQL',
        'How does React reconciliation work?',
        'Design a URL shortening service',
        'Explain database indexing and when to use it',
        'What are microservices and when should you use them?',
      ],
    },
    {
      id: '2',
      title: 'Behavioral Questions (STAR Format)',
      icon: <MessageSquare size={18} />,
      color: '#8b5cf6',
      items: [
        'Tell me about a challenging project you worked on',
        'How do you handle disagreements with team members?',
        'Describe a time you had to learn a new technology quickly',
        'Tell me about a failure and what you learned',
        'How do you prioritize tasks when working on multiple projects?',
      ],
    },
    {
      id: '3',
      title: 'Tips for Success',
      icon: <Lightbulb size={18} />,
      color: '#f59e0b',
      items: [
        'Research the company\'s recent news and products',
        'Prepare 3-5 questions to ask the interviewer',
        'Practice coding on a whiteboard or shared editor',
        'Use the STAR method for behavioral questions',
        'Follow up with a thank-you email within 24 hours',
      ],
    },
    {
      id: '4',
      title: 'Red Flags to Avoid',
      icon: <AlertTriangle size={18} />,
      color: '#ef4444',
      items: [
        'Don\'t badmouth previous employers',
        'Avoid saying "I don\'t know" — say "I\'d approach it by..."',
        'Don\'t lie about your experience or skills',
        'Avoid one-word answers — elaborate with examples',
        'Don\'t ask about salary in the first interview',
      ],
    },
  ];

  return (
    <div>
      {/* Header */}
      <div style={{ marginBottom: 28 }}>
        <h2 style={{ fontSize: 24, fontWeight: 800, letterSpacing: '-0.5px' }}>
          Interview Preparation
        </h2>
        <p style={{ fontSize: 14, color: 'var(--text-secondary)', marginTop: 4 }}>
          AI-generated interview prep materials and practice
        </p>
      </div>

      <div className="resp-grid-sidebar">
        {/* Left: Prep Materials */}
        <div className="stagger-children" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {prepSuggestions.map(section => {
            const isExpanded = expandedPrep === section.id;
            return (
              <div key={section.id} className="glass-card" style={{ padding: 0, overflow: 'hidden' }}>
                <button
                  onClick={() => setExpandedPrep(isExpanded ? null : section.id)}
                  style={{
                    width: '100%',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 12,
                    padding: '16px 20px',
                    background: 'transparent',
                    border: 'none',
                    cursor: 'pointer',
                    color: 'var(--text-primary)',
                  }}
                >
                  <div style={{
                    width: 36, height: 36, borderRadius: 10,
                    background: `${section.color}15`,
                    border: `1px solid ${section.color}25`,
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    color: section.color,
                  }}>
                    {section.icon}
                  </div>
                  <span style={{ flex: 1, textAlign: 'left', fontSize: 15, fontWeight: 700 }}>
                    {section.title}
                  </span>
                  <span style={{ fontSize: 12, color: 'var(--text-muted)', marginRight: 8 }}>
                    {section.items.length} items
                  </span>
                  {isExpanded ? <ChevronDown size={18} /> : <ChevronRight size={18} />}
                </button>
                {isExpanded && (
                  <div style={{
                    padding: '0 20px 20px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: 8,
                    animation: 'fadeIn 0.3s ease-out',
                  }}>
                    {section.items.map((item, i) => (
                      <div key={i} style={{
                        display: 'flex',
                        alignItems: 'flex-start',
                        gap: 10,
                        padding: '10px 14px',
                        background: 'var(--bg-glass)',
                        borderRadius: 'var(--radius-sm)',
                        border: '1px solid var(--border-subtle)',
                        fontSize: 13,
                        color: 'var(--text-secondary)',
                        lineHeight: 1.6,
                      }}>
                        <span style={{ color: section.color, fontWeight: 700, flexShrink: 0 }}>
                          {i + 1}.
                        </span>
                        {item}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            );
          })}

          {/* Agent Logs */}
          {logs.length > 0 && (
            <div className="glass-card" style={{ padding: 24 }}>
              <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 16 }}>
                <BookOpen size={16} style={{ display: 'inline', marginRight: 6 }} />
                AI-Generated Prep (from Agent)
              </h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {logs.map(log => (
                  <div key={log.id} style={{
                    padding: '12px 14px',
                    background: 'var(--bg-glass)',
                    borderRadius: 'var(--radius-sm)',
                    border: '1px solid var(--border-subtle)',
                  }}>
                    <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--color-primary-light)', marginBottom: 4 }}>
                      Iteration {log.iteration}
                    </div>
                    <div style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                      {log.observation || log.action}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right: Chat */}
        <div className="glass-card chat-panel" style={{
          padding: 0,
          display: 'flex',
          flexDirection: 'column',
          height: 'calc(100vh - 140px)',
          position: 'sticky',
          top: 32,
        }}>
          <div style={{
            padding: '16px 20px',
            borderBottom: '1px solid var(--border-subtle)',
          }}>
            <h3 style={{ fontSize: 15, fontWeight: 700 }}>
              <HelpCircle size={16} style={{ display: 'inline', marginRight: 6 }} />
              Ask AI Anything
            </h3>
            <p style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>
              Get interview advice, practice questions, or career tips
            </p>
          </div>

          <div style={{
            flex: 1,
            overflowY: 'auto',
            padding: 16,
            display: 'flex',
            flexDirection: 'column',
            gap: 12,
          }}>
            {chatMessages.length === 0 && (
              <div style={{ textAlign: 'center', padding: '40px 16px', color: 'var(--text-muted)' }}>
                <MessageSquare size={28} style={{ marginBottom: 8, opacity: 0.5 }} />
                <p style={{ fontSize: 13 }}>Ask about interview tips, company research, or practice questions</p>
              </div>
            )}
            {chatMessages.map((msg, i) => (
              <div key={i} style={{
                display: 'flex',
                justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
              }}>
                <div style={{
                  maxWidth: '85%',
                  padding: '10px 14px',
                  borderRadius: 12,
                  fontSize: 13,
                  lineHeight: 1.6,
                  ...(msg.role === 'user' ? {
                    background: 'linear-gradient(135deg, var(--color-primary), var(--color-accent))',
                    color: 'white',
                    borderBottomRightRadius: 4,
                  } : {
                    background: 'var(--bg-glass)',
                    border: '1px solid var(--border-subtle)',
                    color: 'var(--text-secondary)',
                    borderBottomLeftRadius: 4,
                  }),
                }}>
                  {msg.content}
                </div>
              </div>
            ))}
            {chatLoading && (
              <div style={{ display: 'flex' }}>
                <div style={{
                  padding: '10px 14px',
                  borderRadius: 12,
                  background: 'var(--bg-glass)',
                  border: '1px solid var(--border-subtle)',
                  fontSize: 13,
                  color: 'var(--text-muted)',
                }}>
                  <span className="animate-pulse">Thinking...</span>
                </div>
              </div>
            )}
          </div>

          <div style={{
            padding: '12px 16px',
            borderTop: '1px solid var(--border-subtle)',
            display: 'flex',
            gap: 8,
          }}>
            <input
              className="input-field"
              placeholder="Ask about interviews..."
              value={chatInput}
              onChange={e => setChatInput(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleChat()}
              disabled={chatLoading}
            />
            <button
              className="btn btn-primary btn-icon"
              onClick={handleChat}
              disabled={chatLoading || !chatInput.trim()}
            >
              <Send size={16} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default InterviewPrep;
