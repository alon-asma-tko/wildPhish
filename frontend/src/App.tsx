import { useCallback, useEffect, useState } from 'react';
import { api } from './api/client';
import { UploadPanel } from './components/UploadPanel';
import { RadarChart } from './components/RadarChart';
import { StackedBarChart } from './components/StackedBarChart';
import { GeoMap } from './components/GeoMap';
import type {
  GeoMapChart,
  RadarChart as RadarChartData,
  StackedBarChart as StackedBarData,
  Summary,
} from './types';

export default function App() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [lexicalRadar, setLexicalRadar] = useState<RadarChartData | null>(null);
  const [hostRadar, setHostRadar] = useState<RadarChartData | null>(null);
  const [geoMap, setGeoMap] = useState<GeoMapChart | null>(null);
  const [topOrgs, setTopOrgs] = useState<StackedBarData | null>(null);
  const [topRegs, setTopRegs] = useState<StackedBarData | null>(null);

  const refresh = useCallback(async () => {
    const [s, lr, hr, gm, to, tr] = await Promise.all([
      api.summary(),
      api.lexicalRadar(),
      api.hostRadar(),
      api.geoMap(),
      api.topOrganizations(),
      api.topRegistrars(),
    ]);
    setSummary(s);
    setLexicalRadar(lr);
    setHostRadar(hr);
    setGeoMap(gm);
    setTopOrgs(to);
    setTopRegs(tr);
  }, []);

  useEffect(() => {
    refresh().catch(console.error);
  }, [refresh]);

  return (
    <div className="app">
      <header>
        <h1>bad-links</h1>
        <p className="subtitle">
          Comparative analysis of phishing, malware, and benign URLs
        </p>
      </header>

      <UploadPanel onJobDone={refresh} />

      {summary && (
        <section className="panel status-strip">
          {(['benign', 'malware', 'phish'] as const).map((c) => (
            <div key={c} className={`class-chip ${c}`}>
              <strong>{c}</strong>
              <span>
                {summary.classes[c]?.processed
                  ? 'processed'
                  : summary.classes[c]?.source === 'upload'
                    ? 'uploaded'
                    : summary.classes[c]?.source === 'seed'
                      ? 'seed data'
                      : 'no data'}
              </span>
            </div>
          ))}
          <div className="cache-info">
            cache: {Object.entries(summary.cache).map(([k, v]) => `${k.replace('cache_', '')}=${v}`).join(' · ')}
          </div>
        </section>
      )}

      <main className="charts-grid">
        <RadarChart chart={lexicalRadar} />
        <RadarChart chart={hostRadar} />
        <GeoMap chart={geoMap} />
        <StackedBarChart chart={topOrgs} />
        <StackedBarChart chart={topRegs} />
      </main>
    </div>
  );
}
