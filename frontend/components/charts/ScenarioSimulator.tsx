'use client';

import { Lightbulb, AlertTriangle, TrendingUp, ArrowRight, BarChart3 } from 'lucide-react';
import { useState, useMemo } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

import { API_BASE_URL } from '@/lib/api/config';

interface ScenarioImpacts {
  [key: string]: number | string;
}

interface ScenarioResult {
  scenario: string;
  params: Record<string, number>;
  impacts: ScenarioImpacts;
  tradeoffs: string[];
  recommendation?: string;
  error?: string;
}

const SCENARIO_CONFIGS = [
  {
    id: 'increase_frequency',
    label: 'Increase Upload Frequency',
    description: 'Publish more videos per week',
    params: [
      { key: 'target_vpw', label: 'Videos per week', min: 1, max: 7, step: 0.5, default: 2 },
    ],
    icon: TrendingUp,
  },
  {
    id: 'improve_ctr',
    label: 'Improve CTR',
    description: 'Better thumbnails and titles',
    params: [
      { key: 'improvement_pct', label: 'Improvement %', min: 5, max: 50, step: 5, default: 10 },
    ],
    icon: BarChart3,
  },
  {
    id: 'improve_retention',
    label: 'Improve Retention',
    description: 'Keep viewers watching longer',
    params: [
      { key: 'improvement_pct', label: 'Improvement %', min: 5, max: 50, step: 5, default: 15 },
    ],
    icon: TrendingUp,
  },
  {
    id: 'add_shorts',
    label: 'Add Shorts',
    description: 'Supplement with YouTube Shorts',
    params: [
      { key: 'shorts_per_week', label: 'Shorts per week', min: 1, max: 10, step: 1, default: 3 },
    ],
    icon: Lightbulb,
  },
];

export default function ScenarioSimulator() {
  const [selectedScenario, setSelectedScenario] = useState(SCENARIO_CONFIGS[0].id);
  const [params, setParams] = useState<Record<string, number>>({ target_vpw: 2 });
  const [result, setResult] = useState<ScenarioResult | null>(null);
  const [loading, setLoading] = useState(false);
  const fullChartData = useMemo(() => result?.impacts ? Object.entries(result.impacts).filter(([k, v]) => typeof v === 'number' && v > 0 && k !== 'confidence').length : 0, [result]);

  const config = useMemo(() => SCENARIO_CONFIGS.find(s => s.id === selectedScenario)!, [selectedScenario]);

  const updateParam = (key: string, value: number) => {
    setParams(prev => ({ ...prev, [key]: value }));
  };

  const simulate = async () => {
    setLoading(true);
    try {
      const searchParams = new URLSearchParams({
        scenario_type: selectedScenario,
        params: JSON.stringify(params),
      });
      const res = await fetch(`${API_BASE_URL}/dashboard/forecast/scenarios?${searchParams.toString()}`, { credentials: 'include' });
      const json = await res.json();
      setResult(json.data);
    } catch {
      setResult({
        scenario: selectedScenario,
        params: params,
        impacts: {},
        tradeoffs: [],
        error: 'Failed to load simulation',
      });
    } finally {
      setLoading(false);
    }
  };

  const chartData = useMemo(() => {
    if (!result || !result.impacts || result.error) {
      return [];
    }
    return Object.entries(result.impacts)
      .filter(([k, v]) => typeof v === 'number' && v > 0 && k !== 'confidence')
      .map(([key, value]) => ({
        name: key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase()),
        value: value as number,
      }))
      .slice(0, 6);
  }, [result]);

  const impacts = result?.impacts || {};
  const confidence = typeof impacts.confidence === 'number' ? impacts.confidence : null;

  return (
    <div className="rounded-xl border border-border bg-card p-5" role="region" aria-label="Scenario simulator">
      <h3 className="text-sm font-semibold text-foreground mb-1">Scenario Simulator</h3>
      <p className="text-xs text-muted-foreground mb-4">What if you changed your strategy?</p>

      <div className="flex flex-wrap gap-2 mb-4" role="tablist" aria-label="Scenario types">
        {SCENARIO_CONFIGS.map(sc => {
          const Icon = sc.icon;
          return (
            <button
              key={sc.id}
              role="tab"
              aria-selected={selectedScenario === sc.id}
              aria-controls={`scenario-params-${sc.id}`}
              onClick={() => {
                setSelectedScenario(sc.id);
                setParams(sc.params.reduce((a, p) => ({ ...a, [p.key]: p.default }), {}));
                setResult(null);
              }}
              className={`flex items-center gap-1.5 px-3 py-1.5 text-xs rounded-lg font-medium transition-colors ${
                selectedScenario === sc.id
                  ? 'bg-sidebar-primary/10 text-sidebar-primary border border-sidebar-primary/20'
                  : 'bg-muted text-muted-foreground border border-transparent hover:bg-muted/80'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              {sc.label}
            </button>
          );
        })}
      </div>

      <div id={`scenario-params-${selectedScenario}`} className="space-y-3 mb-4" role="tabpanel" aria-label={`${config.label} parameters`}>
        {config.params.map(p => (
          <div key={p.key}>
            <div className="flex items-center justify-between mb-1">
              <label className="text-xs text-muted-foreground" htmlFor={`param-${p.key}`}>{p.label}</label>
              <span className="text-xs font-semibold text-foreground">{params[p.key]}{p.key.includes('pct') ? '%' : ''}</span>
            </div>
            <input
              id={`param-${p.key}`}
              type="range"
              min={p.min}
              max={p.max}
              step={p.step}
              value={params[p.key] || p.default}
              onChange={e => updateParam(p.key, parseFloat(e.target.value))}
              className="w-full h-1.5 bg-muted rounded-full appearance-none cursor-pointer accent-sidebar-primary"
              aria-label={p.label}
              aria-valuenow={params[p.key] || p.default}
              aria-valuemin={p.min}
              aria-valuemax={p.max}
            />
          </div>
        ))}
      </div>

      <button
        onClick={simulate}
        disabled={loading}
        className="w-full flex items-center justify-center gap-2 px-4 py-2 bg-sidebar-primary text-sidebar-primary-foreground rounded-lg text-sm font-medium hover:opacity-90 transition-opacity disabled:opacity-50"
        aria-busy={loading}
      >
        {loading ? 'Simulating...' : 'Run Simulation'}
        <ArrowRight className="w-4 h-4" />
      </button>

      {result && !result.error && (
        <div className="mt-4 space-y-3" aria-live="polite" aria-atomic="true" aria-label="Scenario simulation results">
          <div className="p-3 rounded-lg bg-emerald-500/5 border border-emerald-500/10">
            {chartData.length > 0 && (
              <div className="h-40 mb-3" role="img" aria-label={`Bar chart of ${fullChartData} impact metrics for ${config.label} scenario`}>
                <p className="sr-only">
                  {chartData.map(d => `${d.name}: ${d.value.toLocaleString()}`).join('. ')}
                </p>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} layout="vertical" margin={{ top: 0, right: 10, left: 60, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                    <XAxis type="number" tick={{ fontSize: 10 }} tickFormatter={v => v >= 1000 ? `${(v/1000).toFixed(0)}K` : v.toString()} />
                    <YAxis type="category" dataKey="name" tick={{ fontSize: 10 }} width={80} />
                    <Tooltip
                      contentStyle={{ fontSize: '12px' }}
                      formatter={(value: number) => [value.toLocaleString(), 'Value']}
                    />
                    <Bar dataKey="value" fill="var(--color-sidebar-primary, #6366f1)" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}

            {confidence !== null && (
              <div className="flex items-center gap-2 text-xs text-muted-foreground" role="progressbar" aria-valuenow={Math.round(confidence * 100)} aria-valuemin={0} aria-valuemax={100} aria-label={`Simulation confidence: ${(confidence * 100).toFixed(0)} percent`}>
                <span>Confidence:</span>
                <div className="flex-1 h-1.5 bg-muted rounded-full overflow-hidden">
                  <div className="h-full bg-sidebar-primary rounded-full" style={{ width: `${confidence * 100}%` }} />
                </div>
                <span className="font-semibold">{(confidence * 100).toFixed(0)}%</span>
              </div>
            )}
          </div>

          {result.recommendation && (
            <p className="text-xs text-sidebar-primary font-medium">{result.recommendation}</p>
          )}

          {result.tradeoffs.length > 0 && (
            <div>
              <p className="text-xs font-semibold text-muted-foreground uppercase mb-1">Tradeoffs</p>
              <ul className="space-y-0.5">
                {result.tradeoffs.map((t, i) => (
                  <li key={i} className="text-xs text-muted-foreground flex items-start gap-1">
                    <AlertTriangle className="w-3 h-3 mt-0.5 text-amber-500 flex-shrink-0" />
                    {t}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {result?.error && (
        <div className="mt-4 p-3 rounded-lg bg-amber-500/5 border border-amber-500/10 text-xs text-muted-foreground" role="alert">
          {result.error}
        </div>
      )}
    </div>
  );
}
