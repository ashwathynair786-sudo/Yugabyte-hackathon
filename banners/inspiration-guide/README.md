# ContextCon inspiration guide

- `ContextCon-Inspiration-Guide.pdf`: the finished guide (A4, cover + contents + 8 inspirations, bookmarked)
- `contextcon-inspiration-guide-cover-2481x3509.png`: the cover as an image (A4 at 300 dpi)

Rebuild after editing `source/ContextconInspirationGuide.html` (run from the repo root):

```bash
python3 -I banners/inspiration-guide/build_guide.py banners/inspiration-guide/source/ContextconInspirationGuide.html banners/inspiration-guide/pages.json
node banners/inspiration-guide/render.js body
node banners/inspiration-guide/render.js cover
python3 -I banners/inspiration-guide/merge.py
```

If the content changes length, update `pages.json` with the printed page each inspiration starts on, then run the steps again.
