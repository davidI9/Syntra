export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}

export interface Project {
  project_id: string;
  name: string;
  created_at: string;
  message_count: number;
}

export interface ContextItem {
  chunk_id: string;
  project_id: string;
  title: string;
  source_type: string;
  source_identifier: string;
  content: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface GdriveCredentialsState {
  connected: boolean;
  client_id: string | null;
}

export interface AppContextType {
  sessionToken: string | null;
  activeProjectId: string | null;
  setSessionToken: (token: string | null) => void;
  setActiveProjectId: (projectId: string | null) => void;
}
