import type {
  GeoMapChart,
  Job,
  RadarChart,
  StackedBarChart,
  Summary,
  UrlClass,
} from '../types';

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(path);
  if (!res.ok) throw new Error(`${path} -> ${res.status}`);
  return res.json();
}

export const api = {
  summary: () => getJson<Summary>('/api/summary'),
  jobs: () => getJson<{ jobs: Job[] }>('/api/jobs'),
  job: (id: string) => getJson<Job>(`/api/jobs/${id}`),

  lexicalRadar: async () =>
    (await getJson<{ chart: RadarChart | null }>('/api/charts/lexical-radar')).chart,
  hostRadar: async () =>
    (await getJson<{ chart: RadarChart | null }>('/api/charts/host-radar')).chart,
  geoMap: async () =>
    (await getJson<{ chart: GeoMapChart }>('/api/charts/geo-map')).chart,
  topOrganizations: async () =>
    (await getJson<{ chart: StackedBarChart | null }>('/api/charts/top-organizations')).chart,
  topRegistrars: async () =>
    (await getJson<{ chart: StackedBarChart | null }>('/api/charts/top-registrars')).chart,

  runPipeline: async (urlClass: UrlClass): Promise<{ job_id: string }> => {
    const res = await fetch('/api/runs', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url_class: urlClass }),
    });
    if (!res.ok) {
      const detail = await res.json().catch(() => ({}));
      throw new Error(detail.detail || `Run failed (${res.status})`);
    }
    return res.json();
  },

  upload: async (urlClass: UrlClass, file: File): Promise<{ job_id: string }> => {
    const form = new FormData();
    form.append('url_class', urlClass);
    form.append('file', file);
    const res = await fetch('/api/uploads', { method: 'POST', body: form });
    if (!res.ok) {
      const detail = await res.json().catch(() => ({}));
      throw new Error(detail.detail || `Upload failed (${res.status})`);
    }
    return res.json();
  },
};
