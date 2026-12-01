import React, { useState, useEffect, useMemo } from 'react';
import {
  AlertOctagon,
  Search,
  Filter,
  CheckCircle,
  XCircle,
  Briefcase,
  Eye,
  RefreshCw,
  X,
  AlertTriangle,
  Clock,
  ShieldCheck,
  PlusCircle,
  ExternalLink,
  ChevronRight,
  FileSearch,
} from 'lucide-react';
import { alertService } from '../services/api/alert.service';
import { caseService } from '../services/api/case.service';
import { FraudAlert, AlertStatus, RuleSeverity, CasePriority } from '../types';
import { Badge } from '../components/shared/Badge';
import { LoadingSpinner } from '../components/shared/LoadingSpinner';
import { ErrorBanner } from '../components/shared/ErrorBanner';
import { InvestigationModal } from '../components/investigation/InvestigationModal';

export const Alerts: React.FC = () => {
  const [alerts, setAlerts] = useState<FraudAlert[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Filters & Queues
  const [selectedQueue, setSelectedQueue] = useState<'ALL' | 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW'>('ALL');
  const [selectedStatus, setSelectedStatus] = useState<string>('ALL');
  const [searchTerm, setSearchTerm] = useState<string>('');

  // Triage Drawer / Modal
  const [activeAlert, setActiveAlert] = useState<FraudAlert | null>(null);
  const [isTriaging, setIsTriaging] = useState<boolean>(false);
  const [triageSuccess, setTriageSuccess] = useState<string | null>(null);

  // Escalate to Case Modal
  const [escalatingAlert, setEscalatingAlert] = useState<FraudAlert | null>(null);
  const [caseTitle, setCaseTitle] = useState<string>('');
  const [caseDesc, setCaseDesc] = useState<string>('');
  const [casePriority, setCasePriority] = useState<CasePriority>('HIGH');
  const [isCreatingCase, setIsCreatingCase] = useState<boolean>(false);
  const [caseSuccessMsg, setCaseSuccessMsg] = useState<string | null>(null);

  // Signature Feature: Investigation Mode Workspace
  const [investigatingTxId, setInvestigatingTxId] = useState<string | null>(null);

  const fetchAlerts = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params: any = { limit: 100 };
      if (selectedStatus !== 'ALL') params.status = selectedStatus;
      if (selectedQueue !== 'ALL') params.severity = selectedQueue;

      const data = await alertService.listAlerts(params);
      setAlerts(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to retrieve threat detection queue.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchAlerts();
  }, [selectedStatus, selectedQueue]);

  const handleTriageAction = async (newStatus: AlertStatus) => {
    if (!activeAlert) return;
    setIsTriaging(true);
    setTriageSuccess(null);
    try {
      const updated = await alertService.triageAlert(activeAlert.id, newStatus);
      setTriageSuccess(`Threat status updated to ${newStatus}`);
      setActiveAlert(updated);
      setAlerts((prev) => prev.map((a) => (a.id === updated.id ? updated : a)));
      setTimeout(() => {
        setTriageSuccess(null);
      }, 2500);
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Triage operation failed.');
    } finally {
      setIsTriaging(false);
    }
  };

  const handleOpenEscalateModal = (al: FraudAlert) => {
    setEscalatingAlert(al);
    setCaseTitle(`Investigation: ${al.alert_title} [Tx: ${al.transaction_id.slice(0, 8)}]`);
    setCaseDesc(`Escalated from Threat Detection Center on ${new Date().toUTCString()}.\nSeverity: ${al.severity}\nRisk Score: ${(al.risk_score * 100).toFixed(1)}%\nContext: ${JSON.stringify(al.context_data)}`);
    setCasePriority(al.severity === 'CRITICAL' ? 'CRITICAL' : al.severity === 'HIGH' ? 'HIGH' : 'MEDIUM');
    setCaseSuccessMsg(null);
  };

  const handleCreateCaseSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!escalatingAlert) return;
    setIsCreatingCase(true);
    try {
      const created = await caseService.createCase({
        title: caseTitle,
        description: caseDesc,
        priority: casePriority,
        alert_ids: [escalatingAlert.id],
      });

      // Triage alert to ESCALATED_TO_CASE
      await alertService.triageAlert(escalatingAlert.id, 'ESCALATED_TO_CASE');
      setAlerts((prev) =>
        prev.map((a) =>
          a.id === escalatingAlert.id ? { ...a, status: 'ESCALATED_TO_CASE' } : a
        )
      );

      setCaseSuccessMsg(`Case ${created.case_number} established successfully!`);
      setTimeout(() => {
        setEscalatingAlert(null);
        setCaseSuccessMsg(null);
      }, 2000);
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to establish case dossier.');
    } finally {
      setIsCreatingCase(false);
    }
  };

  const filteredAlerts = useMemo(() => {
    return alerts.filter((a) => {
      if (!searchTerm) return true;
      const term = searchTerm.toLowerCase();
      return (
        a.alert_title.toLowerCase().includes(term) ||
        a.transaction_id.toLowerCase().includes(term) ||
        (a.rule_id && a.rule_id.toLowerCase().includes(term))
      );
    });
  }, [alerts, searchTerm]);

  // Queue counts for pills
  const queueCounts = useMemo(() => {
    return {
      CRITICAL: alerts.filter((a) => a.severity === 'CRITICAL').length,
      HIGH: alerts.filter((a) => a.severity === 'HIGH').length,
      MEDIUM: alerts.filter((a) => a.severity === 'MEDIUM').length,
      LOW: alerts.filter((a) => a.severity === 'LOW').length,
    };
  }, [alerts]);

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-[#111914] p-4 rounded-xl border border-[#26352D] card-glow">
        <div>
          <h2 className="text-sm font-bold font-heading text-[#E8F0EA] tracking-wide uppercase flex items-center space-x-2">
            <AlertOctagon className="w-4 h-4 text-[#F06A6A]" />
            <span>Threat Detection & Alert Center</span>
          </h2>
          <p className="text-xs text-[#82968B] mt-0.5">
            Operational triage queue for automated SQL rule violations and anomalous behavior alerts.
          </p>
        </div>

        <div className="flex items-center space-x-3 text-xs font-mono">
          <span className="text-[#82968B] hidden sm:inline">
            Active Threats: {filteredAlerts.length}
          </span>
          <button
            onClick={fetchAlerts}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-[#17211A] hover:bg-[#26352D] text-[#55E6A5] border border-[#26352D] transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            <span>Refresh Queue</span>
          </button>
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={fetchAlerts} />}

      {/* Queue Selection Tabs */}
      <div className="flex items-center space-x-2 overflow-x-auto pb-1 text-xs font-mono">
        {[
          { id: 'ALL', label: 'All Queues', count: alerts.length },
          { id: 'CRITICAL', label: 'Critical Threat Queue', count: queueCounts.CRITICAL, color: 'text-[#F06A6A]' },
          { id: 'HIGH', label: 'High Priority Queue', count: queueCounts.HIGH, color: 'text-[#F5B85C]' },
          { id: 'MEDIUM', label: 'Medium Triage Queue', count: queueCounts.MEDIUM, color: 'text-[#F5B85C]' },
          { id: 'LOW', label: 'Low / Informational', count: queueCounts.LOW, color: 'text-[#55E6A5]' },
        ].map((q) => (
          <button
            key={q.id}
            onClick={() => setSelectedQueue(q.id as any)}
            className={`px-3 py-2 rounded-lg border font-medium flex items-center space-x-2 transition ${
              selectedQueue === q.id
                ? 'bg-[#17211A] border-[#55E6A5]/40 text-[#55E6A5] shadow-[0_0_12px_-2px_rgba(85,230,165,0.2)]'
                : 'bg-[#111914] border-[#26352D] text-[#82968B] hover:text-[#E8F0EA] hover:bg-[#17211A]'
            }`}
          >
            <span>{q.label}</span>
            <span
              className={`px-1.5 py-0.2 rounded text-[10px] bg-[#080B09] border border-[#26352D] ${
                q.color || 'text-[#82968B]'
              }`}
            >
              {q.count}
            </span>
          </button>
        ))}
      </div>

      {/* Search & Status Filters */}
      <div className="bg-[#111914] p-4 rounded-xl border border-[#26352D] flex flex-col sm:flex-row items-center justify-between gap-3 text-xs font-mono">
        <div className="relative w-full sm:w-96">
          <Search className="absolute left-3 top-2.5 w-4 h-4 text-[#82968B]" />
          <input
            type="text"
            placeholder="Search rule title, transaction ID, or rule code..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full bg-[#080B09] border border-[#26352D] rounded-lg pl-9 pr-3 py-1.5 text-xs text-[#E8F0EA] placeholder-[#82968B] focus:outline-none focus:border-[#55E6A5]"
          />
        </div>

        <div className="flex items-center space-x-2 w-full sm:w-auto">
          <span className="text-[#82968B] whitespace-nowrap">Filter Status:</span>
          <select
            value={selectedStatus}
            onChange={(e) => setSelectedStatus(e.target.value)}
            className="bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-1.5 text-xs text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5]"
          >
            <option value="ALL">All Statuses</option>
            <option value="NEW">NEW</option>
            <option value="IN_TRIAGE">IN_TRIAGE</option>
            <option value="ESCALATED_TO_CASE">ESCALATED_TO_CASE</option>
            <option value="CLOSED_BENIGN">CLOSED_BENIGN</option>
            <option value="CLOSED_FALSE_POSITIVE">CLOSED_FALSE_POSITIVE</option>
          </select>
        </div>
      </div>

      {/* Threats Table */}
      <div className="bg-[#111914] border border-[#26352D] rounded-xl overflow-hidden shadow-lg">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead className="bg-[#080B09] border-b border-[#26352D] text-[10px] uppercase text-[#82968B]">
              <tr>
                <th className="py-3 px-4">Threat Description</th>
                <th className="py-3 px-4">Severity</th>
                <th className="py-3 px-4">Risk Factor</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Detected At (UTC)</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#26352D]/60">
              {isLoading ? (
                <tr>
                  <td colSpan={6} className="py-12 text-center text-[#82968B]">
                    <LoadingSpinner message="Scanning active threat queue..." />
                  </td>
                </tr>
              ) : filteredAlerts.length > 0 ? (
                filteredAlerts.map((al) => (
                  <tr
                    key={al.id}
                    className="hover:bg-[#17211A] transition cursor-pointer"
                    onClick={() => setActiveAlert(al)}
                  >
                    <td className="py-3 px-4">
                      <div className="space-y-0.5">
                        <span className="font-bold text-[#E8F0EA] block font-heading">
                          {al.alert_title}
                        </span>
                        <span className="text-[10px] text-[#82968B] block truncate max-w-xs">
                          Tx Ref: {al.transaction_id}
                        </span>
                      </div>
                    </td>
                    <td className="py-3 px-4">
                      <Badge value={al.severity} size="sm" />
                    </td>
                    <td className="py-3 px-4">
                      <span className="font-bold text-[#55E6A5]">
                        {(al.risk_score * 100).toFixed(0)}%
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <Badge value={al.status} size="sm" variant="outline" />
                    </td>
                    <td className="py-3 px-4 text-[#82968B]">
                      {new Date(al.created_at).toLocaleTimeString([], {
                        hour: '2-digit',
                        minute: '2-digit',
                        second: '2-digit',
                      })}
                    </td>
                    <td className="py-3 px-4 text-right space-x-2">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          setInvestigatingTxId(al.transaction_id);
                        }}
                        className="px-2 py-1 text-[10px] rounded bg-[#17211A] hover:bg-[#55E6A5]/20 text-[#55E6A5] border border-[#26352D] hover:border-[#55E6A5]/40 transition inline-flex items-center space-x-1"
                        title="Open Investigation Mode Workspace"
                      >
                        <FileSearch className="w-3 h-3" />
                        <span>Forensics</span>
                      </button>

                      {al.status !== 'ESCALATED_TO_CASE' && (
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            handleOpenEscalateModal(al);
                          }}
                          className="px-2 py-1 text-[10px] rounded bg-[#17211A] hover:bg-[#F5B85C]/20 text-[#F5B85C] border border-[#26352D] hover:border-[#F5B85C]/40 transition inline-flex items-center space-x-1"
                          title="Open Case Dossier from this alert"
                        >
                          <Briefcase className="w-3 h-3" />
                          <span>Escalate</span>
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={6} className="py-12 text-center text-[#82968B]">
                    No threats detected in the selected queue.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Signature Feature: Investigation Mode Workspace */}
      {investigatingTxId && (
        <InvestigationModal
          transactionId={investigatingTxId}
          onClose={() => setInvestigatingTxId(null)}
        />
      )}

      {/* Threat Triage Drawer / Modal */}
      {activeAlert && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
          <div className="w-full max-w-xl bg-[#0D120F] border border-[#26352D] rounded-xl p-6 shadow-2xl">
            <div className="flex items-center justify-between pb-3 border-b border-[#26352D]">
              <div className="flex items-center space-x-2.5">
                <AlertOctagon className="w-5 h-5 text-[#F06A6A]" />
                <h3 className="text-sm font-bold text-[#E8F0EA] font-heading">
                  Threat Triage & Evaluation
                </h3>
              </div>
              <button onClick={() => setActiveAlert(null)} className="text-[#82968B] hover:text-[#E8F0EA]">
                <X className="w-4 h-4" />
              </button>
            </div>

            {triageSuccess && (
              <div className="mt-3 p-3 rounded-lg bg-[#55E6A5]/10 border border-[#55E6A5]/30 text-[#55E6A5] text-xs font-mono flex items-center space-x-2">
                <CheckCircle className="w-4 h-4" />
                <span>{triageSuccess}</span>
              </div>
            )}

            <div className="mt-4 space-y-4 text-xs font-mono">
              <div className="flex justify-between items-center p-3 rounded-lg bg-[#111914] border border-[#26352D]">
                <div>
                  <span className="text-[10px] text-[#82968B] uppercase block">ALERT RULE</span>
                  <span className="text-sm font-bold text-[#E8F0EA]">{activeAlert.alert_title}</span>
                </div>
                <Badge value={activeAlert.severity} size="md" />
              </div>

              <div className="p-3 rounded-lg bg-[#111914] border border-[#26352D]">
                <span className="text-[10px] text-[#55E6A5] uppercase block mb-1">TRIGGER CONTEXT DATA</span>
                <pre className="text-[#E8F0EA] overflow-x-auto whitespace-pre-wrap max-h-40 bg-[#080B09] p-2 rounded border border-[#26352D]">
                  {JSON.stringify(activeAlert.context_data, null, 2)}
                </pre>
              </div>

              <div className="flex justify-between items-center text-[#82968B]">
                <span>Transaction UUID: {activeAlert.transaction_id}</span>
                <button
                  onClick={() => {
                    setInvestigatingTxId(activeAlert.transaction_id);
                    setActiveAlert(null);
                  }}
                  className="text-[#55E6A5] hover:underline flex items-center space-x-1"
                >
                  <span>Launch Investigation Mode</span>
                  <ExternalLink className="w-3 h-3" />
                </button>
              </div>

              {/* Triage action triggers */}
              <div className="pt-3 border-t border-[#26352D] space-y-2">
                <span className="text-[10px] uppercase text-[#82968B] block">UPDATE TRIAGE STATUS</span>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                  <button
                    disabled={isTriaging}
                    onClick={() => handleTriageAction('IN_TRIAGE')}
                    className="py-1.5 px-2 rounded bg-[#17211A] hover:bg-[#F5B85C]/20 text-[#F5B85C] border border-[#26352D] text-center"
                  >
                    In Triage
                  </button>
                  <button
                    disabled={isTriaging}
                    onClick={() => handleTriageAction('CLOSED_BENIGN')}
                    className="py-1.5 px-2 rounded bg-[#17211A] hover:bg-[#55E6A5]/20 text-[#55E6A5] border border-[#26352D] text-center"
                  >
                    Close (Benign)
                  </button>
                  <button
                    disabled={isTriaging}
                    onClick={() => handleTriageAction('CLOSED_FALSE_POSITIVE')}
                    className="py-1.5 px-2 rounded bg-[#17211A] hover:bg-slate-700 text-[#82968B] border border-[#26352D] text-center"
                  >
                    False Positive
                  </button>
                  <button
                    disabled={isTriaging}
                    onClick={() => {
                      const al = activeAlert;
                      setActiveAlert(null);
                      handleOpenEscalateModal(al);
                    }}
                    className="py-1.5 px-2 rounded bg-[#F06A6A]/15 hover:bg-[#F06A6A]/25 text-[#F06A6A] border border-[#F06A6A]/40 text-center font-bold"
                  >
                    Escalate Case
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Escalate to Case Modal */}
      {escalatingAlert && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
          <div className="w-full max-w-lg bg-[#0D120F] border border-[#26352D] rounded-xl p-6 shadow-2xl">
            <div className="flex items-center justify-between pb-3 border-b border-[#26352D]">
              <h3 className="text-sm font-bold text-[#E8F0EA] font-heading flex items-center space-x-2">
                <Briefcase className="w-4 h-4 text-[#55E6A5]" />
                <span>Establish Investigation Case Dossier</span>
              </h3>
              <button onClick={() => setEscalatingAlert(null)} className="text-[#82968B] hover:text-[#E8F0EA]">
                <X className="w-4 h-4" />
              </button>
            </div>

            {caseSuccessMsg && (
              <div className="mt-3 p-3 rounded-lg bg-[#55E6A5]/10 border border-[#55E6A5]/30 text-[#55E6A5] text-xs font-mono flex items-center space-x-2">
                <CheckCircle className="w-4 h-4 flex-shrink-0" />
                <span>{caseSuccessMsg}</span>
              </div>
            )}

            <form onSubmit={handleCreateCaseSubmit} className="mt-4 space-y-4 text-xs font-mono">
              <div>
                <label className="text-[#82968B] block mb-1">CASE TITLE</label>
                <input
                  type="text"
                  required
                  value={caseTitle}
                  onChange={(e) => setCaseTitle(e.target.value)}
                  className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-2 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5]"
                />
              </div>

              <div>
                <label className="text-[#82968B] block mb-1">CASE PRIORITY</label>
                <select
                  value={casePriority}
                  onChange={(e) => setCasePriority(e.target.value as any)}
                  className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-2 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5]"
                >
                  <option value="CRITICAL">CRITICAL</option>
                  <option value="HIGH">HIGH</option>
                  <option value="MEDIUM">MEDIUM</option>
                  <option value="LOW">LOW</option>
                </select>
              </div>

              <div>
                <label className="text-[#82968B] block mb-1">INITIAL FORENSIC NOTES</label>
                <textarea
                  rows={4}
                  value={caseDesc}
                  onChange={(e) => setCaseDesc(e.target.value)}
                  className="w-full bg-[#080B09] border border-[#26352D] rounded-lg p-3 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5]"
                />
              </div>

              <div className="pt-2 flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setEscalatingAlert(null)}
                  className="px-3 py-2 rounded-lg bg-[#17211A] text-[#82968B] hover:text-[#E8F0EA] border border-[#26352D]"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isCreatingCase}
                  className="px-4 py-2 rounded-lg bg-[#55E6A5] text-black font-semibold font-heading hover:bg-[#55E6A5]/90 transition disabled:opacity-50"
                >
                  {isCreatingCase ? 'Opening Case Docket...' : 'Create & Escalate'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
