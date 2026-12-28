# Interactive explorer

A static page that lets you work the simulation's rules by hand. Live at
<https://jasperan.github.io/emotion-engine/>; `.github/workflows/deploy.yml` publishes it from `main`.

```bash
npm ci
npm run dev      # http://localhost:3000
npm run lint
npm run build    # writes out/, served under /emotion-engine
npm test         # needs Node 22.18+ and the repository's Python environment
```

- `app/lib/engine.ts` holds TypeScript ports of the formulas in `emotionsim/`, and `app/lib/riverside.ts`
  the Rising Flood cast and map. `npm test` runs the Python originals and fails when a port disagrees, so
  run it after changing either side.
- `app/components/widgets/` has one file per widget.
- `public/replay.html` is optional. If it exists at build time, `ReplaySection` embeds it near the top of
  the page; if not, the section and its link are left out.
