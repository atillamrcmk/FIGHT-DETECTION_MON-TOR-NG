export type Profile = "dengeli" | "hassas";
export type Decision = "ONAY" | "RET" | "BELIRSIZ";
export type Status = "RUNNING" | "PAUSED" | "FAILED" | "COMPLETED";
export type Point = [number, number | null];

export interface Job {
  id: string;
  video: string;
  duration_s: number | null;
  created_at: string;
  status: Status;
  error: string | null;
  profile: Profile;
  source_exists: boolean;
  event_count: number | null;
  reviewed_count: number | null;
}

export interface Running {
  id: string;
  video: string;
  stage: "MODEL" | "TARAMA" | "KLIP";
  stopping: boolean;
  analyzed_s: number;
  duration_s: number | null;
  curve: Point[];
  has_preview: boolean;
}

export interface Overview {
  jobs: Job[];
  running: Running | null;
  failed: { id: string; message: string } | null;
  disclaimer: string;
}

export interface Event {
  event_id: string;
  start_s: number;
  end_s: number;
  duration_s: number;
  score: number;
  review_status: Decision | "BEKLIYOR";
  reviewer: string;
  review_note: string;
  clip_start_s: number | null;
  has_clip: boolean;
}

export interface Detail extends Job {
  events: Event[];
  curve: Point[];
  enter: number;
  suggested_review_s: number;
  not_analyzed: { start_s: number; end_s: number }[];
}

export interface LiveStep {
  kind: "step";
  start_s: number;
  end_s: number;
  frames: { t: number; src: string }[];
  box: [number, number, number, number];
  seen: string[];
  score: number | null;
  level: number | null;
  curve: Point[];
  events: [number, number][];
  active: boolean;
}

export type LiveMessage = LiveStep | { kind: "wait" } | { kind: "end" } | { kind: "error"; message: string };

async function read<T>(answer: Response): Promise<T> {
  const data = await answer.json();
  if (!answer.ok) throw new Error(data.error ?? "Beklenmeyen bir hata oluştu.");
  return data as T;
}

const offline = (): never => {
  throw new Error("Program yanıt vermiyor. Pencereyi kapatıp uygulamayı yeniden açın.");
};

export const get = <T>(path: string) =>
  fetch(path)
    .catch(offline)
    .then((answer) => read<T>(answer));

export const post = <T = object>(path: string, body: object = {}) =>
  fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
    .catch(offline)
    .then((answer) => read<T>(answer));

export const jobPath = (id: string) => `/api/jobs/${encodeURIComponent(id)}`;
export const media = (id: string, file: string) => `/media/${encodeURIComponent(id)}/${file}`;

/** 75 → "1:15", 3675 → "1:01:15" */
export function clock(seconds: number): string {
  const total = Math.max(0, Math.floor(seconds + 1e-6));
  const pad = (value: number) => String(value).padStart(2, "0");
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  return hours ? `${hours}:${pad(minutes)}:${pad(total % 60)}` : `${minutes}:${pad(total % 60)}`;
}

export function spoken(seconds: number): string {
  if (seconds < 60) return `${Math.max(1, Math.round(seconds))} saniye`;
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} dakika`;
  return `${Math.floor(minutes / 60)} saat ${minutes % 60} dakika`;
}

export const DECISIONS: { key: Decision; label: string; tone: string }[] = [
  { key: "ONAY", label: "Kavga var", tone: "red" },
  { key: "RET", label: "Kavga yok", tone: "calm" },
  { key: "BELIRSIZ", label: "Emin değilim", tone: "unsure" },
];

export const decisionOf = (status: string) => DECISIONS.find((item) => item.key === status);
