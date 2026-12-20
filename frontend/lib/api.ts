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