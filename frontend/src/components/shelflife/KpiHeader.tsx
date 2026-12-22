'use client';

import React from 'react';
import { LifecycleKPIs } from '@/types';
import { IndianRupee, HeartHandshake, AlertTriangle, Zap } from 'lucide-react';

interface KpiHeaderProps {
  kpis: LifecycleKPIs;
}

/**
 * Top-level KPI Header tracking Revenue Saved (Phase 1 Preventive)
 * and Meals Rescued (Phase 2 Rescue) alongside active pipeline counts.
 */
export function KpiHeader({ kpis }: KpiHeaderProps) {
  const cards = [
    {
      label: 'Revenue Saved',
      value: `₹${kpis.revenue_saved.toLocaleString('en-IN', { maximumFractionDigits: 0 })}`,
      sub: 'Recovered via Flash Specials & ResQMeal',
      icon: IndianRupee,
      badgeClass: 'bg-[#E8F8EE] text-[#05944F]',
    },
    {
      label: 'Meals Rescued',
      value: kpis.meals_rescued.toLocaleString(),
      sub: `${kpis.rescue_escalations_active} active NGO rescue listings`,
      icon: HeartHandshake,
      badgeClass: 'bg-emerald-50 text-emerald-700',
    },
    {
      label: 'At-Risk Inventory (48h)',
      value: kpis.at_risk_batches.toString(),
      sub: 'Flagged by XGBoost Spoilage Radar',
      icon: AlertTriangle,
      badgeClass: 'bg-amber-100 text-amber-900',
    },
    {
      label: 'Active Flash Specials',
      value: kpis.active_flash_specials.toString(),
      sub: 'Live dynamic-priced marketplace deals',
      icon: Zap,
      badgeClass: 'bg-neutral-900 text-white',
    },
  ];

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
      {cards.map((c) => {
        const Icon = c.icon;
        return (
          <div
            key={c.label}
            className="bg-white dark:bg-[#141414] rounded-3xl p-5 border border-neutral-200 dark:border-neutral-800 shadow-sm flex flex-col justify-between"
          >
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-bold uppercase tracking-wider text-neutral-500 dark:text-neutral-400">
                {c.label}
              </span>
              <div className={`w-9 h-9 rounded-2xl flex items-center justify-center ${c.badgeClass}`}>
                <Icon className="w-4 h-4" />
              </div>
            </div>
            <div>
              <div className="text-3xl font-black text-black dark:text-white tracking-tight">{c.value}</div>
              <p className="text-xs text-neutral-500 dark:text-neutral-400 font-medium mt-1">{c.sub}</p>
            </div>
          </div>
        );
      })}
    </div>
  );
}
