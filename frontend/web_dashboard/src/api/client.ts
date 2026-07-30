/* PlacementFlow — API Client
   Centralized HTTP client for all backend API calls.
*/

import axios from 'axios';
import type {
  Student, Goal, GoalCreate, Job, Application,
  DashboardStats, AgentLog, AgentInfo, ChatResponse,
  ResumeAnalysis, GoalProgress, Analytics, OrchestratorState,
} from '../types';

const API_BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
});

// ---- Dashboard ----
export const getDashboardStats = () =>
  api.get<DashboardStats>('/api/dashboard/stats').then(r => r.data);

export const getAnalytics = (studentId?: string, goalId?: string) =>
  api.get<Analytics>('/api/dashboard/analytics', {
    params: { student_id: studentId, goal_id: goalId }
  }).then(r => r.data);

// ---- Students / Resume ----
export const listStudents = () =>
  api.get<Student[]>('/api/resume/students').then(r => r.data);

export const getStudent = (id: string) =>
  api.get<Student>(`/api/resume/students/${id}`).then(r => r.data);

export const createStudent = (data: { full_name: string; email: string; phone?: string }) =>
  api.post<Student>('/api/resume/students', data).then(r => r.data);

export const uploadResume = (file: File, studentId?: string, fullName?: string, email?: string) => {
  const form = new FormData();
  form.append('file', file);
  if (studentId) form.append('student_id', studentId);
  if (fullName) form.append('full_name', fullName);
  if (email) form.append('email', email);
  return api.post<{ student: Student; analysis: ResumeAnalysis; message: string }>(
    '/api/resume/upload', form,
    { headers: { 'Content-Type': 'multipart/form-data' } }
  ).then(r => r.data);
};

// ---- Goals ----
export const listGoals = (studentId?: string, status?: string) =>
  api.get<Goal[]>('/api/goals', {
    params: { student_id: studentId, status }
  }).then(r => r.data);

export const getGoal = (id: string) =>
  api.get<Goal>(`/api/goals/${id}`).then(r => r.data);

export const createGoal = (data: GoalCreate) =>
  api.post<{ goal: Goal; parsed: Record<string, any>; message: string }>('/api/goals', data).then(r => r.data);

export const updateGoal = (id: string, data: Partial<Goal>) =>
  api.patch<Goal>(`/api/goals/${id}`, data).then(r => r.data);

export const startGoal = (id: string) =>
  api.post<{ status: string; message: string; goal?: Record<string, any>; orchestrator?: Record<string, any> }>(`/api/goals/${id}/start`).then(r => r.data);

export const stopGoal = (id: string) =>
  api.post<{ status: string; message: string }>(`/api/goals/${id}/stop`).then(r => r.data);

export const pauseGoal = (id: string) =>
  api.post<{ status: string; message: string }>(`/api/goals/${id}/pause`).then(r => r.data);

export const runIteration = (id: string) =>
  api.post(`/api/goals/${id}/iterate`).then(r => r.data);

export const getGoalStatus = (id: string) =>
  api.get(`/api/goals/${id}/status`).then(r => r.data);

export const getGoalProgress = (id: string) =>
  api.get<GoalProgress>(`/api/goals/${id}/progress`).then(r => r.data);

// ---- Applications ----
export const listApplications = (goalId?: string, studentId?: string, status?: string) =>
  api.get<Application[]>('/api/applications', {
    params: { goal_id: goalId, student_id: studentId, status }
  }).then(r => r.data);

export const getApplication = (id: string) =>
  api.get<Application>(`/api/applications/${id}`).then(r => r.data);

export const updateApplication = (id: string, data: Partial<Application>) =>
  api.patch<Application>(`/api/applications/${id}`, data).then(r => r.data);

export const listJobsForGoal = (goalId: string, status?: string) =>
  api.get<Job[]>(`/api/applications/goal/${goalId}/jobs`, {
    params: { status }
  }).then(r => r.data);

// ---- Agents ----
export const getAgentStatus = () =>
  api.get<OrchestratorState>('/api/agents/status').then(r => r.data);

export const getAgentLogs = (goalId: string, limit?: number, agentName?: string) =>
  api.get<AgentLog[]>(`/api/agents/logs/${goalId}`, {
    params: { limit, agent_name: agentName }
  }).then(r => r.data);

export const getAgentInfo = () =>
  api.get<{ agents: AgentInfo[] }>('/api/agents/info').then(r => r.data);

export const chatWithAgent = (message: string, goalId?: string) =>
  api.post<ChatResponse>('/api/agents/chat', {
    message, goal_id: goalId
  }).then(r => r.data);

// ---- WebSocket ----
export const createWebSocket = (): WebSocket => {
  const wsBase = API_BASE.replace(/^http/, 'ws');
  return new WebSocket(`${wsBase}/ws`);
};

export default api;
