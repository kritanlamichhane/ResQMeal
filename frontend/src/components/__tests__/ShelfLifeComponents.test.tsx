import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { SpoilageRadar } from '@/components/shelflife/SpoilageRadar';
import { LifecyclePipeline } from '@/components/shelflife/LifecyclePipeline';
import { FoodCard } from '@/components/FoodCard';
import { FlashSpecial, FoodListing, InventoryBatch } from '@/types';

const nowIso = new Date().toISOString();
const hoursFromNow = (h: number) => new Date(Date.now() + h * 3600000).toISOString();

const mockBatches: InventoryBatch[] = [
  {
    id: 1,
    provider_id: 1,
    item_name: 'Sourdough Loaves',
    sku_code: 'BAK-01',
    category: 'BAKERY',
    quantity_initial: 20,
    quantity_remaining: 14,
    unit: 'loaves',
    unit_cost: 60,
    retail_price: 220,
    prepared_at: nowIso,
    expires_at: hoursFromNow(8),
    storage_temp_c: 20,
    allergens: ['gluten'],
    spoilage_risk_score: 0.85,
    predicted_unsold_units: 9,
    lifecycle_stage: 'AT_RISK_48H',
    created_at: nowIso,
  },
  {
    id: 2,
    provider_id: 1,
    item_name: 'Paneer Tikka Masala',
    sku_code: 'MEA-01',
    category: 'MEALS',
    quantity_initial: 30,
    quantity_remaining: 20,
    unit: 'portions',
    unit_cost: 90,
    retail_price: 280,
    prepared_at: nowIso,
    expires_at: hoursFromNow(30),
    storage_temp_c: 3.5,
    allergens: ['dairy'],
    spoilage_risk_score: 0.62,
    predicted_unsold_units: 10,
    lifecycle_stage: 'AT_RISK_48H',
    created_at: nowIso,
  },
];

describe('SpoilageRadar', () => {
  it('filters batches by risk tier and category', () => {
    render(
      <SpoilageRadar
        batches={mockBatches}
        busyBatchId={null}
        onGenerateSpecial={vi.fn()}
        onEscalateBatch={vi.fn()}
      />
    );

    expect(screen.getByText('Sourdough Loaves')).toBeInTheDocument();
    expect(screen.getByText('Paneer Tikka Masala')).toBeInTheDocument();

    // Filter to Critical (<=12h)
    fireEvent.click(screen.getByRole('button', { name: /Critical/i }));
    expect(screen.getByText('Sourdough Loaves')).toBeInTheDocument();
    expect(screen.queryByText('Paneer Tikka Masala')).not.toBeInTheDocument();

    // Reset to All and filter by MEALS category
    fireEvent.click(screen.getByRole('button', { name: /All Batches/i }));
    fireEvent.change(screen.getByLabelText('Filter by category'), { target: { value: 'MEALS' } });
    expect(screen.queryByText('Sourdough Loaves')).not.toBeInTheDocument();
    expect(screen.getByText('Paneer Tikka Masala')).toBeInTheDocument();
  });
});

describe('LifecyclePipeline', () => {
  it('submits custom price when approving a Draft Flash Special', () => {
    const onApprove = vi.fn();
    const draftSpecial: FlashSpecial = {
      id: 99,
      batch_id: 2,
      provider_id: 1,
      special_title: 'Flash Special: Paneer Tikka Masala (30% Off)',
      promotional_copy: 'Limited evening special!',
      allergen_warnings: ['dairy'],
      original_price: 280,
      dynamic_price: 196,
      discount_percentage: 30,
      target_quantity: 10,
      units_sold: 0,
      status: 'DRAFT',
      valid_until: hoursFromNow(24),
      created_at: nowIso,
    };

    render(
      <LifecyclePipeline
        batches={mockBatches}
        flashSpecials={[draftSpecial]}
        rescueEscalations={[]}
        onApproveSpecial={onApprove}
        onEscalateSpecial={vi.fn()}
      />
    );

    const priceInput = screen.getByLabelText(`Custom price for ${draftSpecial.special_title}`);
    fireEvent.change(priceInput, { target: { value: '180' } });
    fireEvent.click(screen.getByRole('button', { name: /Approve & Publish/i }));

    expect(onApprove).toHaveBeenCalledWith(99, 180);
  });
});

describe('FoodCard', () => {
  it('renders Flash Special badge for SALE and Free Rescue for DONATION', () => {
    const baseListing: FoodListing = {
      id: 10,
      provider_id: 1,
      title: 'Flash Special: Artisan Croissants (35% Off)',
      category: 'BAKERY',
      quantity: 10,
      remaining_quantity: 6,
      unit: 'pieces',
      original_price: 140,
      surplus_price: 91,
      listing_type: 'SALE',
      is_vegetarian: true,
      expiry_time: hoursFromNow(12),
      pickup_start_time: nowIso,
      pickup_end_time: hoursFromNow(10),
      latitude: 12.97,
      longitude: 77.64,
      status: 'ACTIVE',
      created_at: nowIso,
      updated_at: nowIso,
    };

    const { rerender } = render(<FoodCard listing={baseListing} onReserve={vi.fn()} />);
    expect(screen.getByText('35% OFF')).toBeInTheDocument();
    expect(screen.getByText(/Flash •/i)).toBeInTheDocument();

    rerender(
      <FoodCard
        listing={{ ...baseListing, title: '[NGO Rescue] Sourdough', listing_type: 'DONATION', surplus_price: 0 }}
        onReserve={vi.fn()}
      />
    );
    expect(screen.getByText('Free Rescue')).toBeInTheDocument();
  });
});
