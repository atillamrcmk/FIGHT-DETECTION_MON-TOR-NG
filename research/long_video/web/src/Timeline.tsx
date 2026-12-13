import { useEffect, useRef, useState } from "react";
import { clock, type Point } from "./api";

export interface Mark {
  id: string;
  start: number;
  end: number;
  tone: string;
}

interface Props {
  start: number;
  end: number;
  curve: Point[];
  events: Mark[];
  enter?: number;
  selected?: string;
  onPick?: (id: string) => void;
}

const HEIGHT = 104;
const FLOOR = 80;
const CEILING = 10;
const STEPS = [5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600, 7200];

/** Kayıt boyunca şüphe düzeyi. Renkli bölgeler modelin işaretlediği anlardır. */
export function Timeline({ start, end, curve, events, enter, selected, onPick }: Props) {
  const holder = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(900);
  useEffect(() => {
    const watch = new ResizeObserver(([entry]) => setWidth(Math.max(200, entry.contentRect.width)));
    watch.observe(holder.current!);
    return () => watch.disconnect();
  }, []);

  const span = Math.max(1, end - start);
  const x = (second: number) => ((Math.min(Math.max(second, start), end) - start) / span) * width;
  const y = (value: number) => FLOOR - value * (FLOOR - CEILING);

  // Skor üretilemeyen yerde çizgi birleştirilmez.
  let path = "";
  let joined = false;
  for (const [second, value] of curve) {
    if (value === null) joined = false;
    else {
      path += `${joined ? "L" : "M"}${x(second).toFixed(1)},${y(value).toFixed(1)}`;
      joined = true;
    }
  }
  const gap = STEPS.find((step) => (span / step) * 64 <= width) ?? 14400;
  const ticks: number[] = [];
  for (let at = Math.ceil(start / gap) * gap; at <= end; at += gap) ticks.push(at);

  return (
    <div className="timeline" ref={holder}>
      <svg width={width} height={HEIGHT} role="img" aria-label="Zamana göre şüphe düzeyi">
        <line x1={0} x2={width} y1={FLOOR} y2={FLOOR} className="axis" />
        {events.map((event) => (
          <rect
            key={event.id}
            className={`mark ${event.tone}${event.id === selected ? " on" : ""}`}
            x={x(event.start)}
            width={Math.max(4, x(event.end) - x(event.start))}
            y={CEILING - 6}
            height={FLOOR - CEILING + 6}
            onClick={onPick && (() => onPick(event.id))}
          >
            <title>{`${clock(event.start)} – ${clock(event.end)}`}</title>
          </rect>
        ))}
        {enter !== undefined && <line x1={0} x2={width} y1={y(enter)} y2={y(enter)} className="limit" />}
        <path d={path} className="curve" />
        {ticks.map((at) => {
          const spot = x(at);
          const anchor = spot < 20 ? "start" : spot > width - 24 ? "end" : "middle";
          return (
            <text key={at} x={spot} y={HEIGHT - 8} textAnchor={anchor}>
              {clock(at)}
            </text>
          );
        })}
      </svg>
    </div>
  );
}
