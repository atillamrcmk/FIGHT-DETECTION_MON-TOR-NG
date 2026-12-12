import { useCallback, useEffect, useState } from "react";
import { get, type Overview } from "./api";
import { Home } from "./Home";
import { Progress } from "./Progress";
import { Review } from "./Review";

export function App() {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    try {
      setOverview(await get<Overview>("/api/overview"));
      setError("");
    } catch (problem) {
      setError((problem as Error).message);
    }
  }, []);

  const busy = overview?.running != null;
  useEffect(() => {
    void refresh();
    const timer = setInterval(refresh, busy ? 700 : 4000);
    return () => clearInterval(timer);
  }, [busy, refresh]);

  const running = overview?.running;
  const job = overview?.jobs.find((item) => item.id === open);

  let screen = <p className="empty">Açılıyor…</p>;
  if (overview && running && open === running.id) screen = <Progress running={running} refresh={refresh} />;
  else if (overview && job?.status === "COMPLETED") screen = <Review key={job.id} id={job.id} refresh={refresh} />;
  else if (overview) screen = <Home overview={overview} open={setOpen} refresh={refresh} />;

  return (
    <>
      <header className="top">
        <button className="brand" onClick={() => setOpen(null)}>
          Kavga Analizi
        </button>
        {open && (job || running) && <button onClick={() => setOpen(null)}>← Tüm videolar</button>}
        {running && open !== running.id && (
          <button className="push" onClick={() => setOpen(running.id)}>
            Analiz sürüyor: {running.video}
          </button>
        )}
      </header>
      {error && (
        <p className="notice bad" role="alert">
          {error}
        </p>
      )}
      <main>{screen}</main>
      <footer>{overview?.disclaimer}</footer>
    </>
  );
}
