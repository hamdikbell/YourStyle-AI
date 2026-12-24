import { API_URL } from "./config";

export type Answers = {
  gender: "Women" | "Men" | "Both";
  occasion: "Daily casual" | "Work or office" | "Evening or party" | "Sport or active";
  vibes: string[];
  season: "Summer" | "Fall" | "Winter" | "Spring" | "Any";
  avoid_colors: string[];
  free_text: string;
};

export const cleanName = (n: string) =>
  n.replace(/^(adidas|nike|puma|arrow|peter england|genesis|proline|wildcraft|dc comics|[a-z.&' ]+?)\s+(men|women|unisex)\s+/i, "");

export type Item = { slot: string; id: number; name: string; color: string; image_url: string };
export type Outfit = { score: number; items: Item[]; explanation: string; critic_score?: number; critic_note?: string };
export type Palette = {
  undertone_used: string; depth: string; needs_confirmation: boolean;
  best: string[]; neutrals: string[]; avoid: string[]; hex: Record<string, string | null>;
};
export type Skin = { undertone: string; depth: string; confidence: number; skin_hex?: string };
export type Result = {
  skin: Skin; palette: Palette; profile: Record<string, unknown>;
  outfits: Outfit[]; log: Record<string, unknown>[]; critic_available: boolean; warnings: string[];
};

export class ApiError extends Error {
  constructor(public code: string, public messages: string[]) { super(code); }
}

export async function analyze(portrait: Blob, answers: Answers, onProgress: (label: string) => void): Promise<Result> {
  const fd = new FormData();
  fd.append("portrait", portrait, "portrait.jpg");
  fd.append("answers", JSON.stringify(answers));
  fd.append("consent", "true");
  fd.append("adult", "true");
  const res = await fetch(`${API_URL}/analyze`, { method: "POST", body: fd });
  if (!res.ok || !res.body) throw new Error(`HTTP ${res.status}`);
  const reader = res.body.getReader();
  const dec = new TextDecoder();
  let buf = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    let i: number;
    while ((i = buf.indexOf("\n\n")) >= 0) {
      const chunk = buf.slice(0, i);
      buf = buf.slice(i + 2);
      if (!chunk.startsWith("data: ")) continue;
      const ev = JSON.parse(chunk.slice(6));
      if (ev.event === "progress") onProgress(ev.label);
      else if (ev.event === "error") throw new ApiError(ev.code, ev.messages ?? []);
      else if (ev.event === "result") return ev as Result;
    }
  }
  throw new Error("stream interrupted");
}

export async function restyle(r: Result, undertone: string): Promise<Result> {
  const res = await fetch(`${API_URL}/restyle`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      skin: { undertone: r.skin.undertone, depth: r.skin.depth, confidence: r.skin.confidence },
      profile: r.profile,
      override_undertone: undertone,
    }),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const next = (await res.json()) as Result;
  return { ...r, ...next, skin: r.skin };
}


export async function tryOn(photo: Blob, productId: number): Promise<string> {
  const fd = new FormData();
  fd.append("photo", photo, "body.jpg");
  fd.append("product_id", String(productId));
  fd.append("consent", "true");
  fd.append("adult", "true");
  const res = await fetch(`${API_URL}/tryon`, { method: "POST", body: fd });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const j = await res.json();
  return `${API_URL}${j.result_url}`;
}


export type SkinOut = { ok: boolean; skin_hex?: string; undertone?: "warm" | "cool" | "neutral";
  depth?: "light" | "medium" | "deep"; confidence?: number; skin_lab?: number[] };
export type RankItem = { shape: string; label: string; prob: number };
export type ColorOut = { ok: boolean; name?: string; hex?: string; lab?: number[]; has_grey?: boolean };
export type ProfileOut = { ok: boolean; issues?: string[]; skin: SkinOut;
  face_shape: { shape: string; label: string; confidence: number; ranking: RankItem[] };
  hair: ColorOut; eyes: ColorOut };
export type BodyOut = { ok: boolean; reason?: string; suggestion?: string; ranking?: RankItem[];
  lines?: Record<string, { y: number; x0: number; x1: number }> };
export type Shade = { name: string; hex: string; family: string; trend: boolean; match: number };
export type PaletteV2 = { undertone_used: string; depth: string; contrast: string; needs_confirmation: boolean;
  avoid_provisional: boolean; near_face: Shade[]; signature: Shade[]; accents: Shade[]; neutrals: Shade[];
  trend_2027: Shade[]; avoid: Shade[]; metals: string[] };
export type Link = { piece: string; link: string };
export type Guide = { cuts_favor: Link[]; cuts_avoid: string[];
  accessories: { metals: string[]; jewelry_size: string; glasses: string; earrings: string; neckline: string };
  trends_2027: Link[]; event: { occasion: string; ideas: string[] } };
export type Advice = { palette: PaletteV2; guide: Guide };

async function post<T>(path: string, fd: FormData): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, { method: "POST", body: fd });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as T;
}

export function fetchProfile(portrait: Blob) {
  const fd = new FormData();
  fd.append("portrait", portrait, "portrait.jpg");
  fd.append("consent", "true");
  fd.append("adult", "true");
  return post<ProfileOut>("/profile", fd);
}

export function fetchBody(photo: Blob, gender: string) {
  const fd = new FormData();
  fd.append("photo", photo, "body.jpg");
  fd.append("gender", gender);
  fd.append("consent", "true");
  fd.append("adult", "true");
  return post<BodyOut>("/body", fd);
}

export async function fetchAdvice(payload: Record<string, unknown>): Promise<Advice> {
  const res = await fetch(`${API_URL}/advice`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as Advice;
}