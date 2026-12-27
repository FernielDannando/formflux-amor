# FormFlux Amor 🌹
  
**Una flor para ti:** an interactive, multilingual adaptation of [FormFlux by Sxnjiq](https://github.com/Sxnjiq/formflux). Five procedural 3D flowers, made of repeated love phrases in 42 languages.

**Open the live experience:** [GitHub Pages](https://fernieldannando.github.io/formflux-amor/)

## What it does

- Rose, lotus, dahlia, tulip and hydrangea, with independently generated geometry.
- Choose ocean blue, pink, ruby red, violet, gold, ice white or a custom color.
- A 15-second flower-building animation, play/pause, restart, timeline, orbit and zoom.
- On phones, drag the flower and pinch to zoom. Choose a language and focus on its petal.
- Browser edition uses WebGL 2 and canvas text rasterization; no CDN, API key, user account or analytics. A still image is provided if WebGL 2 is unavailable.
- Desktop edition keeps the original ModernGL renderer, particles, lighting and 3D glyph sampling. The rose uses 59,338 character instances. Video export is portrait QHD (1440 × 2560); optional 4K uses more GPU memory.

## Run on Windows

Python 3.12 or 3.13 x64, a graphics driver supporting OpenGL 4.1, and the pinned packages in `requirements-windows.lock`. Installation uses an isolated virtual environment.

```powershell
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe --require-hashes --only-binary=:all: -r requirements-windows.lock
& .\.venv\Scripts\python.exe -X utf8 rosa_amor_hd.py
```

Render the blue rose video:

```powershell
& .\.venv\Scripts\python.exe -X utf8 rosa_amor_hd.py --video --flower rosa --color azul
```

Available flower keys: `rosa`, `loto`, `dalia`, `tulipan`, `hortensia`. Color keys: `azul`, `rosa`, `rojo`, `violeta`, `dorado`, `blanco`. Add `--4k` for 2160 × 3840 if the GPU has sufficient memory. Output files are written under `out/`. The videos are silent. For complex scripts without Pillow RAQM, the desktop renderer uses romanized spellings in six languages; the browser uses native text shaping.

## Run the web edition locally

The generated assets are in `docs/`. Serve this directory rather than opening the HTML file directly (the viewer fetches its model assets).

```powershell
& .\.venv\Scripts\python.exe -m http.server 8000 --directory docs --bind 127.0.0.1
```

Open http://127.0.0.1:8000. To regenerate the mobile geometry after edits:

```powershell
& .\.venv\Scripts\python.exe -X utf8 export_mobile.py
```

The mobile renderer is an independent, lightweight WebGL implementation using data sampled from the desktop geometries. It approximates the desktop animation and lighting to remain usable on phones. Each flower is fetched only when selected.

## Project layout

- `engine/` and `episodes/`: original FormFlux engine and procedural objects.
- `rosa_amor.py`: multilingual phrase atlas and original rose renderer.
- `rosa_amor_hd.py`: five flowers, color controls, QHD/4K video and desktop viewer.
- `export_mobile.py`: exports glyph positions and occlusion mesh.
- `docs/`: static mobile experience and generated binary geometry.
- `README_UPSTREAM.md`: original project documentation.

## Verification and licensing

The five blue flower previews, original 15-second rose animation, and blue QHD video were rendered on Windows using Intel UHD Graphics. WebGL 2 support and performance depend on the phone/browser.

Original FormFlux copyright and MIT license are preserved in `LICENSE`, along with the DejaVu font notices in `fonts/`. The new procedural flower geometry, phrase viewer and browser adaptation are also distributed under MIT terms. No private data or generated video files are included.

The dependency versions are pinned with SHA-256 hashes. A known Pillow ImageMath denial-of-service advisory, [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9), affects the pinned Pillow release; this project does not use ImageMath. Recheck upstream advisories before distributing/installing newer dependencies. 
