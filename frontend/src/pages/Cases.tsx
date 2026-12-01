import React, { useState, useEffect } from 'react';
import {
  Briefcase,
  Search,
  Filter,
  Plus,
  ArrowUpRight,
  ShieldAlert,
  FileText,
  Lock,
  MessageSquare,
  CheckCircle,
  X,
  RefreshCw,
  Clock,
  Paperclip,
  Hash,
  FileSearch,
} from 'lucide-react';
import { caseService, CreateCasePayload } from '../services/api/case.service';
import { InvestigationCase, CaseDetail, CaseStatus, CasePriority } from '../types';
import { Badge } from '../components/shared/Badge';
import { LoadingSpinner } from '../components/shared/LoadingSpinner';
import { ErrorBanner } from '../components/shared/ErrorBanner';
import { InvestigationModal } from '../components/investigation/InvestigationModal';

export const Cases: React.FC = () => {
  const [cases, setCases] = useState<InvestigationCase[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [selectedStatus, setSelectedStatus] = useState<string>('ALL');
  const [selectedPriority, setSelectedPriority] = useState<string>('ALL');
  const [searchTerm, setSearchTerm] = useState<string>('');

  // Case Detail Drawer
  const [selectedCaseDetail, setSelectedCaseDetail] = useState<CaseDetail | null>(null);
  const [activeTab, setActiveTab] = useState<'overview' | 'notes' | 'evidence' | 'transactions'>('overview');
  const [isDetailLoading, setIsDetailLoading] = useState<boolean>(false);

  // Note addition
  const [newNoteContent, setNewNoteContent] = useState<string>('');
  const [isAddingNote, setIsAddingNote] = useState<boolean>(false);

  // Create Case Modal
  const [showCreateModal, setShowCreateModal] = useState<boolean>(false);
  const [createTitle, setCreateTitle] = useState<string>('');
  const [createDesc, setCreateDesc] = useState<string>('');
  const [createPriority, setCreatePriority] = useState<CasePriority>('HIGH');
  const [isSubmittingCase, setIsSubmittingCase] = useState<boolean>(false);

  // Signature Feature: Investigation Mode Workspace
  const [investigatingTxId, setInvestigatingTxId] = useState<string | null>(null);

  const fetchCases = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params: any = { limit: 50 };
      if (selectedStatus !== 'ALL') params.status = selectedStatus;
      if (selectedPriority !== 'ALL') params.priority = selectedPriority;

      const data = await caseService.listCases(params);
      setCases(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load investigation cases.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchCases();
  }, [selectedStatus, selectedPriority]);

  const handleOpenDetail = async (c: InvestigationCase) => {
    setIsDetailLoading(true);
    try {
      const detail = await caseService.getCase(c.id);
      setSelectedCaseDetail(detail);
      setActiveTab('overview');
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to retrieve case dossier.');
    } finally {
      setIsDetailLoading(false);
    }
  };

  const handleStatusChange = async (newStatus: CaseStatus) => {
    if (!selectedCaseDetail) return;
    try {
      const updated = await caseService.updateCase(selectedCaseDetail.id, {
        status: newStatus,
        closed_reason: newStatus.startsWith('RESOLVED') || newStatus === 'CLOSED' ? 'Case resolved by analyst' : undefined,
      });
      setSelectedCaseDetail((prev) => (prev ? { ...prev, status: updated.status } : null));
      setCases((prev) => prev.map((item) => (item.id === updated.id ? { ...item, status: updated.status } : item)));
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to update case status.');
    }
  };

  const handleAddNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCaseDetail || !newNoteContent.trim()) return;
    setIsAddingNote(true);
    try {
      const note = await caseService.addNote(selectedCaseDetail.id, newNoteContent.trim());
      setSelectedCaseDetail((prev) => (prev ? { ...prev, notes: [note, ...prev.notes] } : null));
      setNewNoteContent('');
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to save case note.');
    } finally {
      setIsAddingNote(false);
    }
  };

  const handleCreateCaseSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!createTitle.trim()) return;
    setIsSubmittingCase(true);
    try {
      const created = await caseService.createCase({
        title: createTitle.trim(),
        description: createDesc.trim() || undefined,
        priority: createPriority,
      });
      setShowCreateModal(false);
      setCreateTitle('');
      setCreateDesc('');
      fetchCases();
      handleOpenDetail(created);
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Case creation failed.');
    } finally {
      setIsSubmittingCase(false);
    }
  };

  const filteredCases = cases.filter((c) => {
    if (!searchTerm) return true;
    const term = searchTerm.toLowerCase();
    return (
      c.title.toLowerCase().includes(term) ||
      c.case_number.toLowerCase().includes(term) ||
      (c.description && c.description.toLowerCase().includes(term))
    );
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-[#111914] p-4 rounded-xl border border-[#26352D] card-glow">
        <div>
          <h2 className="text-sm font-bold font-heading text-[#E8F0EA] tracking-wide uppercase flex items-center space-x-2">
            <Briefcase className="w-4 h-4 text-[#F5B85C]" />
            <span>Case Management & Forensic Dossiers</span>
          </h2>
          <p className="text-xs text-[#82968B] mt-0.5">
            Investigation dockets, chain-of-custody evidence with SHA-256 validation, and notes.
          </p>
        </div>

        <div className="flex items-center space-x-3 text-xs font-mono">
          <button
            onClick={() => setShowCreateModal(true)}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-[#55E6A5] hover:bg-[#55E6A5]/90 text-black font-semibold font-heading transition shadow-[0_0_15px_-3px_rgba(85,230,165,0.4)]"
          >
            <Plus className="w-4 h-4 text-black" />
            <span>Open New Case</span>
          </button>
          <button
            onClick={fetchCases}
            disabled={isLoading}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-[#17211A] hover:bg-[#26352D] text-[#55E6A5] border border-[#26352D] transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={fetchCases} />}

      {/* Filter & Search */}
      <div className="bg-[#111914] border border-[#26352D] rounded-xl p-4 flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="relative w-full md:w-80">
          <Search className="w-4 h-4 text-[#82968B] absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search case # or title..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-9 pr-3 py-1.5 bg-[#080B09] border border-[#26352D] rounded-lg text-xs font-mono text-[#E8F0EA] placeholder-[#82968B] focus:outline-none focus:border-[#55E6A5]"
          />
        </div>

        <div className="flex flex-wrap items-center gap-3 w-full md:w-auto">
          <div className="flex items-center space-x-2 text-xs font-mono text-[#82968B]">
            <Filter className="w-3.5 h-3.5" />
            <span>Status:</span>
            <select
              value={selectedStatus}
              onChange={(e) => setSelectedStatus(e.target.value)}
              className="bg-[#080B09] border border-[#26352D] rounded px-2.5 py-1 text-[#E8F0EA] text-xs focus:outline-none focus:border-[#55E6A5]"
            >
              <option value="ALL">All Statuses</option>
              <option value="OPEN">OPEN</option>
              <option value="INVESTIGATING">INVESTIGATING</option>
              <option value="ESCALATED">ESCALATED</option>
              <option value="RESOLVED_FRAUD">RESOLVED_FRAUD</option>
              <option value="RESOLVED_BENIGN">RESOLVED_BENIGN</option>
              <option value="CLOSED">CLOSED</option>
            </select>
          </div>

          <div className="flex items-center space-x-2 text-xs font-mono text-[#82968B]">
            <span>Priority:</span>
            <select
              value={selectedPriority}
              onChange={(e) => setSelectedPriority(e.target.value)}
              className="bg-[#080B09] border border-[#26352D] rounded px-2.5 py-1 text-[#E8F0EA] text-xs focus:outline-none focus:border-[#55E6A5]"
            >
              <option value="ALL">All Priorities</option>
              <option value="CRITICAL">CRITICAL</option>
              <option value="HIGH">HIGH</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="LOW">LOW</option>
            </select>
          </div>
        </div>
      </div>

      {/* Cases Table */}
      <div className="bg-[#111914] border border-[#26352D] rounded-xl overflow-hidden card-glow">
        {isLoading ? (
          <LoadingSpinner message="Retrieving case ledger..." />
        ) : filteredCases.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-sans">
              <thead className="text-[10px] font-mono uppercase text-[#82968B] bg-[#080B09] border-b border-[#26352D]">
                <tr>
                  <th className="py-3 px-4">Case Number</th>
                  <th className="py-3 px-4">Title</th>
                  <th className="py-3 px-4">Priority</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Fraud Amount</th>
                  <th className="py-3 px-4">Created Date</th>
                  <th className="py-3 px-4 text-right">Dossier</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#26352D]/60 font-mono">
                {filteredCases.map((c) => (
                  <tr
                    key={c.id}
                    onClick={() => handleOpenDetail(c)}
                    className="hover:bg-[#17211A] cursor-pointer transition"
                  >
                    <td className="py-3 px-4 font-bold text-[#55E6A5]">
                      {c.case_number}
                    </td>
                    <td className="py-3 px-4 font-semibold text-[#E8F0EA] truncate max-w-[240px]">
                      {c.title}
                    </td>
                    <td className="py-3 px-4">
                      <Badge value={c.priority} size="sm" />
                    </td>
                    <td className="py-3 px-4">
                      <Badge value={c.status} size="sm" variant="outline" />
                    </td>
                    <td className="py-3 px-4 font-semibold text-[#E8F0EA]">
                      ${Number(c.total_fraud_amount || 0).toLocaleString(undefined, { minimumFractionDigits: 2 })}
                    </td>
                    <td className="py-3 px-4 text-[#82968B]">
                      {new Date(c.created_at).toLocaleDateString()}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <button className="text-[#55E6A5] hover:underline font-mono text-[11px]">
                        Open Dossier →
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="py-16 text-center text-[#82968B] font-mono text-xs">
            No active investigation cases found.
          </div>
        )}
      </div>

      {/* Case Detail Modal / Dossier */}
      {selectedCaseDetail && (
        <div className="fixed inset-0 bg-black/85 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-[#0D120F] border border-[#26352D] rounded-2xl w-full max-w-3xl max-h-[92vh] overflow-y-auto shadow-2xl p-6 card-glow">
            {/* Header */}
            <div className="flex items-center justify-between pb-4 border-b border-[#26352D]">
              <div className="flex items-center space-x-3">
                <div className="p-2 bg-[#17211A] border border-[#F5B85C]/40 rounded-lg text-[#F5B85C]">
                  <Briefcase className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-base font-bold font-heading text-[#E8F0EA]">
                    {selectedCaseDetail.case_number}: {selectedCaseDetail.title}
                  </h3>
                  <div className="flex items-center space-x-2 mt-1">
                    <Badge value={selectedCaseDetail.priority} size="sm" />
                    <Badge value={selectedCaseDetail.status} size="sm" variant="outline" />
                  </div>
                </div>
              </div>
              <button
                onClick={() => setSelectedCaseDetail(null)}
                className="p-1 rounded-lg hover:bg-[#17211A] text-[#82968B] hover:text-[#E8F0EA]"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Navigation Tabs */}
            <div className="flex space-x-2 border-b border-[#26352D] mt-4 text-xs font-mono">
              <button
                onClick={() => setActiveTab('overview')}
                className={`py-2 px-3 border-b-2 font-medium transition ${activeTab === 'overview'
                  ? 'border-[#55E6A5] text-[#55E6A5]'
                  : 'border-transparent text-[#82968B] hover:text-[#E8F0EA]'
                  }`}
              >
                Overview
              </button>
              <button
                onClick={() => setActiveTab('notes')}
                className={`py-2 px-3 border-b-2 font-medium transition flex items-center space-x-1.5 ${activeTab === 'notes'
                  ? 'border-[#55E6A5] text-[#55E6A5]'
                  : 'border-transparent text-[#82968B] hover:text-[#E8F0EA]'
                  }`}
              >
                <MessageSquare className="w-3.5 h-3.5" />
                <span>Notes ({selectedCaseDetail.notes.length})</span>
              </button>
              <button
                onClick={() => setActiveTab('evidence')}
                className={`py-2 px-3 border-b-2 font-medium transition flex items-center space-x-1.5 ${activeTab === 'evidence'
                  ? 'border-[#55E6A5] text-[#55E6A5]'
                  : 'border-transparent text-[#82968B] hover:text-[#E8F0EA]'
                  }`}
              >
                <Paperclip className="w-3.5 h-3.5" />
                <span>Evidence ({selectedCaseDetail.evidence.length})</span>
              </button>
              <button
                onClick={() => setActiveTab('transactions')}
                className={`py-2 px-3 border-b-2 font-medium transition flex items-center space-x-1.5 ${activeTab === 'transactions'
                  ? 'border-[#55E6A5] text-[#55E6A5]'
                  : 'border-transparent text-[#82968B] hover:text-[#E8F0EA]'
                  }`}
              >
                <ShieldAlert className="w-3.5 h-3.5" />
                <span>Transactions ({selectedCaseDetail.case_transactions.length})</span>
              </button>
            </div>

            {/* Tab 1: Overview */}
            {activeTab === 'overview' && (
              <div className="mt-5 space-y-4 text-xs font-sans">
                {selectedCaseDetail.description && (
                  <div className="bg-[#111914] p-4 rounded-xl border border-[#26352D]">
                    <span className="text-[10px] font-mono text-[#82968B] uppercase block mb-1">
                      Case Dossier Description
                    </span>
                    <p className="text-[#E8F0EA] leading-relaxed font-sans">
                      {selectedCaseDetail.description}
                    </p>
                  </div>
                )}

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 bg-[#111914] p-4 rounded-xl border border-[#26352D] font-mono">
                  <div>
                    <span className="text-[#82968B] uppercase text-[10px] block">Total Fraud Volume</span>
                    <span className="text-base font-bold text-[#F06A6A]">
                      ${Number(selectedCaseDetail.total_fraud_amount || 0).toLocaleString(undefined, { minimumFractionDigits: 2 })}
                    </span>
                  </div>
                  <div>
                    <span className="text-[#82968B] uppercase text-[10px] block">Created By</span>
                    <span className="text-[#E8F0EA] truncate block">
                      {selectedCaseDetail.created_by_user_id || 'SYSTEM_ESCALATION'}
                    </span>
                  </div>
                  <div>
                    <span className="text-[#82968B] uppercase text-[10px] block">Assigned Lead</span>
                    <span className="text-[#55E6A5] truncate block">
                      {selectedCaseDetail.assigned_to_user_id || 'UNASSIGNED'}
                    </span>
                  </div>
                  <div>
                    <span className="text-[#82968B] uppercase text-[10px] block">Opened Date</span>
                    <span className="text-[#E8F0EA]">
                      {new Date(selectedCaseDetail.created_at).toLocaleDateString()}
                    </span>
                  </div>
                </div>

                {/* Workflow Status Controls */}
                <div className="bg-[#111914] p-4 rounded-xl border border-[#26352D] font-mono">
                  <span className="text-[10px] text-[#82968B] uppercase block mb-2 font-bold">
                    Case Workflow Status Transitions
                  </span>
                  <div className="flex flex-wrap gap-2">
                    <button
                      onClick={() => handleStatusChange('INVESTIGATING')}
                      disabled={selectedCaseDetail.status === 'INVESTIGATING'}
                      className="px-3 py-1.5 rounded-lg bg-[#F5B85C]/15 hover:bg-[#F5B85C]/25 border border-[#F5B85C]/40 text-[#F5B85C] disabled:opacity-40"
                    >
                      Investigating
                    </button>
                    <button
                      onClick={() => handleStatusChange('ESCALATED')}
                      disabled={selectedCaseDetail.status === 'ESCALATED'}
                      className="px-3 py-1.5 rounded-lg bg-[#F5B85C]/15 hover:bg-[#F5B85C]/25 border border-[#F5B85C]/40 text-[#F5B85C] disabled:opacity-40"
                    >
                      Escalate Priority
                    </button>
                    <button
                      onClick={() => handleStatusChange('RESOLVED_FRAUD')}
                      disabled={selectedCaseDetail.status === 'RESOLVED_FRAUD'}
                      className="px-3 py-1.5 rounded-lg bg-[#F06A6A]/15 hover:bg-[#F06A6A]/25 border border-[#F06A6A]/40 text-[#F06A6A] disabled:opacity-40"
                    >
                      Confirm Fraud
                    </button>
                    <button
                      onClick={() => handleStatusChange('RESOLVED_BENIGN')}
                      disabled={selectedCaseDetail.status === 'RESOLVED_BENIGN'}
                      className="px-3 py-1.5 rounded-lg bg-[#55E6A5]/15 hover:bg-[#55E6A5]/25 border border-[#55E6A5]/40 text-[#55E6A5] disabled:opacity-40"
                    >
                      Resolve as Benign
                    </button>
                    <button
                      onClick={() => handleStatusChange('CLOSED')}
                      disabled={selectedCaseDetail.status === 'CLOSED'}
                      className="px-3 py-1.5 rounded-lg bg-[#17211A] hover:bg-[#26352D] border border-[#26352D] text-[#82968B] disabled:opacity-40"
                    >
                      Close Case
                    </button>
                  </div>
                </div>
              </div>
            )}

            {/* Tab 2: Investigation Notes */}
            {activeTab === 'notes' && (
              <div className="mt-5 space-y-4">
                <form onSubmit={handleAddNote} className="space-y-2">
                  <textarea
                    rows={3}
                    placeholder="Document investigative observations, interviews, or findings..."
                    value={newNoteContent}
                    onChange={(e) => setNewNoteContent(e.target.value)}
                    required
                    className="w-full bg-[#080B09] border border-[#26352D] rounded-xl p-3 text-xs text-[#E8F0EA] placeholder-[#82968B] focus:outline-none focus:border-[#55E6A5] font-sans"
                  />
                  <div className="flex justify-end">
                    <button
                      type="submit"
                      disabled={isAddingNote || !newNoteContent.trim()}
                      className="px-3.5 py-1.5 bg-[#55E6A5] hover:bg-[#55E6A5]/90 text-black text-xs font-mono font-bold rounded-lg transition disabled:opacity-50"
                    >
                      {isAddingNote ? 'Appending Note...' : 'Record Case Note'}
                    </button>
                  </div>
                </form>

                <div className="space-y-2.5">
                  {selectedCaseDetail.notes.length > 0 ? (
                    selectedCaseDetail.notes.map((note) => (
                      <div
                        key={note.id}
                        className="p-3 bg-[#111914] rounded-xl border border-[#26352D] text-xs font-sans"
                      >
                        <div className="flex items-center justify-between font-mono text-[10px] text-[#82968B] mb-1">
                          <span className="text-[#55E6A5]">Investigator: {note.author_id}</span>
                          <span>{new Date(note.created_at).toLocaleString()}</span>
                        </div>
                        <p className="text-[#E8F0EA] whitespace-pre-wrap">{note.content}</p>
                      </div>
                    ))
                  ) : (
                    <p className="text-xs text-[#82968B] py-6 text-center font-mono">
                      No investigation notes recorded yet. Add the first note above.
                    </p>
                  )}
                </div>
              </div>
            )}

            {/* Tab 3: Cryptographic Evidence */}
            {activeTab === 'evidence' && (
              <div className="mt-5 space-y-3 font-mono text-xs">
                {selectedCaseDetail.evidence.length > 0 ? (
                  selectedCaseDetail.evidence.map((ev) => (
                    <div
                      key={ev.id}
                      className="p-3.5 bg-[#111914] rounded-xl border border-[#26352D] flex items-center justify-between"
                    >
                      <div className="space-y-1">
                        <div className="flex items-center space-x-2">
                          <FileText className="w-4 h-4 text-[#55E6A5]" />
                          <span className="font-bold text-[#E8F0EA]">{ev.file_name}</span>
                          <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#17211A] text-[#82968B] border border-[#26352D]">
                            {ev.evidence_type}
                          </span>
                        </div>
                        <div className="flex items-center space-x-1.5 text-[11px] text-[#82968B]">
                          <Hash className="w-3.5 h-3.5 text-[#82968B]" />
                          <span className="truncate max-w-sm">SHA-256: {ev.file_hash}</span>
                        </div>
                      </div>
                      <span className="text-[#82968B] text-[10px]">
                        {(ev.file_size_bytes / 1024).toFixed(1)} KB
                      </span>
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-[#82968B] py-6 text-center">
                    No forensic evidence files attached to this case dossier.
                  </p>
                )}
              </div>
            )}

            {/* Tab 4: Attached Transactions */}
            {activeTab === 'transactions' && (
              <div className="mt-5 space-y-3 font-mono text-xs">
                {selectedCaseDetail.case_transactions.length > 0 ? (
                  selectedCaseDetail.case_transactions.map((ctx) => (
                    <div
                      key={ctx.id}
                      onClick={() => setInvestigatingTxId(ctx.transaction_id)}
                      className="p-3.5 bg-[#111914] hover:bg-[#17211A] rounded-xl border border-[#26352D] flex items-center justify-between cursor-pointer transition"
                    >
                      <div>
                        <span className="text-[#55E6A5] font-bold block">
                          TX ID: {ctx.transaction_id}
                        </span>
                        {ctx.notes && <p className="text-[#82968B] text-xs mt-0.5">{ctx.notes}</p>}
                      </div>
                      <div className="flex items-center space-x-3">
                        <span className="text-[#82968B] text-[10px]">
                          Attached: {new Date(ctx.added_at).toLocaleDateString()}
                        </span>
                        <span className="text-[#55E6A5] text-xs underline">Forensics →</span>
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-[#82968B] py-6 text-center">
                    No transactions directly linked to this case dossier.
                  </p>
                )}
              </div>
            )}

            {/* Footer */}
            <div className="mt-6 pt-4 border-t border-[#26352D] flex justify-end">
              <button
                onClick={() => setSelectedCaseDetail(null)}
                className="px-4 py-2 bg-[#17211A] hover:bg-[#26352D] text-[#E8F0EA] rounded-lg text-xs font-mono transition border border-[#26352D]"
              >
                Close Dossier
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Signature Feature: Investigation Mode Workspace */}
      {investigatingTxId && (
        <InvestigationModal
          transactionId={investigatingTxId}
          onClose={() => setInvestigatingTxId(null)}
        />
      )}

      {/* Create Case Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-black/85 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-[#0D120F] border border-[#26352D] rounded-2xl w-full max-w-md shadow-2xl p-6 card-glow">
            <div className="flex items-center justify-between pb-4 border-b border-[#26352D]">
              <h3 className="text-sm font-bold font-heading text-[#E8F0EA] uppercase flex items-center space-x-2">
                <Plus className="w-4 h-4 text-[#55E6A5]" />
                <span>Open Investigation Case</span>
              </h3>
              <button
                onClick={() => setShowCreateModal(false)}
                className="p-1 rounded-lg hover:bg-[#17211A] text-[#82968B] hover:text-[#E8F0EA]"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleCreateCaseSubmit} className="mt-4 space-y-4 text-xs font-mono">
              <div>
                <label className="block text-[#82968B] mb-1">CASE TITLE</label>
                <input
                  type="text"
                  placeholder="e.g. Card Testing Burst from Untrusted Mule Device"
                  value={createTitle}
                  onChange={(e) => setCreateTitle(e.target.value)}
                  required
                  className="w-full bg-[#080B09] border border-[#26352D] rounded-lg p-2.5 text-[#E8F0EA] font-sans focus:border-[#55E6A5] focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-[#82968B] mb-1">DESCRIPTION & HYPOTHESIS</label>
                <textarea
                  rows={3}
                  placeholder="Detailed investigative synopsis..."
                  value={createDesc}
                  onChange={(e) => setCreateDesc(e.target.value)}
                  className="w-full bg-[#080B09] border border-[#26352D] rounded-lg p-2.5 text-[#E8F0EA] font-sans focus:border-[#55E6A5] focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-[#82968B] mb-1">PRIORITY TIER</label>
                <select
                  value={createPriority}
                  onChange={(e) => setCreatePriority(e.target.value as CasePriority)}
                  className="w-full bg-[#080B09] border border-[#26352D] rounded-lg p-2.5 text-[#E8F0EA] font-mono focus:border-[#55E6A5] focus:outline-none"
                >
                  <option value="CRITICAL">CRITICAL</option>
                  <option value="HIGH">HIGH</option>
                  <option value="MEDIUM">MEDIUM</option>
                  <option value="LOW">LOW</option>
                </select>
              </div>

              <div className="pt-2">
                <button
                  type="submit"
                  disabled={isSubmittingCase}
                  className="w-full py-2.5 bg-[#55E6A5] hover:bg-[#55E6A5]/90 text-black font-bold font-heading rounded-lg transition disabled:opacity-50"
                >
                  {isSubmittingCase ? 'Creating Dossier...' : 'Create & Open Case Dossier'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
