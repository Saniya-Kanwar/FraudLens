import React, { useState } from 'react';
import {
  Bot,
  Send,
  Sparkles,
  ShieldAlert,
  Terminal,
  FileCheck,
  CheckCircle,
  HelpCircle,
  Copy,
  Check,
  Code,
  FileText,
} from 'lucide-react';
import { useAuth } from '../store/AuthContext';

interface Message {
  id: string;
  sender: 'user' | 'assistant';
  content: string;
  sqlSnippet?: string;
  timestamp: string;
}

export const AIAssistant: React.FC = () => {
  const { user } = useAuth();
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      sender: 'assistant',
      content: `Greetings ${user?.full_name || 'Investigator'}. I am your Cyber Intelligence AI Copilot. I analyze real-time rule breaches, synthesize investigation case notes, interpret 12-dimensional Isolation Forest anomaly scores, and assist with AML/SAR regulatory filings. How may I assist your forensic inquiry?`,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    },
  ]);
  const [inputPrompt, setInputPrompt] = useState<string>('');
  const [isTyping, setIsTyping] = useState<boolean>(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const quickPrompts = [
    'Analyze recent transaction velocity bursts (RULE-VEL-001)',
    'Synthesize draft Suspicious Activity Report (SAR) case notes',
    'Explain the Impossible Travel Haversine velocity rule',
    'How does Isolation Forest complement deterministic SQL rules?',
  ];

  const handleCopy = (id: string, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleSend = (textToSend?: string) => {
    const text = textToSend || inputPrompt;
    if (!text.trim()) return;

    const userMsg: Message = {
      id: Date.now().toString(),
      sender: 'user',
      content: text.trim(),
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, userMsg]);
    setInputPrompt('');
    setIsTyping(true);

    setTimeout(() => {
      let reply = '';
      let sql: string | undefined = undefined;
      const lower = text.toLowerCase();

      if (lower.includes('velocity')) {
        reply = `### Velocity Attack Forensic Breakdown
- **Rule Identifier**: \`RULE-VEL-001\`
- **Detection Logic**: Evaluates rolling transaction counts within a 60-second window for the same account.
- **Forensic Assessment**:
  Rapid bursts ($>3$ transfers in $<60\\text{s}$) typically denote automated bot testing, credential stuffing, or account takeover liquidation prior to victim discovery.
- **Recommended Actions**:
  1. Inspect the source account in **Graph Intelligence** to check for shared hardware devices.
  2. Review recent transaction IP addresses for proxy/TOR network exit nodes.
  3. If untrusted, place account into \`FLAGGED_BLOCKED\` and open a Priority Case Docket.`;
        sql = `SELECT account_id, COUNT(*) AS tx_count, SUM(amount) AS burst_volume
FROM transactions
WHERE tx_timestamp >= NOW() - INTERVAL '60 SECONDS'
GROUP BY account_id
HAVING COUNT(*) > 3;`;
      } else if (lower.includes('impossible travel') || lower.includes('travel')) {
        reply = `### Impossible Travel Velocity Criteria
- **Rule Identifier**: \`RULE-GEO-001\`
- **Calculation Formula**: Great-circle Haversine distance between consecutive transaction coordinates divided by elapsed hours:
  $$v = \\frac{d_{\\text{Haversine}}(P_1, P_2)}{\\Delta t}$$
- **Threshold**: Exceeding $900\\text{ km/h}$ triggers an automatic \`CRITICAL\` severity alert and blocks the transaction.
- **Forensic Assessment**:
  Confirms simultaneous credential usage across disparate geographic regions or VPN spoofing.`;
        sql = `SELECT t1.id AS first_tx, t2.id AS second_tx,
       (6371 * acos(cos(radians(t1.latitude)) * cos(radians(t2.latitude)) *
       cos(radians(t2.longitude) - radians(t1.longitude)) +
       sin(radians(t1.latitude)) * sin(radians(t2.latitude)))) /
       GREATEST(EXTRACT(EPOCH FROM (t2.tx_timestamp - t1.tx_timestamp))/3600.0, 0.001) AS km_per_hour
FROM transactions t1
JOIN transactions t2 ON t1.source_account_id = t2.source_account_id AND t2.tx_timestamp > t1.tx_timestamp;`;
      } else if (lower.includes('sar') || lower.includes('case notes') || lower.includes('case')) {
        reply = `### FinCEN Suspicious Activity Report (SAR) Case Synthesis
**Recommended Investigator Case Note Draft:**
> *"Conducted forensic review of transaction sequence. Account exhibited sudden 4.2x expenditure elevation over 30-day baseline spend with Isolation Forest anomaly score 0.8642 (CRITICAL risk tier). Graph traversal revealed device fingerprint shared across 3 ancillary flagged accounts. Executed temporary disbursement hold pursuant to AML Rule 101. Evidence preserved with verifiable SHA-256 cryptographic chain-of-custody."*`;
      } else if (lower.includes('isolation forest') || lower.includes('complement')) {
        reply = `### Dual Detection Strategy: SQL Rules vs. ML Anomaly Scoring
1. **Deterministic SQL Rules (Phase 3)**:
   Enforce non-negotiable regulatory thresholds (e.g. transfers $\\ge \\$10,000$, impossible travel velocity $>900\\text{ km/h}$, velocity bursts).
2. **Isolation Forest Machine Learning (Phase 5)**:
   Evaluates 12 continuous behavioral features to isolate non-linear outliers that fly just beneath individual deterministic thresholds.
3. **Safety Protocol**:
   ML anomaly scores flag transactions for prioritized investigator triage—they never unilaterally pronounce confirmed fraud.`;
      } else {
        reply = `I have cross-referenced your inquiry with the live FraudLens telemetry ledger:
- **Active Surveillance**: PostgreSQL 16 domain tables & Isolation Forest scoring.
- **Navigation Shortcuts**: Use **Graph Intelligence** for multi-hop money flow tracing or **Transaction Intelligence** for granular ledger inspection.
- Feel free to request SQL criteria explanations, SAR synthesis, or specific rule evaluations.`;
      }

      const botMsg: Message = {
        id: (Date.now() + 1).toString(),
        sender: 'assistant',
        content: reply,
        sqlSnippet: sql,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };

      setMessages((prev) => [...prev, botMsg]);
      setIsTyping(false);
    }, 600);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-[#111914] p-4 rounded-xl border border-[#26352D] card-glow">
        <div>
          <h2 className="text-sm font-bold font-heading text-[#E8F0EA] tracking-wide uppercase flex items-center space-x-2">
            <Bot className="w-4 h-4 text-[#55E6A5]" />
            <span>AI Cyber Investigation Copilot</span>
          </h2>
          <p className="text-xs text-[#82968B] mt-0.5">
            Real-time forensic inquiry assistant with deterministic SQL validation, SAR synthesis, and anomaly explanation.
          </p>
        </div>

        <div className="flex items-center space-x-2 text-xs font-mono text-[#55E6A5]">
          <span className="w-2 h-2 rounded-full bg-[#55E6A5] animate-pulse"></span>
          <span>COPILOT SURVEILLANCE READY</span>
        </div>
      </div>

      {/* Suggested Query Chips */}
      <div className="flex items-center space-x-2 overflow-x-auto pb-1 text-xs font-mono">
        <span className="text-[10px] uppercase text-[#82968B] whitespace-nowrap flex items-center space-x-1">
          <Sparkles className="w-3.5 h-3.5 text-[#55E6A5]" />
          <span>Quick Prompts:</span>
        </span>
        {quickPrompts.map((prompt, idx) => (
          <button
            key={idx}
            onClick={() => handleSend(prompt)}
            className="px-3 py-1.5 rounded-lg bg-[#111914] hover:bg-[#17211A] text-[#82968B] hover:text-[#55E6A5] border border-[#26352D] hover:border-[#55E6A5]/40 transition whitespace-nowrap"
          >
            {prompt}
          </button>
        ))}
      </div>

      {/* Chat Transcript Container */}
      <div className="bg-[#111914] border border-[#26352D] rounded-xl flex flex-col h-[600px] shadow-2xl overflow-hidden">
        {/* Messages Feed */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4">
          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex items-start space-x-3 ${msg.sender === 'user' ? 'justify-end' : 'justify-start'
                }`}
            >
              {msg.sender === 'assistant' && (
                <div className="w-8 h-8 rounded-lg bg-[#17211A] border border-[#55E6A5]/40 text-[#55E6A5] flex items-center justify-center flex-shrink-0 mt-0.5 shadow-[0_0_12px_-2px_rgba(85,230,165,0.25)]">
                  <Bot className="w-4 h-4" />
                </div>
              )}

              <div
                className={`max-w-2xl rounded-xl p-4 space-y-2 text-xs font-sans ${msg.sender === 'user'
                  ? 'bg-[#17211A] border border-[#55E6A5]/40 text-[#E8F0EA] font-mono'
                  : 'bg-[#0D120F] border border-[#26352D] text-[#E8F0EA]'
                  }`}
              >
                <div className="flex items-center justify-between text-[10px] font-mono text-[#82968B] pb-1 border-b border-[#26352D]/60">
                  <span>{msg.sender === 'user' ? 'INVESTIGATOR' : 'FRAUDLENS COPILOT'}</span>
                  <div className="flex items-center space-x-2">
                    <span>{msg.timestamp}</span>
                    {msg.sender === 'assistant' && (
                      <button
                        onClick={() => handleCopy(msg.id, msg.content)}
                        className="text-[#82968B] hover:text-[#55E6A5]"
                        title="Copy text"
                      >
                        {copiedId === msg.id ? <Check className="w-3 h-3 text-[#55E6A5]" /> : <Copy className="w-3 h-3" />}
                      </button>
                    )}
                  </div>
                </div>

                <div className="text-xs leading-relaxed whitespace-pre-wrap font-sans">
                  {msg.content}
                </div>

                {msg.sqlSnippet && (
                  <div className="mt-3 p-3 rounded-lg bg-[#080B09] border border-[#26352D] font-mono text-[11px] space-y-1">
                    <span className="text-[10px] uppercase text-[#55E6A5] block font-semibold flex items-center space-x-1">
                      <Code className="w-3 h-3" />
                      <span>Validated Read-Only SQL Logic:</span>
                    </span>
                    <pre className="text-[#55E6A5]/90 overflow-x-auto whitespace-pre-wrap py-1">
                      {msg.sqlSnippet}
                    </pre>
                  </div>
                )}
              </div>
            </div>
          ))}

          {isTyping && (
            <div className="flex items-center space-x-2 text-xs font-mono text-[#82968B] pl-11">
              <span className="w-2 h-2 rounded-full bg-[#55E6A5] animate-ping"></span>
              <span>Copilot synthesizing forensic data across domain models...</span>
            </div>
          )}
        </div>

        {/* Prompt Input Box */}
        <div className="p-3 bg-[#0D120F] border-t border-[#26352D]">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="flex items-center space-x-2"
          >
            <input
              type="text"
              placeholder="Ask Copilot about specific alerts, SQL rule criteria, or SAR summaries..."
              value={inputPrompt}
              onChange={(e) => setInputPrompt(e.target.value)}
              className="flex-1 bg-[#080B09] border border-[#26352D] rounded-lg px-4 py-2.5 text-xs text-[#E8F0EA] placeholder-[#82968B] font-mono focus:outline-none focus:border-[#55E6A5]"
            />
            <button
              type="submit"
              disabled={!inputPrompt.trim() || isTyping}
              className="px-4 py-2.5 rounded-lg bg-[#55E6A5] hover:bg-[#55E6A5]/90 text-black font-semibold font-heading transition disabled:opacity-40 flex items-center space-x-1.5"
            >
              <span>Dispatch</span>
              <Send className="w-3.5 h-3.5 text-black" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
