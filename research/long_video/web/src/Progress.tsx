import { useEffect, useRef, useState } from "react";
import { clock, post, spoken, type Running } from "./api";
import { Timeline } from "./Timeline";

const STAGES = {
  MODEL: "Model hazırlanıyor. İlk açılışta bir dakikaya yakın sürebilir.",
  TARAMA: "Video taranıyor.",
  KLIP: "Bulunan anların klipleri hazırlanıyor.",
};

export function Progress({ running, refresh }: { running: Running; refresh: () => Promise<void> }) {
  const [error, setError] = useState("");
  const origin = useRef<{ at: number; done: number } | null>(null);
  const total = running.duration_s;
  const part = total ? Math.min(1, running.analyzed_s / total) : 0;

  useEffect(() => {
    if (running.stage === "TARAMA" && running.analyzed_s > 0 && !origin.current) {
      origin.current = { at: performance.now(), done: running.analyzed_s };
    }
  }, [running]);

  let left = "";
  if (origin.current && total && running.stage === "TARAMA") {
    const speed = (running.analyzed_s - origin.current.done) / ((performance.now() - origin.current.at) / 1000);
    if (speed > 0) left = `Yaklaşık ${spoken((total - running.analyzed_s) / speed)} kaldı.`;
  }

  const stop = async () => {
    try {
      await post("/api/stop");
      await refresh();
    } catch (problem) {
      setError((problem as Error).message);
    }
  };

  return (
    <div className="progress">
      <div className="row">
        <h1>{running.video}</h1>
        <button onClick={stop} disabled={running.stopping || running.stage === "KLIP"}>
          {running.stopping ? "Durduruluyor…" : "Durdur"}
        </button>
      </div>
      <p aria-live="polite">
        {running.stopping ? "Durduruluyor. Kaldığı yerden sonra devam edebilirsiniz." : `${STAGES[running.stage]} ${left}`}
      </p>
      <div className="meter" role="progressbar" aria-label="Analiz ilerlemesi" aria-valuenow={Math.round(part * 100)} aria-valuemin={0} aria-valuemax={100}>
        <div style={{ width: `${part * 100}%` }} />
      </div>
      {total && (
        <p className="soft">
          {clock(Math.min(running.analyzed_s, total))} / {clock(total)}
        </p>
      )}
      <div className="stage">
        {running.has_preview ? (
          <img src={`/api/preview?t=${running.analyzed_s}`} alt="Şu anda taranan görüntü" />
        ) : (
          <p>Görüntü birazdan burada belirir.</p>
        )}
      </div>
      {total && (
        <>
          <h2>Şüphe düzeyi</h2>
          <Timeline start={0} end={total} curve={running.curve} events={[]} />
        </>
      )}
      {error && (
        <p className="notice bad" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
