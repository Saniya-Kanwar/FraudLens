import React from 'react';
import { AlertTriangle, RefreshCw } from 'lucide-react';

interface ErrorBannerProps {
  title?: string;
  message: string;
  onRetry?: () => void;
}

export const ErrorBanner: React.FC<ErrorBannerProps> = ({
  title = 'System Error',
  message,
  onRetry,
}) => {
  return (
    <div className="bg-[#17211A] border border-[#F06A6A]/40 rounded-xl p-4 text-[#F06A6A]">
      <div className="flex items-start justify-between">
        <div className="flex items-center space-x-3">
          <AlertTriangle className="w-5 h-5 text-[#F06A6A] flex-shrink-0" />
          <div>
            <h4 className="text-sm font-semibold text-[#F06A6A] font-mono tracking-wide">
              {title}
            </h4>
            <p className="text-xs text-[#E8F0EA]/80 mt-1">{message}</p>
          </div>
        </div>
        {onRetry && (
          <button
            onClick={onRetry}
            className="flex items-center space-x-1.5 px-3 py-1.5 text-xs font-mono font-medium rounded-lg bg-[#F06A6A]/20 hover:bg-[#F06A6A]/30 text-[#F06A6A] transition border border-[#F06A6A]/40"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Retry</span>
          </button>
        )}
      </div>
    </div>
  );
};
