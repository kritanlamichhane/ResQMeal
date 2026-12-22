import type { Metadata } from 'next';
import './globals.css';
import { AuthProvider } from '@/lib/auth-context';
import { ToastProvider } from '@/lib/toast-context';
import { ThemeProvider } from '@/lib/theme-context';
import { Navbar } from '@/components/Navbar';
import { Footer } from '@/components/Footer';
import { FixedNavDock } from '@/components/FixedNavDock';

export const metadata: Metadata = {
  title: 'ResQMeal - Real-World Food Surplus Reduction Platform',
  description: 'Connects restaurants, bakeries, consumers, and NGOs to rescue surplus food, eliminate waste, and prevent carbon emissions.',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="antialiased font-sans flex flex-col min-h-screen bg-white text-black dark:bg-[#0A0A0A] dark:text-white">
        <ThemeProvider>
          <AuthProvider>
            <ToastProvider>
              <Navbar />
              <main className="flex-1 pb-20">
                {children}
              </main>
              <Footer />
              <FixedNavDock />
            </ToastProvider>
          </AuthProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
