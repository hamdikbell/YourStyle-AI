"use client";
import { useEffect, useState } from "react";
import { APP_NAME } from "@/lib/config";
import { analyze, restyle, ApiError, type Answers, type Result } from "@/lib/api";

async function shrink(file: File, max = 1600): Promise<Blob> {
  const bmp = await createImageBitmap(file);
  const scale = Math.min(1, max / Math.max(bmp.width, bmp.height));
  const c = document.createElement("canvas");
  c.width = Math.round(bmp.width * scale);
  c.height = Math.round(bmp.height * scale);
  c.getContext("2d")!.drawImage(bmp, 0, 0, c.width, c.height);
  return new Promise((res, rej) =>
    c.toBlob((b) => (b ? res(b) : rej(new Error("encode"))), "image/jpeg", 0.9)
  );
}

const GENDERS = [["Women", "Femme"], ["Men", "Homme"], ["Both", "Les deux"]] as const;
const OCCASIONS = [["Daily casual", "Quotidien"], ["Work or office", "Bureau"], ["Evening or party", "Soirée"], ["Sport or active", "Sport"]] as const;
const VIBES = [["Timeless and refined", "Intemporel et raffiné"], ["Clean and simple", "Épuré et simple"], ["Bold and urban", "Audacieux et urbain"], ["Soft and romantic", "Doux et romantique"], ["Comfortable and sporty", "Confortable et sportif"], ["Smart and polished", "Soigné et élégant"]] as const;
const SEASONS = [["Any", "Toute l'année"], ["Summer", "Été"], ["Fall", "Automne"], ["Winter", "Hiver"], ["Spring", "Printemps"]] as const;
const COLORS = ["Black", "White", "Grey", "Red", "Orange", "Yellow", "Pink", "Purple", "Blue", "Green", "Brown", "Beige"];
const TONES = [["warm", "Chaud"], ["cool", "Froid"], ["neutral", "Neutre"]] as const;

function Chip({ on, onClick, children }: { on: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button type="button" onClick={onClick}
      className={`rounded-full border px-3 py-2 text-sm ${on ? "border-neutral-900 bg-neutral-900 text-white" : "border-neutral-300"}`}>
      {children}
    </button>
  );
}

function Swatch({ name, hex }: { name: string; hex?: string | null }) {
  return (
    <div className="flex flex-col items-center gap-1 text-xs">
      <span className="h-10 w-10 rounded-full border border-neutral-300" style={{ background: hex ?? "#ddd" }} />
      {name}
    </div>
  );
}

export default function Home() {
  const [step, setStep] = useState<"upload" | "quiz" | "loading" | "result">("upload");
  const [blob, setBlob] = useState<Blob | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [adult, setAdult] = useState(false);
  const [consent, setConsent] = useState(false);
  const [answers, setAnswers] = useState<Answers>({
    gender: "Women", occasion: "Daily casual", vibes: [], season: "Any", avoid_colors: [], free_text: "",
  });
  const [progress, setProgress] = useState<string[]>([]);
  const [result, setResult] = useState<Result | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  async function onFile(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (!f) return;
    setError(null);
    try {
      const b = await shrink(f);
      setBlob(b);
      setPreview(URL.createObjectURL(b));
    } catch {
      setError("Impossible de lire cette photo. Essaie une photo JPEG ou PNG.");
    }
  }

  const toggle = (key: "vibes" | "avoid_colors", v: string, max: number) =>
    setAnswers((a) => {
      const cur = a[key];
      const next = cur.includes(v) ? cur.filter((x) => x !== v) : cur.length < max ? [...cur, v] : cur;
      return { ...a, [key]: next };
    });

  async function run() {
    setStep("loading"); setError(null); setProgress([]);
    try {
      const r = await analyze(blob!, answers, (l) => setProgress((p) => [...p, l]));
      setResult(r); setStep("result");
    } catch (e) {
      if (e instanceof ApiError) { setError(e.messages.join(" ") || "Photo refusée."); setStep("upload"); }
      else { setError("Le service est indisponible, réessaie dans un instant."); setStep("quiz"); }
    }
  }

  async function confirmTone(t: string) {
    if (!result) return;
    setBusy(true); setError(null);
    try { setResult(await restyle(result, t)); }
    catch { setError("Impossible de mettre à jour la palette, réessaie."); }
    finally { setBusy(false); }
  }

  return (
    <main className="mx-auto flex min-h-dvh max-w-md flex-col gap-5 p-4 md:max-w-3xl">
      <header className="pt-4">
        <h1 className="text-2xl font-bold">{APP_NAME}</h1>
        <p className="text-sm text-neutral-600">Un portrait, quelques questions : ta palette, 3 tenues et l&apos;essayage virtuel.</p>
      </header>

      {error && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}

      {step === "upload" && (
        <>
          <label className="flex cursor-pointer flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-neutral-300 p-6 text-center">
            {preview ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={preview} alt="Aperçu du portrait" className="max-h-72 rounded-xl object-contain" />
            ) : (
              <span className="text-sm text-neutral-600">Prends un portrait de face, bien éclairé, ou choisis une photo</span>
            )}
            <input type="file" accept="image/*" capture="user" onChange={onFile} className="hidden" />
            <span className="rounded-full bg-neutral-900 px-4 py-2 text-sm text-white">{preview ? "Changer la photo" : "Ajouter un portrait"}</span>
          </label>
          <ul className="list-disc pl-5 text-xs text-neutral-600">
            <li>Une seule personne, visage de face, sans lunettes de soleil.</li>
            <li>Lumière du jour ou lumière douce, sans filtre.</li>
          </ul>
          <label className="flex items-start gap-3 text-sm">
            <input type="checkbox" checked={adult} onChange={(e) => setAdult(e.target.checked)} className="mt-1 h-5 w-5 shrink-0" />
            <span>Je confirme avoir 18 ans ou plus.</span>
          </label>
          <label className="flex items-start gap-3 text-sm">
            <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-1 h-5 w-5 shrink-0" />
            <span>Je consens à l&apos;analyse de ma photo. Elle est traitée en mémoire et n&apos;est pas enregistrée.</span>
          </label>
          <button disabled={!blob || !adult || !consent} onClick={() => setStep("quiz")}
            className="rounded-full bg-neutral-900 py-3 text-white disabled:opacity-40">Continuer</button>
        </>
      )}

      {step === "quiz" && (
        <>
          <section><h2 className="mb-2 font-semibold">Quelles coupes cherches-tu ?</h2>
            <div className="flex flex-wrap gap-2">{GENDERS.map(([v, l]) => <Chip key={v} on={answers.gender === v} onClick={() => setAnswers({ ...answers, gender: v })}>{l}</Chip>)}</div></section>
          <section><h2 className="mb-2 font-semibold">Pour quelle occasion ?</h2>
            <div className="flex flex-wrap gap-2">{OCCASIONS.map(([v, l]) => <Chip key={v} on={answers.occasion === v} onClick={() => setAnswers({ ...answers, occasion: v })}>{l}</Chip>)}</div></section>
          <section><h2 className="mb-2 font-semibold">Quels mots te correspondent ? (2 maximum)</h2>
            <div className="flex flex-wrap gap-2">{VIBES.map(([v, l]) => <Chip key={v} on={answers.vibes.includes(v)} onClick={() => toggle("vibes", v, 2)}>{l}</Chip>)}</div></section>
          <section><h2 className="mb-2 font-semibold">Quelle saison ?</h2>
            <div className="flex flex-wrap gap-2">{SEASONS.map(([v, l]) => <Chip key={v} on={answers.season === v} onClick={() => setAnswers({ ...answers, season: v })}>{l}</Chip>)}</div></section>
          <section><h2 className="mb-2 font-semibold">Couleurs à éviter (facultatif)</h2>
            <div className="flex flex-wrap gap-2">{COLORS.map((c) => <Chip key={c} on={answers.avoid_colors.includes(c)} onClick={() => toggle("avoid_colors", c, 10)}>{c}</Chip>)}</div></section>
          <section><h2 className="mb-2 font-semibold">Un mot sur ton style idéal (facultatif)</h2>
            <input value={answers.free_text} maxLength={200} onChange={(e) => setAnswers({ ...answers, free_text: e.target.value })}
              className="w-full rounded-xl border border-neutral-300 p-3 text-sm" /></section>
          <div className="flex gap-2">
            <button onClick={() => setStep("upload")} className="rounded-full border border-neutral-300 px-5 py-3">Retour</button>
            <button disabled={answers.vibes.length === 0} onClick={run} className="flex-1 rounded-full bg-neutral-900 py-3 text-white disabled:opacity-40">Voir mes tenues</button>
          </div>
        </>
      )}

      {step === "loading" && (
        <ul className="flex flex-col gap-2 text-sm">
          {progress.map((p) => <li key={p}>✔ {p}</li>)}
          <li className="animate-pulse text-neutral-500">En cours…</li>
        </ul>
      )}

      {step === "result" && result && (
        <>
          <section className="rounded-2xl border border-neutral-200 p-4">
            <h2 className="mb-3 font-semibold">Ta palette</h2>
            {result.palette.needs_confirmation ? (
              <>
                <p className="mb-2 text-sm text-neutral-700">Ton sous-ton est difficile à estimer avec cette photo. Choisis celui qui te correspond :</p>
                <div className="mb-3 flex gap-2">{TONES.map(([v, l]) => (
                  <button key={v} disabled={busy} onClick={() => confirmTone(v)} className="rounded-full border border-neutral-900 px-4 py-2 text-sm disabled:opacity-40">{l}</button>))}</div>
              </>
            ) : (
              <p className="mb-3 text-sm text-neutral-700">Sous-ton : {TONES.find(([v]) => v === result.palette.undertone_used)?.[1]} · Teint : {result.palette.depth}</p>
            )}
            <div className="flex flex-wrap gap-3">
              {result.skin.skin_hex && <Swatch name="Ta peau" hex={result.skin.skin_hex} />}
              {result.palette.best.slice(0, 8).map((c) => <Swatch key={c} name={c} hex={result.palette.hex[c]} />)}
            </div>
          </section>

          {busy && <p className="animate-pulse text-sm text-neutral-500">Mise à jour des tenues…</p>}
          <div className="grid gap-4 md:grid-cols-3">
            {result.outfits.map((o, k) => (
              <article key={k} className="rounded-2xl border border-neutral-200 p-3">
                <h3 className="mb-2 font-semibold">Tenue {k + 1}{o.critic_score != null && <span className="ml-2 text-xs font-normal text-neutral-500">note {o.critic_score}/10</span>}</h3>
                <div className="grid grid-cols-2 gap-2">
                  {o.items.map((i) => (
                    <div key={i.id} className="text-xs">
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img src={i.image_url} alt={i.name} className="aspect-[3/4] w-full rounded-lg bg-white object-contain" />
                      <span className="line-clamp-2">{i.name}</span>
                    </div>
                  ))}
                </div>
                <p className="mt-2 text-sm text-neutral-700">{o.explanation}</p>
              </article>
            ))}
          </div>
          <button onClick={() => { setResult(null); setStep("upload"); }} className="rounded-full border border-neutral-300 py-3">Recommencer</button>
        </>
      )}
    </main>
  );
}