'use client';

import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Home, Compass, Sparkles, HeartHandshake, ShoppingBag } from 'lucide-react';

const DOCK_ITEMS = [
  { href: '/', label: 'Home', icon: Home, exact: true },
  { href: '/consumer/dashboard', label: 'Browse Food', icon: Compass, exact: false },
  { href: '/provider/shelflife', label: 'ShelfLife AI', icon: Sparkles, exact: false },
  { href: '/ngo/dashboard', label: 'NGO Rescue', icon: HeartHandshake, exact: false },
  { href: '/consumer/reservations', label: 'My Orders', icon: ShoppingBag, exact: false },
];

/**
 * Fixed floating navigation bar (inspired by jobs.uber.com's fixed quick-nav)
 * keeping core ResQMeal & ShelfLife destinations one click away while scrolling.
 */
export function FixedNavDock() {
  const pathname = usePathname();

  return (
    <nav
      aria-label="Quick navigation"
      className="fixed bottom-5 left-1/2 -translate-x-1/2 z-40 px-2 py-1.5 rounded-full bg-black/90 dark:bg-neutral-900/90 backdrop-blur-lg border border-neutral-800 shadow-2xl flex items-center gap-1 max-w-[95vw] overflow-x-auto"
    >
      {DOCK_ITEMS.map((item) => {
        const Icon = item.icon;
        const isActive = item.exact
          ? pathname === item.href
          : pathname.startsWith(item.href);

        return (
          <Link
            key={item.href}
            href={item.href}
            className={`px-3.5 py-2 rounded-full text-xs font-bold flex items-center gap-1.5 whitespace-nowrap transition-all ${
              isActive
                ? 'bg-[#06C167] text-black shadow-sm'
                : 'text-neutral-300 hover:text-white hover:bg-neutral-800'
            }`}
          >
            <Icon className="w-3.5 h-3.5 shrink-0" />
            <span>{item.label}</span>
          </Link>
        );
      })}
    </nav>
  );
}
