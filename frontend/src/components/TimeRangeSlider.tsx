"use client";

import { useState, useCallback, useRef, useEffect } from "react";

interface TimeRangeSliderProps {
  minTimestamp: string; // e.g. "2026-03-29 21:31:07.246" or "2026/01/30 16:46:20:112"
  maxTimestamp: string;
  onRangeChange: (start: string, end: string) => void;
}

function parseTimestamp(ts: string): number {
  let normalized = ts.trim();
  // Normalize iOS format: YYYY/MM/DD HH:mm:ss:SSS → YYYY-MM-DD HH:mm:ss.SSS
  // Also handles YYYY/MM/DD HH:mm:ss (without ms)
  if (normalized[4] === "/") {
    // Replace date slashes with dashes
    normalized = normalized.slice(0, 10).replace(/\//g, "-") + normalized.slice(10);
    // Replace last colon before milliseconds (position 19) with dot
    // Pattern: "2026-01-30 16:46:20:112" → "2026-01-30 16:46:20.112"
    if (normalized.length >= 23 && normalized[19] === ":") {
      normalized = normalized.slice(0, 19) + "." + normalized.slice(20);
    }
  }
  const result = new Date(normalized.replace(" ", "T")).getTime();
  if (isNaN(result)) {
    // Fallback: try parsing without T
    const fallback = Date.parse(normalized);
    return isNaN(fallback) ? 0 : fallback;
  }
  return result;
}

function formatTimestamp(ms: number): string {
  const d = new Date(ms);
  const pad = (n: number, len = 2) => String(n).padStart(len, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}

function formatShort(ms: number): string {
  const d = new Date(ms);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${pad(d.getMonth() + 1)}/${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export default function TimeRangeSlider({ minTimestamp, maxTimestamp, onRangeChange }: TimeRangeSliderProps) {
  const totalMin = parseTimestamp(minTimestamp);
  const totalMax = parseTimestamp(maxTimestamp);
  const totalRange = Math.max(totalMax - totalMin, 1000); // Minimum 1 second to avoid division by zero

  const [leftPct, setLeftPct] = useState(0);
  const [rightPct, setRightPct] = useState(100);
  const trackRef = useRef<HTMLDivElement>(null);
  const dragging = useRef<"left" | "right" | null>(null);

  const getStartMs = useCallback(() => totalMin + (leftPct / 100) * totalRange, [leftPct, totalMin, totalRange]);
  const getEndMs = useCallback(() => totalMin + (rightPct / 100) * totalRange, [rightPct, totalMin, totalRange]);

  // Notify parent when range changes
  useEffect(() => {
    const start = formatTimestamp(getStartMs());
    const end = formatTimestamp(getEndMs());
    onRangeChange(start, end);
  }, [leftPct, rightPct]); // eslint-disable-line react-hooks/exhaustive-deps

  const handlePointerDown = (side: "left" | "right") => (e: React.PointerEvent) => {
    e.preventDefault();
    dragging.current = side;
    (e.target as HTMLElement).setPointerCapture(e.pointerId);
  };

  const handlePointerMove = (e: React.PointerEvent) => {
    if (!dragging.current || !trackRef.current) return;
    const rect = trackRef.current.getBoundingClientRect();
    let pct = ((e.clientX - rect.left) / rect.width) * 100;
    pct = Math.max(0, Math.min(100, pct));

    if (dragging.current === "left") {
      setLeftPct(Math.min(pct, rightPct - 2));
    } else {
      setRightPct(Math.max(pct, leftPct + 2));
    }
  };

  const handlePointerUp = () => {
    dragging.current = null;
  };

  // Duration display
  const durationMs = getEndMs() - getStartMs();
  const durationMin = Math.round(durationMs / 60000);
  const durationStr = durationMin >= 60
    ? `${Math.floor(durationMin / 60)}h ${durationMin % 60}m`
    : durationMin >= 1
      ? `${durationMin}m`
      : `${Math.round(durationMs / 1000)}s`;

  return (
    <div className="space-y-3">
      {/* Selected range display */}
      <div className="flex items-center justify-between text-xs">
        <span className="font-mono text-blue-400">{formatTimestamp(getStartMs())}</span>
        <span className="text-gray-500 bg-gray-800 px-2 py-0.5 rounded">⏱ {durationStr}</span>
        <span className="font-mono text-blue-400">{formatTimestamp(getEndMs())}</span>
      </div>

      {/* Slider Track */}
      <div
        ref={trackRef}
        className="relative h-8 select-none touch-none"
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        onPointerLeave={handlePointerUp}
      >
        {/* Background track */}
        <div className="absolute top-3 left-0 right-0 h-2 bg-gray-700 rounded-full" />

        {/* Selected range highlight */}
        <div
          className="absolute top-3 h-2 bg-gradient-to-r from-blue-500 to-cyan-500 rounded-full"
          style={{ left: `${leftPct}%`, right: `${100 - rightPct}%` }}
        />

        {/* Left handle */}
        <div
          className="absolute top-1 w-5 h-5 bg-blue-500 border-2 border-blue-300 rounded-full cursor-grab active:cursor-grabbing shadow-lg shadow-blue-500/30 hover:scale-110 transition-transform z-10"
          style={{ left: `calc(${leftPct}% - 10px)` }}
          onPointerDown={handlePointerDown("left")}
        />

        {/* Right handle */}
        <div
          className="absolute top-1 w-5 h-5 bg-cyan-500 border-2 border-cyan-300 rounded-full cursor-grab active:cursor-grabbing shadow-lg shadow-cyan-500/30 hover:scale-110 transition-transform z-10"
          style={{ left: `calc(${rightPct}% - 10px)` }}
          onPointerDown={handlePointerDown("right")}
        />
      </div>

      {/* Min/Max labels */}
      <div className="flex justify-between text-[10px] text-gray-600 font-mono">
        <span>{formatShort(totalMin)}</span>
        <span>{formatShort(totalMin + totalRange * 0.25)}</span>
        <span>{formatShort(totalMin + totalRange * 0.5)}</span>
        <span>{formatShort(totalMin + totalRange * 0.75)}</span>
        <span>{formatShort(totalMax)}</span>
      </div>
    </div>
  );
}
