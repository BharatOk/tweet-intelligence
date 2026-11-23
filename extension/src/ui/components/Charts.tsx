/**
 * Dependency-free SVG charts for the dashboard.
 * All colours come from CSS variables so the same chart works in light and dark.
 */

import React, { useId } from 'react';

const clamp = (value: number, min: number, max: number) => Math.min(max, Math.max(min, value));
const niceMax = (value: number) => {
  if (value <= 0) return 4;
  const magnitude = Math.pow(10, Math.floor(Math.log10(value)));
  const scaled = value / magnitude;
  const step = scaled <= 1 ? 1 : scaled <= 2 ? 2 : scaled <= 5 ? 5 : 10;
  return step * magnitude;
};

/** Smooth cubic path through evenly-spaced points (the wavy chart look). */
function smoothPath(points: Array<{ x: number; y: number }>): string {
  if (!points.length) return '';
  let d = `M ${points[0].x.toFixed(2)} ${points[0].y.toFixed(2)}`;
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1];
    const b = points[i];
    const mid = (a.x + b.x) / 2;
    d += ` C ${mid.toFixed(2)} ${a.y.toFixed(2)}, ${mid.toFixed(2)} ${b.y.toFixed(2)}, ${b.x.toFixed(2)} ${b.y.toFixed(2)}`;
  }
  return d;
}

const fmt = (n: number) => (n >= 1000 ? `${(n / 1000).toFixed(n >= 10000 ? 0 : 1)}k` : `${Math.round(n)}`);

export interface AreaSeries {
  name: string;
  color: string;
  values: number[];
}

export const AreaChart: React.FC<{
  series: AreaSeries[];
  labels: string[];
  height?: number;
  ariaLabel?: string;
  /** Give each series its own honest scale so small-volume sources stay visible. */
  dualAxis?: boolean;
}> = ({ series, labels, height = 210, ariaLabel = 'Ingestion over time chart', dualAxis = false }) => {
  const rawId = useId().replace(/[^a-zA-Z0-9]/g, '');
  const max = niceMax(Math.max(1, ...series.flatMap((s) => s.values)));
  const secondaryMax = niceMax(Math.max(1, ...(series[1]?.values || [])));
  const gridLines = [0, 0.25, 0.5, 0.75, 1];
  const count = Math.max(labels.length, 1);
  const xAt = (i: number) => (count === 1 ? 50 : (i / (count - 1)) * 1000);
  const scaleFor = (index: number) => (dualAxis && index === 1 ? secondaryMax : max);
  const yAt = (v: number, index: number) => 100 - (clamp(v, 0, scaleFor(index)) / scaleFor(index)) * 100;

  return (
    <div className="chart-area" style={{ height }}>
      <div className="chart-y" aria-hidden="true">
        {[...gridLines].reverse().map((g) => (
          <span key={g} style={{ bottom: `${g * 100}%` }}>{fmt(max * g)}</span>
        ))}
      </div>
      <div className="chart-plot">
        <div className="chart-grid" aria-hidden="true">
          {gridLines.map((g) => <span key={g} style={{ bottom: `${g * 100}%` }} />)}
        </div>
        <svg viewBox="0 0 1000 100" preserveAspectRatio="none" role="img" aria-label={ariaLabel}>
          <defs>
            {series.map((s, i) => (
              <linearGradient key={i} id={`area-${rawId}-${i}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={s.color} stopOpacity="0.38" />
                <stop offset="100%" stopColor={s.color} stopOpacity="0.02" />
              </linearGradient>
            ))}
          </defs>
          {series.map((s, i) => {
            const points = s.values.map((v, idx) => ({ x: xAt(idx), y: yAt(v, i) }));
            const line = smoothPath(points);
            const area = points.length
              ? `${line} L ${points[points.length - 1].x.toFixed(2)} 100 L ${points[0].x.toFixed(2)} 100 Z`
              : '';
            return (
              <g key={i}>
                {area && <path d={area} fill={`url(#area-${rawId}-${i})`} stroke="none" />}
                {line && <path d={line} fill="none" stroke={s.color} strokeWidth="2.4" vectorEffect="non-scaling-stroke" strokeLinecap="round" />}
                {points.map((p, idx) => (
                  <circle key={idx} cx={p.x} cy={p.y} r="3.2" fill="#fff" stroke={s.color} strokeWidth="2" vectorEffect="non-scaling-stroke" />
                ))}
              </g>
            );
          })}
        </svg>
        <div className="chart-x" aria-hidden="true">
          {labels.map((label, i) => <span key={i}>{label}</span>)}
        </div>
        {dualAxis && series[1] && (
          <div className="chart-y chart-y-right" aria-hidden="true" style={{ color: series[1].color }}>
            {[...gridLines].reverse().map((g) => (
              <span key={g} style={{ bottom: `${g * 100}%` }}>{fmt(secondaryMax * g)}</span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export interface BarGroup {
  label: string;
  values: number[];
  colors: string[];
}

export const BarChart: React.FC<{
  groups: BarGroup[];
  height?: number;
  ariaLabel?: string;
}> = ({ groups, height = 180, ariaLabel = 'LLM processing chart' }) => {
  const max = niceMax(Math.max(1, ...groups.flatMap((g) => g.values)));
  const slots = Math.max(groups.length, 1);
  const slot = 1000 / slots;
  const barW = Math.min(70, (slot * 0.68) / Math.max(1, groups[0]?.values.length || 1));
  const gridLines = [0, 0.5, 1];

  return (
    <div className="chart-area" style={{ height }}>
      <div className="chart-y" aria-hidden="true">
        {[...gridLines].reverse().map((g) => (
          <span key={g} style={{ bottom: `${g * 100}%` }}>{fmt(max * g)}</span>
        ))}
      </div>
      <div className="chart-plot">
        <div className="chart-grid" aria-hidden="true">
          {gridLines.map((g) => <span key={g} style={{ bottom: `${g * 100}%` }} />)}
        </div>
        <svg viewBox="0 0 1000 100" preserveAspectRatio="none" role="img" aria-label={ariaLabel}>
          {groups.map((group, gi) => {
            const start = gi * slot + (slot - barW * group.values.length) / 2;
            return group.values.map((value, vi) => {
              const h = (clamp(value, 0, max) / max) * 100;
              return (
                <rect
                  key={`${gi}-${vi}`}
                  x={start + vi * barW}
                  y={100 - h}
                  width={barW * 0.82}
                  height={h}
                  rx="3"
                  fill={group.colors[vi] || group.colors[0]}
                />
              );
            });
          })}
        </svg>
        <div className="chart-x" aria-hidden="true">
          {groups.map((g, i) => <span key={i}>{g.label}</span>)}
        </div>
      </div>
    </div>
  );
};

export interface DonutSegment {
  label: string;
  value: number;
  color: string;
}

export const DonutChart: React.FC<{
  segments: DonutSegment[];
  size?: number;
  thickness?: number;
  centerLabel?: string;
  centerValue?: string;
  ariaLabel?: string;
}> = ({ segments, size = 150, thickness = 20, centerLabel, centerValue, ariaLabel = 'Source distribution' }) => {
  const total = segments.reduce((sum, s) => sum + Math.max(0, s.value), 0);
  const radius = (size - thickness) / 2;
  const circumference = 2 * Math.PI * radius;
  let offset = 0;

  return (
    <div className="donut-wrap" style={{ width: size, height: size }} role="img" aria-label={ariaLabel}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="var(--chart-track)" strokeWidth={thickness} />
        <g transform={`rotate(-90 ${size / 2} ${size / 2})`}>
          {segments.map((s, i) => {
            const fraction = total > 0 ? Math.max(0, s.value) / total : 0;
            const dash = fraction * circumference;
            const circle = (
              <circle
                key={i}
                cx={size / 2}
                cy={size / 2}
                r={radius}
                fill="none"
                stroke={s.color}
                strokeWidth={thickness}
                strokeDasharray={`${dash} ${circumference - dash}`}
                strokeDashoffset={-offset}
                strokeLinecap="butt"
              />
            );
            offset += dash;
            return circle;
          })}
        </g>
      </svg>
      <div className="donut-center">
        {centerValue && <strong>{centerValue}</strong>}
        {centerLabel && <span>{centerLabel}</span>}
      </div>
    </div>
  );
};

/** Tiny decorative line used inside the gradient stat cards. */
export const Sparkline: React.FC<{ color?: string; points?: number[] }> = ({
  color = 'rgba(255,255,255,0.9)',
  points = [6, 12, 8, 16, 11, 19, 13, 22],
}) => {
  const max = Math.max(...points, 1);
  const min = Math.min(...points, 0);
  const span = max - min || 1;
  const d = points
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${(i / (points.length - 1)) * 100} ${28 - ((p - min) / span) * 24}`)
    .join(' ');
  return (
    <svg className="sparkline" viewBox="0 0 100 30" preserveAspectRatio="none" aria-hidden="true">
      <path d={d} fill="none" stroke={color} strokeWidth="2" vectorEffect="non-scaling-stroke" strokeLinecap="round" />
    </svg>
  );
};
