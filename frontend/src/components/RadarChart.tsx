import {
  Chart as ChartJS,
  RadialLinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend,
} from 'chart.js';
import { Radar } from 'react-chartjs-2';
import type { RadarChart as RadarChartData } from '../types';

ChartJS.register(RadialLinearScale, PointElement, LineElement, Filler, Tooltip, Legend);

export function RadarChart({ chart }: { chart: RadarChartData | null }) {
  if (!chart) {
    return <EmptyState message="No data yet — upload a URL export to generate this chart." />;
  }

  const data = {
    labels: chart.labels,
    datasets: chart.datasets.map((d) => ({
      label: d.label,
      data: d.data,
      borderColor: d.color,
      backgroundColor: `${d.color}33`,
      pointBackgroundColor: d.color,
      fill: true,
    })),
  };

  const options = {
    responsive: true,
    maintainAspectRatio: true,
    plugins: {
      legend: { position: 'top' as const },
      title: { display: false },
    },
    scales: {
      r: {
        suggestedMin: -2,
        suggestedMax: 2,
        ticks: { display: false },
      },
    },
  };

  return (
    <figure className="chart-card">
      <figcaption>{chart.title}</figcaption>
      <div className="chart-body">
        <Radar data={data} options={options} />
      </div>
    </figure>
  );
}

export function EmptyState({ message }: { message: string }) {
  return (
    <figure className="chart-card">
      <figcaption>No data</figcaption>
      <div className="chart-body empty">{message}</div>
    </figure>
  );
}
