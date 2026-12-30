import { useMemo } from 'react';
import { CircleMarker, MapContainer, TileLayer } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import type { GeoMapChart as GeoMapData } from '../types';

const CLASS_LABELS: Record<string, string> = {
  Benign: 'Benign',
  Malware: 'Malware',
  Phishing: 'Phishing',
};

export function GeoMap({ chart }: { chart: GeoMapData | null }) {
  const points = chart?.points ?? [];

  const layer = useMemo(
    () =>
      points.map((p, i) => (
        <CircleMarker
          key={i}
          center={[p.lat, p.lon]}
          radius={3}
          pathOptions={{
            color: chart?.colors?.[p.label] ?? '#666',
            fillColor: chart?.colors?.[p.label] ?? '#666',
            fillOpacity: 0.35,
            weight: 0.5,
          }}
        />
      )),
    [points, chart],
  );

  return (
    <figure className="chart-card wide">
      <figcaption>Map of IP Address Geographic Coordinates</figcaption>
      <div className="chart-body map">
        {points.length === 0 ? (
          <div className="empty">
            No geo data yet — upload a URL export and ensure IPINFO_TOKEN is set.
          </div>
        ) : (
          <MapContainer
            center={[20, 0]}
            zoom={2}
            worldCopyJump
            style={{ height: '100%', width: '100%' }}
          >
            <TileLayer
              url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>'
            />
            {layer}
          </MapContainer>
        )}
      </div>
      <div className="map-legend">
        {Object.entries(CLASS_LABELS).map(([key, label]) => (
          <span key={key} className="legend-item">
            <i style={{ background: chart?.colors?.[key] ?? '#666' }} />
            {label} ({points.filter((p) => p.label === key).length.toLocaleString()})
          </span>
        ))}
      </div>
    </figure>
  );
}
