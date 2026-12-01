import React from 'react';
import { Construction } from 'lucide-react';

interface PlaceholderPageProps {
  title: string;
  description: string;
  phaseNote?: string;
}

export const PlaceholderPage: React.FC<PlaceholderPageProps> = ({
  title,
  description,
  phaseNote = 'Scheduled for implementation in subsequent Phase 6 milestones.',
}) => {
  return (
    <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-12 text-center card-glow flex flex-col items-center justify-center min-h-[450px]">
      <div className="p-4 rounded-2xl bg-cyan-950/60 border border-cyan-800/60 text-cyan-400 mb-4">
        <Construction className="w-10 h-10 animate-pulse" />
      </div>
      <h2 className="text-xl font-bold font-mono text-white tracking-wide uppercase">
        {title}
      </h2>
      <p className="mt-2 text-sm text-slate-300 max-w-md font-sans">
        {description}
      </p>
      <div className="mt-6 inline-flex items-center space-x-2 px-3 py-1.5 rounded-full bg-slate-800 text-xs font-mono text-slate-400 border border-slate-700">
        <span className="w-2 h-2 rounded-full bg-cyan-400"></span>
        <span>{phaseNote}</span>
      </div>
    </div>
  );
};
