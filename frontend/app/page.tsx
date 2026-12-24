"use client";
import { useState } from "react";
import { APP_NAME } from "@/lib/config";
import { shrink } from "@/lib/image";
import { fetchAdvice, fetchBody, fetchProfile, type Advice, type BodyOut, type ProfileOut, type Shade } from "@/lib/api";

type Step = "photos" | "quiz" | "loading" | "verify" | "result";
type Gender = "Women" | "Men" | "Both";
type Tone = "warm" | "cool" | "neutral";
type Depth = "light" | "medium" | "deep";
type Photo = { blob: Blob; url: string };

const GENDERS: [Gender, string][] = [["Women", "Femme"], ["Men", "Homme"], ["Both", "Les deux"]];
const OCCASIONS: [string, string][] = [["Daily casual", "Quotidien"], ["Work or office", "Bureau"], ["Evening or party", "Soirée"], ["Sport or active", "Sport"]];
const TONES: [Tone, string][] = [["warm", "Chaud"], ["cool", "Froid"], ["neutral", "Neutre"]];
const DEPTHS: [Depth, string][] = [["light", "Clair"], ["medium", "Moyen"], ["deep", "Foncé"]];
const FACES: [string, string][] = [["oval", "Ovale"], ["round", "Rond"], ["square", "Carré"], ["heart", "Cœur"], ["diamond", "Losange"], ["long", "Allongé"]];
const MORPH_W: [string, string][] = [["hourglass", "Sablier"], ["pear", "Poire"], ["inverted_triangle", "Triangle inversé"], ["rectangle", "Rectangle"], ["apple", "Pomme"]];
const MORPH_M: [string, string][] = [["hourglass", "Trapèze"], ["pear", "Triangle"], ["inverted_triangle", "Triangle inversé"], ["rectangle", "Rectangle"], ["apple", "Ovale"]];
const HAIR_L: Record<string, number> = { "noir": 8, "brun très foncé": 16, "brun foncé": 25, "châtain": 35, "châtain clair": 45, "roux / auburn": 40, "blond foncé": 55, "blond": 68, "gris": 55, "gris / blanc": 65 };
const EYE_L: Record<string, number> = { "brun très foncé": 18, "brun foncé": 26, "brun": 36, "brun clair": 44, "noisette / ambre": 46, "vert": 50, "bleu": 55, "gris": 55 };
const ISSUES: Record<string, string> = {
  no_face: "Aucun visage détecté : envoie un portrait de face.",
  multiple_faces: "Plusieurs visages détectés : envoie un portrait avec une seule personne.",
  face_too_small: "Le visage est trop petit : rapproche-toi ou recadre.",
};

function Chip({ on, onClick, children }: { on: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button type="button" onClick={onClick}
      className={`rounded-full border px-3 py-2 text-sm ${on ? "border-neutral-900 bg-neutral-900 text-white" : "border-neutral-300"}`}>
      {children}
    </button>
  );
}
function Card({ title, children }: { title: string; children: React.ReactNode }) {
  return <section className="flex flex-col gap-3 rounded-2xl border border-neutral-200 p-4"><h2 className="font-semibold">{title}</h2>{children}</section>;
}
function Swatch({ s, big, match }: { s: Shade; big?: boolean; match?: boolean }) {
  return (
    <div className="flex w-16 flex-col items-center gap-1 text-center text-[11px] leading-tight">
      <span className={`${big ? "h-14 w-14" : "h-11 w-11"} rounded-full border border-neutral-300`} style={{ background: s.hex }} />
      <span>{s.name}</span>
      {match && <span className="text-neutral-500">{s.match}%</span>}
      {s.trend && <span className="rounded bg-amber-100 px-1 text-[10px]">2027</span>}
    </div>
  );
}
function Row({ items, big, match }: { items: Shade[]; big?: boolean; match?: boolean }) {
  return <div className="flex flex-wrap gap-3">{items.map((s) => <Swatch key={s.name} s={s} big={big} match={match} />)}</div>;
}

export default function Home() {
  const [step, setStep] = useState<Step>("photos");
  const [portrait, setPortrait] = useState<Photo | null>(null);
  const [bodyPhoto, setBodyPhoto] = useState<Photo | null>(null);
  const [adult, setAdult] = useState(false);
  const [consent, setConsent] = useState(false);
  const [gender, setGender] = useState<Gender>("Women");
  const [occasion, setOccasion] = useState("Daily casual");
  const [profile, setProfile] = useState<ProfileOut | null>(null);
  const [body, setBody] = useState<BodyOut | null>(null);
  const [tone, setTone] = useState<Tone>("neutral");
  const [touched, setTouched] = useState(false);
  const [depth, setDepth] = useState<Depth>("medium");
  const [face, setFace] = useState("oval");
  const [hairName, setHairName] = useState("");
  const [eyeName, setEyeName] = useState("");
  const [morph, setMorph] = useState("rectangle");
  const [advice, setAdvice] = useState<Advice | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function pick(e: React.ChangeEvent<HTMLInputElement>, old: Photo | null, set: (p: Photo) => void) {
    const f = e.target.files?.[0];
    if (!f) return;
    setError(null);
    try {
      const blob = await shrink(f);
      if (old) URL.revokeObjectURL(old.url);
      set({ blob, url: URL.createObjectURL(blob) });
    } catch {
      setError("Impossible de lire cette photo. Essaie une photo JPEG ou PNG.");
    }
  }

  async function analyze() {
    if (!portrait) return;
    setStep("loading"); setError(null);
    try {
      const [p, b] = await Promise.all([
        fetchProfile(portrait.blob),
        bodyPhoto ? fetchBody(bodyPhoto.blob, gender) : Promise.resolve(null),
      ]);
      if (!p.ok) {
        setError((p.issues ?? []).map((i) => ISSUES[i] ?? i).join(" ") || "Photo refusée.");
        setStep("photos");
        return;
      }
      setProfile(p); setBody(b);
      setTone(p.skin.undertone ?? "neutral"); setTouched(false);
      setDepth(p.skin.depth ?? "medium");
      setFace(p.face_shape.shape);
      setHairName(p.hair.ok ? p.hair.name ?? "" : "");
      setEyeName(p.eyes.ok ? p.eyes.name ?? "" : "");
      setMorph(b?.ok && b.suggestion ? b.suggestion : "rectangle");
      setStep("verify");
    } catch {
      setError("Le service est indisponible, réessaie dans un instant.");
      setStep("quiz");
    }
  }

  async function getAdvice(t: Tone = tone, isTouched: boolean = touched) {
    if (!profile) return;
    setBusy(true); setError(null);
    const lab = (name: string, det: ColorLike, table: Record<string, number>) =>
      name ? { ok: true, lab: name === det.name && det.lab ? det.lab : [table[name] ?? 30, 0, 0] } : null;
    try {
      const a = await fetchAdvice({
        skin: { undertone: t, depth, confidence: profile.skin.confidence ?? 0.35, skin_lab: profile.skin.skin_lab ?? [65, 15, 20] },
        hair: lab(hairName, profile.hair, HAIR_L),
        eyes: lab(eyeName, profile.eyes, EYE_L),
        face_shape: face, morph_shape: morph, gender, occasion,
        override_undertone: isTouched ? t : null,
      });
      setAdvice(a); setStep("result");
    } catch {
      setError("Impossible de calculer les conseils, réessaie.");
    } finally {
      setBusy(false);
    }
  }

  const morphs = gender === "Men" ? MORPH_M : MORPH_W;
  const pal = advice?.palette;

  return (
    <main className="mx-auto flex min-h-dvh max-w-md flex-col gap-5 p-4 md:max-w-3xl">
      <header className="pt-4">
        <h1 className="text-2xl font-bold">{APP_NAME}</h1>
        <p className="text-sm text-neutral-600">Ton profil, ta palette de couleurs et des conseils de style.</p>
      </header>
      {error && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}

      {step === "photos" && (
        <>
          {([["Portrait (obligatoire)", portrait, setPortrait, true], ["Photo en pied (facultative, pour la silhouette et l'essayage)", bodyPhoto, setBodyPhoto, false]] as const).map(([label, ph, set, user]) => (
            <label key={label} className="flex cursor-pointer flex-col items-center gap-2 rounded-2xl border-2 border-dashed border-neutral-300 p-4 text-center">
              <span className="text-sm font-medium">{label}</span>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              {ph && <img src={ph.url} alt={label} className="max-h-56 rounded-xl object-contain" />}
              <input type="file" accept="image/*" capture={user ? "user" : undefined} onChange={(e) => pick(e, ph, set)} className="hidden" />
              <span className="rounded-full bg-neutral-900 px-4 py-2 text-sm text-white">{ph ? "Changer" : "Ajouter"}</span>
            </label>
          ))}
          <ul className="list-disc pl-5 text-xs text-neutral-600">
            <li>Portrait : de face, front dégagé, lumière douce, sans filtre.</li>
            <li>Photo en pied : debout, de face, bras légèrement écartés, vêtements ajustés.</li>
          </ul>
          <label className="flex items-start gap-3 text-sm">
            <input type="checkbox" checked={adult} onChange={(e) => setAdult(e.target.checked)} className="mt-1 h-5 w-5 shrink-0" />
            <span>Je confirme avoir 18 ans ou plus.</span>
          </label>
          <label className="flex items-start gap-3 text-sm">
            <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-1 h-5 w-5 shrink-0" />
            <span>Je consens à l&apos;analyse de mes photos. Elles sont traitées en mémoire sur notre serveur, ne sont pas enregistrées et ne sont envoyées à aucun service d&apos;IA externe. La photo en pied n&apos;est envoyée à Clothsy AI que si tu lances un essayage.</span>
          </label>
          <button disabled={!portrait || !adult || !consent} onClick={() => setStep("quiz")} className="rounded-full bg-neutral-900 py-3 text-white disabled:opacity-40">Continuer</button>
        </>
      )}

      {step === "quiz" && (
        <>
          <Card title="Quelles coupes cherches-tu ?">
            <div className="flex flex-wrap gap-2">{GENDERS.map(([v, l]) => <Chip key={v} on={gender === v} onClick={() => setGender(v)}>{l}</Chip>)}</div>
          </Card>
          <Card title="Pour quelle occasion ?">
            <div className="flex flex-wrap gap-2">{OCCASIONS.map(([v, l]) => <Chip key={v} on={occasion === v} onClick={() => setOccasion(v)}>{l}</Chip>)}</div>
          </Card>
          <div className="flex gap-2">
            <button onClick={() => setStep("photos")} className="rounded-full border border-neutral-300 px-5 py-3">Retour</button>
            <button onClick={analyze} className="flex-1 rounded-full bg-neutral-900 py-3 text-white">Analyser</button>
          </div>
        </>
      )}

      {step === "loading" && <p className="animate-pulse text-sm text-neutral-600">Analyse de tes photos…</p>}

      {step === "verify" && profile && (
        <>
          <p className="text-sm text-neutral-600">Voici ce que nous avons détecté. Ce sont des estimations : corrige ce qui ne te ressemble pas.</p>
          <Card title="Teint et sous-ton">
            <div className="flex items-center gap-3">
              {profile.skin.skin_hex && <span className="h-10 w-10 rounded-full border border-neutral-300" style={{ background: profile.skin.skin_hex }} />}
              <span className="text-xs text-neutral-600">
                {(profile.skin.confidence ?? 0) < 0.5 ? "Estimation peu sûre : choisis ton sous-ton." : "Estimation correcte, tu peux la changer."}
              </span>
            </div>
            <div className="flex flex-wrap gap-2">{TONES.map(([v, l]) => <Chip key={v} on={touched && tone === v} onClick={() => { setTone(v); setTouched(true); }}>{l}</Chip>)}</div>
            <div className="flex flex-wrap gap-2">{DEPTHS.map(([v, l]) => <Chip key={v} on={depth === v} onClick={() => setDepth(v)}>{l}</Chip>)}</div>
          </Card>
          <Card title="Forme du visage">
            <p className="text-xs text-neutral-600">Suggestion : {profile.face_shape.ranking.map((r) => `${r.label} ${Math.round(r.prob * 100)}%`).join(" · ")}</p>
            <div className="flex flex-wrap gap-2">{FACES.map(([v, l]) => <Chip key={v} on={face === v} onClick={() => setFace(v)}>{l}</Chip>)}</div>
          </Card>
          <Card title="Cheveux et yeux">
            <div className="flex items-center gap-3">
              {profile.hair.hex && <span className="h-8 w-8 rounded-full border" style={{ background: profile.hair.hex }} />}
              <span className="text-sm">Cheveux{profile.hair.has_grey ? " (quelques cheveux gris)" : ""}</span>
            </div>
            <div className="flex flex-wrap gap-2">{Object.keys(HAIR_L).map((n) => <Chip key={n} on={hairName === n} onClick={() => setHairName(n)}>{n}</Chip>)}</div>
            <div className="flex items-center gap-3">
              {profile.eyes.hex && <span className="h-8 w-8 rounded-full border" style={{ background: profile.eyes.hex }} />}
              <span className="text-sm">Yeux{profile.eyes.ok ? "" : " : non détectés, choisis"}</span>
            </div>
            <div className="flex flex-wrap gap-2">{Object.keys(EYE_L).map((n) => <Chip key={n} on={eyeName === n} onClick={() => setEyeName(n)}>{n}</Chip>)}</div>
          </Card>
          <Card title="Silhouette">
            {bodyPhoto && body?.ok && body.lines ? (
              <>
                <div className="relative mx-auto w-44">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img src={bodyPhoto.url} alt="Ta silhouette" className="w-full rounded-lg" />
                  {Object.entries(body.lines).map(([k, l]) => (
                    <div key={k} className="absolute h-0.5 bg-fuchsia-500" style={{ top: `${l.y * 100}%`, left: `${l.x0 * 100}%`, width: `${(l.x1 - l.x0) * 100}%` }} />
                  ))}
                </div>
                <p className="text-xs text-neutral-600">Les lignes montrent où nous avons mesuré (poitrine, taille, hanches). Suggestion peu sûre : vérifie-la.</p>
              </>
            ) : (
              <p className="text-xs text-neutral-600">{bodyPhoto ? "Silhouette non mesurable sur cette photo." : "Pas de photo en pied."} Choisis ta forme.</p>
            )}
            <div className="flex flex-wrap gap-2">{morphs.map(([v, l]) => <Chip key={v} on={morph === v} onClick={() => setMorph(v)}>{l}</Chip>)}</div>
          </Card>
          <div className="flex gap-2">
            <button onClick={() => setStep("quiz")} className="rounded-full border border-neutral-300 px-5 py-3">Retour</button>
            <button disabled={busy} onClick={() => getAdvice()} className="flex-1 rounded-full bg-neutral-900 py-3 text-white disabled:opacity-40">{busy ? "Calcul…" : "Voir ma palette et mes conseils"}</button>
          </div>
        </>
      )}

      {step === "result" && advice && pal && (
        <>
          <Card title="Ton sous-ton">
            <div className="flex flex-wrap gap-2">{TONES.map(([v, l]) => <Chip key={v} on={touched && tone === v} onClick={() => { setTone(v); setTouched(true); getAdvice(v, true); }}>{l}</Chip>)}</div>
            {pal.needs_confirmation && <p className="text-xs text-amber-700">Sous-ton non confirmé : palette neutre provisoire. Choisis le tien pour l&apos;affiner.</p>}
            {busy && <p className="animate-pulse text-xs text-neutral-500">Mise à jour…</p>}
          </Card>
          <Card title="Tes couleurs"><Row items={pal.near_face} big match /><Row items={pal.signature.slice(5)} match /></Card>
          <Card title="À éviter">
            <Row items={pal.avoid} match />
            {pal.avoid_provisional && <p className="text-xs text-amber-700">Liste provisoire tant que ton sous-ton n&apos;est pas confirmé.</p>}
          </Card>
          <Card title="Neutres"><Row items={pal.neutrals} /></Card>
          <Card title="Accents"><Row items={pal.accents} /></Card>
          <Card title="Couleurs tendance 2027"><Row items={pal.trend_2027} /></Card>
          <Card title="Métaux et bijoux">
            <p className="text-sm">{advice.guide.accessories.metals.join(" · ")} · {advice.guide.accessories.jewelry_size}</p>
            <p className="text-sm text-neutral-700">Lunettes : {advice.guide.accessories.glasses}. Boucles d&apos;oreilles : {advice.guide.accessories.earrings}. Encolure : {advice.guide.accessories.neckline}.</p>
          </Card>
          <Card title="Coupes qui te vont">
            <ul className="flex flex-col gap-1 text-sm">{advice.guide.cuts_favor.map((c) => <li key={c.piece}><a className="underline" href={c.link} target="_blank" rel="noreferrer">{c.piece}</a></li>)}</ul>
            <p className="text-xs text-neutral-600">À éviter : {advice.guide.cuts_avoid.join(" ; ")}</p>
          </Card>
          <Card title="Tendances 2027">
            <ul className="flex flex-col gap-1 text-sm">{advice.guide.trends_2027.map((c) => <li key={c.piece}><a className="underline" href={c.link} target="_blank" rel="noreferrer">{c.piece}</a></li>)}</ul>
          </Card>
          <Card title="Pour ton occasion"><ul className="list-disc pl-5 text-sm">{advice.guide.event.ideas.map((i) => <li key={i}>{i}</li>)}</ul></Card>
          <div className="flex gap-2">
            <button onClick={() => setStep("verify")} className="rounded-full border border-neutral-300 px-5 py-3">Modifier mon profil</button>
            <button onClick={() => { setAdvice(null); setProfile(null); setStep("photos"); }} className="flex-1 rounded-full border border-neutral-300 py-3">Recommencer</button>
          </div>
        </>
      )}
    </main>
  );
}

type ColorLike = { name?: string; lab?: number[] };