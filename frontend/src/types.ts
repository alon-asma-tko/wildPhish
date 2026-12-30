export type UrlClass = 'benign' | 'malware' | 'phish';

export interface Job {
  id: string;
  url_class: UrlClass;
  status: 'queued' | 'running' | 'done' | 'failed' | 'cancelled';
  stage?: string | null;
  progress_done: number;
  progress_total: number;
  message?: string | null;
  error?: string | null;
  created_at: number;
  updated_at: number;
}

export interface RadarDataset {
  label: string;
  data: number[];
  color: string;
}

export interface RadarChart {
  title: string;
  labels: string[];
  datasets: RadarDataset[];
}

export interface BarDataset {
  label: string;
  data: number[];
  color: string;
}

export interface StackedBarChart {
  title: string;
  xLabel: string;
  labels: string[];
  datasets: BarDataset[];
}

export interface GeoPoint {
  lat: number;
  lon: number;
  label: string;
}

export interface GeoMapChart {
  points: GeoPoint[];
  colors: Record<string, string>;
}

export interface Summary {
  classes: Record<UrlClass, { source: 'upload' | 'seed' | null; url_count: number; processed: boolean }>;
  active_job: Job | null;
  cache: Record<string, number>;
  runner_busy: boolean;
}
