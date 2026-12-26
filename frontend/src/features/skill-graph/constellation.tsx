"use client";

import { useState } from "react";
import { Minus, Plus, RotateCcw } from "lucide-react";
import type { Mastery } from "@/lib/api/client";

export function Constellation({ nodes, selected, onSelect }: { nodes: Mastery[]; selected?: string; onSelect: (id: string) => void }) {
  const [zoom, setZoom] = useState(1);
  const levels = new Map<string, number>();
  function level(node: Mastery, seen = new Set<string>()): number {
    const cached = levels.get(node.id);
    if (cached !== undefined) return cached;
    if (seen.has(node.id)) return 0;
    const parents = nodes.filter(item => node.prerequisites?.includes(item.id));
    const next = new Set(seen).add(node.id);
    const depth = parents.length ? 1 + Math.max(...parents.map(parent => level(parent, next))) : 0;
    levels.set(node.id, depth);
    return depth;
  }
  const maxLevel = Math.max(0, ...nodes.map(node => level(node)));
  const points = new Map(nodes.map(node => {
    const depth = level(node);
    const peers = nodes.filter(item => level(item) === depth);
    return [node.id, { x: 9 + 82 * (depth + .5) / (maxLevel + 1), y: 12 + 76 * (peers.indexOf(node) + .5) / peers.length }];
  }));
  return <div className="constellation">
    <div className="constellation-tools">
      <button className="icon-button" type="button" aria-label="Zoom out" disabled={zoom <= 1} onClick={() => setZoom(zoom - .25)}><Minus size={16} /></button>
      <button className="icon-button" type="button" aria-label="Zoom in" disabled={zoom >= 2} onClick={() => setZoom(zoom + .25)}><Plus size={16} /></button>
      <button className="icon-button" type="button" aria-label="Reset zoom" onClick={() => setZoom(1)}><RotateCcw size={16} /></button>
    </div>
    <div className="constellation-scroll" tabIndex={0} aria-label="Scrollable competency constellation">
      <div className="constellation-surface" style={{width: `${zoom * 100}%`, height: `${zoom * 320}px`}}>
        <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          {nodes.flatMap(node => (node.prerequisites ?? []).map(id => {
            const from = points.get(id), to = points.get(node.id);
            if (!from || !to) return null;
            const active = id === selected || node.id === selected;
            return <line key={`${id}-${node.id}`} x1={from.x} y1={from.y} x2={to.x} y2={to.y} vectorEffect="non-scaling-stroke" data-active={active} />;
          }))}
        </svg>
        {nodes.map(node => {
          const point = points.get(node.id)!;
          return <button type="button" className="constellation-node" key={node.id} style={{left: `${point.x}%`, top: `${point.y}%`}} aria-pressed={selected === node.id} onClick={() => onSelect(node.id)}>
            <span aria-hidden="true" /><strong>{node.title}</strong>
          </button>;
        })}
      </div>
    </div>
  </div>;
}
