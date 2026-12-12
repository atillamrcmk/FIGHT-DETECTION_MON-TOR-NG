import { useEffect, useRef, useState } from "react";
import { clock, get, jobPath, post, type Detail, type Event, type LiveMessage, type LiveStep } from "./api";
import { Timeline } from "./Timeline";

interface Ready extends LiveStep {
  images: HTMLImageElement[];
}

const picture = async (src: string) => {
  const image = new Image();
  image.src = src;
  await image.decode();
  return image;
};

/** Modeli seçilen bölümde yeniden çalıştırır. Hazır sonuç oynatılmaz. */
export function Live({ detail, event, close }: { detail: Detail; event?: Event; close: () => void }) {
  const length = detail.duration_s ?? 60;
  const [whole, setWhole] = useState(!event);
  const [round, setRound] = useState(0);
  const [paused, setPaused] = useState(false);
  const [step, setStep] = useState<LiveStep | null>(null);
  const [limits, setLimits] = useState({ enter: detail.enter, leave: 0 });
  const [state, setState] = useState<"loading" | "playing" | "done">("loading");
  const [error, setError] = useState("");
  const [now, setNow] = useState(0);
  const canvas = useRef<HTMLCanvasElement>(null);
  const hold = useRef(false);
  hold.current = paused;

  const start = whole || !event ? 0 : Math.max(0, Math.floor(event.start_s - 10));
  const end = whole || !event ? length : Math.min(length, event.end_s + 8);

  useEffect(() => {
    let alive = true;
    const pause = (ms: number) => new Promise((done) => setTimeout(done, ms));
    setStep(null);
    setError("");
    setState("loading");
    setPaused(false);
    setNow(start);

    const draw = (image: HTMLImageElement, item: LiveStep) => {
      const target = canvas.current;
      const pen = target?.getContext("2d");
      if (!target || !pen) return;
      if (target.width !== image.naturalWidth || target.height !== image.naturalHeight) {
        target.width = image.naturalWidth;
        target.height = image.naturalHeight;
      }
      pen.drawImage(image, 0, 0);
      const [left, top, wide, high] = item.box;
      pen.lineWidth = Math.max(2, target.width / 260);
      pen.strokeStyle = "#ffb020";
      pen.strokeRect(left * target.width, top * target.height, wide * target.width, high * target.height);
    };

    const run = async () => {
      const opened = await post<{ session: string; enter: number; leave: number }>(`${jobPath(detail.id)}/live`, { start_s: start, end_s: end });
      if (!alive) return;
      setLimits(opened);
      const queue: (Ready | null)[] = [];
      let failure: Error | undefined;

      const load = async () => {
        while (alive) {
          if (queue.length >= 2) {
            await pause(40);
            continue;
          }
          const message = await get<LiveMessage>(`/api/live/${opened.session}`);
          if (message.kind === "wait") continue;
          if (message.kind === "error") throw new Error(message.message);
          if (message.kind === "end") {
            queue.push(null);
            return;
          }
          queue.push({ ...message, images: await Promise.all(message.frames.map((frame) => picture(frame.src))) });
        }
      };
      load().catch((problem: Error) => {
        failure = problem;
      });

      let origin: { clock: number; video: number } | undefined;
      while (alive) {
        if (failure) throw failure;
        if (!queue.length) {
          await pause(20);
          continue;
        }
        const item = queue.shift()!;
        if (item === null) {
          setState("done");
          return;
        }
        setState("playing");
        setStep(item);
        for (let index = 0; index < item.images.length && alive; index++) {
          if (hold.current) {
            while (hold.current && alive) await pause(60);
            origin = undefined;
          }
          const time = item.frames[index].t;
          const real = performance.now() / 1000;
          // Model geride kaldıysa video hızlandırılmaz, saat yeniden kurulur.
          if (!origin || real - origin.clock - (time - origin.video) > 0.3) origin = { clock: real, video: time };
          const wait = origin.clock + (time - origin.video) - real;
          if (wait > 0) await pause(wait * 1000);
          if (!alive) return;
          draw(item.images[index], item);
          setNow(time);
        }
      }
    };
    run().catch((problem: Error) => alive && setError(problem.message));
    return () => {
      alive = false;
      void post("/api/live/stop").catch(() => undefined);
    };
  }, [detail.id, start, end, round]);

  const score = step?.score ?? 0;
  const found = step?.events.length ?? 0;
  let verdict = "Hazırlanıyor…";
  if (state === "playing") verdict = step?.active ? "Kavga şüphesi" : "Sakin";
  if (state === "done") verdict = found ? `Bitti: ${found} şüpheli an` : "Bitti: şüpheli an yok";
  const tone = state === "playing" ? (step?.active ? "red" : "calm") : "";

  return (
    <div className="live">
      <div className="row">
        <h1>Program nasıl karar veriyor?</h1>
        <div className="actions">
          {event && (
            <button onClick={() => setWhole(!whole)}>
              {whole ? `Yalnız ${clock(event.start_s)} – ${clock(event.end_s)} anı` : "Tüm videoyu izle"}
            </button>
          )}
          <button onClick={() => setRound(round + 1)}>Baştan oynat</button>
          <button onClick={() => setPaused(!paused)} disabled={state !== "playing"}>
            {paused ? "Sürdür" : "Duraklat"}
          </button>
          <button className="primary" onClick={close}>
            Kliplere dön
          </button>
        </div>
      </div>
      {error && (
        <p className="notice bad" role="alert">
          {error}
        </p>
      )}
      <div className="desk">
        <div className={`stage ${tone}`}>
          <canvas ref={canvas} hidden={!step} />
          {!step && !error && <p>Model hazırlanıyor. İlk açılışta bir dakikaya yakın sürebilir.</p>}
        </div>
        <section className="explain">
          <p className={`verdict ${tone}`} aria-live="polite">
            {verdict}
          </p>
          <p className="soft">
            {clock(now)} / {clock(end)}
          </p>
          <h2>1. En hareketli bölgeyi bulur</h2>
          <p>Sarı kutu bu bölgedir. Model orayı büyütüp 2 saniyeyi birlikte izler:</p>
          <div className="seen">
            {step?.seen.map((src, index) => (
              <img key={index} src={src} alt="" />
            ))}
          </div>
          <h2>2. Kavgaya benzerliği puanlar</h2>
          <div className="score">
            <div className={score >= limits.enter ? "red" : ""} style={{ width: `${score * 100}%` }} />
            <i style={{ left: `${limits.enter * 100}%` }} />
            <span>{score.toFixed(2)}</span>
          </div>
          <h2>3. Karar verir</h2>
          <p>
            Yakın saniyelerin ortalaması: {(step?.level ?? 0).toFixed(2)}. Ortalama {limits.enter.toFixed(2)} çizgisini geçince şüpheli an başlar,{" "}
            {limits.leave.toFixed(2)} altına inince biter.
          </p>
        </section>
      </div>
      <Timeline
        start={start}
        end={end}
        curve={step?.curve ?? []}
        enter={limits.enter}
        events={(step?.events ?? []).map(([low, high]) => ({ id: `${low}`, start: low, end: high, tone: "waiting" }))}
      />
    </div>
  );
}
