import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ShieldAlert,
  X,
  Activity,
  AlertTriangle,
  Cpu,
  Clock,
  Smartphone,
  CreditCard,
  User,
  ArrowRight,
  ExternalLink,
  Copy,
  Check,
  Briefcase,
  Layers,
  MapPin,
  CheckCircle,
  Hash,
  AlertOctagon,
  Share2,
} from 'lucide-react';
import { transactionService } from '../../services/api/transaction.service';
import { mlService } from '../../services/api/ml.service';
import { alertService } from '../../services/api/alert.service';
import { caseService } from '../../services/api/case.service';
import { entityService } from '../../services/api/entity.service';
import { graphService } from '../../services/api/graph.service';
import {
  Transaction,
  MLPrediction,
  FraudAlert,
  InvestigationCase,
  Customer,
  Account,
  Device,
} from '../../types';
import { Badge } from '../shared/Badge';
import { LoadingSpinner } from '../shared/LoadingSpinner';

interface InvestigationModalProps {
  transactionId: string;
  onClose: () => void;
}

export const InvestigationModal: React.FC<InvestigationModalProps> = ({
  transactionId,
  onClose,
}) => {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState<'dossier' | 'entities' | 'detection' | 'timeline' | 'cases'>('dossier');

  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [tx, setTx] = useState<Transaction | null>(null);
  const [mlPrediction, setMlPrediction] = useState<MLPrediction | null>(null);
  const [alerts, setAlerts] = useState<FraudAlert[]>([]);
  const [allCases, setAllCases] = useState<InvestigationCase[]>([]);
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [sourceAccount, setSourceAccount] = useState<Account | null>(null);
  const [destinationAccount, setDestinationAccount] = useState<Account | null>(null);
  const [device, setDevice] = useState<Device | null>(null);
  const [historyTxs, setHistoryTxs] = useState<Transaction[]>([]);

  // Action states
  const [copied, setCopied] = useState<boolean>(false);
  const [isAttaching, setIsAttaching] = useState<boolean>(false);
  const [attachSuccess, setAttachSuccess] = useState<string | null>(null);

  useEffect(() => {
    let isMounted = true;

    const loadForensicData = async () => {
      setIsLoading(true);
      try {
        // Step 1: Fetch transaction, prediction, alerts, and cases in parallel
        const [txRes, mlRes, alertsRes, casesRes] = await Promise.allSettled([
          transactionService.getTransaction(transactionId),
          mlService.getPrediction(transactionId),
          alertService.listAlerts({ transaction_id: transactionId }),
          caseService.listCases({ limit: 20 }),
        ]);

        if (!isMounted) return;

        const loadedTx = txRes.status === 'fulfilled' ? txRes.value : null;
        setTx(loadedTx);
        setMlPrediction(mlRes.status === 'fulfilled' ? mlRes.value : null);
        setAlerts(alertsRes.status === 'fulfilled' ? alertsRes.value : []);
        setAllCases(casesRes.status === 'fulfilled' ? casesRes.value : []);

        // Step 2: Correlate entities using transaction relationships
        if (loadedTx) {
          const promises: Promise<any>[] = [];

          if (loadedTx.source_account_id) {
            promises.push(
              entityService.getAccount(loadedTx.source_account_id).catch(() => null)
            );
            promises.push(
              transactionService.listTransactions({ account_id: loadedTx.source_account_id, limit: 6 }).catch(() => [])
            );
          } else {
            promises.push(Promise.resolve(null));
            promises.push(Promise.resolve([]));
          }

          if (loadedTx.destination_account_id) {
            promises.push(
              entityService.getAccount(loadedTx.destination_account_id).catch(() => null)
            );
          } else {
            promises.push(Promise.resolve(null));
          }

          const [srcAcc, hist, dstAcc] = await Promise.all(promises);

          if (!isMounted) return;

          setSourceAccount(srcAcc);
          setHistoryTxs(Array.isArray(hist) ? hist : []);
          setDestinationAccount(dstAcc);

          // Step 3: If source account has customer_id, fetch Customer
          if (srcAcc?.customer_id) {
            try {
              const cust = await entityService.getCustomer(srcAcc.customer_id);
              if (isMounted) setCustomer(cust);
            } catch (e) {
              // ignore
            }
          }
        }
      } catch (err) {
        // ignore
      } finally {
        if (isMounted) setIsLoading(false);
      }
    };

    loadForensicData();

    return () => {
      isMounted = false;
    };
  }, [transactionId]);

  const copyForensicSummary = () => {
    if (!tx) return;
    const summary = `[FRAUDLENS CYBER FORENSICS DOSSIER]
Transaction ID: ${tx.id}
Reference: ${tx.external_tx_id}
Amount: $${Number(tx.amount).toFixed(2)} ${tx.currency}
Channel: ${tx.channel} | Type: ${tx.tx_type} | Status: ${tx.status}
Timestamp: ${tx.tx_timestamp}
ML Anomaly Score: ${mlPrediction ? (mlPrediction.anomaly_score * 100).toFixed(1) + '%' : 'N/A'}
Triggered Alerts: ${alerts.map((a) => `${a.alert_title} (${a.severity})`).join(', ') || 'None'}
Customer: ${customer ? `${customer.first_name} ${customer.last_name} (${customer.external_customer_id})` : 'Unassigned'}
Generated: ${new Date().toISOString()}`;

    navigator.clipboard.writeText(summary);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleAttachToCase = async (caseId: string) => {
    if (!tx) return;
    setIsAttaching(true);
    try {
      await caseService.attachTransaction(
        caseId,
        tx.id,
        `Attached during Investigation Mode triage. ML score: ${mlPrediction?.anomaly_score ?? 'N/A'}`
      );
      setAttachSuccess(`Transaction linked to case dossier successfully.`);
      setTimeout(() => setAttachSuccess(null), 3000);
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to attach transaction to case.');
    } finally {
      setIsAttaching(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6 bg-black/85 backdrop-blur-md animate-in fade-in duration-200">
      <div className="w-full max-w-5xl h-[90vh] bg-[#0D120F] border border-[#26352D] rounded-2xl shadow-[0_0_60px_rgba(0,0,0,0.9)] flex flex-col overflow-hidden">
        {/* Workspace Top Header */}
        <div className="p-4 sm:px-6 bg-[#111914] border-b border-[#26352D] flex items-center justify-between flex-shrink-0">
          <div className="flex items-center space-x-3">
            <div className="p-2.5 rounded-xl bg-[#17211A] border border-[#55E6A5]/40 text-[#55E6A5] shadow-[0_0_15px_-3px_rgba(85,230,165,0.3)]">
              <ShieldAlert className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className="text-[10px] font-mono uppercase tracking-widest text-[#55E6A5]">
                  FORENSIC INVESTIGATION WORKSPACE //
                </span>
                <span className="text-xs font-mono text-[#82968B]">ID: {transactionId}</span>
              </div>
              <h2 className="text-lg font-bold text-[#E8F0EA] font-heading flex items-center space-x-2">
                <span>{tx ? tx.external_tx_id : 'Loading Transaction...'}</span>
                {tx && <Badge value={tx.status} size="sm" />}
              </h2>
            </div>
          </div>

          <div className="flex items-center space-x-2">
            <button
              onClick={copyForensicSummary}
              className="hidden sm:flex items-center space-x-1.5 px-3 py-1.5 text-xs font-mono rounded-lg bg-[#17211A] hover:bg-[#26352D] text-[#E8F0EA] border border-[#26352D] transition"
              title="Copy Forensic Digest to clipboard"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-[#55E6A5]" /> : <Copy className="w-3.5 h-3.5 text-[#82968B]" />}
              <span>{copied ? 'Copied' : 'Digest'}</span>
            </button>

            {tx?.source_account_id && (
              <button
                onClick={() => {
                  navigate(`/graph?entity=ACCOUNT&id=${tx.source_account_id}`);
                  onClose();
                }}
                className="hidden sm:flex items-center space-x-1.5 px-3 py-1.5 text-xs font-mono rounded-lg bg-[#17211A] hover:bg-[#55E6A5]/20 text-[#55E6A5] border border-[#26352D] transition"
              >
                <Share2 className="w-3.5 h-3.5" />
                <span>Trace Graph</span>
              </button>
            )}

            <button
              onClick={onClose}
              className="p-1.5 rounded-lg text-[#82968B] hover:text-[#E8F0EA] hover:bg-[#17211A] transition"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="px-6 bg-[#111914] border-b border-[#26352D] flex items-center space-x-2 overflow-x-auto flex-shrink-0 text-xs font-mono">
          {[
            { id: 'dossier', label: 'Forensic Dossier' },
            { id: 'entities', label: 'Entities & Accounts' },
            { id: 'detection', label: `Detection Rules & ML (${alerts.length})` },
            { id: 'timeline', label: 'Activity Timeline' },
            { id: 'cases', label: 'Case Docket' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`py-3 px-3.5 border-b-2 font-medium transition whitespace-nowrap ${
                activeTab === tab.id
                  ? 'border-[#55E6A5] text-[#55E6A5] bg-[#17211A]/50'
                  : 'border-transparent text-[#82968B] hover:text-[#E8F0EA]'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Workspace Body */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 bg-[#080B09]">
          {isLoading ? (
            <LoadingSpinner message="Aggregating multi-source forensic evidence..." />
          ) : !tx ? (
            <div className="py-16 text-center text-[#82968B] font-mono text-xs">
              Transaction details could not be retrieved.
            </div>
          ) : (
            <div className="space-y-6">
              {/* TAB 1: FORENSIC DOSSIER */}
              {activeTab === 'dossier' && (
                <div className="space-y-6">
                  {/* Key Metrics Banner */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                    <div className="bg-[#111914] border border-[#26352D] rounded-xl p-4">
                      <span className="text-[10px] font-mono uppercase text-[#82968B]">Transaction Amount</span>
                      <p className="text-2xl font-bold font-mono text-[#E8F0EA] mt-1">
                        ${Number(tx.amount).toLocaleString(undefined, { minimumFractionDigits: 2 })}{' '}
                        <span className="text-xs text-[#82968B]">{tx.currency}</span>
                      </p>
                      <span className="text-[11px] font-mono text-[#55E6A5] mt-1 block">
                        Channel: {tx.channel}
                      </span>
                    </div>

                    <div className="bg-[#111914] border border-[#26352D] rounded-xl p-4">
                      <span className="text-[10px] font-mono uppercase text-[#82968B]">ML Anomaly Score</span>
                      <p className="text-2xl font-bold font-mono text-[#55E6A5] mt-1">
                        {mlPrediction ? (mlPrediction.anomaly_score * 100).toFixed(1) + '%' : (Number(tx.ml_risk_score) * 100).toFixed(1) + '%'}
                      </p>
                      <span className="text-[11px] font-mono text-[#82968B] mt-1 block">
                        Model: {mlPrediction?.model_version || 'IsolationForest_v1.0'}
                      </span>
                    </div>

                    <div className="bg-[#111914] border border-[#26352D] rounded-xl p-4">
                      <span className="text-[10px] font-mono uppercase text-[#82968B]">SQL Rule Violations</span>
                      <p className={`text-2xl font-bold font-mono mt-1 ${alerts.length > 0 ? 'text-[#F06A6A]' : 'text-[#55E6A5]'}`}>
                        {alerts.length} Triggered
                      </p>
                      <span className="text-[11px] font-mono text-[#82968B] mt-1 block truncate">
                        {alerts.map((a) => a.severity).includes('CRITICAL') ? 'CRITICAL severity match' : 'Evaluated realtime'}
                      </span>
                    </div>

                    <div className="bg-[#111914] border border-[#26352D] rounded-xl p-4">
                      <span className="text-[10px] font-mono uppercase text-[#82968B]">Surveillance Decision</span>
                      <div className="mt-1.5">
                        <Badge value={tx.status} size="md" />
                      </div>
                      <span className="text-[11px] font-mono text-[#82968B] mt-1 block">
                        Timestamp: {new Date(tx.tx_timestamp).toLocaleTimeString()}
                      </span>
                    </div>
                  </div>

                  {/* Dual Detection Summary Card */}
                  <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5">
                    <h3 className="text-sm font-bold text-[#E8F0EA] font-heading uppercase tracking-wide flex items-center space-x-2 mb-3">
                      <Cpu className="w-4 h-4 text-[#55E6A5]" />
                      <span>Hybrid Detection Telemetry (Rules + ML)</span>
                    </h3>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs font-mono">
                      <div className="p-3.5 rounded-lg bg-[#17211A] border border-[#26352D]">
                        <span className="text-[11px] text-[#55E6A5] font-semibold block mb-1">
                          Deterministic SQL Rule Engine
                        </span>
                        {alerts.length > 0 ? (
                          <ul className="space-y-1.5 mt-2">
                            {alerts.map((a) => (
                              <li key={a.id} className="flex items-start justify-between">
                                <span className="text-[#E8F0EA]">{a.alert_title}</span>
                                <Badge value={a.severity} size="sm" />
                              </li>
                            ))}
                          </ul>
                        ) : (
                          <p className="text-[#82968B] mt-2">No deterministic SQL fraud rules triggered.</p>
                        )}
                      </div>

                      <div className="p-3.5 rounded-lg bg-[#17211A] border border-[#26352D]">
                        <span className="text-[11px] text-[#55E6A5] font-semibold block mb-1">
                          Isolation Forest Anomaly Classifier
                        </span>
                        <div className="space-y-1.5 mt-2 text-[#E8F0EA]">
                          <div className="flex justify-between">
                            <span className="text-[#82968B]">Anomaly Score:</span>
                            <span className="font-bold text-[#55E6A5]">
                              {mlPrediction ? (mlPrediction.anomaly_score * 100).toFixed(2) + '%' : '0.00%'}
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-[#82968B]">Risk Classification:</span>
                            <Badge value={mlPrediction?.risk_category || 'LOW'} size="sm" />
                          </div>
                          <p className="text-[10px] text-[#82968B] pt-1 border-t border-[#26352D]">
                            *Note: Anomaly scores reflect behavioral deviations across 12 features and do not automatically constitute confirmed fraud.
                          </p>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Transaction Metadata Table */}
                  <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5">
                    <h3 className="text-sm font-bold text-[#E8F0EA] font-heading uppercase tracking-wide mb-3">
                      Cryptographic & Ledger Metadata
                    </h3>
                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs font-mono">
                      <div>
                        <span className="text-[#82968B] block text-[10px]">INTERNAL UUID</span>
                        <span className="text-[#E8F0EA] break-all">{tx.id}</span>
                      </div>
                      <div>
                        <span className="text-[#82968B] block text-[10px]">EXTERNAL REFERENCE</span>
                        <span className="text-[#55E6A5] font-semibold">{tx.external_tx_id}</span>
                      </div>
                      <div>
                        <span className="text-[#82968B] block text-[10px]">TRANSACTION TYPE</span>
                        <span className="text-[#E8F0EA]">{tx.tx_type}</span>
                      </div>
                      <div>
                        <span className="text-[#82968B] block text-[10px]">CHANNEL</span>
                        <span className="text-[#E8F0EA]">{tx.channel}</span>
                      </div>
                      <div>
                        <span className="text-[#82968B] block text-[10px]">GPS COORDINATES</span>
                        <span className="text-[#E8F0EA]">
                          {tx.latitude && tx.longitude ? `${Number(tx.latitude).toFixed(4)}, ${Number(tx.longitude).toFixed(4)}` : 'N/A'}
                        </span>
                      </div>
                      <div>
                        <span className="text-[#82968B] block text-[10px]">EXECUTION TIME (UTC)</span>
                        <span className="text-[#E8F0EA]">{new Date(tx.tx_timestamp).toISOString()}</span>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* TAB 2: ENTITIES & ACCOUNTS */}
              {activeTab === 'entities' && (
                <div className="space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    {/* Customer 360 Card */}
                    <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5 space-y-3">
                      <div className="flex items-center space-x-2 text-[#55E6A5] font-heading text-sm font-bold uppercase tracking-wide">
                        <User className="w-4 h-4" />
                        <span>Account Holder Profile</span>
                      </div>
                      {customer ? (
                        <div className="space-y-2 text-xs font-mono">
                          <div className="flex justify-between border-b border-[#26352D] pb-1.5">
                            <span className="text-[#82968B]">Full Name:</span>
                            <span className="text-[#E8F0EA] font-semibold">
                              {customer.first_name} {customer.last_name}
                            </span>
                          </div>
                          <div className="flex justify-between border-b border-[#26352D] pb-1.5">
                            <span className="text-[#82968B]">External ID:</span>
                            <span className="text-[#55E6A5]">{customer.external_customer_id}</span>
                          </div>
                          <div className="flex justify-between border-b border-[#26352D] pb-1.5">
                            <span className="text-[#82968B]">Email Address:</span>
                            <span className="text-[#E8F0EA]">{customer.email}</span>
                          </div>
                          <div className="flex justify-between border-b border-[#26352D] pb-1.5">
                            <span className="text-[#82968B]">KYC Status:</span>
                            <Badge value={customer.kyc_status} size="sm" />
                          </div>
                          <div className="flex justify-between">
                            <span className="text-[#82968B]">Baseline Risk:</span>
                            <Badge value={customer.risk_level || 'LOW'} size="sm" />
                          </div>
                        </div>
                      ) : (
                        <p className="text-xs text-[#82968B] font-mono py-4">
                          No direct customer record linked to source account.
                        </p>
                      )}
                    </div>

                    {/* Source & Destination Accounts */}
                    <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5 space-y-3">
                      <div className="flex items-center space-x-2 text-[#55E6A5] font-heading text-sm font-bold uppercase tracking-wide">
                        <CreditCard className="w-4 h-4" />
                        <span>Monetary Instruments</span>
                      </div>
                      <div className="space-y-3 text-xs font-mono">
                        <div className="p-3 rounded-lg bg-[#17211A] border border-[#26352D]">
                          <span className="text-[10px] text-[#82968B] uppercase block">SOURCE ACCOUNT</span>
                          <span className="text-sm font-bold text-[#E8F0EA] block">
                            {sourceAccount ? sourceAccount.account_number : tx.source_account_id || 'EXTERNAL DEPOSIT'}
                          </span>
                          <div className="flex justify-between text-[11px] text-[#82968B] mt-1">
                            <span>Type: {sourceAccount?.account_type || 'CHECKING'}</span>
                            <span>Balance: ${sourceAccount ? Number(sourceAccount.balance).toLocaleString() : '—'}</span>
                          </div>
                        </div>

                        <div className="p-3 rounded-lg bg-[#17211A] border border-[#26352D]">
                          <span className="text-[10px] text-[#82968B] uppercase block">DESTINATION COUNTERPARTY</span>
                          <span className="text-sm font-bold text-[#E8F0EA] block">
                            {destinationAccount ? destinationAccount.account_number : tx.destination_account_id || 'MERCHANT DISBURSEMENT'}
                          </span>
                          <div className="flex justify-between text-[11px] text-[#82968B] mt-1">
                            <span>Type: {destinationAccount?.account_type || 'SAVINGS'}</span>
                            <span>Currency: {tx.currency}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Historical Account Transactions */}
                  <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5">
                    <h3 className="text-sm font-bold text-[#E8F0EA] font-heading uppercase tracking-wide mb-3">
                      Recent Account Spending History (Last {historyTxs.length} Transactions)
                    </h3>
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs font-mono">
                        <thead className="text-[10px] uppercase text-[#82968B] bg-[#080B09] border-b border-[#26352D]">
                          <tr>
                            <th className="py-2 px-3">Date</th>
                            <th className="py-2 px-3">Reference</th>
                            <th className="py-2 px-3">Type</th>
                            <th className="py-2 px-3">Amount</th>
                            <th className="py-2 px-3">Status</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#26352D]/60">
                          {historyTxs.map((ht) => (
                            <tr key={ht.id} className={ht.id === tx.id ? 'bg-[#55E6A5]/10 font-bold' : ''}>
                              <td className="py-2 px-3 text-[#82968B]">
                                {new Date(ht.tx_timestamp).toLocaleDateString()}
                              </td>
                              <td className="py-2 px-3 text-[#E8F0EA]">{ht.external_tx_id}</td>
                              <td className="py-2 px-3 text-[#82968B]">{ht.tx_type}</td>
                              <td className="py-2 px-3 text-[#55E6A5]">
                                ${Number(ht.amount).toFixed(2)}
                              </td>
                              <td className="py-2 px-3">
                                <Badge value={ht.status} size="sm" />
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              )}

              {/* TAB 3: DETECTION RULES & ML BREAKDOWN */}
              {activeTab === 'detection' && (
                <div className="space-y-6">
                  {/* SQL Rule Contexts */}
                  <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5">
                    <h3 className="text-sm font-bold text-[#E8F0EA] font-heading uppercase tracking-wide mb-3">
                      Deterministic Fraud Rule Matches
                    </h3>
                    {alerts.length > 0 ? (
                      <div className="space-y-3">
                        {alerts.map((al) => (
                          <div key={al.id} className="p-4 rounded-lg bg-[#17211A] border border-[#26352D] space-y-2">
                            <div className="flex items-center justify-between">
                              <span className="text-sm font-bold text-[#E8F0EA] font-heading">{al.alert_title}</span>
                              <Badge value={al.severity} size="sm" />
                            </div>
                            <div className="bg-[#080B09] p-2.5 rounded border border-[#26352D] font-mono text-xs text-[#82968B]">
                              <span className="text-[10px] uppercase text-[#55E6A5] block mb-1">TRIGGER CONTEXT DATA</span>
                              <pre className="text-[#E8F0EA] overflow-x-auto whitespace-pre-wrap">
                                {JSON.stringify(al.context_data, null, 2)}
                              </pre>
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-[#82968B] font-mono py-4">No deterministic SQL rules triggered.</p>
                    )}
                  </div>

                  {/* ML Feature Snapshot */}
                  <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5">
                    <h3 className="text-sm font-bold text-[#E8F0EA] font-heading uppercase tracking-wide mb-3">
                      Isolation Forest Feature Vector Snapshot (12 Dimensions)
                    </h3>
                    {mlPrediction?.feature_snapshot ? (
                      <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3 font-mono text-xs">
                        {Object.entries(mlPrediction.feature_snapshot).map(([featName, val]) => (
                          <div key={featName} className="p-2.5 rounded-lg bg-[#17211A] border border-[#26352D]">
                            <span className="text-[10px] text-[#82968B] uppercase block truncate">{featName}</span>
                            <span className="text-sm font-bold text-[#55E6A5]">
                              {typeof val === 'number' ? Number(val).toFixed(3) : String(val)}
                            </span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-[#82968B] font-mono py-4">Feature snapshot telemetry not recorded for this model version.</p>
                    )}
                  </div>
                </div>
              )}

              {/* TAB 4: CHRONOLOGICAL TIMELINE */}
              {activeTab === 'timeline' && (
                <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5">
                  <h3 className="text-sm font-bold text-[#E8F0EA] font-heading uppercase tracking-wide mb-4">
                    Forensic Chronological Timeline
                  </h3>
                  <div className="space-y-6 relative border-l-2 border-[#26352D] ml-3 pl-5 text-xs font-mono">
                    <div className="relative">
                      <span className="absolute -left-[27px] top-1 w-3.5 h-3.5 rounded-full bg-[#55E6A5] border-2 border-[#0D120F]"></span>
                      <p className="text-xs text-[#82968B]">{new Date(tx.tx_timestamp).toUTCString()}</p>
                      <h4 className="text-sm font-bold text-[#E8F0EA] mt-0.5">Transaction Ingested</h4>
                      <p className="text-[#82968B] mt-0.5">
                        Amount: ${Number(tx.amount).toFixed(2)} {tx.currency} via channel {tx.channel}
                      </p>
                    </div>

                    {alerts.map((al) => (
                      <div key={al.id} className="relative">
                        <span className="absolute -left-[27px] top-1 w-3.5 h-3.5 rounded-full bg-[#F06A6A] border-2 border-[#0D120F]"></span>
                        <p className="text-xs text-[#82968B]">{new Date(al.created_at).toUTCString()}</p>
                        <h4 className="text-sm font-bold text-[#F06A6A] mt-0.5">Fraud Alert Generated: {al.alert_title}</h4>
                        <p className="text-[#82968B] mt-0.5">
                          Severity: {al.severity} | Risk Score: {Number(al.risk_score).toFixed(2)}
                        </p>
                      </div>
                    ))}

                    <div className="relative">
                      <span className="absolute -left-[27px] top-1 w-3.5 h-3.5 rounded-full bg-[#55E6A5] border-2 border-[#0D120F]"></span>
                      <p className="text-xs text-[#82968B]">{new Date(tx.created_at).toUTCString()}</p>
                      <h4 className="text-sm font-bold text-[#E8F0EA] mt-0.5">Graph Edges Materialized</h4>
                      <p className="text-[#82968B] mt-0.5">
                        Topology links established in PostgreSQL money flow graph.
                      </p>
                    </div>
                  </div>
                </div>
              )}

              {/* TAB 5: CASE DOCKET */}
              {activeTab === 'cases' && (
                <div className="space-y-6">
                  {attachSuccess && (
                    <div className="p-3 rounded-lg bg-[#55E6A5]/10 border border-[#55E6A5]/30 text-[#55E6A5] text-xs font-mono flex items-center space-x-2">
                      <CheckCircle className="w-4 h-4" />
                      <span>{attachSuccess}</span>
                    </div>
                  )}

                  <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5">
                    <div className="flex items-center justify-between mb-3">
                      <div>
                        <h3 className="text-sm font-bold text-[#E8F0EA] font-heading uppercase tracking-wide">
                          Attach to Active Case Docket
                        </h3>
                        <p className="text-xs text-[#82968B]">
                          Link this transaction as evidence to an open investigation case.
                        </p>
                      </div>
                      <button
                        onClick={() => {
                          navigate('/cases');
                          onClose();
                        }}
                        className="px-3 py-1.5 text-xs font-mono rounded-lg bg-[#17211A] hover:bg-[#55E6A5]/20 text-[#55E6A5] border border-[#26352D] transition flex items-center space-x-1.5"
                      >
                        <Briefcase className="w-3.5 h-3.5" />
                        <span>Create New Case</span>
                      </button>
                    </div>

                    <div className="space-y-2 mt-4">
                      {allCases.filter((c) => c.status === 'OPEN' || c.status === 'INVESTIGATING').map((c) => (
                        <div
                          key={c.id}
                          className="flex items-center justify-between p-3 rounded-lg bg-[#17211A] border border-[#26352D] text-xs font-mono"
                        >
                          <div>
                            <span className="text-[#55E6A5] font-bold block">{c.case_number}</span>
                            <span className="text-[#E8F0EA] block text-xs mt-0.5">{c.title}</span>
                          </div>
                          <div className="flex items-center space-x-3">
                            <Badge value={c.priority} size="sm" />
                            <button
                              disabled={isAttaching}
                              onClick={() => handleAttachToCase(c.id)}
                              className="px-3 py-1 rounded bg-[#55E6A5] hover:bg-[#55E6A5]/90 text-black font-semibold text-xs font-heading transition disabled:opacity-50"
                            >
                              Attach Evidence
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Workspace Footer */}
        <div className="p-4 px-6 bg-[#111914] border-t border-[#26352D] flex items-center justify-between flex-shrink-0 text-xs font-mono text-[#82968B]">
          <div className="flex items-center space-x-3">
            <span className="flex items-center space-x-1.5 text-[#55E6A5]">
              <span className="w-2 h-2 rounded-full bg-[#55E6A5] animate-pulse"></span>
              <span>CHAIN-OF-CUSTODY AUDIT ACTIVE</span>
            </span>
          </div>
          <button
            onClick={onClose}
            className="px-4 py-1.5 rounded-lg bg-[#17211A] hover:bg-[#26352D] text-[#E8F0EA] border border-[#26352D] transition"
          >
            Close Workspace
          </button>
        </div>
      </div>
    </div>
  );
};
