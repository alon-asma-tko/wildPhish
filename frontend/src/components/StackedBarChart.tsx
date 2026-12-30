import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  LogarithmicScale,
  BarElement,
  Tooltip,
  Legend,
} from 'chart.js';
import { Bar } from 'react-chartjs-2';
import type { StackedBarChart as StackedBarData } from '../types';

ChartJS.register(CategoryScale, LinearScale, LogarithmicScale, BarElement, Tooltip, Legend);

export function StackedBarChart({ chart }: { chart: StackedBarData | null }) {
  if (!chart) {
    return (
      <figure className="chart-card">
        <figcaption>No data</figcaption>
        <div className="chart-body empty">
          No data yet — upload a URL export to generate this chart.
        </div>
      </figure>
    );
  }

  const data = {
    labels: chart.labels,
    datasets: chart.datasets.map((d) => ({
      label: d.label,
      // log scale can't represent 0 — nulls are skipped when stacking
      data: d.data.map((v) => (v > 0 ? v : null)),
      backgroundColor: d.color,
      borderColor: d.color,
      borderWidth: 0.5,
      stack: 'urls',
    })),
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { position: 'top' as const },
      tooltip: {
        callbacks: {
          label: (ctx: { dataset: { label?: string }; parsed: { y: number | null } }) =>
            `${ctx.dataset.label}: ${ctx.parsed.y ?? 0}`,
        },
      },
    },
    scales: {
      x: {
        stacked: true,
        ticks: { autoSkip: false, maxRotation: 75, minRotation: 75, font: { size: 9 } },
      },
      y: {
        stacked: true,
        type: 'logarithmic' as const,
        title: { display: true, text: 'Log Number of URLs' },
      },
    },
  };

  return (
    <figure className="chart-card wide">
      <figcaption>{chart.title}</figcaption>
      <div className="chart-body tall">
        <Bar data={data} options={options} />
      </div>
    </figure>
  );
}
