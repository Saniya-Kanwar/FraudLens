import React from 'react';
import { RiskLevel, RuleSeverity, AlertStatus, CaseStatus, CasePriority, TransactionStatus } from '../../types';

interface BadgeProps {
  value: RiskLevel | RuleSeverity | AlertStatus | CaseStatus | CasePriority | TransactionStatus | string;
  variant?: 'solid' | 'subtle' | 'outline';
  size?: 'sm' | 'md';
}

export const Badge: React.FC<BadgeProps> = ({ value, variant = 'subtle', size = 'sm' }) => {
  const normalized = String(value).toUpperCase();

  let colorClasses = 'bg-[#17211A] text-[#82968B] border-[#26352D]';

  if (['CRITICAL', 'FLAGGED_BLOCKED', 'RESOLVED_FRAUD'].includes(normalized)) {
    colorClasses = variant === 'solid'
      ? 'bg-[#F06A6A] text-black font-semibold border-[#F06A6A]'
      : 'bg-[#F06A6A]/15 text-[#F06A6A] border-[#F06A6A]/40';
  } else if (['HIGH', 'ESCALATED', 'DECLINED'].includes(normalized)) {
    colorClasses = variant === 'solid'
      ? 'bg-[#F5B85C] text-black font-semibold border-[#F5B85C]'
      : 'bg-[#F5B85C]/20 text-[#F5B85C] border-[#F5B85C]/50 font-semibold';
  } else if (['MEDIUM', 'IN_TRIAGE', 'INVESTIGATING', 'PENDING'].includes(normalized)) {
    colorClasses = variant === 'solid'
      ? 'bg-[#F5B85C] text-black font-semibold border-[#F5B85C]'
      : 'bg-[#F5B85C]/15 text-[#F5B85C] border-[#F5B85C]/40';
  } else if (['LOW', 'COMPLETED', 'RESOLVED_BENIGN', 'CLOSED_BENIGN'].includes(normalized)) {
    colorClasses = variant === 'solid'
      ? 'bg-[#55E6A5] text-black font-semibold border-[#55E6A5]'
      : 'bg-[#55E6A5]/15 text-[#55E6A5] border-[#55E6A5]/40';
  } else if (['NEW', 'OPEN', 'ACTIVE', 'VERIFIED'].includes(normalized)) {
    colorClasses = variant === 'solid'
      ? 'bg-[#55E6A5] text-black font-semibold border-[#55E6A5]'
      : 'bg-[#55E6A5]/10 text-[#55E6A5] border-[#55E6A5]/30';
  }

  const sizeClasses = size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-2.5 py-1 text-sm font-medium';

  return (
    <span
      className={`inline-flex items-center font-mono font-medium rounded border tracking-wide uppercase ${colorClasses} ${sizeClasses}`}
    >
      {value}
    </span>
  );
};
