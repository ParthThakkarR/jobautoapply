/* PlacementFlow — TypeScript type definitions */

// ---- Enums ----
export type GoalStatus = 'active' | 'paused' | 'achieved' | 'failed';
export type JobStatus = 'discovered' | 'matched' | 'tailored' | 'applied' | 'rejected' | 'interview' | 'offer';
export type ApplicationStatus = 'pending' | 'ready_to_apply' | 'submitted' | 'viewed' | 'rejected' | 'interview_scheduled' | 'offer';
export type AgentStatusType = 'idle' | 'thinking' | 'acting' | 'observing' | 'error';
export type RemotePreference = 'remote' | 'hybrid' | 'onsite' | 'any';

// ---- Student ----
export interface Student {
  id: string;
  full_name: string;
  email: string;
  phone?: string;
  linkedin_url?: string;
  github_url?: string;
  portfolio_url?: string;
  resume_text?: string;
  resume_path?: string;
  skills: string[];
  experience_years: number;
  education?: Record<string, string>;
  preferences?: Record<string, unknown>;
  created_at?: string;
  updated_at?: string;
}

// ---- Goal ----
export interface Goal {
  id: string;
  student_id: string;
  description: string;
  target_role?: string;
  target_companies: string[];
  tech_stack: string[];
  min_salary?: number;
  max_salary?: number;
  location_preference?: string;
  remote_preference: string;
  status: GoalStatus;
  target_date?: string;
  loop_count: number;
  max_loops: number;
  created_at?: string;
  updated_at?: string;
  total_jobs_found: number;
  total_applications: number;
  total_interviews: number;
  total_offers: number;
}

export interface GoalCreate {
  student_id: string;
  description: string;
  target_role?: string;
  target_companies?: string[];
  tech_stack?: string[];
  min_salary?: number;
  max_salary?: number;
  location_preference?: string;
  remote_preference?: RemotePreference;
  target_date?: string;
  max_loops?: number;
}

// ---- Job ----
export interface Job {
  id: string;
  goal_id: string;
  title: string;
  company: string;
  description?: string;
  url: string;
  source?: string;
  location?: string;
  salary_range?: string;
  tech_stack: string[];
  job_type?: string;
  remote_type?: string;
  match_score?: number;
  gap_analysis?: string;
  status: JobStatus;
  discovered_at?: string;
}

// ---- Application ----
export interface Application {
  id: string;
  job_id: string;
  goal_id: string;
  student_id: string;
  tailored_resume?: string;
  cover_letter?: string;
  linkedin_note?: string;
  submission_date?: string;
  status: ApplicationStatus;
  follow_up_count: number;
  last_follow_up?: string;
  interview_date?: string;
  interview_notes?: string;
  offer_amount?: number;
  offer_date?: string;
  notes?: string;
  created_at?: string;
  updated_at?: string;
  job_title?: string;
  company?: string;
  match_score?: number;
}

// ---- Agent ----
export interface AgentState {
  agent_name: string;
  status: AgentStatusType;
  current_thought?: string;
  current_action?: string;
  last_observation?: string;
  iteration: number;
  goal_id?: string;
  started_at?: string;
}

export interface AgentLog {
  id: string;
  goal_id: string;
  iteration: number;
  agent_name: string;
  action: string;
  thought?: string;
  observation?: string;
  duration_ms?: number;
  status: string;
  error_message?: string;
  created_at?: string;
}

export interface AgentInfo {
  name: string;
  description: string;
}

// ---- Orchestrator ----
export interface OrchestratorState {
  is_running: boolean;
  current_goal_id?: string;
  current_agent?: string;
  iteration: number;
  max_iterations: number;
  agents: AgentState[];
  last_decision?: string;
  started_at?: string;
}

// ---- Dashboard ----
export interface DashboardStats {
  total_students: number;
  active_goals: number;
  total_jobs_found: number;
  total_applications: number;
  total_interviews: number;
  total_offers: number;
  avg_match_score: number;
  applications_this_week: number;
  response_rate: number;
  active_agents: string[];
  recent_logs: AgentLog[];
}

export interface FunnelStage {
  stage: string;
  count: number;
  color: string;
}

export interface Analytics {
  funnel: FunnelStage[];
  conversions: Record<string, number>;
  summary: DashboardStats;
}

// ---- Resume ----
export interface ResumeAnalysis {
  skills_extracted: string[];
  experience_years: number;
  education?: Record<string, string>;
  strengths: string[];
  weaknesses: string[];
  suggestions: string[];
  ats_score: number;
  summary: string;
}

// ---- Chat ----
export interface ChatMessage {
  role: 'user' | 'assistant' | 'system';
  content: string;
  agent_name?: string;
  timestamp?: string;
}

export interface ChatResponse {
  reply: string;
  agent_name: string;
  suggested_actions: string[];
}

// ---- Progress ----
export interface GoalProgress {
  goal_id: string;
  status: GoalStatus;
  progress_percent: number;
  loop_count: number;
  stages: string[];
  next_action: string;
  stats: {
    jobs_found: number;
    applications: number;
    interviews: number;
    offers: number;
  };
}
