import { useEffect, useRef, useState } from "react";
import { clock, DECISIONS, decisionOf, get, jobPath, media, post, spoken, type Decision, type Detail, type Event } from "./api";
import { Live } from "./Live";
import { Timeline } from "./Timeline";

const NAME = "inceleyen";
const WAITING = "BEKLIYOR";

export function Review({ id, refresh }: { id: string; refresh: () => Promise<void> }) {
  const [detail, setDetail] = useState<Detail | null>(null);
  const [chosen, setChosen] = useState<string | null>(null);
  const [onlyWaiting, setOnlyWaiting] = useState(false);
  const [name, setName] = useState(() => localStorage.getItem(NAME) ?? "");
  const [note, setNote] = useState("");
  const [live, setLive] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const list = useRef<HTMLUListElement>(null);

  useEffect(() => {
    get<Detail>(jobPath(id)).then(
      (data) => {
        setDetail(data);
        setChosen((data.events.find((event) => event.review_status === WAITING) ?? data.events[0])?.event_id ?? null);
      },
      (problem: Error) => setError(problem.message),
    );
  }, [id]);

  useEffect(() => {
    // Yalnız liste kayar; sayfanın kendisi yerinden oynamaz.
    const item = list.current?.querySelector<HTMLElement>('[aria-current="true"]');
    if (item && list.current) {
      const { top, bottom } = item.getBoundingClientRect();
      const view = list.current.getBoundingClientRect();
      if (top < view.top) list.current.scrollTop -= view.top - top + 4;
      else if (bottom > view.bottom) list.current.scrollTop += bottom - view.bottom + 4;
    }
    setNote("");
    setError("");
  }, [chosen]);

  if (!detail) return <p className={error ? "notice bad" : "empty"}>{error || "Sonuçlar açılıyor…"}</p>;

  const events = detail.events;
  const current = events.find((event) => event.event_id === chosen);
  const waiting = events.filter((event) => event.review_status === WAITING).length;
  const shown = onlyWaiting ? events.filter((event) => event.review_status === WAITING || event.event_id === chosen) : events;
  const length = detail.duration_s ?? events.at(-1)?.end_s ?? 60;

  if (live) return <Live detail={detail} event={current} close={() => setLive(false)} />;

  const decide = async (decision: Decision) => {
    if (!current) return;
    if (!name.trim()) {
      setError("Önce adınızı veya sicil kodunuzu yazın. Karar bu adla kaydedilir.");
      document.getElementById("reviewer")?.focus();
      return;
    }
    setSaving(true);
    try {
      localStorage.setItem(NAME, name.trim());
      const next = await post<Detail>(`${jobPath(id)}/review`, { event_id: current.event_id, decision, reviewer: name, note });
      setDetail(next);
      setError("");
      setNote("");
      // Sıradaki bekleyen ana geçer; sonda kalmadıysa baştaki bekleyene döner.
      const at = next.events.findIndex((event) => event.event_id === current.event_id);
      const order = [...next.events.slice(at + 1), ...next.events.slice(0, at)];
      const following = order.find((event) => event.review_status === WAITING);
      if (following) setChosen(following.event_id);
      void refresh();
    } catch (problem) {
      setError((problem as Error).message);
    }
    setSaving(false);
  };

  const summary = waiting ? `${waiting} tanesi karar bekliyor.` : "Hepsi incelendi.";
  return (
    <div className="review">
      <div className="row">
        <div>
          <h1>{detail.video}</h1>
          <p className="soft">
            {events.length ? `${events.length} şüpheli an, toplam ${spoken(detail.suggested_review_s)}. ${summary}` : "Şüpheli an bulunmadı."}
          </p>
        </div>
        <div className="actions">
          <button onClick={() => setLive(true)} disabled={!detail.source_exists} title={detail.source_exists ? "" : "Kaynak video yerinde değil"}>
            Analizi adım adım izle
          </button>
          <button onClick={() => post(`${jobPath(id)}/open`).catch((problem: Error) => setError(problem.message))}>Klasörü aç</button>
        </div>
      </div>

      <div>
        <Timeline
          start={0}
          end={length}
          curve={detail.curve}
          enter={detail.enter}
          selected={chosen ?? undefined}
          onPick={setChosen}
          events={events.map((event) => ({
            id: event.event_id,
            start: event.start_s,
            end: event.end_s,
            tone: decisionOf(event.review_status)?.tone ?? "waiting",
          }))}
        />
        <p className="soft key">
          Renkli bölgeler şüpheli anlardır, tıklayınca açılır. Çizgi kavgaya benzerliği gösterir, doğruluk yüzdesi değildir.
        </p>
      </div>
      {detail.not_analyzed.length > 0 && (
        <p className="notice">
          İncelenemeyen bölümler: {detail.not_analyzed.map((gap) => `${clock(gap.start_s)} – ${clock(gap.end_s)}`).join(", ")}. Bu bölümleri elle
          izleyin.
        </p>
      )}

      {current ? (
        <div className="desk">
          <section className="viewer">
            <Player key={current.event_id} id={id} event={current} />
            <h2 className="ask">Bu klipte kavga var mı?</h2>
            <div className="decide">
              {DECISIONS.map((item) => (
                <button
                  key={item.key}
                  className={`${item.tone}${current.review_status === item.key ? " on" : ""}`}
                  aria-pressed={current.review_status === item.key}
                  onClick={() => decide(item.key)}
                  disabled={saving}
                >
                  {item.label}
                </button>
              ))}
            </div>
            {error && (
              <p className="notice bad" role="alert">
                {error}
              </p>
            )}
            {current.review_status !== WAITING && (
              <p className="soft">
                Karar: {decisionOf(current.review_status)?.label}, {current.reviewer}.{current.review_note && ` Not: ${current.review_note}.`} Değiştirmek
                için başka bir düğmeye basın.
              </p>
            )}
            <div className="fields">
              <label>
                Adınız veya sicil kodunuz
                <input id="reviewer" value={name} onChange={(event) => setName(event.target.value)} maxLength={60} />
              </label>
              <label>
                Not (isteğe bağlı)
                <input id="note" value={note} onChange={(event) => setNote(event.target.value)} maxLength={300} />
              </label>
            </div>
          </section>
          <section className="side">
            <div className="row">
              <h2>Şüpheli anlar</h2>
              <label className="check">
                <input type="checkbox" checked={onlyWaiting} onChange={(event) => setOnlyWaiting(event.target.checked)} />
                Yalnız bekleyenler
              </label>
            </div>
            <ul ref={list}>
              {shown.map((event) => {
                const decision = decisionOf(event.review_status);
                return (
                  <li key={event.event_id}>
                    <button aria-current={event.event_id === chosen} onClick={() => setChosen(event.event_id)}>
                      {event.has_clip ? <img src={media(id, `${event.event_id}.jpg`)} alt="" loading="lazy" /> : <span className="noimage" />}
                      <span>
                        <strong>
                          {clock(event.start_s)} – {clock(event.end_s)}
                        </strong>
                        <span className={`tag ${decision?.tone ?? "waiting"}`}>{decision?.label ?? "Karar bekliyor"}</span>
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          </section>
        </div>
      ) : (
        <p className="empty">
          Program bu videoda eşiği geçen bir an bulmadı. Bu, kavga olmadığının kanıtı değildir. Emin olmak için videoyu “Hassas” ayarla yeniden
          tarayabilirsiniz.
        </p>
      )}
    </div>
  );
}

/** Klip, olayın birkaç saniye öncesinden başlar. Alttaki çubuk işaretlenen kısmı gösterir. */
function Player({ id, event }: { id: string; event: Event }) {
  const [length, setLength] = useState(0);
  const [at, setAt] = useState(0);
  const video = useRef<HTMLVideoElement>(null);
  if (!event.has_clip)
    return (
      <div className="stage">
        <p>Bu an için klip üretilmemiş.</p>
      </div>
    );
  const offset = event.clip_start_s ?? event.start_s;
  const percent = (second: number) => (length ? Math.min(100, Math.max(0, (second / length) * 100)) : 0);
  const low = percent(event.start_s - offset);
  return (
    <div className="player">
      <div className="stage">
        <video
          ref={video}
          src={media(id, `${event.event_id}.mp4`)}
          autoPlay
          muted
          loop
          controls
          controlsList="nodownload noremoteplayback"
          disablePictureInPicture
          onLoadedMetadata={(e) => setLength(e.currentTarget.duration)}
          onTimeUpdate={(e) => setAt(e.currentTarget.currentTime)}
        />
      </div>
      <div
        className="span"
        onClick={(e) => {
          const box = e.currentTarget.getBoundingClientRect();
          if (video.current && length) video.current.currentTime = ((e.clientX - box.left) / box.width) * length;
        }}
      >
        <i style={{ left: `${low}%`, width: `${percent(event.end_s - offset) - low}%` }} />
        <b style={{ left: `${percent(at)}%` }} />
      </div>
      <p className="soft">Videodaki yeri: {clock(offset + at)}. Çubuktaki kırmızı bölüm, programın işaretlediği kısımdır.</p>
    </div>
  );
}
