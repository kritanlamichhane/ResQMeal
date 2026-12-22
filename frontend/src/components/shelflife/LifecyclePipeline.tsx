'use client';

import React, { useState } from 'react';
import { FlashSpecial, InventoryBatch, RescueEscalation } from '@/types';
import { CheckCircle2, ArrowRight, ShieldCheck, ShieldAlert, Tag } from 'lucide-react';

interface LifecyclePipelineProps {
  batches: InventoryBatch[];
  flashSpecials: FlashSpecial[];
  rescueEscalations: RescueEscalation[];
  onApproveSpecial: (specialId: number, customPrice?: number) => void;
  onEscalateSpecial: (batchId: number, specialId: number) => void;
}

const RAG_RULE_DESCRIPTIONS: Record<string, string> = {
  'FSSAI-BAK-01': 'Ambient baked goods safe for NGO donation below 25°C with >= 2h before best-before.',
  'FSSAI-MEA-01': 'Cooked meals must be held chilled <= 5°C with >= 3h remaining before expiry.',
  'FSSAI-DAI-01': 'Dairy requires strict cold-chain <= 5°C and >= 4h shelf life remaining.',
  'FSSAI-PRO-01': 'Fresh produce must be stored <= 8°C with >= 4h safe shelf life.',
  'FSSAI-GEN-01': 'All donations must carry prep timestamp, expiry timestamp, and allergen declarations.',
};

/**
 * Three-stage Lifecycle Pipeline tracker:
 * At-Risk Inventory (Draft Specials) -> Active Flash Special -> Auto-Listed on ResQMeal
 */
export function LifecyclePipeline({
  batches,
  flashSpecials,
  rescueEscalations,
  onApproveSpecial,
  onEscalateSpecial,
}: LifecyclePipelineProps) {
  const [priceEdits, setPriceEdits] = useState<Record<number, string>>({});
  const [selectedCitation, setSelectedCitation] = useState<string | null>(null);
  const batchById = new Map(batches.map((b) => [b.id, b]));

  const draftSpecials = flashSpecials.filter((s) => s.status === 'DRAFT');
  const activeSpecials = flashSpecials.filter(
    (s) => s.status === 'ACTIVE' || s.status === 'APPROVED'
  );

  return (
    <section className="bg-white dark:bg-[#141414] rounded-3xl p-6 sm:p-8 border border-neutral-200 dark:border-neutral-800 shadow-sm">
      <div className="mb-6">
        <span className="text-xs font-bold text-neutral-400 uppercase tracking-widest">
          Two-Stage Food Lifecycle
        </span>
        <h2 className="text-2xl font-black text-black dark:text-white tracking-tight mt-0.5">
          Lifecycle Pipeline Tracker
        </h2>
        <p className="text-xs text-neutral-500 dark:text-neutral-400 font-medium mt-1">
          Track batches from AI-flagged preventive specials to FSSAI-verified ResQMeal NGO donations.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Column 1: At-Risk Inventory / Draft Specials */}
        <div className="rounded-2xl bg-neutral-50 dark:bg-[#191919] border border-neutral-200 dark:border-neutral-800 p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-xs font-black uppercase tracking-wider text-amber-900">
              1. At-Risk &amp; Draft Specials
            </h3>
            <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-900 text-xs font-black">
              {draftSpecials.length}
            </span>
          </div>

          <div className="space-y-3">
            {draftSpecials.length === 0 ? (
              <p className="text-xs text-neutral-500 py-4 text-center">
                No pending Draft Specials. Run Forecast to generate Tier 1 proposals.
              </p>
            ) : (
              draftSpecials.map((sp) => (
                <div key={sp.id} className="bg-white rounded-xl p-3.5 border border-neutral-200 shadow-sm">
                  <div className="flex items-start justify-between gap-2">
                    <h4 className="text-sm font-extrabold text-black">{sp.special_title}</h4>
                    <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-900 text-[10px] font-black shrink-0">
                      -{sp.discount_percentage}%
                    </span>
                  </div>
                  <p className="text-xs text-neutral-600 mt-1.5">{sp.promotional_copy}</p>
                  {sp.suggested_recipe_note && (
                    <p className="text-[11px] text-neutral-500 mt-2 bg-neutral-50 p-2 rounded-lg border border-neutral-100">
                      <strong>RAG Chef Tip:</strong> {sp.suggested_recipe_note}
                    </p>
                  )}
                  <div className="flex flex-wrap items-center justify-between gap-2 mt-3 pt-2 border-t border-neutral-100">
                    <div className="flex items-center gap-1.5">
                      <span className="text-xs font-bold text-neutral-500">₹</span>
                      <input
                        type="number"
                        min={1}
                        step="1"
                        value={priceEdits[sp.id] ?? String(sp.dynamic_price)}
                        onChange={(e) =>
                          setPriceEdits((prev) => ({ ...prev, [sp.id]: e.target.value }))
                        }
                        className="w-16 px-2 py-1 rounded-lg bg-neutral-100 border border-neutral-200 text-xs font-black text-black"
                        aria-label={`Custom price for ${sp.special_title}`}
                      />
                      <span className="line-through text-neutral-400 text-xs font-semibold">
                        ₹{sp.original_price}
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={() => {
                        const edited = priceEdits[sp.id];
                        const parsed = edited !== undefined ? Number(edited) : undefined;
                        onApproveSpecial(
                          sp.id,
                          parsed && parsed > 0 && parsed !== sp.dynamic_price ? parsed : undefined
                        );
                      }}
                      className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl bg-[#05944F] text-white text-xs font-bold hover:bg-[#047a40] transition-colors"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      Approve &amp; Publish
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Column 2: Active Flash Specials */}
        <div className="rounded-2xl bg-neutral-50 border border-neutral-200 p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-xs font-black uppercase tracking-wider text-black">
              2. Active Flash Specials
            </h3>
            <span className="px-2 py-0.5 rounded-full bg-black text-white text-xs font-black">
              {activeSpecials.length}
            </span>
          </div>

          <div className="space-y-3">
            {activeSpecials.length === 0 ? (
              <p className="text-xs text-neutral-500 py-4 text-center">
                No active Flash Specials published yet.
              </p>
            ) : (
              activeSpecials.map((sp) => (
                <div key={sp.id} className="bg-white rounded-xl p-3.5 border border-neutral-200 shadow-sm">
                  <div className="flex items-start justify-between gap-2">
                    <h4 className="text-sm font-extrabold text-black">{sp.special_title}</h4>
                    <span className="px-2 py-0.5 rounded-full bg-[#E8F8EE] text-[#05944F] text-[10px] font-black shrink-0">
                      LIVE #{sp.listing_id ?? sp.id}
                    </span>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 mt-2 text-xs font-semibold text-neutral-600">
                    <span className="inline-flex items-center gap-1">
                      <Tag className="w-3 h-3" /> ₹{sp.dynamic_price} ({sp.target_quantity} units)
                    </span>
                    {sp.allergen_warnings.length > 0 && (
                      <span className="text-[11px] text-amber-800 bg-amber-50 px-2 py-0.5 rounded-full">
                        Allergens: {sp.allergen_warnings.join(', ')}
                      </span>
                    )}
                  </div>
                  <div className="mt-3 pt-2 border-t border-neutral-100 flex justify-end">
                    <button
                      type="button"
                      onClick={() => onEscalateSpecial(sp.batch_id, sp.id)}
                      className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl bg-neutral-900 text-white text-xs font-bold hover:bg-neutral-700 transition-colors"
                    >
                      Escalate Unsold <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Column 3: Auto-Listed on ResQMeal (NGO Rescue) */}
        <div className="rounded-2xl bg-neutral-50 border border-neutral-200 p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-xs font-black uppercase tracking-wider text-[#05944F]">
              3. Auto-Listed on ResQMeal
            </h3>
            <span className="px-2 py-0.5 rounded-full bg-[#E8F8EE] text-[#05944F] text-xs font-black">
              {rescueEscalations.length}
            </span>
          </div>

          <div className="space-y-3">
            {rescueEscalations.length === 0 ? (
              <p className="text-xs text-neutral-500 py-4 text-center">
                No batches escalated to NGO rescue yet.
              </p>
            ) : (
              rescueEscalations.map((esc) => {
                const batch = batchById.get(esc.batch_id);
                return (
                  <div key={esc.id} className="bg-white rounded-xl p-3.5 border border-neutral-200 shadow-sm">
                    <div className="flex items-start justify-between gap-2">
                      <h4 className="text-sm font-extrabold text-black">
                        {batch ? batch.item_name : `Batch #${esc.batch_id}`}
                      </h4>
                      {esc.safety_check_passed ? (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-[#E8F8EE] text-[#05944F] text-[10px] font-black shrink-0">
                          <ShieldCheck className="w-3 h-3" /> {esc.status}
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-rose-100 text-rose-800 text-[10px] font-black shrink-0">
                          <ShieldAlert className="w-3 h-3" /> {esc.status}
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-neutral-600 mt-1.5">{esc.safety_notes}</p>
                    <div className="flex flex-wrap gap-1.5 mt-2">
                      {esc.safety_rag_citations.map((cite) => (
                        <button
                          key={cite}
                          type="button"
                          onClick={() => setSelectedCitation((prev) => (prev === cite ? null : cite))}
                          className="px-2 py-0.5 rounded-md bg-neutral-100 dark:bg-neutral-800 hover:bg-black hover:text-white dark:hover:bg-[#06C167] dark:hover:text-black text-neutral-700 dark:text-neutral-300 text-[10px] font-bold transition-colors"
                          title="Inspect FSSAI RAG rule"
                        >
                          {cite}
                        </button>
                      ))}
                    </div>
                    {selectedCitation && esc.safety_rag_citations.includes(selectedCitation) && (
                      <div className="mt-2 p-2.5 rounded-lg bg-neutral-50 dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-700 text-[11px] text-neutral-700 dark:text-neutral-300">
                        <strong className="text-black dark:text-white">{selectedCitation}:</strong>{' '}
                        {RAG_RULE_DESCRIPTIONS[selectedCitation] || 'Verified via ShelfLife Food-Safety RAG knowledge base.'}
                      </div>
                    )}
                    {esc.food_listing_id && (
                      <div className="mt-2 pt-2 border-t border-neutral-100 text-[11px] font-bold text-[#05944F]">
                        Donation Listing #{esc.food_listing_id} • {esc.escalated_quantity} units available for NGOs
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
