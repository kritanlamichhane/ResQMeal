'use client';

import React, { useEffect } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/lib/auth-context';
import { UserRole } from '@/types';
import { ShieldAlert } from 'lucide-react';

interface ProtectedRouteProps {
  allowedRoles: UserRole[];
  children: React.ReactNode;
}

/**
 * Client-side role guard for authenticated dashboards.
 * Redirects unauthenticated visitors to `/login` and blocks mismatched roles.
 */
export function ProtectedRoute({ allowedRoles, children }: ProtectedRouteProps) {
  const { user, role, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading && !user) {
      router.replace('/login');
    }
  }, [isLoading, user, router]);

  if (isLoading || !user) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="h-32 bg-neutral-100 rounded-3xl animate-pulse" />
      </div>
    );
  }

  if (!role || !allowedRoles.includes(role)) {
    return (
      <div className="max-w-lg mx-auto px-4 py-20 text-center">
        <div className="bg-white rounded-3xl p-8 border border-neutral-200 shadow-sm">
          <ShieldAlert className="w-10 h-10 text-rose-600 mx-auto mb-3" />
          <h1 className="text-xl font-black text-black mb-1">Access Restricted</h1>
          <p className="text-xs text-neutral-500 font-medium mb-6">
            This workspace is restricted to {allowedRoles.join(' / ')} accounts.
          </p>
          <Link
            href="/"
            className="inline-flex px-5 py-2.5 rounded-xl bg-black text-white text-xs font-bold hover:bg-neutral-800"
          >
            Return Home
          </Link>
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
