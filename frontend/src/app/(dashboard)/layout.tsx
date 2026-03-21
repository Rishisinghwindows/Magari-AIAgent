'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useAuthStore } from '@/store/auth';
import {
  MessageSquare,
  BookOpen,
  BarChart3,
  Settings,
  LogOut,
  Menu,
  X,
  Brain,
  Headphones,
  FileText,
  Users,
  Search,
} from 'lucide-react';

const navItems = [
  { href: '/chat', label: 'Chat', icon: MessageSquare, roles: null },
  { href: '/knowledge', label: 'Knowledge Base', icon: BookOpen, roles: null },
  { href: '/support', label: 'Support', icon: Headphones, roles: null },
  { href: '/quotes', label: 'Quotes', icon: FileText, roles: ['sales', 'design', 'operations', 'leadership', 'admin', 'super_admin'] },
  { href: '/leads', label: 'Leads', icon: Users, roles: ['sales', 'leadership', 'admin', 'super_admin'] },
  { href: '/analytics', label: 'Analytics', icon: BarChart3, roles: ['leadership', 'admin', 'super_admin'] },
  { href: '/insights', label: 'Insights', icon: Search, roles: ['leadership', 'admin', 'super_admin'] },
  { href: '/settings', label: 'Settings', icon: Settings, roles: null },
];

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [hydrated, setHydrated] = useState(false);
  const pathname = usePathname();
  const router = useRouter();
  const { user, logout } = useAuthStore();

  useEffect(() => {
    setHydrated(true);
  }, []);

  useEffect(() => {
    if (hydrated && !user) {
      router.push('/auth/login');
    }
  }, [hydrated, user, router]);

  const handleLogout = () => {
    logout();
    router.push('/auth/login');
  };

  if (!hydrated || !user) {
    return (
      <div className="flex items-center justify-center h-screen bg-background">
        <div className="relative">
          <div className="w-10 h-10 border-2 border-gold/20 rounded-full" />
          <div className="absolute inset-0 w-10 h-10 border-2 border-gold border-t-transparent rounded-full animate-spin" />
        </div>
      </div>
    );
  }

  const isActive = (href: string) => pathname === href || pathname?.startsWith(href + '/');

  return (
    <div className="flex h-screen bg-background">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 w-64 bg-charcoal text-white transform transition-all duration-300 ease-[cubic-bezier(0.16,1,0.3,1)] lg:translate-x-0 lg:static lg:inset-0 ${
          sidebarOpen ? 'translate-x-0 shadow-2xl shadow-black/50' : '-translate-x-full'
        }`}
      >
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="flex items-center gap-3 px-6 py-5 border-b border-white/10">
            <div className="w-8 h-8 rounded-lg bg-gold flex items-center justify-center animate-glow-pulse">
              <Brain className="w-5 h-5 text-charcoal" />
            </div>
            <div>
              <h1 className="text-lg font-semibold text-white">Magari</h1>
              <p className="text-xs text-gold-light">AiGENT</p>
            </div>
          </div>

          {/* Navigation */}
          <nav className="flex-1 px-3 py-4 space-y-1">
            {navItems
              .filter((item) => {
                if (item.roles && !item.roles.includes(user.role)) return false;
                return true;
              })
              .map((item, index) => {
                const Icon = item.icon;
                const active = isActive(item.href);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    target={item.href === '/chat' ? '_blank' : undefined}
                    onClick={() => setSidebarOpen(false)}
                    className={`relative flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-all duration-200 animate-fade-in-up ${
                      active
                        ? 'bg-gold/15 text-gold nav-active-indicator'
                        : 'text-white/70 hover:bg-white/5 hover:text-white hover:translate-x-0.5'
                    }`}
                    style={{ animationDelay: `${index * 0.05}s` }}
                  >
                    <Icon className={`w-5 h-5 transition-transform duration-200 ${active ? 'scale-110' : ''}`} />
                    {item.label}
                    {active && (
                      <div className="absolute right-3 w-1.5 h-1.5 rounded-full bg-gold glow-dot" />
                    )}
                  </Link>
                );
              })}
          </nav>

          {/* User info */}
          <div className="px-4 py-4 border-t border-white/10">
            <div className="flex items-center gap-3 mb-3">
              <div className="w-9 h-9 rounded-full bg-gold/20 flex items-center justify-center ring-2 ring-gold/10">
                <span className="text-sm font-medium text-gold">
                  {user.full_name?.charAt(0) || 'M'}
                </span>
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-white truncate">{user.full_name}</p>
                <p className="text-xs text-white/50 capitalize">{user.role.replace('_', ' ')}</p>
              </div>
            </div>
            <button
              onClick={handleLogout}
              className="flex items-center gap-2 text-sm text-white/50 hover:text-red-400 transition-colors duration-200 w-full group"
            >
              <LogOut className="w-4 h-4 group-hover:rotate-[-12deg] transition-transform duration-200" />
              Sign out
            </button>
          </div>
        </div>
      </aside>

      {/* Overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/60 backdrop-blur-sm z-40 lg:hidden animate-fade-in"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Main content */}
      <main className="flex-1 flex flex-col min-h-0 overflow-hidden">
        {/* Mobile header */}
        <div className="lg:hidden flex items-center gap-3 px-4 py-3 border-b border-border bg-background">
          <button onClick={() => setSidebarOpen(true)} className="p-1 hover:bg-white/5 rounded-lg transition-colors">
            <Menu className="w-6 h-6" />
          </button>
          <h1 className="text-lg font-semibold">Magari AiGENT</h1>
        </div>

        {/* Page content with enter animation */}
        <div className="flex-1 overflow-auto page-enter">{children}</div>
      </main>
    </div>
  );
}
