'use client';

import React, { useState, useEffect, useRef } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { FoodListing, PlatformMetrics } from '@/types';
import { FoodCard } from '@/components/FoodCard';
import { ReservationModal } from '@/components/ReservationModal';
import { ScrollReveal } from '@/components/ScrollReveal';
import { BANGALORE_NEIGHBORHOODS, NeighborhoodLocation, resolveNeighborhood } from '@/lib/neighborhoods';
import {
  ArrowRight,
  MapPin,
  ChevronDown,
  Check,
  Search,
  Sparkles,
  HeartHandshake,
  Utensils,
  Store,
} from 'lucide-react';

const DEMO_FALLBACK_LISTINGS: FoodListing[] = [
  {
    id: 901,
    provider_id: 1,
    title: 'Flash Special: Artisan Butter Croissants (35% Off)',
    description: 'Freshly baked French butter croissants. Re-crisp at 180C for 3 mins.',
    category: 'BAKERY',
    quantity: 20,
    remaining_quantity: 12,
    unit: 'pieces',
    original_price: 140,
    surplus_price: 91,
    listing_type: 'SALE',
    image_url: 'https://images.unsplash.com/photo-1555507036-ab1f4038808a?w=700',
    is_vegetarian: true,
    expiry_time: new Date(Date.now() + 18 * 3600000).toISOString(),
    pickup_start_time: new Date().toISOString(),
    pickup_end_time: new Date(Date.now() + 10 * 3600000).toISOString(),
    latitude: 12.9784,
    longitude: 77.6408,
    status: 'ACTIVE',
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
    provider: {
      id: 1,
      business_name: 'Artisan Crust & Pastry Bar',
      business_type: 'Bakery',
      address: '100 Feet Road, Indiranagar',
      city: 'Bangalore',
      latitude: 12.9784,
      longitude: 77.6408,
    },
    distance_km: 1.4,
  },
  {
    id: 902,
    provider_id: 2,
    title: 'Flash Special: Paneer Tikka Masala Bowl (30% Off)',
    description: 'Slow-cooked cottage cheese in aromatic gravy with jeera rice.',
    category: 'MEALS',
    quantity: 15,
    remaining_quantity: 8,
    unit: 'portions',
    original_price: 280,
    surplus_price: 196,
    listing_type: 'SALE',
    image_url: 'https://images.unsplash.com/photo-1565557623262-b51c2513a641?w=700',
    is_vegetarian: true,
    expiry_time: new Date(Date.now() + 14 * 3600000).toISOString(),
    pickup_start_time: new Date().toISOString(),
    pickup_end_time: new Date(Date.now() + 8 * 3600000).toISOString(),
    latitude: 12.9352,
    longitude: 77.6245,
    status: 'ACTIVE',
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
    provider: {
      id: 2,
      business_name: 'Royal Spice Grand Kitchen',
      business_type: 'Restaurant',
      address: '80 Feet Road, Koramangala',
      city: 'Bangalore',
      latitude: 12.9352,
      longitude: 77.6245,
    },
    distance_km: 2.8,
  },
  {
    id: 903,
    provider_id: 1,
    title: '[NGO Rescue] Sourdough Country Loaves',
    description: 'FSSAI Safety Verified (FSSAI-BAK-01). Ambient baked goods ready for shelter pickup.',
    category: 'BAKERY',
    quantity: 18,
    remaining_quantity: 18,
    unit: 'loaves',
    original_price: 220,
    surplus_price: 0,
    listing_type: 'DONATION',
    image_url: 'https://images.unsplash.com/photo-1509440159596-0249088772ff?w=700',
    is_vegetarian: true,
    expiry_time: new Date(Date.now() + 9 * 3600000).toISOString(),
    pickup_start_time: new Date().toISOString(),
    pickup_end_time: new Date(Date.now() + 7 * 3600000).toISOString(),
    latitude: 12.9784,
    longitude: 77.6408,
    status: 'ACTIVE',
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
    provider: {
      id: 1,
      business_name: 'Artisan Crust & Pastry Bar',
      business_type: 'Bakery',
      address: '100 Feet Road, Indiranagar',
      city: 'Bangalore',
      latitude: 12.9784,
      longitude: 77.6408,
    },
    distance_km: 1.4,
  },
];

export default function HomePage() {
  const router = useRouter();
  const dropdownRef = useRef<HTMLDivElement>(null);

  const [metrics, setMetrics] = useState<PlatformMetrics | null>(null);
  const [backendOffline, setBackendOffline] = useState(false);
  const [featuredListings, setFeaturedListings] = useState<FoodListing[]>([]);
  const [selectedListing, setSelectedListing] = useState<FoodListing | null>(null);
  const [activeTab, setActiveTab] = useState<'consumer' | 'provider' | 'ngo'>('consumer');

  // Neighborhood search state
  const [selectedLocation, setSelectedLocation] = useState('Bangalore Central');
  const [selectedCoords, setSelectedCoords] = useState({ lat: 12.9716, lng: 77.5946 });
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);

  const loadListingsForCoords = (lat: number, lng: number) => {
    api.getNearbyListings(lat, lng, 15)
      .then((items) => {
        if (items && items.length > 0) {
          setFeaturedListings(items.slice(0, 3));
        } else {
          return api.getListings({ size: 3 }).then((d) => {
            setFeaturedListings(d.items?.length ? d.items : DEMO_FALLBACK_LISTINGS);
          });
        }
      })
      .catch(() => {
        api.getListings({ size: 3 })
          .then((d) => setFeaturedListings(d.items?.length ? d.items : DEMO_FALLBACK_LISTINGS))
          .catch(() => setFeaturedListings(DEMO_FALLBACK_LISTINGS));
      });
  };

  useEffect(() => {
    api.getPlatformMetrics()
      .then((m) => {
        setMetrics(m);
        setBackendOffline(false);
      })
      .catch(() => setBackendOffline(true));

    loadListingsForCoords(selectedCoords.lat, selectedCoords.lng);

    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsDropdownOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleSelectPlace = (place: NeighborhoodLocation) => {
    setSelectedLocation(place.name);
    setSelectedCoords({ lat: place.lat, lng: place.lng });
    setIsDropdownOpen(false);
    loadListingsForCoords(place.lat, place.lng);
  };

  const handleLocationSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const matched = resolveNeighborhood(selectedLocation);
    router.push(
      `/consumer/dashboard?location=${encodeURIComponent(selectedLocation)}&lat=${matched.lat}&lng=${matched.lng}`
    );
  };

  return (
    <div className="flex flex-col min-h-screen font-sans bg-white dark:bg-[#0A0A0A] text-black dark:text-white transition-colors">
      {backendOffline && (
        <div className="bg-neutral-900 text-neutral-300 text-xs font-medium px-4 py-2 text-center border-b border-neutral-800 flex items-center justify-center gap-3">
          <span>Backend API is offline — showing demo preview. Start FastAPI on port 8000 for live data.</span>
          <button
            type="button"
            onClick={() => setBackendOffline(false)}
            className="text-white underline font-bold"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* 1. Uber Editorial Dark Hero */}
      <section className="bg-black text-white pt-16 pb-20 lg:pt-24 lg:pb-28">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            <div className="lg:col-span-7">
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#06C167] mb-4">
                ResQMeal &times; ShelfLife AI
              </p>
              <h1 className="text-4xl sm:text-6xl lg:text-[64px] font-black tracking-tighter leading-[1.03] text-white mb-6">
                Rethink how kitchens handle surplus.
              </h1>
              <p className="text-base sm:text-lg text-neutral-300 max-w-xl font-normal leading-relaxed mb-8">
                A unified food waste prevention and rescue platform—helping kitchens sell at-risk inventory early and auto-donate unsold meals to local shelters.
              </p>

              {/* Minimal Underline Role Switcher (Uber Editorial Style) */}
              <div
                role="tablist"
                aria-label="Select platform experience"
                className="flex items-center gap-6 border-b border-neutral-800 mb-7"
              >
                {[
                  { id: 'consumer' as const, label: 'Order Food', icon: Utensils },
                  { id: 'provider' as const, label: 'For Kitchens', icon: Store },
                  { id: 'ngo' as const, label: 'For Relief NGOs', icon: HeartHandshake },
                ].map((tab) => {
                  const Icon = tab.icon;
                  const active = activeTab === tab.id;
                  return (
                    <button
                      key={tab.id}
                      type="button"
                      role="tab"
                      aria-selected={active}
                      onClick={() => setActiveTab(tab.id)}
                      className={`pb-3.5 text-sm font-bold flex items-center gap-2 border-b-2 transition-colors ${
                        active
                          ? 'border-white text-white'
                          : 'border-transparent text-neutral-400 hover:text-white'
                      }`}
                    >
                      <Icon className={`w-4 h-4 ${active ? 'text-[#06C167]' : ''}`} />
                      {tab.label}
                    </button>
                  );
                })}
              </div>

              {/* Dynamic Action Area */}
              {activeTab === 'consumer' && (
                <div className="max-w-xl" ref={dropdownRef}>
                  <form
                    onSubmit={handleLocationSubmit}
                    className="flex flex-col sm:flex-row bg-white rounded-xl p-1.5 shadow-2xl"
                  >
                    <div className="relative flex-1 flex items-center gap-3 px-3.5 py-2.5">
                      <Search className="w-4 h-4 text-neutral-500 shrink-0" />
                      <input
                        type="text"
                        value={selectedLocation}
                        onChange={(e) => {
                          setSelectedLocation(e.target.value);
                          setIsDropdownOpen(true);
                        }}
                        onFocus={() => setIsDropdownOpen(true)}
                        placeholder="Search neighborhood (e.g. Indiranagar)"
                        className="w-full bg-transparent text-sm font-semibold text-black placeholder-neutral-400 focus:outline-none"
                      />
                      <button
                        type="button"
                        onClick={() => setIsDropdownOpen(!isDropdownOpen)}
                        className="p-1 text-neutral-400 hover:text-black"
                        aria-label="Toggle neighborhood list"
                      >
                        <ChevronDown
                          className={`w-4 h-4 transition-transform ${isDropdownOpen ? 'rotate-180 text-black' : ''}`}
                        />
                      </button>

                      {isDropdownOpen && (
                        <div className="absolute top-full left-0 right-0 mt-3 bg-white rounded-xl border border-neutral-200 shadow-2xl z-40 overflow-hidden divide-y divide-neutral-100">
                          <div className="px-4 py-2 bg-neutral-50 text-[10px] font-black uppercase tracking-wider text-neutral-400">
                            Pickup Zones
                          </div>
                          <div className="max-h-56 overflow-y-auto">
                            {BANGALORE_NEIGHBORHOODS.map((place) => {
                              const isSelected =
                                selectedLocation.toLowerCase() === place.name.toLowerCase();
                              return (
                                <button
                                  key={place.id}
                                  type="button"
                                  onClick={() => handleSelectPlace(place)}
                                  className="w-full px-4 py-3 flex items-center justify-between text-left hover:bg-neutral-50 transition-colors"
                                >
                                  <div className="flex items-center gap-3">
                                    <MapPin className="w-4 h-4 text-neutral-500" />
                                    <div>
                                      <div className="text-xs font-bold text-black">{place.name}</div>
                                      <div className="text-[11px] text-neutral-500">{place.landmark}</div>
                                    </div>
                                  </div>
                                  {isSelected && <Check className="w-4 h-4 text-[#06C167] stroke-[3]" />}
                                </button>
                              );
                            })}
                          </div>
                        </div>
                      )}
                    </div>

                    <button
                      type="submit"
                      className="px-6 py-3 bg-black hover:bg-neutral-800 text-white font-bold rounded-lg text-sm transition-colors flex items-center justify-center gap-2 shrink-0"
                    >
                      Find Surplus <ArrowRight className="w-4 h-4" />
                    </button>
                  </form>

                  <div className="flex flex-wrap items-center gap-3 mt-4 text-xs text-neutral-400">
                    <span className="font-semibold">Popular:</span>
                    {BANGALORE_NEIGHBORHOODS.slice(0, 4).map((place) => (
                      <button
                        key={place.id}
                        type="button"
                        onClick={() => handleSelectPlace(place)}
                        className={`hover:text-white transition-colors font-medium ${
                          selectedLocation.toLowerCase() === place.name.toLowerCase()
                            ? 'text-white underline underline-offset-4'
                            : ''
                        }`}
                      >
                        {place.label}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {activeTab === 'provider' && (
                <div className="flex flex-wrap items-center gap-4">
                  <Link
                    href="/provider/shelflife"
                    className="px-6 py-3.5 bg-white text-black hover:bg-neutral-200 font-bold rounded-lg text-sm transition-colors inline-flex items-center gap-2"
                  >
                    <Sparkles className="w-4 h-4 text-[#05944F]" />
                    Open ShelfLife AI
                    <ArrowRight className="w-4 h-4" />
                  </Link>
                  <Link
                    href="/provider/create-listing"
                    className="px-6 py-3.5 bg-neutral-900 text-white border border-neutral-700 hover:border-white font-bold rounded-lg text-sm transition-colors"
                  >
                    Add Surplus Listing
                  </Link>
                </div>
              )}

              {activeTab === 'ngo' && (
                <div className="flex flex-wrap items-center gap-4">
                  <Link
                    href="/ngo/dashboard"
                    className="px-6 py-3.5 bg-white text-black hover:bg-neutral-200 font-bold rounded-lg text-sm transition-colors inline-flex items-center gap-2"
                  >
                    <HeartHandshake className="w-4 h-4 text-[#05944F]" />
                    Open Relief Portal
                    <ArrowRight className="w-4 h-4" />
                  </Link>
                </div>
              )}
            </div>

            {/* Right Clean Editorial Visual */}
            <div className="lg:col-span-5 relative">
              <div
                aria-hidden="true"
                className="absolute -inset-4 rounded-3xl bg-gradient-to-tr from-[#06C167]/20 via-transparent to-white/5 blur-2xl pointer-events-none"
              />
              <div className="relative rounded-2xl overflow-hidden aspect-[4/3] bg-neutral-900 border border-neutral-800 shadow-2xl group">
                <img
                  src="https://images.unsplash.com/photo-1555507036-ab1f4038808a?w=1000"
                  alt="Freshly baked artisan surplus"
                  className="w-full h-full object-cover opacity-90 group-hover:scale-105 transition-transform duration-700"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/15 to-transparent" />
                <div className="absolute top-4 right-4 px-3 py-1.5 rounded-full bg-black/75 backdrop-blur-md border border-neutral-700 flex items-center gap-2 text-[11px] font-bold text-white">
                  <span className="w-2 h-2 rounded-full bg-[#06C167] animate-pulse" />
                  Live AI Triage
                </div>
                <div className="absolute bottom-5 left-5 right-5 flex items-end justify-between text-white">
                  <div>
                    <div className="text-[11px] font-bold uppercase tracking-wider text-[#06C167]">
                      Two-Stage Lifecycle
                    </div>
                    <div className="text-base font-bold mt-0.5">
                      Flash Specials at 48h &rarr; NGO Rescue at 12h
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 2. Explore by Role (Uber Careers "Teams" Grid Style) */}
      <section className="py-20 bg-white dark:bg-[#0A0A0A] border-b border-neutral-200 dark:border-neutral-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <ScrollReveal>
            <div className="max-w-2xl mb-12">
              <h2 className="text-3xl sm:text-4xl font-black tracking-tight text-black dark:text-white">
                Built for every part of the food chain
              </h2>
              <p className="text-sm sm:text-base text-neutral-600 dark:text-neutral-400 mt-3 font-normal">
                Whether you are picking up dinner, managing a commercial kitchen, or coordinating shelter meals, every workflow connects seamlessly.
              </p>
            </div>
          </ScrollReveal>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {[
              {
                title: 'Consumers',
                desc: 'Reserve freshly prepared Flash Specials from nearby bakeries and restaurants at up to 70% off.',
                href: '/consumer/dashboard',
                cta: 'Browse local surplus',
                img: 'https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=700',
              },
              {
                title: 'Commercial Kitchens',
                desc: 'Spot slow-moving batches 48 hours ahead with Spoilage Radar and launch dynamic specials in one click.',
                href: '/provider/shelflife',
                cta: 'Launch ShelfLife AI',
                img: 'https://images.unsplash.com/photo-1556910103-1c02745aae4d?w=700',
              },
              {
                title: 'Relief NGOs',
                desc: 'Claim FSSAI-verified surplus donations automatically matched to your shelter capacity and location.',
                href: '/ngo/dashboard',
                cta: 'Go to Relief Portal',
                img: 'https://images.unsplash.com/photo-1593113598332-cd288d649433?w=700',
              },
            ].map((card, idx) => (
              <ScrollReveal key={card.title} delayMs={idx * 110}>
                <Link
                  href={card.href}
                  className="group block"
                >
                  <div className="rounded-xl overflow-hidden aspect-[16/10] bg-neutral-100 dark:bg-neutral-900 mb-4 border border-transparent dark:border-neutral-800">
                    <img
                      src={card.img}
                      alt={card.title}
                      className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
                    />
                  </div>
                  <h3 className="text-xl font-black text-black dark:text-white tracking-tight">{card.title}</h3>
                  <p className="text-sm text-neutral-600 dark:text-neutral-400 mt-1.5 leading-relaxed">{card.desc}</p>
                  <span className="inline-flex items-center gap-1.5 text-sm font-bold text-black dark:text-white mt-4 border-b border-black dark:border-[#06C167] pb-0.5 group-hover:gap-2.5 transition-all">
                    {card.cta} <ArrowRight className="w-4 h-4 text-[#06C167]" />
                  </span>
                </Link>
              </ScrollReveal>
            ))}
          </div>
        </div>
      </section>

      {/* 3. Two-Stage Lifecycle (Uber Editorial Split List) */}
      <section className="py-20 bg-[#F6F6F6] dark:bg-[#111111] border-b border-neutral-200 dark:border-neutral-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12">
            <ScrollReveal className="lg:col-span-5">
              <p className="text-xs font-bold uppercase tracking-widest text-neutral-500 dark:text-neutral-400 mb-3">
                Two-Stage Lifecycle
              </p>
              <h2 className="text-3xl sm:text-4xl font-black tracking-tight text-black dark:text-white leading-tight">
                Prevent waste early. Rescue what remains.
              </h2>
              <p className="text-sm text-neutral-600 dark:text-neutral-400 mt-4 leading-relaxed max-w-md">
                Instead of waiting until closing time, ShelfLife acts 48 hours ahead and seamlessly hands off remaining stock to ResQMeal.
              </p>
            </ScrollReveal>

            <div className="lg:col-span-7 divide-y divide-neutral-300 dark:divide-neutral-800 border-t border-b border-neutral-300 dark:border-neutral-800">
              <ScrollReveal delayMs={100}>
                <div className="py-7 flex flex-col sm:flex-row sm:items-start gap-4 sm:gap-8">
                  <span className="text-xs font-black tracking-widest text-neutral-400 uppercase pt-1 shrink-0">
                    Stage 01 &bull; 48h Out
                  </span>
                  <div>
                    <h3 className="text-xl font-black text-black dark:text-white">Preventive Flash Specials</h3>
                    <p className="text-sm text-neutral-600 dark:text-neutral-400 mt-1.5 leading-relaxed">
                      Spoilage forecasting flags at-risk batches early and pairs them with recipe ideas, allergen tags, and margin-safe dynamic pricing.
                    </p>
                  </div>
                </div>
              </ScrollReveal>

              <ScrollReveal delayMs={200}>
                <div className="py-7 flex flex-col sm:flex-row sm:items-start gap-4 sm:gap-8">
                  <span className="text-xs font-black tracking-widest text-[#06C167] uppercase pt-1 shrink-0">
                    Stage 02 &bull; 6–12h Out
                  </span>
                  <div>
                    <h3 className="text-xl font-black text-black dark:text-white">Automated Shelter Rescue</h3>
                    <p className="text-sm text-neutral-600 dark:text-neutral-400 mt-1.5 leading-relaxed">
                      Unsold specials or critically expiring batches are verified against FSSAI cold-chain rules and auto-listed for nearby NGOs.
                    </p>
                  </div>
                </div>
              </ScrollReveal>
            </div>
          </div>
        </div>
      </section>

      {/* 4. Platform Impact Numbers */}
      <section className="py-16 bg-white dark:bg-[#0A0A0A] border-b border-neutral-200 dark:border-neutral-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <ScrollReveal>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-8">
              <div className="border-t-2 border-black dark:border-neutral-700 pt-4">
                <div className="text-3xl sm:text-4xl font-black text-black dark:text-white tracking-tight">
                  {metrics?.total_meals_rescued || 1250}+
                </div>
                <div className="text-xs font-bold text-neutral-500 dark:text-neutral-400 uppercase tracking-wider mt-1">
                  Meals Rescued
                </div>
              </div>
              <div className="border-t-2 border-black dark:border-neutral-700 pt-4">
                <div className="text-3xl sm:text-4xl font-black text-black dark:text-white tracking-tight">
                  {metrics?.total_food_weight_kg || 560} kg
                </div>
                <div className="text-xs font-bold text-neutral-500 dark:text-neutral-400 uppercase tracking-wider mt-1">
                  Food Diverted
                </div>
              </div>
              <div className="border-t-2 border-black dark:border-neutral-700 pt-4">
                <div className="text-3xl sm:text-4xl font-black text-black dark:text-white tracking-tight">
                  ₹{metrics?.total_money_saved_consumers || 185000}
                </div>
                <div className="text-xs font-bold text-neutral-500 dark:text-neutral-400 uppercase tracking-wider mt-1">
                  Consumer Savings
                </div>
              </div>
              <div className="border-t-2 border-[#06C167] pt-4">
                <div className="text-3xl sm:text-4xl font-black text-[#06C167] tracking-tight">
                  {metrics?.pickup_completion_rate_pct || 98.5}%
                </div>
                <div className="text-xs font-bold text-neutral-500 dark:text-neutral-400 uppercase tracking-wider mt-1">
                  Fulfillment Rate
                </div>
              </div>
            </div>
          </ScrollReveal>
        </div>
      </section>

      {/* 5. Featured Surplus Listings */}
      <section className="py-20 bg-white dark:bg-[#0A0A0A]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <ScrollReveal>
            <div className="flex justify-between items-end mb-10">
              <div>
                <span className="text-xs font-bold uppercase tracking-widest text-[#06C167]">
                  Live Marketplace
                </span>
                <h2 className="text-3xl sm:text-4xl font-black text-black dark:text-white tracking-tight mt-1">
                  Surplus near {selectedLocation}
                </h2>
              </div>

              <Link
                href={`/consumer/dashboard?location=${encodeURIComponent(selectedLocation)}&lat=${selectedCoords.lat}&lng=${selectedCoords.lng}`}
                className="hidden sm:inline-flex items-center gap-1.5 text-sm font-bold text-black dark:text-white border-b border-black dark:border-[#06C167] pb-0.5"
              >
                See all listings <ArrowRight className="w-4 h-4 text-[#06C167]" />
              </Link>
            </div>
          </ScrollReveal>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {featuredListings.map((listing, idx) => (
              <ScrollReveal key={listing.id} delayMs={idx * 100}>
                <FoodCard
                  listing={listing}
                  onReserve={(l) => setSelectedListing(l)}
                />
              </ScrollReveal>
            ))}
          </div>

          <div className="mt-8 text-center sm:hidden">
            <Link
              href="/consumer/dashboard"
              className="inline-flex px-6 py-3 bg-neutral-100 rounded-lg text-xs font-bold text-black"
            >
              View All Listings
            </Link>
          </div>
        </div>
      </section>

      <ReservationModal
        listing={selectedListing}
        onClose={() => setSelectedListing(null)}
        onSuccess={() => {
          api.getListings({ size: 3 })
            .then((d) => setFeaturedListings(d.items?.length ? d.items : DEMO_FALLBACK_LISTINGS))
            .catch(() => setFeaturedListings(DEMO_FALLBACK_LISTINGS));
        }}
      />
    </div>
  );
}
