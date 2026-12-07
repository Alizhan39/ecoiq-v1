# Living Earth motion

GSAP 3.13.0 and Lenis 1.3.11 are declared as exact frontend dependencies. Before merging this branch, regenerate the npm lockfile from the official registry, build the committed static assets and run the existing frontend checks:

```sh
cd frontend/web
npm install --package-lock-only --ignore-scripts
npm ci
npm run lint
npm run test
npm run build
cd ../..
git add frontend/web/package-lock.json static/spa/
git commit -m 'build: regenerate cinematic home assets and dependency lock'
```

Do not merge a stale static bundle or bypass the existing rebuild/diff check. Review dependency audit and verify desktop/mobile layouts, route changes, keyboard navigation, reduced motion, pause/resume and optional smooth scrolling. Lenis is opt-in and disabled on reduced motion or non-fine pointers. GSAP context and ticker are cleaned up on unmount. The globe is illustrative SVG, not a geographically accurate map or 3D model. The CTA shine is original CSS inspired by modern animated UI patterns; no React Bits component has been imported yet. React Bits distributes individual components rather than requiring the entire library; review the license and dependencies of each selected component before importing it. No Render runtime changes.
