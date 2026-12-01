import React, { useState, useEffect, useRef } from 'react';
import cytoscape from 'cytoscape';
import {
  Share2,
  Search,
  Sliders,
  Eye,
  RefreshCw,
  GitBranch,
  Layers,
  Info,
  ShieldAlert,
  ArrowRight,
  ZoomIn,
  ZoomOut,
  Maximize2,
  ExternalLink,
  X,
  Filter,
} from 'lucide-react';
import { graphService } from '../services/api/graph.service';
import { entityService } from '../services/api/entity.service';
import { GraphDataResponse, MoneyFlowPathResponse } from '../types';
import { Badge } from '../components/shared/Badge';
import { LoadingSpinner } from '../components/shared/LoadingSpinner';
import { ErrorBanner } from '../components/shared/ErrorBanner';

export const GraphInvestigation: React.FC = () => {
  const containerRef = useRef<HTMLDivElement>(null);
  const cyRef = useRef<cytoscape.Core | null>(null);

  const [entityType, setEntityType] = useState<string>('ACCOUNT');
  const [entityId, setEntityId] = useState<string>('');
  const [depth, setDepth] = useState<number>(2);

  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [graphData, setGraphData] = useState<GraphDataResponse | null>(null);

  // Selected node details
  const [selectedNode, setSelectedNode] = useState<any | null>(null);

  // Mode: Network Exploration vs Money Flow Pathfinder
  const [mode, setMode] = useState<'network' | 'pathfinder'>('network');
  const [srcAccId, setSrcAccId] = useState<string>('');
  const [dstAccId, setDstAccId] = useState<string>('');
  const [pathData, setPathData] = useState<MoneyFlowPathResponse | null>(null);

  // Preload initial entity ID from accounts if empty
  useEffect(() => {
    const initDefault = async () => {
      try {
        const accounts = await entityService.listAccounts({ limit: 1 });
        if (accounts.length > 0 && !entityId) {
          setEntityId(accounts[0].id);
          setSrcAccId(accounts[0].id);
        }
      } catch (e) {
        // ignore
      }
    };
    initDefault();
  }, []);

  // Initialize Cytoscape once container is mounted
  useEffect(() => {
    if (!containerRef.current) return;

    const cy = cytoscape({
      container: containerRef.current,
      style: [
        {
          selector: 'node',
          style: {
            label: 'data(label)',
            color: '#E8F0EA',
            'font-size': '10px',
            'font-family': 'JetBrains Mono, monospace',
            'text-valign': 'bottom',
            'text-margin-y': 6,
            'background-color': '#0ea5e9',
            'border-width': 2,
            'border-color': '#38bdf8',
            width: 32,
            height: 32,
          },
        },
        {
          selector: 'node[type = "CUSTOMER"]',
          style: {
            'background-color': '#55E6A5',
            'border-color': '#34d399',
          },
        },
        {
          selector: 'node[type = "ACCOUNT"]',
          style: {
            'background-color': '#0ea5e9',
            'border-color': '#38bdf8',
          },
        },
        {
          selector: 'node[type = "DEVICE"]',
          style: {
            'background-color': '#a855f7',
            'border-color': '#c084fc',
          },
        },
        {
          selector: 'node[type = "MERCHANT"]',
          style: {
            'background-color': '#F5B85C',
            'border-color': '#fbbf24',
          },
        },
        {
          selector: 'node[risk_level = "CRITICAL"], node[risk_level = "HIGH"]',
          style: {
            'background-color': '#F06A6A',
            'border-color': '#F06A6A',
            'border-width': 3,
          },
        },
        {
          selector: 'node:selected',
          style: {
            'border-color': '#F06A6A',
            'border-width': 4,
            'background-color': '#F06A6A',
          },
        },
        {
          selector: 'edge',
          style: {
            width: 2,
            'line-color': '#26352D',
            'target-arrow-color': '#55E6A5',
            'target-arrow-shape': 'triangle',
            'curve-style': 'bezier',
            label: 'data(label)',
            'font-size': '9px',
            'font-family': 'JetBrains Mono, monospace',
            color: '#82968B',
            'text-rotation': 'autorotate',
            'text-margin-y': -8,
          },
        },
        {
          selector: 'edge[weight > 5000]',
          style: {
            width: 3.5,
            'line-color': '#F06A6A',
            'target-arrow-color': '#F06A6A',
          },
        },
      ],
      layout: {
        name: 'cose',
        animate: false,
      },
    });

    cy.on('tap', 'node', (evt) => {
      const node = evt.target;
      setSelectedNode({
        id: node.id(),
        ...node.data(),
      });
    });

    cy.on('tap', (evt) => {
      if (evt.target === cy) {
        setSelectedNode(null);
      }
    });

    cyRef.current = cy;

    return () => {
      cy.destroy();
    };
  }, []);

  const handleFetchGraph = async (e?: React.FormEvent, customId?: string) => {
    if (e) e.preventDefault();
    const idToFetch = (customId || entityId).trim();
    if (!idToFetch) return;

    setIsLoading(true);
    setError(null);
    setSelectedNode(null);

    try {
      const data = await graphService.getEntityGraph(entityType, idToFetch, depth);
      setGraphData(data);

      if (cyRef.current) {
        const cy = cyRef.current;
        cy.elements().remove();

        // Convert backend GraphNodes to Cytoscape elements
        const cyNodes = data.nodes.map((n) => ({
          group: 'nodes' as const,
          data: {
            id: n.id,
            label: `${n.type}: ${n.label.slice(0, 14)}`,
            type: n.type,
            risk_level: n.risk_level,
            metadata: n.metadata,
          },
        }));

        // Convert backend GraphEdges to Cytoscape elements
        const cyEdges = data.edges.map((edge) => ({
          group: 'edges' as const,
          data: {
            id: edge.id,
            source: edge.source,
            target: edge.target,
            label: `$${edge.weight > 0 ? Number(edge.weight).toLocaleString() : ''}`,
            weight: edge.weight,
            type: edge.type,
          },
        }));

        cy.add([...cyNodes, ...cyEdges]);
        cy.layout({
          name: 'cose',
          animate: true,
          animationDuration: 400,
          padding: 50,
        }).run();
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'No graph topology found for this entity ID.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleTraceMoneyFlow = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!srcAccId.trim() || !dstAccId.trim()) return;

    setIsLoading(true);
    setError(null);
    try {
      const res = await graphService.traceMoneyFlow(srcAccId.trim(), dstAccId.trim());
      setPathData(res);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'No path discovered between these accounts.');
      setPathData(null);
    } finally {
      setIsLoading(false);
    }
  };

  const handleZoomIn = () => cyRef.current?.zoom(cyRef.current.zoom() * 1.25);
  const handleZoomOut = () => cyRef.current?.zoom(cyRef.current.zoom() * 0.8);
  const handleFit = () => cyRef.current?.fit();
  const handleResetLayout = () => {
    cyRef.current?.layout({ name: 'cose', animate: true, animationDuration: 400, padding: 50 }).run();
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-[#111914] p-4 rounded-xl border border-[#26352D] card-glow">
        <div>
          <h2 className="text-sm font-bold font-heading text-[#E8F0EA] tracking-wide uppercase flex items-center space-x-2">
            <Share2 className="w-4 h-4 text-[#55E6A5]" />
            <span>Graph Intelligence & Network Analytics</span>
          </h2>
          <p className="text-xs text-[#82968B] mt-0.5">
            Cytoscape.js topological visualization of shared devices, money laundering mule rings, and account counterparties.
          </p>
        </div>

        <div className="flex items-center space-x-2 font-mono text-xs">
          <button
            onClick={() => setMode('network')}
            className={`px-3 py-1.5 rounded-lg border transition ${
              mode === 'network'
                ? 'bg-[#55E6A5]/20 text-[#55E6A5] border-[#55E6A5]/40 font-bold'
                : 'bg-[#17211A] text-[#82968B] border-[#26352D] hover:text-[#E8F0EA]'
            }`}
          >
            Sub-Graph Explorer
          </button>
          <button
            onClick={() => setMode('pathfinder')}
            className={`px-3 py-1.5 rounded-lg border transition ${
              mode === 'pathfinder'
                ? 'bg-[#55E6A5]/20 text-[#55E6A5] border-[#55E6A5]/40 font-bold'
                : 'bg-[#17211A] text-[#82968B] border-[#26352D] hover:text-[#E8F0EA]'
            }`}
          >
            Money Flow Pathfinder
          </button>
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={() => handleFetchGraph()} />}

      {/* Control Panel */}
      {mode === 'network' ? (
        <form onSubmit={handleFetchGraph} className="bg-[#111914] p-4 rounded-xl border border-[#26352D]">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 text-xs font-mono">
            <div>
              <label className="text-[#82968B] block mb-1">TARGET ENTITY TYPE</label>
              <select
                value={entityType}
                onChange={(e) => setEntityType(e.target.value)}
                className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-1.5 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5]"
              >
                <option value="ACCOUNT">ACCOUNT</option>
                <option value="CUSTOMER">CUSTOMER</option>
                <option value="DEVICE">DEVICE</option>
                <option value="MERCHANT">MERCHANT</option>
              </select>
            </div>

            <div className="lg:col-span-2">
              <label className="text-[#82968B] block mb-1">ENTITY UUID / IDENTIFIER</label>
              <div className="relative">
                <Search className="absolute left-3 top-2.5 w-3.5 h-3.5 text-[#82968B]" />
                <input
                  type="text"
                  placeholder="Enter UUID..."
                  value={entityId}
                  onChange={(e) => setEntityId(e.target.value)}
                  className="w-full bg-[#080B09] border border-[#26352D] rounded-lg pl-9 pr-3 py-1.5 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5]"
                />
              </div>
            </div>

            <div>
              <label className="text-[#82968B] block mb-1">TRAVERSAL DEPTH: {depth} HOPS</label>
              <input
                type="range"
                min={1}
                max={4}
                value={depth}
                onChange={(e) => setDepth(Number(e.target.value))}
                className="w-full mt-2 accent-[#55E6A5]"
              />
            </div>

            <div className="flex items-end">
              <button
                type="submit"
                disabled={isLoading || !entityId}
                className="w-full py-1.5 px-4 rounded-lg bg-[#55E6A5] text-black font-semibold font-heading hover:bg-[#55E6A5]/90 transition disabled:opacity-50"
              >
                {isLoading ? 'Traversing Graph...' : 'Execute Traversal'}
              </button>
            </div>
          </div>
        </form>
      ) : (
        <form onSubmit={handleTraceMoneyFlow} className="bg-[#111914] p-4 rounded-xl border border-[#26352D]">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs font-mono">
            <div>
              <label className="text-[#82968B] block mb-1">SOURCE ACCOUNT UUID</label>
              <input
                type="text"
                placeholder="Source Account ID..."
                value={srcAccId}
                onChange={(e) => setSrcAccId(e.target.value)}
                className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-1.5 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5]"
              />
            </div>
            <div>
              <label className="text-[#82968B] block mb-1">TARGET ACCOUNT UUID</label>
              <input
                type="text"
                placeholder="Target Account ID..."
                value={dstAccId}
                onChange={(e) => setDstAccId(e.target.value)}
                className="w-full bg-[#080B09] border border-[#26352D] rounded-lg px-3 py-1.5 text-[#E8F0EA] focus:outline-none focus:border-[#55E6A5]"
              />
            </div>
            <div className="flex items-end">
              <button
                type="submit"
                disabled={isLoading || !srcAccId || !dstAccId}
                className="w-full py-1.5 px-4 rounded-lg bg-[#55E6A5] text-black font-semibold font-heading hover:bg-[#55E6A5]/90 transition disabled:opacity-50"
              >
                Trace Flow Path
              </button>
            </div>
          </div>
        </form>
      )}

      {/* Main Canvas & Inspection Drawer */}
      <div className="relative bg-[#080B09] border border-[#26352D] rounded-xl h-[550px] overflow-hidden shadow-2xl">
        <div ref={containerRef} className="w-full h-full" />

        {/* Floating Zoom & Layout Toolbar */}
        <div className="absolute top-4 left-4 z-10 flex flex-col space-y-1.5 bg-[#111914]/90 backdrop-blur border border-[#26352D] p-1.5 rounded-lg shadow-lg">
          <button
            onClick={handleZoomIn}
            className="p-1.5 rounded hover:bg-[#17211A] text-[#82968B] hover:text-[#55E6A5] transition"
            title="Zoom In"
          >
            <ZoomIn className="w-4 h-4" />
          </button>
          <button
            onClick={handleZoomOut}
            className="p-1.5 rounded hover:bg-[#17211A] text-[#82968B] hover:text-[#55E6A5] transition"
            title="Zoom Out"
          >
            <ZoomOut className="w-4 h-4" />
          </button>
          <button
            onClick={handleFit}
            className="p-1.5 rounded hover:bg-[#17211A] text-[#82968B] hover:text-[#55E6A5] transition"
            title="Fit to Viewport"
          >
            <Maximize2 className="w-4 h-4" />
          </button>
          <button
            onClick={handleResetLayout}
            className="p-1.5 rounded hover:bg-[#17211A] text-[#82968B] hover:text-[#55E6A5] transition"
            title="Reset Graph Layout"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>

        {/* Legend Overlay */}
        <div className="absolute bottom-4 left-4 z-10 hidden sm:flex items-center space-x-3 bg-[#111914]/90 backdrop-blur border border-[#26352D] px-3 py-1.5 rounded-lg text-[10px] font-mono">
          <div className="flex items-center space-x-1">
            <span className="w-2.5 h-2.5 rounded-full bg-[#55E6A5]"></span>
            <span className="text-[#82968B]">Customer</span>
          </div>
          <div className="flex items-center space-x-1">
            <span className="w-2.5 h-2.5 rounded-full bg-[#0ea5e9]"></span>
            <span className="text-[#82968B]">Account</span>
          </div>
          <div className="flex items-center space-x-1">
            <span className="w-2.5 h-2.5 rounded-full bg-[#a855f7]"></span>
            <span className="text-[#82968B]">Device</span>
          </div>
          <div className="flex items-center space-x-1">
            <span className="w-2.5 h-2.5 rounded-full bg-[#F5B85C]"></span>
            <span className="text-[#82968B]">Merchant</span>
          </div>
          <div className="flex items-center space-x-1">
            <span className="w-2.5 h-2.5 rounded-full bg-[#F06A6A]"></span>
            <span className="text-[#F06A6A]">High Risk / Critical</span>
          </div>
        </div>

        {/* Node Inspection Drawer */}
        {selectedNode && (
          <div className="absolute top-4 right-4 z-10 w-80 bg-[#111914]/95 backdrop-blur border border-[#26352D] rounded-xl p-4 shadow-2xl space-y-3 font-mono text-xs animate-in slide-in-from-right duration-150">
            <div className="flex items-center justify-between pb-2 border-b border-[#26352D]">
              <span className="text-[10px] uppercase text-[#55E6A5] font-semibold">ENTITY INSPECTION</span>
              <button onClick={() => setSelectedNode(null)} className="text-[#82968B] hover:text-[#E8F0EA]">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div>
              <span className="text-[10px] text-[#82968B] uppercase block">LABEL / IDENTIFIER</span>
              <p className="text-sm font-bold text-[#E8F0EA] break-all">{selectedNode.label}</p>
            </div>

            <div className="flex justify-between items-center">
              <span className="text-[10px] text-[#82968B] uppercase">ENTITY TYPE</span>
              <Badge value={selectedNode.type} size="sm" />
            </div>

            <div>
              <span className="text-[10px] text-[#82968B] uppercase block">DATABASE UUID</span>
              <span className="text-[11px] text-[#82968B] break-all">{selectedNode.id}</span>
            </div>

            {selectedNode.metadata && Object.keys(selectedNode.metadata).length > 0 && (
              <div className="bg-[#080B09] p-2.5 rounded border border-[#26352D] text-[11px] text-[#82968B] space-y-1">
                <span className="text-[10px] uppercase text-[#55E6A5] block">METADATA ATTRIBUTES</span>
                <pre className="text-[#E8F0EA] overflow-x-auto whitespace-pre-wrap max-h-32">
                  {JSON.stringify(selectedNode.metadata, null, 2)}
                </pre>
              </div>
            )}

            <div className="pt-2 border-t border-[#26352D] flex flex-col space-y-2">
              <button
                onClick={() => {
                  setEntityType(selectedNode.type);
                  setEntityId(selectedNode.id);
                  handleFetchGraph(undefined, selectedNode.id);
                }}
                className="w-full py-1.5 px-3 rounded bg-[#17211A] hover:bg-[#55E6A5]/20 text-[#55E6A5] border border-[#26352D] text-center"
              >
                Expand Connected Entities (Next Hop)
              </button>
            </div>
          </div>
        )}

        {/* Pathfinder Result Overlay */}
        {mode === 'pathfinder' && pathData && (
          <div className="absolute top-4 right-4 z-10 w-96 bg-[#111914]/95 backdrop-blur border border-[#26352D] rounded-xl p-4 shadow-2xl space-y-2 font-mono text-xs">
            <div className="flex items-center justify-between pb-2 border-b border-[#26352D]">
              <span className="text-sm font-bold text-[#E8F0EA]">Mule Flow Path Results</span>
              <button onClick={() => setPathData(null)} className="text-[#82968B] hover:text-[#E8F0EA]">
                <X className="w-4 h-4" />
              </button>
            </div>
            <p className="text-[#82968B]">
              Found <span className="text-[#55E6A5] font-bold">{pathData.paths_count}</span> directed money routing paths.
            </p>
            <div className="max-h-48 overflow-y-auto space-y-2">
              {pathData.paths.map((p, idx) => (
                <div key={idx} className="p-2.5 rounded bg-[#080B09] border border-[#26352D] text-[11px] space-y-1">
                  <span className="text-[10px] text-[#55E6A5] block">PATH ROUTE #{idx + 1}</span>
                  {p.map((hop, hIdx) => (
                    <div key={hIdx} className="flex items-center space-x-1.5 text-[#E8F0EA]">
                      <span>→</span>
                      <span>{hop.entity_type || 'ACCOUNT'}:</span>
                      <span className="text-[#82968B] truncate">{hop.entity_id}</span>
                    </div>
                  ))}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
