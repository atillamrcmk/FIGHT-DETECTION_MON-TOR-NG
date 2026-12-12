import { useState } from "react";
import { clock, jobPath, post, type Job, type Overview, type Profile } from "./api";

const PROFILES: { key: Profile; title: string; text: string }[] = [
  { key: "dengeli", title: "Dengeli (önerilen)", text: "Daha az yanlış alarm verir. Günlük kullanım için uygundur." },
  { key: "hassas", title: "Hassas", text: "Daha az şey kaçırmaya çalışır. Daha çok yanlış alarm izlersiniz." },
];

interface Props {
  overview: Overview;
  open: (id: string) => void;
  refresh: () => Promise<void>;
}

export function Home({ overview, open, refresh }: Props) {
  const [path, setPath] = useState<string | null>(null);
  const [profile, setProfile] = useState<Profile>("dengeli");
  const [waiting, setWaiting] = useState(false);
  const [error, setError] = useState("");

  const guard = async (work: () => Promise<void>) => {
    setWaiting(true);
    setError("");
    try {
      await work();
    } catch (problem) {
      setError((problem as Error).message);
    }
    setWaiting(false);
  };

  const pick = () =>
    guard(async () => {
      const answer = await post<{ path: string | null }>("/api/pick");
      if (answer.path) setPath(answer.path);
    });

  const start = () =>
    guard(async () => {
      const { id } = await post<{ id: string }>("/api/analyze", { path, profile });
      await refresh();
      open(id);
    });

  const resume = (job: Job) =>
    guard(async () => {
      await post(`${jobPath(job.id)}/resume`);
      await refresh();
      open(job.id);
    });

  const busy = overview.running !== null;
  return (
    <div className="home">
      <section className="start">
        <h1>Videodaki kavgaları bulun</h1>
        {path === null ? (
          <>
            <p>Bir video seçin. Program şüpheli anları bulup kısa klipler hâlinde gösterir, son kararı siz verirsiniz.</p>
            <button className="primary big" onClick={pick} disabled={waiting}>
              {waiting ? "Dosya penceresi açık…" : "Video seç"}
            </button>
            <p className="soft">MP4, AVI, MKV, MPG. Video bu bilgisayardan çıkmaz ve değiştirilmez.</p>
          </>
        ) : (
          <>
            <p className="chosen">
              <strong>{path.split(/[\\/]/).pop()}</strong>
              <button className="link" onClick={pick} disabled={waiting}>
                Başka video seç
              </button>
            </p>
            <fieldset>
              <legend>Nasıl taransın?</legend>
              {PROFILES.map((item) => (
                <label key={item.key} className={profile === item.key ? "choice on" : "choice"}>
                  <input type="radio" name="profile" checked={profile === item.key} onChange={() => setProfile(item.key)} />
                  <span>
                    <strong>{item.title}</strong>
                    {item.text}
                  </span>
                </label>
              ))}
            </fieldset>
            <button className="primary big" onClick={start} disabled={waiting || busy}>
              Analizi başlat
            </button>
            {busy && <p className="soft">Başka bir analiz sürüyor. Bitince başlatabilirsiniz.</p>}
          </>
        )}
        {error && (
          <p className="notice bad" role="alert">
            {error}
          </p>
        )}
      </section>

      <section className="history">
        <h2>Videolarım</h2>
        {overview.jobs.length === 0 && <p className="empty">Henüz analiz edilmiş video yok.</p>}
        <ul className="jobs">
          {overview.jobs.map((job) => (
            <li key={job.id}>
              <div>
                <strong>{job.video}</strong>
                <span className="soft">
                  {job.duration_s ? clock(job.duration_s) : "süre bilinmiyor"} · {new Date(job.created_at).toLocaleDateString("tr-TR")} ·{" "}
                  {job.profile === "hassas" ? "Hassas" : "Dengeli"}
                </span>
              </div>
              <JobState job={job} failed={overview.failed?.id === job.id ? overview.failed.message : job.error} />
              {job.status === "COMPLETED" || job.status === "RUNNING" ? (
                <button onClick={() => open(job.id)}>{job.status === "RUNNING" ? "İzle" : "Aç"}</button>
              ) : (
                <button onClick={() => resume(job)} disabled={waiting || busy || !job.source_exists}>
                  {job.status === "FAILED" ? "Yeniden dene" : "Devam et"}
                </button>
              )}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

function JobState({ job, failed }: { job: Job; failed: string | null }) {
  if (job.status === "RUNNING") return <span className="state">Analiz ediliyor</span>;
  if (failed && job.status !== "COMPLETED") return <span className="state red">Durdu: {failed}</span>;
  if (job.status !== "COMPLETED") return <span className="state">{job.source_exists ? "Yarım kaldı" : "Video yerinde değil"}</span>;
  if (!job.event_count) return <span className="state">Şüpheli an bulunmadı</span>;
  const left = job.event_count - (job.reviewed_count ?? 0);
  return (
    <span className={left ? "state red" : "state done"}>
      {left ? `${job.event_count} şüpheli an, ${left} tanesi bekliyor` : `${job.event_count} şüpheli anın hepsi incelendi`}
    </span>
  );
}
