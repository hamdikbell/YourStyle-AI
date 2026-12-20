"use client";
import { useEffect, useState } from "react";
import { tryOn, type Outfit } from "@/lib/api";
import { shrink } from "@/lib/image";

const WEARABLE = new Set(["top", "bottom", "onepiece", "layer"]);
type Shot = { id: number; name: string; url: string };

export default function TryOnPanel({ outfits }: { outfits: Outfit[] }) {
  const [body, setBody] = useState<Blob | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [adult, setAdult] = useState(false);
  const [consent, setConsent] = useState(false);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [gallery, setGallery] = useState<Shot[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  const all = outfits.flatMap((o) => o.items).filter((i) => WEARABLE.has(i.slot));
  const items = all.filter((i, k) => all.findIndex((x) => x.id === i.id) === k);
  const ready = !!body && adult && consent;

  async function onFile(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (!f) return;
    setError(null);
    try {
      const b = await shrink(f);
      setBody(b);
      setPreview(URL.createObjectURL(b));
    } catch {
      setError("Impossible de lire cette photo.");
    }
  }

  async function run(id: number, name: string) {
    if (!body) return;
    setBusyId(id); setError(null);
    try {
      const url = await tryOn(body, id);
      setGallery((g) => [{ id, name, url }, ...g.filter((x) => x.id !== id)]);
    } catch {
      setError("L'essayage a échoué. Vérifie ta photo (en pied, de face) et réessaie.");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section className="flex flex-col gap-4 rounded-2xl border border-neutral-200 p-4">
      <h2 className="font-semibold">Essayage virtuel</h2>
      <p className="text-sm text-neutral-600">
        Ajoute une photo de toi en pied, de face, puis essaie une pièce à la fois.
      </p>

      <label className="flex cursor-pointer flex-col items-center gap-2 rounded-xl border-2 border-dashed border-neutral-300 p-4 text-center">
        {preview ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={preview} alt="Ta photo en pied" className="max-h-64 rounded-lg object-contain" />
        ) : (
          <span className="text-sm text-neutral-600">Photo en pied</span>
        )}
        <input type="file" accept="image/*" onChange={onFile} className="hidden" />
        <span className="rounded-full bg-neutral-900 px-4 py-2 text-sm text-white">
          {preview ? "Changer la photo" : "Ajouter une photo"}
        </span>
      </label>

      <label className="flex items-start gap-3 text-sm">
        <input type="checkbox" checked={adult} onChange={(e) => setAdult(e.target.checked)} className="mt-1 h-5 w-5 shrink-0" />
        <span>Je confirme avoir 18 ans ou plus et être la personne sur la photo.</span>
      </label>
      <label className="flex items-start gap-3 text-sm">
        <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-1 h-5 w-5 shrink-0" />
        <span>
          Je consens à l&apos;envoi de cette photo au service d&apos;essayage virtuel (Clothsy AI). Les images
          générées sont conservées temporairement sur notre serveur.
        </span>
      </label>

      {error && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {items.map((i) => (
          <div key={i.id} className="flex flex-col gap-1 text-xs">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={i.image_url} alt={i.name} className="aspect-[3/4] w-full rounded-lg bg-white object-contain" />
            <span className="line-clamp-2">{i.name}</span>
            <button
              disabled={!ready || busyId !== null}
              onClick={() => run(i.id, i.name)}
              className="rounded-full border border-neutral-900 py-2 disabled:opacity-40"
            >
              {busyId === i.id ? "Essayage…" : "Essayer"}
            </button>
          </div>
        ))}
      </div>

      {gallery.length > 0 && (
        <div className="flex flex-col gap-3">
          <h3 className="font-semibold">Tes essayages</h3>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
            {gallery.map((s) => (
              <figure key={s.id} className="text-xs">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={s.url} alt={`Essayage : ${s.name}`} className="w-full rounded-lg" />
                <figcaption className="mt-1 text-neutral-600">Image générée par IA</figcaption>
              </figure>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}