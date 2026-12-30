import { useEffect, useRef, useState } from 'react';
import { api } from '../api/client';
import type { Job, UrlClass } from '../types';

const STAGE_LABELS: Record<string, string> = {
  extract: 'Extracting URLs',
  lexical: 'Lexical features',
  dns: 'DNS resolution',
  geo: 'Geo/ASN enrichment',
  whois: 'WHOIS lookup',
  combine: 'Combining data',
  done: 'Complete',
};

export function UploadPanel({ onJobDone }: { onJobDone: () => void }) {
  const [urlClass, setUrlClass] = useState<UrlClass>('phish');
  const [file, setFile] = useState<File | null>(null);
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

  const startPolling = (jobId: string) => {
    if (pollRef.current) clearInterval(pollRef.current);
    pollRef.current = setInterval(async () => {
      try {
        const j = await api.job(jobId);
        setJob(j);
        if (j.status === 'done' || j.status === 'failed' || j.status === 'cancelled') {
          if (pollRef.current) clearInterval(pollRef.current);
          if (j.status === 'done') onJobDone();
        }
      } catch {
        // transient poll failure — keep trying
      }
    }, 2000);
  };

  const submit = async () => {
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      const { job_id } = await api.upload(urlClass, file);
      setJob({ id: job_id } as Job);
      startPolling(job_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  const runExisting = async () => {
    setUploading(true);
    setError(null);
    try {
      const { job_id } = await api.runPipeline(urlClass);
      setJob({ id: job_id } as Job);
      startPolling(job_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Run failed');
    } finally {
      setUploading(false);
    }
  };

  const running = job && !['done', 'failed', 'cancelled'].includes(job.status);
  const pct =
    job && job.progress_total > 0
      ? Math.round((job.progress_done / job.progress_total) * 100)
      : null;

  return (
    <section className="panel">
      <h2>Upload URL Export</h2>
      <div className="upload-row">
        <select value={urlClass} onChange={(e) => setUrlClass(e.target.value as UrlClass)}>
          <option value="phish">Phishing</option>
          <option value="malware">Malware</option>
          <option value="benign">Benign</option>
        </select>
        <input
          type="file"
          accept=".txt"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
        />
        <button onClick={submit} disabled={!file || uploading || !!running}>
          {uploading ? 'Uploading…' : 'Upload & Process'}
        </button>
        <button
          className="secondary"
          onClick={runExisting}
          disabled={uploading || !!running}
          title="Run the pipeline on the existing urls.txt for this class (upload or seed data)"
        >
          Process existing data
        </button>
      </div>
      <p className="hint">
        One URL per line. Processing runs in the background — DNS, WHOIS and geo
        lookups are cached, so repeated domains are fast.
      </p>

      {error && <p className="error">{error}</p>}

      {job && (
        <div className="job-status">
          <div className="job-head">
            <span>
              Job <code>{job.id}</code> — {job.url_class}
            </span>
            <span className={`badge status-${job.status ?? 'queued'}`}>
              {job.status ?? 'queued'}
            </span>
          </div>
          {running && (
            <>
              <div className="progress-track">
                <div
                  className="progress-fill"
                  style={{ width: pct !== null ? `${pct}%` : '30%' }}
                />
              </div>
              <p className="hint">
                {STAGE_LABELS[job.stage ?? ''] ?? job.stage}
                {job.message ? ` — ${job.message}` : ''}
                {pct !== null ? ` (${pct}%)` : ''}
              </p>
            </>
          )}
          {job.status === 'failed' && (
            <pre className="error">{job.error}</pre>
          )}
          {job.status === 'done' && <p className="hint">Charts updated.</p>}
        </div>
      )}
    </section>
  );
}
