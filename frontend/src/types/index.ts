// TypeScript types matching Django API responses

export interface User {
  id: number;
  username: string;
  email: string;
  created_at: string;
}

export interface PersonalInfo {
  name: string;
  location: string;
  phone: string;
  email: string;
  linkedin: string;
  github: string;
}

export interface Bullet {
  id: number;
  text: string;
  order: number;
}

export interface Project {
  id: number;
  title: string;
  tech_stack: string[];
  start_date: string;
  end_date: string;
  original_order: number;
  bullets: Bullet[];
}

export interface SkillCategory {
  category: string;
  label: string;
  skills: string[];
}

export interface Education {
  institution: string;
  degree: string;
  score: string;
  year: string;
  location: string;
}

export interface Certification {
  name: string;
  issuer: string;
  date: string;
  url: string;
}

export interface Training {
  id: number;
  title: string;
  organization: string;
  start_date: string;
  end_date: string;
  bullets: Bullet[];
}

export interface MasterResume {
  id: number;
  personal_info: PersonalInfo;
  trainings: Training[];
  projects: Project[];
  certifications: Certification[];
  skills: SkillCategory[];
  education: Education[];
  parse_status: 'pending' | 'processing' | 'done' | 'error';
  parsed_at: string | null;
}

export interface ATSBreakdown {
  overall_score: number;
  keyword_match: number;
  semantic_match: number;
  skill_relevance: number;
  project_relevance: number;
  matched_keywords: string[];
  missing_keywords: string[];
  project_ranking: ProjectRankEntry[];
  suggestions: ATSSuggestion[];
  weak_sections?: string[];
}

export interface ProjectRankEntry {
  title: string;
  score: number;
  semantic_score: number;
  tech_overlap: number;
  rank: number;
}

export interface ATSSuggestion {
  type: string;
  priority: 'high' | 'medium' | 'low';
  message: string;
  action: string;
}

export interface JDAnalysis {
  jd_id: number;
  role_title: string;
  company_name: string;
  ats_preview: ATSBreakdown;
  tech_keywords: string[];
  required_skills: string[];
}

export interface GeneratedResume {
  id: number;
  status: 'pending' | 'generating' | 'done' | 'error';
  jd_role: string;
  company: string;
  project_order: string[];
  skill_order: Record<string, { label: string; skills: string[] }>;
  pdf_available: boolean;
  created_at: string;
  ats: ATSBreakdown | null;
}

export interface HistoryItem {
  id: number;
  role: string;
  company: string;
  status: string;
  pdf_available: boolean;
  created_at: string;
  ats_score: number | null;
}

export interface OllamaStatus {
  available: boolean;
  model?: string;
  status?: string;
  message?: string;
  steps?: string[];
  fallback_note?: string;
}
