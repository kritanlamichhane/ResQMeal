'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { useToast } from '@/lib/toast-context';
import { LifecyclePipelineSummary } from '@/types';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { KpiHeader } from '@/components/shelflife/KpiHeader';
import { SpoilageRadar } from '@/components/shelflife/SpoilageRadar';
import { LifecyclePipeline } from '@/components/shelflife/LifecyclePipeline';
import { BrainCircuit, Plus, RefreshCw } from 'lucide-react';

/**
 * Provider ShelfLife AI Control Center
 * Combines the KPI Header, 48h Spoilage Radar, and 3-Stage Lifecycle Pipeline.
 */
function ShelfLifeContent() {
  const { showToast } = useToast();
  const [summary, setSummary] = useState<LifecyclePipelineSummary | null>(null);
  const [weather, setWeather] = useState('Clear');
  const [isLoading, setIsLoading] = useState(true);
  const [isForecasting, setIsForecasting] = useState(false);
  const [busyBatchId, setBusyBatchId] = useState<number | null>(null);

  // Quick-add batch modal state
  const [showAddForm, setShowAddForm] = useState(false);
  const [newItemName, setNewItemName] = useState('');
  const [newCategory, setNewCategory] = useState('BAKERY');
  const [newQty, setNewQty] = useState(25);
  const [newPrice, setNewPrice] = useState(160);
  const [newCost, setNewCost] = useState(50);
  const [newHours, setNewHours] = useState(36);
  const [newTemp, setNewTemp] = useState(18);

  const loadSummary = useCallback(async () => {
    try {
      setIsLoading(true);
      const data = await api.getShelfLifePipelineSummary();
      setSummary(data);
    } catch (err: any) {
      showToast(err.message || 'Failed to load ShelfLife pipeline summary.', 'error');
    } finally {
      setIsLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadSummary();
  }, [loadSummary]);

  const handleRunForecast = async (batchId?: number) => {
    if (batchId) setBusyBatchId(batchId);
    else setIsForecasting(true);

    try {
      const res = await api.runShelfLifeForecast({
        batch_id: batchId,
        weather_condition: weather,
        auto_escalate_tier2: true,
      });
      showToast(
        `Forecast complete: ${res.processed_count} batch(es) • ${res.tier1_flagged_count} Flash Special(s) • ${res.tier2_escalated_count} Rescue(s).`,
        'success'
      );
      await loadSummary();
    } catch (err: any) {
      showToast(err.message || 'Forecast run failed.', 'error');
    } finally {
      setIsForecasting(false);
      setBusyBatchId(null);
    }
  };

  // Optimistic UI update with automatic rollback on failure
  const handleApproveSpecial = async (specialId: number, customPrice?: number) => {
    const previousSummary = summary;
    if (summary) {
      setSummary({
        ...summary,
        flash_specials: summary.flash_specials.map((sp) =>
          sp.id === specialId
            ? {
                ...sp,
                status: 'ACTIVE',
                dynamic_price: customPrice ?? sp.dynamic_price,
              }
            : sp
        ),
        kpis: {
          ...summary.kpis,
          active_flash_specials: summary.kpis.active_flash_specials + 1,
        },
      });
    }

    try {
      await api.approveFlashSpecial(specialId, {
        publish_to_marketplace: true,
        ...(customPrice !== undefined ? { custom_price: customPrice } : {}),
      });
      showToast('Flash Special approved and published to ResQMeal Marketplace!', 'success');
      await loadSummary();
    } catch (err: any) {
      setSummary(previousSummary);
      showToast(err.message || 'Failed to approve Flash Special. Changes rolled back.', 'error');
    }
  };

  const handleEscalate = async (batchId: number, flashSpecialId?: number) => {
    setBusyBatchId(batchId);
    try {
      const esc = await api.escalateToRescue({
        batch_id: batchId,
        flash_special_id: flashSpecialId,
        trigger_reason: flashSpecialId ? 'UNSOLD_FLASH_SPECIAL' : 'MANUAL',
      });
      showToast(
        esc.safety_check_passed
          ? `Safety RAG passed (${esc.safety_rag_citations.join(', ')}) — listed on ResQMeal!`
          : `Safety RAG rejected escalation: ${esc.safety_notes}`,
        esc.safety_check_passed ? 'success' : 'error'
      );
      await loadSummary();
    } catch (err: any) {
      showToast(err.message || 'Escalation failed.', 'error');
    } finally {
      setBusyBatchId(null);
    }
  };

  const handleCreateBatch = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const expiresAt = new Date(Date.now() + Number(newHours) * 3600000).toISOString();
      await api.createShelfLifeBatch({
        item_name: newItemName,
        category: newCategory,
        quantity_initial: Number(newQty),
        quantity_remaining: Number(newQty),
        unit: 'portions',
        unit_cost: Number(newCost),
        retail_price: Number(newPrice),
        expires_at: expiresAt,
        storage_temp_c: Number(newTemp),
        allergens: newCategory === 'BAKERY' ? ['gluten', 'dairy'] : [],
      });
      setNewItemName('');
      setShowAddForm(false);
      showToast('New inventory batch registered. Run Forecast to evaluate spoilage risk.', 'success');
      await loadSummary();
    } catch (err: any) {
      showToast(err.message || 'Failed to register batch.', 'error');
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 font-sans">
      {/* Header & Controls */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-8">
        <div>
          <span className="text-xs font-bold text-neutral-400 uppercase tracking-widest">
            ShelfLife AI Engine • XGBoost + RAG + LangGraph
          </span>
          <h1 className="text-3xl sm:text-4xl font-black text-black dark:text-white tracking-tight mt-0.5">
            Predictive Waste Prevention &amp; Rescue
          </h1>
          <p className="text-xs text-neutral-500 dark:text-neutral-400 font-medium mt-1">
            Catch at-risk batches 48h before expiry with dynamic Flash Specials, and auto-escalate unsold stock to NGOs.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={weather}
            onChange={(e) => setWeather(e.target.value)}
            className="px-3.5 py-2.5 rounded-xl bg-white border border-neutral-200 text-xs font-bold text-black"
            aria-label="Weather Forecast"
          >
            <option value="Clear">Weather: Clear</option>
            <option value="Cloudy">Weather: Cloudy</option>
            <option value="Rain">Weather: Rain</option>
            <option value="Storm">Weather: Storm</option>
          </select>

          <button
            type="button"
            onClick={() => setShowAddForm((prev) => !prev)}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-white border border-neutral-300 text-black text-xs font-bold hover:bg-neutral-100 transition-colors"
          >
            <Plus className="w-4 h-4" /> Add Batch
          </button>

          <button
            type="button"
            disabled={isForecasting}
            onClick={() => handleRunForecast()}
            className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-xl bg-black text-white text-xs font-bold hover:bg-neutral-800 disabled:opacity-50 transition-colors"
          >
            {isForecasting ? (
              <RefreshCw className="w-4 h-4 animate-spin" />
            ) : (
              <BrainCircuit className="w-4 h-4 text-[#06C167]" />
            )}
            {isForecasting ? 'Running AI...' : 'Run Spoilage Forecast'}
          </button>
        </div>
      </div>

      {/* Optional Add Batch Form */}
      {showAddForm && (
        <form
          onSubmit={handleCreateBatch}
          className="bg-white rounded-3xl p-6 border border-neutral-200 shadow-sm mb-8 grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-7 gap-3 items-end"
        >
          <div className="lg:col-span-2">
            <label className="block text-[11px] font-bold text-neutral-600 mb-1">Item Name</label>
            <input
              required
              value={newItemName}
              onChange={(e) => setNewItemName(e.target.value)}
              placeholder="e.g. Multigrain Baguettes"
              className="w-full px-3 py-2 rounded-xl bg-neutral-100 border border-neutral-200 text-xs font-bold"
            />
          </div>
          <div>
            <label className="block text-[11px] font-bold text-neutral-600 mb-1">Category</label>
            <select
              value={newCategory}
              onChange={(e) => setNewCategory(e.target.value)}
              className="w-full px-3 py-2 rounded-xl bg-neutral-100 border border-neutral-200 text-xs font-bold"
            >
              <option value="BAKERY">BAKERY</option>
              <option value="MEALS">MEALS</option>
              <option value="PRODUCE">PRODUCE</option>
              <option value="DAIRY">DAIRY</option>
              <option value="SNACKS">SNACKS</option>
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-bold text-neutral-600 mb-1">Qty</label>
            <input
              type="number"
              min={1}
              value={newQty}
              onChange={(e) => setNewQty(Number(e.target.value))}
              className="w-full px-3 py-2 rounded-xl bg-neutral-100 border border-neutral-200 text-xs font-bold"
            />
          </div>
          <div>
            <label className="block text-[11px] font-bold text-neutral-600 mb-1">Price / Cost (₹)</label>
            <div className="flex gap-1">
              <input
                type="number"
                min={1}
                value={newPrice}
                onChange={(e) => setNewPrice(Number(e.target.value))}
                className="w-1/2 px-2 py-2 rounded-xl bg-neutral-100 border border-neutral-200 text-xs font-bold"
                title="Retail Price"
              />
              <input
                type="number"
                min={0}
                value={newCost}
                onChange={(e) => setNewCost(Number(e.target.value))}
                className="w-1/2 px-2 py-2 rounded-xl bg-neutral-100 border border-neutral-200 text-xs font-bold"
                title="Unit Cost"
              />
            </div>
          </div>
          <div>
            <label className="block text-[11px] font-bold text-neutral-600 mb-1">Expiry (h) / Temp (°C)</label>
            <div className="flex gap-1">
              <input
                type="number"
                min={1}
                value={newHours}
                onChange={(e) => setNewHours(Number(e.target.value))}
                className="w-1/2 px-2 py-2 rounded-xl bg-neutral-100 border border-neutral-200 text-xs font-bold"
                title="Hours to expiry"
              />
              <input
                type="number"
                step="0.5"
                value={newTemp}
                onChange={(e) => setNewTemp(Number(e.target.value))}
                className="w-1/2 px-2 py-2 rounded-xl bg-neutral-100 border border-neutral-200 text-xs font-bold"
                title="Storage Temp C"
              />
            </div>
          </div>
          <button
            type="submit"
            className="px-4 py-2.5 rounded-xl bg-[#05944F] text-white text-xs font-bold hover:bg-[#047a40]"
          >
            Save Batch
          </button>
        </form>
      )}

      {isLoading || !summary ? (
        <div className="py-20 text-center text-sm font-bold text-neutral-500">
          Loading ShelfLife AI Radar &amp; Pipeline...
        </div>
      ) : (
        <>
          <KpiHeader kpis={summary.kpis} />
          <SpoilageRadar
            batches={summary.batches}
            busyBatchId={busyBatchId}
            onGenerateSpecial={(batchId) => handleRunForecast(batchId)}
            onEscalateBatch={(batchId) => handleEscalate(batchId)}
          />
          <LifecyclePipeline
            batches={summary.batches}
            flashSpecials={summary.flash_specials}
            rescueEscalations={summary.rescue_escalations}
            onApproveSpecial={handleApproveSpecial}
            onEscalateSpecial={(batchId, specialId) => handleEscalate(batchId, specialId)}
          />
        </>
      )}
    </div>
  );
}

export default function ProviderShelfLifePage() {
  return (
    <ProtectedRoute allowedRoles={['PROVIDER']}>
      <ShelfLifeContent />
    </ProtectedRoute>
  );
}
