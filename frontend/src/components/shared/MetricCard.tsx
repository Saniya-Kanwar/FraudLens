import React from 'react';
import { LucideIcon } from 'lucide-react';

interface MetricCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: LucideIcon;
  trend?: {
    value: string;
    isPositive?: boolean;
  };
  glowColor?: 'cyan' | 'rose' | 'amber' | 'emerald';
}

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  trend,
  glowColor = 'emerald',
}) => {
  const glowStyles = {
    cyan: 'border-[#26352D] hover:border-[#55E6A5]/50 hover:shadow-[0_0_20px_-3px_rgba(85,230,165,0.15)]',
    rose: 'border-[#26352D] hover:border-[#F06A6A]/50 hover:shadow-[0_0_20px_-3px_rgba(240,106,106,0.18)]',
    amber: 'border-[#26352D] hover:border-[#F5B85C]/50 hover:shadow-[0_0_20px_-3px_rgba(245,184,92,0.18)]',
    emerald: 'border-[#26352D] hover:border-[#55E6A5]/50 hover:shadow-[0_0_20px_-3px_rgba(85,230,165,0.18)]',
  };

  const iconColors = {
    cyan: 'text-[#55E6A5] bg-[#17211A] border-[#26352D]',
    rose: 'text-[#F06A6A] bg-[#F06A6A]/10 border-[#F06A6A]/30',
    amber: 'text-[#F5B85C] bg-[#F5B85C]/10 border-[#F5B85C]/30',
    emerald: 'text-[#55E6A5] bg-[#55E6A5]/10 border-[#55E6A5]/30',
  };

  return (
    <div
      className={`bg-[#111914] rounded-xl border p-5 transition-all duration-200 ${glowStyles[glowColor]}`}
    >
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-mono uppercase tracking-wider text-[#82968B]">
          {title}
        </span>
        <div className={`p-2 rounded-lg border ${iconColors[glowColor]}`}>
          <Icon className="w-4 h-4" />
        </div>
      </div>
      <div className="mt-3 flex items-baseline justify-between">
        <span className="text-2xl font-bold font-mono tracking-tight text-[#E8F0EA]">
          {value}
        </span>
        {trend && (
          <span
            className={`text-xs font-mono font-medium px-2 py-0.5 rounded border ${
              trend.isPositive
                ? 'text-[#55E6A5] bg-[#55E6A5]/10 border-[#55E6A5]/30'
                : 'text-[#F06A6A] bg-[#F06A6A]/10 border-[#F06A6A]/30'
            }`}
          >
            {trend.value}
          </span>
        )}
      </div>
      {subtitle && (
        <p className="mt-1.5 text-xs text-[#82968B] font-sans truncate">
          {subtitle}
        </p>
      )}
    </div>
  );
};
