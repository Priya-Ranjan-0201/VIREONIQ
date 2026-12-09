import { useFeatureFlagStore } from '@/lib/featureFlags';
import { cn } from '@/lib/utils';
import { useAuthStore } from '@/store/authStore';
import {
    Code2,
    LayoutDashboard,
    LogOut,
    MessageSquare,
    Settings,
    Sparkles,
    Target,
    X,
} from 'lucide-react';
import { Link, useLocation } from 'react-router-dom';

interface NavItem {
  name: string;
  href: string;
  icon: typeof LayoutDashboard;
  badge?: string;
  flagKey?: string;
}

const navSections: { label: string; items: NavItem[] }[] = [
  {
    label: 'College MVP',
    items: [
      { name: 'Dashboard', href: '/app/dashboard', icon: LayoutDashboard, flagKey: 'career_readiness_engine' },
      { name: 'ATS Resume Check', href: '/app/ats-score', icon: Sparkles, flagKey: 'ats_resume_studio' },
      { name: 'JD Match Engine', href: '/app/jd-match', icon: Target, flagKey: 'jd_matcher' },
      { name: 'Interview Practice', href: '/app/interview', icon: MessageSquare, flagKey: 'interview_studio' },
      { name: 'Coding Practice', href: '/app/coding-interview', icon: Code2, flagKey: 'coding_practice_mvp' },
    ],
  },
  {
    label: 'Account',
    items: [
      { name: 'Settings & Security', href: '/app/settings', icon: Settings },
    ],
  },
];

export const Sidebar = ({ onClose }: { onClose?: () => void }) => {
  const location = useLocation();
  const { user, logout } = useAuthStore();
  const isEnabled = useFeatureFlagStore((s) => s.isEnabled);

  const visibleSections = navSections
    .map((section) => ({
      ...section,
      items: section.items.filter((item) => !item.flagKey || isEnabled(item.flagKey)),
    }))
    .filter((section) => section.items.length > 0);

  return (
    <aside className="w-full h-full border-r border-slate-200/90 dark:border-white/[0.08] bg-[#f5f7fa] dark:bg-[#07080d] flex flex-col overflow-hidden transition-colors">
      {/* Brand Header */}
      <div className="h-14 px-5 border-b border-slate-200/80 dark:border-white/[0.08] flex items-center justify-between shrink-0">
        <div className="flex items-center gap-2.5">
          <div className="w-7 h-7 rounded-lg bg-slate-900 dark:bg-white text-white dark:text-slate-900 flex items-center justify-center font-bold text-xs tracking-tight shadow-2xs">
            V
          </div>
          <div className="flex items-center gap-2">
            <span className="text-sm font-semibold tracking-tight text-slate-900 dark:text-[#eef0f5] font-heading">
              VIREONIQ
            </span>
            <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-slate-200/70 dark:bg-white/[0.06] text-slate-600 dark:text-slate-400 border border-slate-300/60 dark:border-white/10">
              v2.0
            </span>
          </div>
        </div>
        {onClose && (
          <button
            onClick={onClose}
            className="lg:hidden text-slate-400 hover:text-slate-700 dark:hover:text-white p-1 rounded-md hover:bg-slate-200/50 dark:hover:bg-white/5 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* Navigation Sections */}
      <nav className="flex-1 px-3 py-3 overflow-y-auto custom-scrollbar space-y-4">
        {visibleSections.map((section) => (
          <div key={section.label} className="space-y-0.5">
            <p className="text-[11px] font-medium text-slate-400 dark:text-slate-500 px-2.5 py-1">
              {section.label}
            </p>
            {section.items.map((item) => {
              const isActive = location.pathname === item.href;
              return (
                <Link
                  key={item.name}
                  to={item.href}
                  data-testid="sidebar-nav-item"
                  className={cn(
                    "flex items-center justify-between px-2.5 py-1.5 rounded-lg transition-colors duration-150 group text-xs",
                    isActive
                      ? "bg-slate-200/80 dark:bg-white/[0.08] text-slate-900 dark:text-white font-medium"
                      : "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 hover:bg-slate-200/40 dark:hover:bg-white/[0.04]"
                  )}
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <item.icon className={cn(
                      "w-4 h-4 shrink-0 transition-colors",
                      isActive ? "text-slate-900 dark:text-white" : "text-slate-400 dark:text-slate-500 group-hover:text-slate-600 dark:group-hover:text-slate-300"
                    )} />
                    <span className="truncate">{item.name}</span>
                  </div>
                  {item.badge && (
                    <span className={cn(
                      "text-[10px] font-mono px-1.5 py-0.2 rounded shrink-0",
                      isActive
                        ? "bg-slate-900 text-white dark:bg-white dark:text-slate-900 font-semibold"
                        : "bg-slate-200 dark:bg-white/[0.06] text-slate-500 dark:text-slate-400"
                    )}>
                      {item.badge}
                    </span>
                  )}
                </Link>
              );
            })}
          </div>
        ))}
      </nav>

      {/* User Profile Footer */}
      <div className="p-3 border-t border-slate-200/80 dark:border-white/[0.08] bg-[#f5f7fa] dark:bg-[#07080d] shrink-0">
        <div className="flex items-center justify-between p-2 rounded-lg bg-white dark:bg-[#11141c] border border-slate-200/80 dark:border-white/[0.06] shadow-2xs">
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="w-7 h-7 rounded-md bg-slate-200 dark:bg-slate-800 text-slate-800 dark:text-slate-200 flex items-center justify-center font-semibold text-xs shrink-0">
              {user?.full_name?.[0] || 'U'}
            </div>
            <div className="overflow-hidden min-w-0">
              <p className="text-xs font-medium truncate text-slate-800 dark:text-slate-200">{user?.full_name || 'Candidate'}</p>
              <p className="text-[10px] text-slate-500 truncate font-mono">{user?.email || 'user@vireoniq.com'}</p>
            </div>
          </div>
          <button 
            onClick={logout}
            title="Sign Out"
            className="p-1.5 text-slate-400 hover:text-rose-500 rounded-md hover:bg-slate-100 dark:hover:bg-white/5 transition-colors shrink-0 cursor-pointer"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </aside>
  );
};
