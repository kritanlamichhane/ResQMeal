'use client';

import React, { useState, useEffect, useRef } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { FoodListing, PlatformMetrics } from '@/types';
import { FoodCard } from '@/components/FoodCard';
import { ReservationModal } from '@/components/ReservationModal';
import { 
  ArrowRight, ShieldCheck, Zap, Utensils, 
  Leaf, HeartHandshake, Store, TrendingUp, Lock, MapPin, Search, ChevronDown, Check, Sparkles, BrainCircuit
} from 'lucide-react';
import { BANGALORE_NEIGHBORHOODS, NeighborhoodLocation, resolveNeighborhood } from '@/lib/neighborhoods';

export default function HomePage() {
  const router = useRouter();
  const dropdownRef = useRef<HTMLDivElement>(null);

  const [metrics, setMetrics] = useState<PlatformMetrics | null>(null);
  const [backendOffline, setBackendOffline] = useState(false);
  const [featuredListings, setFeaturedListings] = useState<FoodListing[]>([]);
  const [selectedListing, setSelectedListing] = useState<FoodListing | null>(null);
  const [activeTab, setActiveTab] = useState<'consumer' | 'provider' | 'ngo'>('consumer');

  // Interactive Place Selection State
  const [selectedLocation, setSelectedLocation] = useState('Bangalore Central');
  const [selectedCoords, setSelectedCoords] = useState({ lat: 12.9716, lng: 77.5946 });
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);

  const loadListingsForCoords = (lat: number, lng: number) => {
    api.getNearbyListings(lat, lng, 15)
      .then((items) => {
        if (items && items.length > 0) {
          setFeaturedListings(items.slice(0, 3));
        } else {
          api.getListings({ size: 3 }).then((d) => setFeaturedListings(d.items || []));
        }
      })
      .catch(() => {
        api.getListings({ size: 3 }).then((d) => setFeaturedListings(d.items || []));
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
    <div className="flex flex-col min-h-screen font-sans bg-white text-black">
      {backendOffline && (
        <div className="bg-neutral-900 text-neutral-200 text-xs font-semibold px-4 py-2 text-center border-b border-neutral-800 flex items-center justify-center gap-3">
          <span>Backend API is currently offline — showing cached demo preview. Start FastAPI on port 8000 for live data.</span>
          <button
            type="button"
            onClick={() => setBackendOffline(false)}
            className="text-white underline font-bold"
          >
            Dismiss
          </button>
        </div>
      )}
      
      {/* 1. Hero Section (Uber Website Style) */}
      <section className="relative bg-white pt-10 pb-20 border-b border-neutral-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            
            {/* Left Content Column */}
            <div className="lg:col-span-7">
              <p className="text-xs sm:text-sm font-semibold text-neutral-500 mb-4">
                A unified food waste prevention and surplus rescue platform—helping kitchens sell at-risk inventory early and auto-donate unsold meals to local shelters.
              </p>

              {/* Interactive 3-Card Role Journey Selector */}
              <div
                role="tablist"
                aria-label="Choose your ResQMeal role"
                className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 mb-8"
              >
                {[
                  {
                    id: 'consumer' as const,
                    step: '01',
                    title: 'Order Food',
                    subtitle: 'Flash deals up to 70% off',
                    icon: Utensils,
                  },
                  {
                    id: 'provider' as const,
                    step: '02',
                    title: 'For Kitchens',
                    subtitle: '48h AI spoilage radar',
                    icon: Store,
                  },
                  {
                    id: 'ngo' as const,
                    step: '03',
                    title: 'For Relief NGOs',
                    subtitle: 'Verified free donations',
                    icon: HeartHandshake,
                  },
                ].map((item) => {
                  const Icon = item.icon;
                  const isActive = activeTab === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      role="tab"
                      aria-selected={isActive}
                      onClick={() => setActiveTab(item.id)}
                      className={`group text-left p-3.5 rounded-2xl border transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-black ${
                        isActive
                          ? 'bg-black text-white border-black shadow-md'
                          : 'bg-neutral-50 text-black border-neutral-200 hover:border-black hover:bg-white'
                      }`}
                    >
                      <div className="flex items-center justify-between mb-2">
                        <span
                          className={`text-[10px] font-black tracking-widest uppercase ${
                            isActive ? 'text-[#06C167]' : 'text-neutral-400'
                          }`}
                        >
                          {item.step}
                        </span>
                        <Icon
                          className={`w-4 h-4 ${
                            isActive ? 'text-[#06C167]' : 'text-neutral-500 group-hover:text-black'
                          }`}
                        />
                      </div>
                      <div className="text-xs font-extrabold leading-tight">{item.title}</div>
                      <div
                        className={`text-[11px] font-medium mt-0.5 leading-snug ${
                          isActive ? 'text-neutral-300' : 'text-neutral-500'
                        }`}
                      >
                        {item.subtitle}
                      </div>
                    </button>
                  );
                })}
              </div>

              {/* Dynamic Headline Based on Uber Tab */}
              {activeTab === 'consumer' && (
                <div className="animate-in fade-in duration-200">
                  <h1 className="text-4xl sm:text-6xl font-black tracking-tight text-black leading-[1.08] mb-6">
                    Order surplus food.<br />
                    Save up to <span className="text-[#06C167]">70%</span>.
                  </h1>
                  <p className="text-base sm:text-lg text-neutral-600 max-w-xl font-medium leading-relaxed mb-8">
                    Discover freshly prepared meals, pastries, and produce from top restaurants and bakeries near you before closing time.
                  </p>
                  
                  {/* Uber Style Location Search Bar with Neighborhood Selection */}
                  <div className="relative max-w-xl mb-6" ref={dropdownRef}>
                    <form onSubmit={handleLocationSubmit} className="flex flex-col sm:flex-row gap-3">
                      <div className="relative flex-1 flex items-center gap-3 px-4 py-3.5 bg-neutral-100 rounded-2xl border border-neutral-200 focus-within:border-black focus-within:bg-white transition-all">
                        <MapPin className="w-5 h-5 text-black flex-shrink-0" />
                        <input
                          type="text"
                          value={selectedLocation}
                          onChange={(e) => {
                            setSelectedLocation(e.target.value);
                            setIsDropdownOpen(true);
                          }}
                          onFocus={() => setIsDropdownOpen(true)}
                          placeholder="Select neighborhood (e.g. Koramangala)"
                          className="w-full bg-transparent text-sm font-semibold text-black placeholder-neutral-400 focus:outline-none"
                        />
                        <button
                          type="button"
                          onClick={() => setIsDropdownOpen(!isDropdownOpen)}
                          className="p-1 text-neutral-400 hover:text-black transition-colors"
                          title="Select neighborhood"
                        >
                          <ChevronDown className={`w-4 h-4 transition-transform duration-200 ${isDropdownOpen ? 'rotate-180 text-black' : ''}`} />
                        </button>
                      </div>

                      <button
                        type="submit"
                        className="px-7 py-3.5 bg-black hover:bg-neutral-800 text-white font-extrabold rounded-2xl text-sm transition-all flex items-center justify-center gap-2 shadow-md flex-shrink-0 active:scale-98"
                      >
                        Find Food <ArrowRight className="w-4 h-4" />
                      </button>
                    </form>

                    {/* Neighborhood Dropdown Menu */}
                    {isDropdownOpen && (
                      <div className="absolute top-full left-0 right-0 sm:right-36 mt-2 bg-white rounded-2xl border border-neutral-200 shadow-2xl z-40 overflow-hidden divide-y divide-neutral-100 animate-in fade-in slide-in-from-top-2 duration-150">
                        <div className="px-4 py-2 bg-neutral-50 text-[10px] font-black uppercase tracking-wider text-neutral-400">
                          Select Delivery / Pickup Zone
                        </div>
                        <div className="max-h-60 overflow-y-auto">
                          {BANGALORE_NEIGHBORHOODS.map((place) => {
                            const isSelected = selectedLocation.toLowerCase() === place.name.toLowerCase();
                            return (
                              <button
                                key={place.id}
                                type="button"
                                onClick={() => handleSelectPlace(place)}
                                className={`w-full px-4 py-3 flex items-center justify-between text-left hover:bg-neutral-50 transition-colors ${
                                  isSelected ? 'bg-neutral-100' : ''
                                }`}
                              >
                                <div className="flex items-center gap-3">
                                  <div className="w-8 h-8 rounded-full bg-neutral-200 flex items-center justify-center text-black">
                                    <MapPin className="w-4 h-4" />
                                  </div>
                                  <div>
                                    <div className="text-xs font-bold text-black">{place.name}</div>
                                    <div className="text-[11px] text-neutral-500 font-medium">{place.landmark}</div>
                                  </div>
                                </div>
                                {isSelected && (
                                  <Check className="w-4 h-4 text-[#06C167] stroke-[3]" />
                                )}
                              </button>
                            );
                          })}
                        </div>
                      </div>
                    )}

                    {/* Quick Select Neighborhood Chips */}
                    <div className="flex flex-wrap items-center gap-2 mt-3.5">
                      <span className="text-[11px] font-bold text-neutral-400 uppercase tracking-wider mr-1">
                        Popular:
                      </span>
                      {BANGALORE_NEIGHBORHOODS.slice(0, 4).map((place) => {
                        const isSelected = selectedLocation.toLowerCase() === place.name.toLowerCase();
                        return (
                          <button
                            key={place.id}
                            type="button"
                            onClick={() => handleSelectPlace(place)}
                            className={`px-3 py-1.5 rounded-full text-xs font-bold transition-all ${
                              isSelected
                                ? 'bg-black text-white shadow-sm'
                                : 'bg-neutral-100 hover:bg-neutral-200 text-neutral-700'
                            }`}
                          >
                            {place.label}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                </div>
              )}

              {activeTab === 'provider' && (
                <div className="animate-in fade-in duration-200">
                  <h1 className="text-4xl sm:text-6xl font-black tracking-tight text-black leading-[1.08] mb-6">
                    Predict spoilage.<br />
                    Save <span className="text-[#06C167]">revenue &amp; meals</span>.
                  </h1>
                  <p className="text-base sm:text-lg text-neutral-600 max-w-xl font-medium leading-relaxed mb-8">
                    Catch at-risk inventory 48h early with XGBoost &amp; Flash Specials, then auto-escalate unsold batches to verified NGOs via Food-Safety RAG.
                  </p>
                  <div className="flex flex-wrap gap-3">
                    <Link
                      href="/provider/shelflife"
                      className="px-7 py-3.5 bg-black hover:bg-neutral-800 text-white font-extrabold rounded-2xl text-sm transition-all flex items-center gap-2 shadow-md"
                    >
                      <Sparkles className="w-4 h-4 text-[#06C167]" /> Open ShelfLife AI <ArrowRight className="w-4 h-4" />
                    </Link>
                    <Link
                      href="/provider/create-listing"
                      className="px-6 py-3.5 bg-neutral-100 hover:bg-neutral-200 text-black font-extrabold rounded-2xl text-sm transition-all flex items-center gap-2"
                    >
                      + Add Surplus Listing
                    </Link>
                  </div>
                </div>
              )}

              {activeTab === 'ngo' && (
                <div className="animate-in fade-in duration-200">
                  <h1 className="text-4xl sm:text-6xl font-black tracking-tight text-black leading-[1.08] mb-6">
                    Connect kitchens to<br />
                    <span className="text-[#06C167]">community shelters</span>.
                  </h1>
                  <p className="text-base sm:text-lg text-neutral-600 max-w-xl font-medium leading-relaxed mb-8">
                    Claim 100% free food donations automatically matched to your shelter&apos;s daily meal capacity and dietary needs.
                  </p>
                  <Link
                    href="/ngo/dashboard"
                    className="inline-flex px-7 py-3.5 bg-black hover:bg-neutral-800 text-white font-extrabold rounded-2xl text-sm transition-all items-center gap-2 shadow-md"
                  >
                    Claim Free Donations <ArrowRight className="w-4 h-4" />
                  </Link>
                </div>
              )}

              <div className="flex items-center gap-6 mt-8 pt-6 border-t border-neutral-100 text-xs text-neutral-500 font-semibold">
                <span className="flex items-center gap-1.5"><ShieldCheck className="w-4 h-4 text-[#06C167]" /> FSSAI Certified Partners</span>
                <span className="flex items-center gap-1.5"><Lock className="w-4 h-4 text-black" /> Atomic Concurrency Locked</span>
              </div>

            </div>

            {/* Right Visual Card (Uber Eats Lifestyle Composition) */}
            <div className="lg:col-span-5">
              <div className="relative rounded-3xl overflow-hidden shadow-2xl border border-neutral-200 aspect-[4/3] lg:aspect-[1/1] bg-neutral-900">
                <img
                  src="https://images.unsplash.com/photo-1555507036-ab1f4038808a?w=1000"
                  alt="Delicious surplus food"
                  className="w-full h-full object-cover opacity-90 hover:scale-105 transition-transform duration-700"
                />
                
                {/* Floating Two-Stage Lifecycle Tags */}
                <div className="absolute top-6 left-6 bg-white/95 backdrop-blur-md px-4 py-2.5 rounded-2xl shadow-lg border border-neutral-200">
                  <div className="text-[10px] uppercase font-black text-amber-600 tracking-wider">Phase 1 • 48h Preventive</div>
                  <div className="text-sm font-extrabold text-black">Flash Special • ₹90 <span className="line-through text-neutral-400 font-medium">₹220</span></div>
                </div>

                <div className="absolute bottom-6 right-6 bg-black text-white px-4 py-2.5 rounded-2xl shadow-xl flex items-center gap-2">
                  <div className="w-2.5 h-2.5 rounded-full bg-[#06C167] animate-ping" />
                  <span className="text-xs font-bold">Phase 2 • FSSAI-Verified NGO Rescue</span>
                </div>
              </div>
            </div>

          </div>

        </div>
      </section>

      {/* 2. Uber Metric Ticker */}
      <section className="py-12 bg-neutral-50 border-b border-neutral-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
            
            <div className="bg-white p-6 rounded-2xl border border-neutral-200/80 shadow-sm">
              <div className="text-3xl sm:text-4xl font-black text-black tracking-tight">
                {metrics?.total_meals_rescued || 1250}+
              </div>
              <div className="text-xs font-bold text-neutral-500 uppercase tracking-wider mt-1">
                Meals Rescued
              </div>
            </div>

            <div className="bg-white p-6 rounded-2xl border border-neutral-200/80 shadow-sm">
              <div className="text-3xl sm:text-4xl font-black text-black tracking-tight">
                {metrics?.total_food_weight_kg || 560} kg
              </div>
              <div className="text-xs font-bold text-neutral-500 uppercase tracking-wider mt-1">
                Food Diverted
              </div>
            </div>

            <div className="bg-white p-6 rounded-2xl border border-neutral-200/80 shadow-sm">
              <div className="text-3xl sm:text-4xl font-black text-black tracking-tight">
                ₹{metrics?.total_money_saved_consumers || 185000}
              </div>
              <div className="text-xs font-bold text-neutral-500 uppercase tracking-wider mt-1">
                Consumer Savings
              </div>
            </div>

            <div className="bg-white p-6 rounded-2xl border border-neutral-200/80 shadow-sm">
              <div className="text-3xl sm:text-4xl font-black text-[#06C167] tracking-tight">
                {metrics?.pickup_completion_rate_pct || 98.5}%
              </div>
              <div className="text-xs font-bold text-neutral-500 uppercase tracking-wider mt-1">
                Fulfillment Rate
              </div>
            </div>

          </div>
        </div>
      </section>

      {/* 2.5 Two-Stage Food Lifecycle */}
      <section className="py-16 bg-white border-b border-neutral-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-10">
            <div>
              <span className="text-xs font-black uppercase tracking-widest text-[#06C167]">
                How It Works
              </span>
              <h2 className="text-3xl sm:text-4xl font-black text-black tracking-tight mt-1">
                Prevent waste early. Rescue what remains.
              </h2>
            </div>
            <p className="text-sm text-neutral-500 font-medium max-w-md">
              Every batch moves from proactive merchant discounts to community food relief without manual guesswork.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="p-8 rounded-3xl bg-neutral-50 border border-neutral-200 hover:border-black transition-colors flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-6">
                  <div className="w-11 h-11 rounded-2xl bg-black text-white flex items-center justify-center">
                    <Sparkles className="w-5 h-5 text-[#06C167]" />
                  </div>
                  <span className="text-xs font-bold text-neutral-500 uppercase tracking-wider">
                    48h Before Expiry
                  </span>
                </div>
                <h3 className="text-2xl font-black text-black mb-2">
                  Sell Surplus Early
                </h3>
                <p className="text-sm text-neutral-600 font-medium leading-relaxed">
                  Spot slow-moving inventory days ahead and launch dynamic Flash Specials with recipe ideas and allergen tags—recovering revenue before food ever nears spoilage.
                </p>
              </div>
              <div className="mt-6 pt-4 border-t border-neutral-200/80 flex items-center justify-between text-xs font-bold">
                <span className="text-neutral-500">ShelfLife Preventive Engine</span>
                <Link href="/provider/shelflife" className="inline-flex items-center gap-1 text-black hover:underline">
                  Open Spoilage Radar <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>

            <div className="p-8 rounded-3xl bg-neutral-50 border border-neutral-200 hover:border-black transition-colors flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-6">
                  <div className="w-11 h-11 rounded-2xl bg-black text-white flex items-center justify-center">
                    <HeartHandshake className="w-5 h-5 text-[#06C167]" />
                  </div>
                  <span className="text-xs font-bold text-neutral-500 uppercase tracking-wider">
                    6–12h Before Expiry
                  </span>
                </div>
                <h3 className="text-2xl font-black text-black mb-2">
                  Auto-Rescue to Shelters
                </h3>
                <p className="text-sm text-neutral-600 font-medium leading-relaxed">
                  Anything left unsold is checked against FSSAI cold-chain &amp; safety rules and matched automatically to nearby NGOs based on capacity and dietary needs.
                </p>
              </div>
              <div className="mt-6 pt-4 border-t border-neutral-200/80 flex items-center justify-between text-xs font-bold">
                <span className="text-neutral-500">ResQMeal Relief Network</span>
                <Link href="/ngo/dashboard" className="inline-flex items-center gap-1 text-black hover:underline">
                  NGO Relief Portal <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 3. Featured Surplus Listings (Uber Eats Grid) */}
      <section className="py-20 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          
          <div className="flex justify-between items-end mb-10">
            <div>
              <span className="text-xs font-black uppercase tracking-widest text-[#06C167]">
                Available Right Now
              </span>
              <h2 className="text-3xl sm:text-4xl font-black text-black tracking-tight mt-1">
                Surplus Near {selectedLocation}
              </h2>
            </div>

            <Link
              href={`/consumer/dashboard?location=${encodeURIComponent(selectedLocation)}&lat=${selectedCoords.lat}&lng=${selectedCoords.lng}`}
              className="hidden sm:inline-flex items-center gap-1 text-sm font-bold text-black hover:underline"
            >
              See all {selectedLocation} listings <ArrowRight className="w-4 h-4" />
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {featuredListings.map((listing) => (
              <FoodCard
                key={listing.id}
                listing={listing}
                onReserve={(l) => setSelectedListing(l)}
              />
            ))}
          </div>

          <div className="mt-8 text-center sm:hidden">
            <Link
              href="/consumer/dashboard"
              className="inline-flex px-6 py-3 bg-neutral-100 rounded-full text-xs font-bold text-black"
            >
              View All Listings
            </Link>
          </div>

        </div>
      </section>

      {/* Reservation Modal */}
      <ReservationModal
        listing={selectedListing}
        onClose={() => setSelectedListing(null)}
        onSuccess={() => {
          api.getListings({ size: 3 }).then((d) => setFeaturedListings(d.items || []));
        }}
      />

    </div>
  );
}
