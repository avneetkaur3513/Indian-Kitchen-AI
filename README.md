# Indian Kitchen AI

MSc Computer Science project by **Avneet Kaur**.

A responsive Indian cooking application with 48 documented recipes, guided cooking, ingredient scaling, pantry matching, meal planning, shopping lists, favourites and an AI cooking assistant. The existing UI and selected food photographs are preserved.

## Cloud hosting

The website uses Cloudflare Workers, static assets and Workers AI. It does not depend on the author's Mac, an Ollama process or a temporary tunnel. Exact recipe facts and bounded guidance use the existing Python grounding rules before model inference.

The model is `@cf/meta/llama-3.1-8b-instruct-fp8-fast`. Cloudflare's Free plan has daily limits; AI may be unavailable when its allowance is exhausted. This project has no paid-provider fallback. Free hosting is not an uptime SLA.

```sh
python3 build_cloud.py
uv sync
uv run pywrangler login
uv run pywrangler deploy
```

Keep the account on the Free plan. No API key belongs in frontend code or Git history. Credentials stay outside the repository. Personal plans and favourites are saved in each visitor's browser, not in a shared account database.

## Local application

`python3 run_app.py` runs the original local application. `setup_local_ai.py` installs its optional Ollama runtime and model. Local AI is independent of the cloud AI provider. Local runtime downloads, `.env`, build outputs and credentials are excluded from this repository.

## Verification

```sh
python3 -m unittest discover -s tests
uv run pywrangler deploy --dry-run
```

Cloud model quality and deployed visitor journeys must be verified against the actual deployment before it is reported as working. Build success alone does not verify AI inference.

## Recipe and photography provenance

Recipe sources, measurements, yields and editorial notes are in `data/recipes.json`. Photography attribution and provenance are in `data/photo_manifest.json`, `data/hero_photo.json` and the website's Sources & photography dialog.

The catalogue contains 43 generated food illustrations, two attributed licensed photographs, two user-selected source photographs and one user-supplied photograph. The independent thali hero is a user-selected source photograph. Reuse permissions for selected/supplied photographs have not been verified; attribution must remain intact. This repository does not grant blanket rights to third-party content. Source measurements are not a claim of kitchen testing.
