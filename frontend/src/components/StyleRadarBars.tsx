import React from 'react';

interface BarItem {
  label: string;
  value: number;
  max?: number;
  colorClass?: string;
  suffix?: string;
}

export const StyleMetricBars: React.FC<{ items: BarItem[] }> = ({ items }) => (
  <div className="space-y-3.5">
    {items.map((item) => {
      const pct = Math.min(100, Math.round((item.value / (item.max || 100)) * 100));
      return (
        <div key={item.label} className="space-y-1.5">
          <div className="flex items-center justify-between text-xs">
            <span className="font-medium text-slate-700">{item.label}</span>
            <span className="font-semibold text-slate-900">
              {item.value}
              {item.suffix ?? '/100'}
            </span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
            <div
              className={`h-full rounded-full transition-all duration-500 ${item.colorClass || 'bg-indigo-600'}`}
              style={{ width: `${pct}%` }}
            />
          </div>
        </div>
      );
    })}
  </div>
);
