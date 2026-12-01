import React, { useState, useEffect } from 'react';
import {
  Cpu,
  Search,
  Activity,
  Layers,
  RefreshCw,
  CheckCircle,
  AlertTriangle,
  Play,
  Sliders,
  ShieldAlert,
  Info,
  Lock,
  Zap,
} from 'lucide-react';
import { mlService } from '../services/api/ml.service';
import { ModelInfo, MLStatistics, MLPrediction } from '../types';
import { Badge } from '../components/shared/Badge';
import { LoadingSpinner } from '../components/shared/LoadingSpinner';
import { ErrorBanner } from '../components/shared/ErrorBanner';
import { useAuth } from '../store/AuthContext';

export const MLAnalytics: React.FC = () => {
  const { user } = useAuth();
  const isAdmin = user?.role === 'ADMIN';

  const [modelInfo, setModelInfo] = useState<ModelInfo | null>(null);
  const [stats, setStats] = useState<MLStatistics | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Live Scorer
  const [targetTxId, setTargetTxId] = useState<string>('');
  const [prediction, setPrediction] = useState<MLPrediction | null>(null);
  const [isScoring, setIsScoring] = useState<boolean>(false);

  // Training Console
  const [trainSamples, setTrainSamples] = useState<number>(5000);
  const [trainContam, setTrainContam] = useState<number>(0.08);
  const [trainThreshold, setTrainThreshold] = useState<number>(0.7);
  const [isTraining, setIsTraining] = useState<boolean>(false);
  const [trainSuccessMsg, setTrainSuccessMsg] = useState<string | null>(null);

  const fetchMLData = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [infoRes, statsRes] = await Promise.all([
        mlService.getModelInfo(),
        mlService.getStatistics(),
      ]);
      setModelInfo(infoRes);
      setStats(statsRes);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to retrieve ML model state.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchMLData();
  }, []);

  const handlePredict = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!targetTxId.trim()) return;

    setIsScoring(true);
    try {
      const res = await mlService.predictTransaction(targetTxId.trim(), true);
      setPrediction(res);
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Transaction prediction failed. Enter a valid transaction UUID.');
    } finally {
      setIsScoring(false);
    }
  };

  const handleTriggerTraining = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsTraining(true);
    setTrainSuccessMsg(null);
    try {
      const res = await mlService.trainModel({
        n_samples: trainSamples,
        anomaly_ratio: trainContam,
        anomaly_threshold: trainThreshold,
      });
      setTrainSuccessMsg(
        `Isolation Forest re-trained to version ${res.model_version}! ROC-AUC: ${res.evaluation?.metrics?.roc_auc}.`
      );
      fetchMLData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Model training failed.');
    } finally {
      setIsTraining(false);
    }
  };

  if (isLoading) {
    return <LoadingSpinner message="Querying Isolation Forest model governance metrics..." />;
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-[#111914] p-4 rounded-xl border border-[#26352D] card-glow">
        <div>
          <h2 className="text-sm font-bold font-heading text-[#E8F0EA] tracking-wide uppercase flex items-center space-x-2">
            <Cpu className="w-4 h-4 text-[#55E6A5]" />
            <span>ML Anomaly Detection Intelligence & Governance</span>
          </h2>
          <p className="text-xs text-[#82968B] mt-0.5">
            Isolation Forest unsupervised anomaly detection engine operating alongside deterministic SQL fraud rules.
          </p>
        </div>

        <button
          onClick={fetchMLData}
          className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-[#17211A] hover:bg-[#26352D] text-[#55E6A5] border border-[#26352D] text-xs font-mono transition"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Refresh Governance</span>
        </button>
      </div>

      {error && <ErrorBanner message={error} onRetry={fetchMLData} />}

      {/* Mandatory Operational Safety Notice */}
      <div className="p-3.5 rounded-xl bg-[#17211A] border border-[#55E6A5]/30 flex items-start space-x-3 text-xs font-mono">
        <Info className="w-4 h-4 text-[#55E6A5] flex-shrink-0 mt-0.5" />
        <div className="space-y-1">
          <p className="font-bold text-[#55E6A5] uppercase tracking-wider text-[11px]">
            Operational Safety Protocol: Anomaly Scoring vs. Confirmed Fraud
          </p>
          <p className="text-[#E8F0EA]/90 leading-relaxed font-sans">
            Isolation Forest scores (0.00 to 1.00) identify multidimensional statistical outliers across 12 behavioral features.
            Anomalous transactions are complementary triage signals that alert risk investigators—they are <strong className="text-white">never automatically labeled as confirmed fraud</strong>.
          </p>
        </div>
      </div>

      {/* Model Governance KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-[#111914] border border-[#26352D] rounded-xl p-4 card-glow">
          <span className="text-[10px] font-mono text-[#82968B] uppercase block">Active Model Engine</span>
          <p className="text-base font-bold font-mono text-[#55E6A5] mt-1">
            {modelInfo?.active_model.model_version || 'IsolationForest_v1.0'}
          </p>
          <span className="text-[11px] font-mono text-[#82968B] mt-1 block">
            Algorithm: {modelInfo?.active_model.algorithm || 'IsolationForest'}
          </span>
        </div>

        <div className="bg-[#111914] border border-[#26352D] rounded-xl p-4 card-glow">
          <span className="text-[10px] font-mono text-[#82968B] uppercase block">Total Scored Records</span>
          <p className="text-2xl font-bold font-mono text-[#E8F0EA] mt-1">
            {stats?.total_scored_transactions.toLocaleString() ?? '—'}
          </p>
          <span className="text-[11px] font-mono text-[#82968B] mt-1 block">
            Anomalies Detected: {stats?.total_anomalies_detected ?? 0}
          </span>
        </div>

        <div className="bg-[#111914] border border-[#26352D] rounded-xl p-4 card-glow">
          <span className="text-[10px] font-mono text-[#82968B] uppercase block">Model ROC-AUC Score</span>
          <p className="text-2xl font-bold font-mono text-[#55E6A5] mt-1">
            {modelInfo?.latest_evaluation?.metrics?.roc_auc != null
              ? modelInfo.latest_evaluation.metrics.roc_auc.toFixed(4)
              : 'N/A'}
          </p>
          <span className="text-[11px] font-mono text-[#82968B] mt-1 block">
            {modelInfo?.latest_evaluation?.metrics
              ? `Precision: ${(modelInfo.latest_evaluation.metrics.precision * 100).toFixed(1)}% | Recall: ${(modelInfo.latest_evaluation.metrics.recall * 100).toFixed(1)}%`
              : 'Evaluation metrics pending execution'}
          </span>
        </div>

        <div className="bg-[#111914] border border-[#26352D] rounded-xl p-4 card-glow">
          <span className="text-[10px] font-mono text-[#82968B] uppercase block">Feature Vector Count</span>
          <p className="text-2xl font-bold font-mono text-[#E8F0EA] mt-1">
            {modelInfo?.active_model.feature_count || 12} Features
          </p>
          <span className="text-[11px] font-mono text-[#82968B] mt-1 block">
            Normalized Scaling: Standard
          </span>
        </div>
      </div>

      {/* Feature Space & Risk Bands */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* 12 Engineered Features */}
        <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5 card-glow space-y-3">
          <h3 className="text-sm font-bold font-heading text-[#E8F0EA] uppercase tracking-wide flex items-center space-x-2">
            <Layers className="w-4 h-4 text-[#55E6A5]" />
            <span>Engineered 12-Dimensional Feature Space</span>
          </h3>
          <div className="grid grid-cols-2 gap-2 text-xs font-mono">
            {(modelInfo?.active_model.feature_names || [
              'amount',
              'hist_avg_amount',
              'amount_to_avg_ratio',
              'hist_std_amount',
              'tx_count_24h',
              'tx_amount_sum_24h',
              'time_since_prev_tx_hours',
              'is_new_destination',
              'device_tx_count_24h',
              'is_night_transaction',
              'velocity_zscore',
              'composite_risk_weight',
            ]).map((feat, idx) => (
              <div key={feat} className="p-2 rounded bg-[#17211A] border border-[#26352D] flex items-center justify-between">
                <span className="text-[#82968B] text-[10px] truncate max-w-[150px]">{feat}</span>
                <span className="text-[10px] text-[#55E6A5]">F{idx + 1}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Risk Bands & Confusion Matrix */}
        <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5 card-glow space-y-3">
          <h3 className="text-sm font-bold font-heading text-[#E8F0EA] uppercase tracking-wide">
            Configured Risk Threshold Bands
          </h3>
          <div className="space-y-2 text-xs font-mono">
            <div className="flex justify-between items-center p-2 rounded bg-[#17211A] border border-[#26352D]">
              <span className="text-[#55E6A5] font-bold">LOW RISK</span>
              <span className="text-[#82968B]">Anomaly Score &lt; 0.45</span>
            </div>
            <div className="flex justify-between items-center p-2 rounded bg-[#17211A] border border-[#26352D]">
              <span className="text-[#F5B85C] font-bold">MEDIUM RISK</span>
              <span className="text-[#82968B]">0.45 ≤ Score &lt; 0.70</span>
            </div>
            <div className="flex justify-between items-center p-2 rounded bg-[#17211A] border border-[#26352D]">
              <span className="text-[#F5B85C] font-bold">HIGH RISK</span>
              <span className="text-[#82968B]">0.70 ≤ Score &lt; 0.85 (Triggers Alert)</span>
            </div>
            <div className="flex justify-between items-center p-2 rounded bg-[#17211A] border border-[#26352D]">
              <span className="text-[#F06A6A] font-bold">CRITICAL RISK</span>
              <span className="text-[#82968B]">Score ≥ 0.85 (Enforces Block)</span>
            </div>
          </div>
        </div>
      </div>

      {/* Live Transaction Scorer & Admin Retraining */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Scorer */}
        <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5 card-glow">
          <h3 className="text-sm font-bold font-heading text-[#E8F0EA] uppercase tracking-wide mb-3 flex items-center space-x-2">
            <Zap className="w-4 h-4 text-[#55E6A5]" />
            <span>Interactive Transaction Scorer</span>
          </h3>
          <form onSubmit={handlePredict} className="space-y-3 text-xs font-mono">
            <div>
              <label className="text-[#82968B] block mb-1">TARGET TRANSACTION UUID</label>
              <div className="relative">
                <input
                  type="text"
                  required
                  placeholder="Enter transaction UUID to score..."
                  value={targetTxId}
                  onChange={(e) => setTargetTxId(e.target.value)}
                  className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-2 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5]"
                />
              </div>
            </div>
            <button
              type="submit"
              disabled={isScoring}
              className="w-full py-2 bg-[#55E6A5] hover:bg-[#55E6A5]/90 text-black font-bold font-heading rounded-lg transition disabled:opacity-50"
            >
              {isScoring ? 'Extracting Features & Scoring...' : 'Execute Model Inference'}
            </button>
          </form>

          {prediction && (
            <div className="mt-4 p-4 rounded-lg bg-[#17211A] border border-[#26352D] space-y-2 text-xs font-mono">
              <div className="flex justify-between items-center">
                <span className="text-[#82968B]">Anomaly Score:</span>
                <span className="text-base font-bold text-[#55E6A5]">
                  {(prediction.anomaly_score * 100).toFixed(2)}%
                </span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-[#82968B]">Assigned Risk Category:</span>
                <Badge value={prediction.risk_category} size="sm" />
              </div>
              <div className="flex justify-between items-center">
                <span className="text-[#82968B]">Model Engine:</span>
                <span className="text-[#E8F0EA]">{prediction.model_version}</span>
              </div>
            </div>
          )}
        </div>

        {/* Retraining Console */}
        <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5 card-glow">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-bold font-heading text-[#E8F0EA] uppercase tracking-wide flex items-center space-x-2">
              <Sliders className="w-4 h-4 text-[#F5B85C]" />
              <span>Model Calibration & Retraining</span>
            </h3>
            {!isAdmin && (
              <span className="text-[10px] font-mono text-[#F5B85C] flex items-center space-x-1">
                <Lock className="w-3 h-3" />
                <span>Admin Required</span>
              </span>
            )}
          </div>

          {trainSuccessMsg && (
            <div className="mb-3 p-3 rounded-lg bg-[#55E6A5]/10 border border-[#55E6A5]/30 text-[#55E6A5] text-xs font-mono flex items-center space-x-2">
              <CheckCircle className="w-4 h-4 flex-shrink-0" />
              <span>{trainSuccessMsg}</span>
            </div>
          )}

          <form onSubmit={handleTriggerTraining} className="space-y-3 text-xs font-mono">
            <div>
              <label className="text-[#82968B] block mb-1">SYNTHETIC SAMPLES COUNT</label>
              <input
                type="number"
                min={1000}
                max={50000}
                disabled={!isAdmin}
                value={trainSamples}
                onChange={(e) => setTrainSamples(Number(e.target.value))}
                className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-2 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5] disabled:opacity-50"
              />
            </div>
            <div>
              <label className="text-[#82968B] block mb-1">ANOMALY CONTAMINATION RATIO</label>
              <input
                type="number"
                step="0.01"
                min={0.01}
                max={0.2}
                disabled={!isAdmin}
                value={trainContam}
                onChange={(e) => setTrainContam(Number(e.target.value))}
                className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-2 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5] disabled:opacity-50"
              />
            </div>
            <button
              type="submit"
              disabled={!isAdmin || isTraining}
              className="w-full py-2 bg-[#17211A] hover:bg-[#26352D] text-[#55E6A5] border border-[#55E6A5]/40 font-bold font-heading rounded-lg transition disabled:opacity-40"
            >
              {isTraining ? 'Training Calibration...' : 'Trigger Model Retraining'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
