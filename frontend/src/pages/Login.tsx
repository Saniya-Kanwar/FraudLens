import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ShieldAlert,
  Lock,
  Mail,
  ArrowRight,
  ShieldCheck,
  AlertCircle,
  Terminal,
  Key,
} from 'lucide-react';
import { useAuth } from '../store/AuthContext';

export const Login: React.FC = () => {
  const navigate = useNavigate();
  const { login } = useAuth();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) {
      setError('Please provide both operator identity and security key.');
      return;
    }

    setError(null);
    setIsSubmitting(true);

    try {
      await login(email, password);
      navigate('/');
    } catch (err: any) {
      const msg = err.response?.data?.detail || 'Authentication failed. Check credentials.';
      setError(msg);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleQuickFill = (demoEmail: string, demoPass: string) => {
    setEmail(demoEmail);
    setPassword(demoPass);
    setError(null);
  };

  return (
    <div className="min-h-screen bg-[#080B09] flex flex-col justify-center items-center px-4 sm:px-6 lg:px-8 relative overflow-hidden select-none">
      {/* Background cyber ambient gradients */}
      <div className="absolute top-1/4 left-1/2 -translate-x-1/2 w-[600px] h-[600px] bg-[#55E6A5]/5 rounded-full blur-3xl pointer-events-none"></div>
      <div className="absolute -bottom-20 right-10 w-[400px] h-[400px] bg-[#F06A6A]/5 rounded-full blur-3xl pointer-events-none"></div>

      <div className="sm:mx-auto sm:w-full sm:max-w-md z-10 text-center">
        <div className="inline-flex p-3 bg-[#111914] border border-[#55E6A5]/40 rounded-xl text-[#55E6A5] shadow-[0_0_25px_-5px_rgba(85,230,165,0.3)] mb-3">
          <ShieldAlert className="w-8 h-8" />
        </div>
        <h2 className="text-2xl font-bold tracking-tight text-[#E8F0EA] font-heading">
          FraudLens Platform
        </h2>
        <p className="text-xs uppercase font-mono tracking-widest text-[#55E6A5] mt-1">
          Cyber Forensics // Financial Threat Intelligence
        </p>
      </div>

      <div className="mt-7 sm:mx-auto sm:w-full sm:max-w-md z-10">
        <div className="bg-[#111914] border border-[#26352D] py-7 px-6 shadow-2xl rounded-2xl sm:px-9 card-glow">
          {error && (
            <div className="mb-5 p-3 rounded-lg bg-[#17211A] border border-[#F06A6A]/40 flex items-start space-x-2.5 text-[#F06A6A]">
              <AlertCircle className="w-4 h-4 text-[#F06A6A] flex-shrink-0 mt-0.5" />
              <div className="text-xs">
                <p className="font-semibold font-mono">Authentication Denied</p>
                <p className="text-[#E8F0EA]/80 mt-0.5">{error}</p>
              </div>
            </div>
          )}

          <form className="space-y-4" onSubmit={handleSubmit}>
            <div>
              <label className="block text-[11px] font-mono font-medium uppercase tracking-wider text-[#82968B]">
                Investigator Identity (Email)
              </label>
              <div className="mt-1.5 relative rounded-lg">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <Mail className="h-4 w-4 text-[#82968B]" />
                </div>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  placeholder="analyst@fraudlens.io"
                  className="block w-full pl-9 pr-3 py-2 bg-[#080B09] border border-[#26352D] rounded-lg text-sm text-[#E8F0EA] placeholder-[#82968B]/60 focus:outline-none focus:border-[#55E6A5] font-mono"
                />
              </div>
            </div>

            <div>
              <label className="block text-[11px] font-mono font-medium uppercase tracking-wider text-[#82968B]">
                Security Passkey
              </label>
              <div className="mt-1.5 relative rounded-lg">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <Lock className="h-4 w-4 text-[#82968B]" />
                </div>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  placeholder="••••••••••••"
                  className="block w-full pl-9 pr-3 py-2 bg-[#080B09] border border-[#26352D] rounded-lg text-sm text-[#E8F0EA] placeholder-[#82968B]/60 focus:outline-none focus:border-[#55E6A5] font-mono"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full mt-2 flex justify-center items-center space-x-2 py-2.5 px-4 rounded-lg text-sm font-semibold text-black bg-[#55E6A5] hover:bg-[#55E6A5]/90 focus:outline-none transition shadow-[0_0_20px_-3px_rgba(85,230,165,0.4)] disabled:opacity-50 font-heading"
            >
              <span>{isSubmitting ? 'Authenticating Session...' : 'Establish Secure Connection'}</span>
              <ArrowRight className="w-4 h-4 text-black" />
            </button>
          </form>

          {/* Quick Fill Demo Access Credentials */}
          <div className="mt-6 pt-5 border-t border-[#26352D]">
            <p className="text-[10px] font-mono uppercase tracking-wider text-[#82968B] mb-2.5 flex items-center space-x-1.5">
              <Key className="w-3.5 h-3.5 text-[#55E6A5]" />
              <span>Quick Test Access Profiles:</span>
            </p>
            <div className="grid grid-cols-2 gap-2 text-xs font-mono">
              <button
                type="button"
                onClick={() => handleQuickFill('analyst@example.com', 'Analyst12345!')}
                className="px-2.5 py-1.5 rounded-lg bg-[#17211A] hover:bg-[#111914] text-[#E8F0EA] border border-[#26352D] hover:border-[#55E6A5]/40 text-left transition truncate"
              >
                <span className="text-[#55E6A5] block font-semibold text-[11px]">Analyst</span>
                <span className="text-[10px] text-[#82968B]">analyst@example.com</span>
              </button>
              <button
                type="button"
                onClick={() => handleQuickFill('admin@example.com', 'Admin12345!')}
                className="px-2.5 py-1.5 rounded-lg bg-[#17211A] hover:bg-[#111914] text-[#E8F0EA] border border-[#26352D] hover:border-[#55E6A5]/40 text-left transition truncate"
              >
                <span className="text-[#F5B85C] block font-semibold text-[11px]">Admin</span>
                <span className="text-[10px] text-[#82968B]">admin@example.com</span>
              </button>
            </div>
          </div>
        </div>

        <div className="mt-5 text-center text-[10px] font-mono text-[#82968B] flex items-center justify-center space-x-2">
          <span className="w-1.5 h-1.5 rounded-full bg-[#55E6A5] animate-pulse"></span>
          <span>POSTGRESQL 16 & ML ISOLATION FOREST TELEMETRY ONLINE</span>
        </div>
      </div>
    </div>
  );
};
