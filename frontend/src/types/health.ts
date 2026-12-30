export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  timestamp_utc: string;
}

export type ConnectionState = 'checking' | 'connected' | 'disconnected';
