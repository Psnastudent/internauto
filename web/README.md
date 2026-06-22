# JobCraft AI — Web Frontend

A professional, animated React + Three.js marketing site and product UI for JobCraft AI.

## Stack
- **Vite + React 18** — fast HMR dev experience
- **Three.js + React Three Fiber + Drei** — 3D hero scene + signature match-score ring
- **Framer Motion** — scroll-triggered + entrance animations
- **TailwindCSS** — design-system utility styling
- **Lucide React** — icon set

## Design language
- Light editorial palette: `#FAFAF9` background, `#0E0E10` ink, `#2563EB`/`#7C3AED` accents
- Typography pairing: **DM Serif Display** (display) + **Inter** (body) + **JetBrains Mono** (numerics)
- Restrained motion — cubic-bezier eased entrances, staggered reveals, no flashy bouncing
- Subtle grain noise overlay for editorial paper feel
- Glassmorphic 3D focal orb surrounded by paper-document meshes (the "tailoring" metaphor)
- Signature 3D match-score ring with tweened arc + animated number readout

## Run

```bash
cd web
npm install
npm run dev
```

Open <http://localhost:5173>.

## Build for production

```bash
npm run build
npm run preview
```

## Sections (single-page)
1. **Nav** — sticky, frosted backdrop on scroll
2. **Hero** — 3D floating documents + glass orb, headline, dual CTA
3. **How it works** — 4 staggered cards with animated underlines
4. **Features** — 6-card grid with hover gradient washes
5. **Match Score Demo** — signature 3D animated ring (the moment users screenshot)
6. **App Demo** — working upload + JD textarea + animated result panel with tabs (Bullets / Cover / Email)
7. **Pricing** — Free + Pro one-time tier cards
8. **CTA banner**
9. **Footer**

## Hooking it up to the Streamlit backend

The `AppDemo` component currently uses `SAMPLE_RESULT` for the live demo. To wire it
to the real `tailor.py` / `outreach.py` engine:

1. Wrap `internshala-bot/core/tailor.py` and `core/outreach.py` in a small **FastAPI**
   service (or expose them via a Streamlit-API endpoint).
2. In `src/components/AppDemo.jsx`, replace the `setTimeout` inside `generate()` with:

   ```js
   const fd = new FormData()
   fd.append('resume', file)
   fd.append('jd', jd)
   const res = await fetch('/api/craft', { method: 'POST', body: fd })
   const data = await res.json()
   setResult(data)
   setStage('done')
   ```

3. Add a Vite proxy in `vite.config.js`:
   ```js
   server: { proxy: { '/api': 'http://localhost:8000' } }
   ```
