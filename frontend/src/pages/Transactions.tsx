import React, { useState, useEffect, useMemo } from 'react';
import {
  Activity,
  Search,
  Filter,
  Plus,
  ArrowUpRight,
  ShieldAlert,
  Clock,
  Smartphone,
  MapPin,
  RefreshCw,
  X,
  CheckCircle,
  AlertTriangle,
  ArrowUpDown,
  Share2,
  FileSearch,
} from 'lucide-react';
import { transactionService } from '../services/api/transaction.service';
import { mlService } from '../services/api/ml.service';
import { Transaction, TransactionType, TransactionChannel } from '../types';
import { Badge } from '../components/shared/Badge';
import { LoadingSpinner } from '../components/shared/LoadingSpinner';
import { ErrorBanner } from '../components/shared/ErrorBanner';
import { InvestigationModal } from '../components/investigation/InvestigationModal';

export const Transactions: React.FC = () => {
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Filters & Search
  const [searchTerm, setSearchTerm] = useState<string>('');
  const [selectedStatus, setSelectedStatus] = useState<string>('ALL');
  const [selectedRiskCategory, setSelectedRiskCategory] = useState<string>('ALL');
  const [selectedType, setSelectedType] = useState<string>('ALL');
  const [sortBy, setSortBy] = useState<'timestamp' | 'amount' | 'risk'>('timestamp');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');
  const [currentPage, setCurrentPage] = useState<number>(1);
  const itemsPerPage = 12;

  // Signature Feature: Investigation Mode Modal
  const [investigatingTxId, setInvestigatingTxId] = useState<string | null>(null);

  // Quick Ingest Modal
  const [showIngestModal, setShowIngestModal] = useState<boolean>(false);
  const [ingestAmount, setIngestAmount] = useState<string>('18500.00');
  const [ingestType, setIngestType] = useState<TransactionType>('TRANSFER');
  const [ingestChannel, setIngestChannel] = useState<TransactionChannel>('API');
  const [ingestSubmitting, setIngestSubmitting] = useState<boolean>(false);
  const [ingestSuccessMsg, setIngestSuccessMsg] = useState<string | null>(null);

  const fetchTransactions = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params: any = { limit: 100 };
      if (selectedStatus !== 'ALL') params.status = selectedStatus;

      const data = await transactionService.listTransactions(params);
      setTransactions(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load transaction surveillance ledger.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchTransactions();
  }, [selectedStatus]);

  // Client-side multi-filter & search & sort
  const filteredTransactions = useMemo(() => {
    return transactions
      .filter((tx) => {
        // Search term
        if (searchTerm) {
          const term = searchTerm.toLowerCase();
          const matchId = tx.external_tx_id.toLowerCase().includes(term);
          const matchUuid = tx.id.toLowerCase().includes(term);
          const matchAmount = String(tx.amount).includes(term);
          if (!matchId && !matchUuid && !matchAmount) return false;
        }

        // Risk category filter using aggregated risk (deterministic rules + ML)
        if (selectedRiskCategory !== 'ALL') {
          const score = Number(tx.ml_risk_score);
          const isCritical = tx.risk_level === 'CRITICAL' || tx.status === 'FLAGGED_BLOCKED' || score >= 0.85;
          const isHigh = !isCritical && (tx.risk_level === 'HIGH' || (score >= 0.7 && score < 0.85));
          const isMedium = !isCritical && !isHigh && (tx.risk_level === 'MEDIUM' || (score >= 0.45 && score < 0.7));
          const isLow = !isCritical && !isHigh && !isMedium && (tx.risk_level === 'LOW' || score < 0.45);

          if (selectedRiskCategory === 'CRITICAL' && !isCritical) return false;
          if (selectedRiskCategory === 'HIGH' && !isHigh) return false;
          if (selectedRiskCategory === 'MEDIUM' && !isMedium) return false;
          if (selectedRiskCategory === 'LOW' && !isLow) return false;
        }

        // Type filter
        if (selectedType !== 'ALL' && tx.tx_type !== selectedType) return false;

        return true;
      })
      .sort((a, b) => {
        let diff = 0;
        if (sortBy === 'timestamp') {
          diff = new Date(a.tx_timestamp).getTime() - new Date(b.tx_timestamp).getTime();
        } else if (sortBy === 'amount') {
          diff = Number(a.amount) - Number(b.amount);
        } else if (sortBy === 'risk') {
          diff = Number(a.ml_risk_score) - Number(b.ml_risk_score);
        }
        return sortOrder === 'desc' ? -diff : diff;
      });
  }, [transactions, searchTerm, selectedRiskCategory, selectedType, sortBy, sortOrder]);

  const totalPages = Math.ceil(filteredTransactions.length / itemsPerPage) || 1;
  const paginatedTransactions = filteredTransactions.slice(
    (currentPage - 1) * itemsPerPage,
    currentPage * itemsPerPage
  );

  const handleIngestSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIngestSubmitting(true);
    setIngestSuccessMsg(null);
    try {
      const res = await transactionService.ingestTransaction({
        external_tx_id: `TX-CYBER-${Date.now().toString().slice(-6)}`,
        amount: parseFloat(ingestAmount),
        currency: 'USD',
        tx_type: ingestType,
        channel: ingestChannel,
        latitude: 40.7128,
        longitude: -74.006,
      });

      setIngestSuccessMsg(
        `Transaction ${res.transaction.external_tx_id} ingested! Fraud Detected: ${res.fraud_detected}. Alerts: ${res.alerts.length}`
      );
      fetchTransactions();
      setTimeout(() => {
        setShowIngestModal(false);
        setIngestSuccessMsg(null);
      }, 2000);
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to ingest transaction.');
    } finally {
      setIngestSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-[#111914] p-4 rounded-xl border border-[#26352D] card-glow">
        <div>
          <h2 className="text-sm font-bold font-heading text-[#E8F0EA] tracking-wide uppercase flex items-center space-x-2">
            <Activity className="w-4 h-4 text-[#55E6A5]" />
            <span>Transaction Intelligence & Forensics</span>
          </h2>
          <p className="text-xs text-[#82968B] mt-0.5">
            Continuous surveillance stream of incoming transactions with dual SQL rules & ML anomaly assessment.
          </p>
        </div>

        <div className="flex items-center space-x-3 text-xs font-mono">
          <button
            onClick={() => setShowIngestModal(true)}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-[#55E6A5] hover:bg-[#55E6A5]/90 text-black font-semibold font-heading transition shadow-[0_0_15px_-3px_rgba(85,230,165,0.4)]"
          >
            <Plus className="w-4 h-4 text-black" />
            <span>Simulate Transaction</span>
          </button>

          <button
            onClick={fetchTransactions}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-[#17211A] hover:bg-[#26352D] text-[#55E6A5] border border-[#26352D] transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={fetchTransactions} />}

      {/* Advanced Filter & Search Toolbar */}
      <div className="bg-[#111914] p-4 rounded-xl border border-[#26352D] space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          {/* Search box */}
          <div className="lg:col-span-2 relative">
            <Search className="absolute left-3 top-2.5 w-4 h-4 text-[#82968B]" />
            <input
              type="text"
              placeholder="Search reference ID, UUID, or amount..."
              value={searchTerm}
              onChange={(e) => {
                setSearchTerm(e.target.value);
                setCurrentPage(1);
              }}
              className="w-full bg-[#080B09] border border-[#26352D] rounded-lg pl-9 pr-3 py-1.5 text-xs text-[#E8F0EA] placeholder-[#82968B] font-mono focus:outline-none focus:border-[#55E6A5]"
            />
          </div>

          {/* Status Filter */}
          <div>
            <select
              value={selectedStatus}
              onChange={(e) => {
                setSelectedStatus(e.target.value);
                setCurrentPage(1);
              }}
              className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-1.5 text-xs text-[#E8F0EA] font-mono focus:outline-none focus:border-[#55E6A5]"
            >
              <option value="ALL">All Statuses</option>
              <option value="COMPLETED">COMPLETED</option>
              <option value="FLAGGED_BLOCKED">FLAGGED_BLOCKED</option>
              <option value="PENDING">PENDING</option>
              <option value="DECLINED">DECLINED</option>
            </select>
          </div>

          {/* ML Risk Band Filter */}
          <div>
            <select
              value={selectedRiskCategory}
              onChange={(e) => {
                setSelectedRiskCategory(e.target.value);
                setCurrentPage(1);
              }}
              className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-1.5 text-xs text-[#E8F0EA] font-mono focus:outline-none focus:border-[#55E6A5]"
            >
              <option value="ALL">All Risk Bands</option>
              <option value="CRITICAL">Critical Risk (≥ 85% or Rule Blocked)</option>
              <option value="HIGH">High Risk (70-85%)</option>
              <option value="MEDIUM">Medium Risk (45-70%)</option>
              <option value="LOW">Low Risk (&lt; 45%)</option>
            </select>
          </div>

          {/* Sort By */}
          <div className="flex items-center space-x-1">
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as any)}
              className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-1.5 text-xs text-[#E8F0EA] font-mono focus:outline-none focus:border-[#55E6A5]"
            >
              <option value="timestamp">Sort: Time</option>
              <option value="amount">Sort: Amount</option>
              <option value="risk">Sort: Risk Score</option>
            </select>
            <button
              onClick={() => setSortOrder((o) => (o === 'asc' ? 'desc' : 'asc'))}
              className="p-1.5 rounded-lg bg-[#080B09] border border-[#26352D] text-[#82968B] hover:text-[#55E6A5]"
              title={`Toggle sort direction (current: ${sortOrder.toUpperCase()})`}
            >
              <ArrowUpDown className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        <div className="flex items-center justify-between text-[11px] font-mono text-[#82968B] pt-2 border-t border-[#26352D]/60">
          <span>Showing {paginatedTransactions.length} of {filteredTransactions.length} matching transactions</span>
          <span>Click any row to open the full Forensic Investigation Workspace</span>
        </div>
      </div>

      {/* Transactions Table */}
      <div className="bg-[#111914] border border-[#26352D] rounded-xl overflow-hidden shadow-lg">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead className="bg-[#080B09] border-b border-[#26352D] text-[10px] uppercase text-[#82968B]">
              <tr>
                <th className="py-3 px-4">Reference ID</th>
                <th className="py-3 px-4">Timestamp (UTC)</th>
                <th className="py-3 px-4">Channel / Type</th>
                <th className="py-3 px-4">Amount</th>
                <th className="py-3 px-4">ML Anomaly Score</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Investigation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#26352D]/60">
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="py-12 text-center text-[#82968B]">
                    <LoadingSpinner message="Scanning financial surveillance stream..." />
                  </td>
                </tr>
              ) : paginatedTransactions.length > 0 ? (
                paginatedTransactions.map((tx) => {
                  const score = Number(tx.ml_risk_score);
                  const isCritical = tx.risk_level === 'CRITICAL' || tx.status === 'FLAGGED_BLOCKED' || score >= 0.85;
                  const isHigh = !isCritical && (tx.risk_level === 'HIGH' || score >= 0.7);
                  const isMedium = !isCritical && !isHigh && (tx.risk_level === 'MEDIUM' || score >= 0.45);
                  return (
                    <tr
                      key={tx.id}
                      onClick={() => setInvestigatingTxId(tx.id)}
                      className="hover:bg-[#17211A] transition cursor-pointer group"
                    >
                      <td className="py-3 px-4">
                        <span className="font-bold text-[#55E6A5] group-hover:underline">
                          {tx.external_tx_id}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-[#82968B]">
                        {new Date(tx.tx_timestamp).toLocaleString([], {
                          month: 'short',
                          day: '2-digit',
                          hour: '2-digit',
                          minute: '2-digit',
                          second: '2-digit',
                        })}
                      </td>
                      <td className="py-3 px-4 text-[#E8F0EA]">
                        <span className="block">{tx.tx_type}</span>
                        <span className="text-[10px] text-[#82968B]">{tx.channel}</span>
                      </td>
                      <td className="py-3 px-4 text-[#E8F0EA] font-bold">
                        ${Number(tx.amount).toLocaleString(undefined, { minimumFractionDigits: 2 })}
                      </td>
                      <td className="py-3 px-4">
                        <div className="flex items-center space-x-2">
                          <div className="w-16 bg-[#080B09] h-2 rounded-full overflow-hidden border border-[#26352D]">
                            <div
                              className={`h-full rounded-full ${
                                isCritical
                                  ? 'bg-[#F06A6A]'
                                  : isHigh || isMedium
                                  ? 'bg-[#F5B85C]'
                                  : 'bg-[#55E6A5]'
                              }`}
                              style={{ width: `${Math.min(100, Math.max(5, isCritical ? 100 : score * 100))}%` }}
                            ></div>
                          </div>
                          <span
                            className={`font-semibold ${
                              isCritical ? 'text-[#F06A6A]' : isHigh ? 'text-[#F5B85C]' : 'text-[#82968B]'
                            }`}
                          >
                            {isCritical && tx.status === 'FLAGGED_BLOCKED' && score < 0.85
                              ? `${(score * 100).toFixed(0)}% (BLOCKED)`
                              : `${(score * 100).toFixed(0)}%`}
                          </span>
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <Badge value={tx.status} size="sm" />
                      </td>
                      <td className="py-3 px-4 text-right">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            setInvestigatingTxId(tx.id);
                          }}
                          className="px-2.5 py-1 text-[11px] rounded bg-[#17211A] hover:bg-[#55E6A5]/20 text-[#55E6A5] border border-[#26352D] hover:border-[#55E6A5]/40 transition inline-flex items-center space-x-1"
                        >
                          <FileSearch className="w-3.5 h-3.5" />
                          <span>Forensics</span>
                        </button>
                      </td>
                    </tr>
                  );
                })
              ) : (
                <tr>
                  <td colSpan={7} className="py-12 text-center text-[#82968B]">
                    No transactions match the selected filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Footer */}
        {totalPages > 1 && (
          <div className="p-3 bg-[#080B09] border-t border-[#26352D] flex items-center justify-between text-xs font-mono">
            <button
              disabled={currentPage === 1}
              onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
              className="px-3 py-1 rounded bg-[#111914] hover:bg-[#17211A] text-[#E8F0EA] border border-[#26352D] disabled:opacity-40"
            >
              Previous
            </button>
            <span className="text-[#82968B]">
              Page {currentPage} of {totalPages}
            </span>
            <button
              disabled={currentPage === totalPages}
              onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
              className="px-3 py-1 rounded bg-[#111914] hover:bg-[#17211A] text-[#E8F0EA] border border-[#26352D] disabled:opacity-40"
            >
              Next
            </button>
          </div>
        )}
      </div>

      {/* Signature Feature: Investigation Mode Workspace */}
      {investigatingTxId && (
        <InvestigationModal
          transactionId={investigatingTxId}
          onClose={() => setInvestigatingTxId(null)}
        />
      )}

      {/* Ingest Simulation Modal */}
      {showIngestModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
          <div className="w-full max-w-md bg-[#0D120F] border border-[#26352D] rounded-xl p-6 shadow-2xl">
            <div className="flex items-center justify-between pb-3 border-b border-[#26352D]">
              <h3 className="text-sm font-bold text-[#E8F0EA] font-heading flex items-center space-x-2">
                <Plus className="w-4 h-4 text-[#55E6A5]" />
                <span>Simulate Inbound Transaction</span>
              </h3>
              <button onClick={() => setShowIngestModal(false)} className="text-[#82968B] hover:text-[#E8F0EA]">
                <X className="w-4 h-4" />
              </button>
            </div>

            {ingestSuccessMsg && (
              <div className="mt-3 p-3 rounded-lg bg-[#55E6A5]/10 border border-[#55E6A5]/30 text-[#55E6A5] text-xs font-mono flex items-center space-x-2">
                <CheckCircle className="w-4 h-4 flex-shrink-0" />
                <span>{ingestSuccessMsg}</span>
              </div>
            )}

            <form onSubmit={handleIngestSubmit} className="mt-4 space-y-4 text-xs font-mono">
              <div>
                <label className="text-[#82968B] block mb-1">TRANSACTION AMOUNT ($)</label>
                <input
                  type="number"
                  step="0.01"
                  required
                  value={ingestAmount}
                  onChange={(e) => setIngestAmount(e.target.value)}
                  className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-2 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5]"
                />
                <span className="text-[10px] text-[#82968B] mt-1 block">
                  Tip: Amounts ≥ $10,000 trigger High-Amount SQL rule.
                </span>
              </div>

              <div>
                <label className="text-[#82968B] block mb-1">TRANSACTION TYPE</label>
                <select
                  value={ingestType}
                  onChange={(e) => setIngestType(e.target.value as any)}
                  className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-2 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5]"
                >
                  <option value="TRANSFER">TRANSFER</option>
                  <option value="PAYMENT">PAYMENT</option>
                  <option value="WITHDRAWAL">WITHDRAWAL</option>
                  <option value="DEPOSIT">DEPOSIT</option>
                </select>
              </div>

              <div>
                <label className="text-[#82968B] block mb-1">CHANNEL</label>
                <select
                  value={ingestChannel}
                  onChange={(e) => setIngestChannel(e.target.value as any)}
                  className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-2 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5]"
                >
                  <option value="API">API</option>
                  <option value="WEB">WEB</option>
                  <option value="MOBILE_APP">MOBILE_APP</option>
                  <option value="WIRE_TRANSFER">WIRE_TRANSFER</option>
                </select>
              </div>

              <div className="pt-2 flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setShowIngestModal(false)}
                  className="px-3 py-2 rounded-lg bg-[#17211A] text-[#82968B] hover:text-[#E8F0EA] border border-[#26352D]"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={ingestSubmitting}
                  className="px-4 py-2 rounded-lg bg-[#55E6A5] text-black font-semibold font-heading hover:bg-[#55E6A5]/90 transition disabled:opacity-50"
                >
                  {ingestSubmitting ? 'Processing Rules...' : 'Submit & Ingest'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
