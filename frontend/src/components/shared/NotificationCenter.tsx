import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Bell,
  X,
  AlertTriangle,
  AlertOctagon,
  ArrowRight,
  ShieldCheck,
  CheckCircle,
} from 'lucide-react';
import { alertService } from '../../services/api/alert.service';
import { FraudAlert, AlertStatus } from '../../types';
import { Badge } from './Badge';

interface NotificationCenterProps {
  isOpen: boolean;
  onClose: () => void;
  onSelectAlert?: (alert: FraudAlert) => void;
}

export const NotificationCenter: React.FC<NotificationCenterProps> = ({
  isOpen,
  onClose,
  onSelectAlert,
}) => {
  const navigate = useNavigate();
  const [alerts, setAlerts] = useState<FraudAlert[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(false);

  const fetchRecentAlerts = async () => {
    setIsLoading(true);
    try {
      const data = await alertService.listAlerts({ limit: 12 });
      setAlerts(data);
    } catch (e) {
      // ignore
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      fetchRecentAlerts();
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const handleTriage = async (e: React.MouseEvent, alertId: string, status: AlertStatus) => {
    e.stopPropagation();
    try {
      await alertService.triageAlert(alertId, status);
      setAlerts((prev) =>
        prev.map((a) => (a.id === alertId ? { ...a, status } : a))
      );
    } catch (err) {
      // ignore
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-xs">
      <div className="w-full max-w-md bg-[#0D120F] border-l border-[#26352D] h-full flex flex-col shadow-2xl animate-in slide-in-from-right duration-200">
        {/* Header */}
        <div className="p-4 border-b border-[#26352D] bg-[#111914] flex items-center justify-between">
          <div className="flex items-center space-x-2.5">
            <div className="p-1.5 rounded-lg bg-[#F06A6A]/15 border border-[#F06A6A]/30 text-[#F06A6A]">
              <Bell className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-[#E8F0EA] font-heading">
                Threat Notification Feed
              </h3>
              <p className="text-[10px] font-mono text-[#82968B]">
                Active security triage stream
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded text-[#82968B] hover:text-[#E8F0EA] hover:bg-[#17211A] transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Content stream */}
        <div className="flex-1 overflow-y-auto p-3 space-y-2.5">
          {alerts.length > 0 ? (
            alerts.map((alert) => (
              <div
                key={alert.id}
                onClick={() => {
                  if (onSelectAlert) onSelectAlert(alert);
                  else navigate('/alerts');
                  onClose();
                }}
                className="p-3 rounded-lg bg-[#111914] border border-[#26352D] hover:border-[#55E6A5]/40 transition cursor-pointer space-y-2"
              >
                <div className="flex items-start justify-between">
                  <Badge value={alert.severity} size="sm" variant="subtle" />
                  <span className="text-[10px] font-mono text-[#82968B]">
                    {new Date(alert.created_at).toLocaleTimeString([], {
                      hour: '2-digit',
                      minute: '2-digit',
                    })}
                  </span>
                </div>
                <p className="text-xs font-semibold text-[#E8F0EA] font-heading">
                  {alert.alert_title}
                </p>
                <div className="flex items-center justify-between text-[11px] font-mono text-[#82968B]">
                  <span>Score: {(alert.risk_score * 100).toFixed(0)}%</span>
                  <Badge value={alert.status} size="sm" variant="outline" />
                </div>
                {alert.status === 'NEW' && (
                  <div className="flex items-center space-x-2 pt-1 border-t border-[#26352D]/60">
                    <button
                      onClick={(e) => handleTriage(e, alert.id, 'IN_TRIAGE')}
                      className="px-2 py-0.5 text-[10px] font-mono rounded bg-[#17211A] hover:bg-[#55E6A5]/20 text-[#55E6A5] border border-[#26352D] transition"
                    >
                      Acknowledge
                    </button>
                    <button
                      onClick={(e) => handleTriage(e, alert.id, 'CLOSED_BENIGN')}
                      className="px-2 py-0.5 text-[10px] font-mono rounded bg-[#17211A] hover:bg-slate-700 text-[#82968B] border border-[#26352D] transition"
                    >
                      Dismiss
                    </button>
                  </div>
                )}
              </div>
            ))
          ) : (
            <div className="py-12 text-center text-[#82968B] font-mono text-xs">
              No recent threat notifications.
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-3 border-t border-[#26352D] bg-[#111914] flex justify-between items-center text-xs font-mono">
          <button
            onClick={() => {
              navigate('/alerts');
              onClose();
            }}
            className="flex items-center space-x-1.5 text-[#55E6A5] hover:underline"
          >
            <span>Open Threat Center</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
          <span className="text-[10px] text-[#82968B]">
            {alerts.length} total events
          </span>
        </div>
      </div>
    </div>
  );
};
