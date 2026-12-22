'use client';

import React, { useState } from 'react';
import { InventoryBatch } from '@/types';
import { Flame, Thermometer, Clock, Sparkles, HeartHandshake } from 'lucide-react';

interface SpoilageRadarProps {
  batches: InventoryBatch[];
  busyBatchId: number | null;
  onGenerateSpecial: (batchId: number) => void;
  onEscalateBatch: (batchId: number) => void;
}

function getHoursRemaining(expiresAt: string): number {
  const diffMs = new Date(expiresAt).getTime() - Date.now();
  return Math.max(0, Math.round((diffMs / 3600000) * 10) / 10);
}

function getHeatmapStyle(riskScore: number, hoursLeft: number) {
  if (hoursLeft <= 12 || riskScore >= 0.75) {
    return {
      card: 'border-rose-300 dark:border-rose-900/70 bg-rose-50/70 dark:bg-rose-950/30',
      pill: 'bg-rose-600 text-white',
      label: 'CRITICAL',
    };
  }
  if (hoursLeft <= 48 && riskScore >= 0.45) {
    return {
      card: 'border-amber-300 dark:border-amber-900/70 bg-amber-50/70 dark:bg-amber-950/30',
      pill: 'bg-amber-500 text-black',
      label: '48H AT-RISK',
    };
  }
  return {
    card: 'border-neutral-200 dark:border-neutral-800 bg-white dark:bg-[#191919]',
    pill: 'bg-[#E8F8EE] text-[#05944F]',
    label: 'HEALTHY',
  };
}

/**
 * 48h Spoilage Risk Heatmap with one-click Flash Special generator and NGO escalation.
 */
export function SpoilageRadar({
  batches,
  busyBatchId,
  onGenerateSpecial,
  onEscalateBatch,
}: SpoilageRadarProps) {
  const [riskFilter, setRiskFilter] = useState<'ALL' | 'CRITICAL' | '48H AT-RISK' | 'HEALTHY'>('ALL');
  const [categoryFilter, setCategoryFilter] = useState<string>('ALL');

  const categories = ['ALL', ...Array.from(new Set(batches.map((b) => b.category)))];

  const filteredBatches = batches.filter((batch) => {
    const hoursLeft = getHoursRemaining(batch.expires_at);
    const tier = getHeatmapStyle(batch.spoilage_risk_score, hoursLeft).label;
    const matchesRisk = riskFilter === 'ALL' || tier === riskFilter;
    const matchesCat = categoryFilter === 'ALL' || batch.category === categoryFilter;
    return matchesRisk && matchesCat;
  });

  return (
    <section className="bg-white dark:bg-[#141414] rounded-3xl p-6 sm:p-8 border border-neutral-200 dark:border-neutral-800 shadow-sm mb-8">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 mb-6">
        <div>
          <span className="text-xs font-bold text-neutral-400 uppercase tracking-widest">
            Phase 1 Preventive • 48h Risk Heatmap
          </span>
          <h2 className="text-2xl font-black text-black dark:text-white tracking-tight flex items-center gap-2 mt-0.5">
            <Flame className="w-5 h-5 text-amber-500" />
            Spoilage Radar
          </h2>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs font-bold">
          {(['ALL', 'CRITICAL', '48H AT-RISK', 'HEALTHY'] as const).map((tier) => (
            <button
              key={tier}
              type="button"
              onClick={() => setRiskFilter(tier)}
              className={`px-3 py-1.5 rounded-full transition-colors ${
                riskFilter === tier
                  ? 'bg-black dark:bg-white text-white dark:text-black'
                  : 'bg-neutral-100 dark:bg-neutral-800 text-neutral-600 dark:text-neutral-300 hover:bg-neutral-200 dark:hover:bg-neutral-700'
              }`}
            >
              {tier === 'ALL' ? 'All Batches' : tier === 'CRITICAL' ? 'Critical (≤12h)' : tier === '48H AT-RISK' ? 'At-Risk (≤48h)' : 'Healthy'}
            </button>
          ))}
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="px-3 py-1.5 rounded-full bg-neutral-100 dark:bg-neutral-800 text-neutral-700 dark:text-neutral-200 border border-neutral-200 dark:border-neutral-700 text-xs font-bold"
            aria-label="Filter by category"
          >
            {categories.map((cat) => (
              <option key={cat} value={cat}>
                {cat === 'ALL' ? 'All Categories' : cat}
              </option>
            ))}
          </select>
        </div>
      </div>

      {filteredBatches.length === 0 ? (
        <div className="text-center py-10 text-sm text-neutral-500 font-medium">
          {batches.length === 0
            ? 'No inventory batches tracked yet. Add a batch above or run a forecast.'
            : 'No batches match the selected filter.'}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredBatches.map((batch) => {
            const hoursLeft = getHoursRemaining(batch.expires_at);
            const style = getHeatmapStyle(batch.spoilage_risk_score, hoursLeft);
            const riskPct = Math.round(batch.spoilage_risk_score * 100);
            const isBusy = busyBatchId === batch.id;

            return (
              <div
                key={batch.id}
                className={`rounded-2xl p-4 border transition-all flex flex-col justify-between ${style.card}`}
              >
                <div>
                  <div className="flex items-start justify-between gap-2 mb-2">
                    <div>
                      <span className="text-[10px] font-extrabold uppercase tracking-wider text-neutral-500">
                        {batch.category} {batch.sku_code ? `• ${batch.sku_code}` : ''}
                      </span>
                      <h3 className="text-base font-extrabold text-black leading-snug">
                        {batch.item_name}
                      </h3>
                    </div>
                    <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-black shrink-0 ${style.pill}`}>
                      {style.label}
                    </span>
                  </div>

                  {/* Risk Progress Bar */}
                  <div className="mt-3 mb-3">
                    <div className="flex justify-between text-xs font-bold mb-1">
                      <span className="text-neutral-600">Spoilage Risk</span>
                      <span className="text-black">{riskPct}% ({batch.predicted_unsold_units} unsold est.)</span>
                    </div>
                    <div className="w-full h-2 bg-neutral-200/80 rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full ${
                          riskPct >= 70 ? 'bg-rose-600' : riskPct >= 45 ? 'bg-amber-500' : 'bg-[#05944F]'
                        }`}
                        style={{ width: `${Math.max(6, riskPct)}%` }}
                      />
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-3 text-xs font-semibold text-neutral-600 mb-4">
                    <span className="flex items-center gap-1">
                      <Clock className="w-3.5 h-3.5" /> {hoursLeft}h left
                    </span>
                    <span className="flex items-center gap-1">
                      <Thermometer className="w-3.5 h-3.5" /> {batch.storage_temp_c}&deg;C
                    </span>
                    <span>
                      {batch.quantity_remaining}/{batch.quantity_initial} {batch.unit}
                    </span>
                  </div>
                </div>

                {/* One-click actions */}
                <div className="flex items-center gap-2 pt-2 border-t border-neutral-200/60">
                  <button
                    type="button"
                    disabled={isBusy || batch.quantity_remaining <= 0}
                    onClick={() => onGenerateSpecial(batch.id)}
                    className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-black text-white text-xs font-bold hover:bg-neutral-800 disabled:opacity-50 transition-colors"
                  >
                    <Sparkles className="w-3.5 h-3.5 text-[#06C167]" />
                    {isBusy ? 'Running...' : 'Flash Special'}
                  </button>
                  <button
                    type="button"
                    disabled={isBusy || batch.quantity_remaining <= 0}
                    onClick={() => onEscalateBatch(batch.id)}
                    className="inline-flex items-center justify-center gap-1 px-3 py-2 rounded-xl bg-white border border-neutral-300 text-black text-xs font-bold hover:bg-neutral-100 disabled:opacity-50 transition-colors"
                    title="Escalate to ResQMeal NGO Rescue"
                  >
                    <HeartHandshake className="w-3.5 h-3.5 text-[#05944F]" />
                    Rescue
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
