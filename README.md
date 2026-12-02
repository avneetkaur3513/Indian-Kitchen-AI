# Indian Kitchen AI

A full-stack Indian cooking platform combining a curated recipe catalogue, deterministic ingredient calculations and a conversational AI assistant. Built with vanilla JavaScript, Python and Cloudflare Workers AI.

**Live application:** https://indian-kitchen-ai.avneetkaur3513.workers.dev

## What makes it different

- **Recipe-grounded answers:** exact quantities, recorded steps and bounded cooking guidance are resolved from structured recipe data before using a language model.
- **A hybrid assistant:** deterministic rules handle source facts and proportional calculations; cloud inference handles open-ended cooking questions. Responses distinguish source information from culinary estimates.
- **Context-aware conversations:** selected recipes, named dishes, recent messages, pantry ingredients and serving adjustments inform follow-up answers.
- **Traceable recipe data:** measurements, yield confidence, source references and editorial notes are retained rather than replaced with invented precision.
- **An integrated cooking journey:** recipe discovery, ingredient checklists, guided cooking, favourites, pantry matching, meal planning and shopping lists share the same catalogue.
- **Mac-independent deployment:** the cloud version serves its frontend and AI endpoint without a local computer, Ollama process or temporary tunnel.

## Technology stack

| Layer | Implementation |
| --- | --- |
| Frontend | HTML5, CSS3, vanilla JavaScript; responsive layouts and hash-based routing |
| Cloud backend | Python Worker with same-origin JSON endpoints |
| AI inference | Cloudflare Workers AI; `@cf/meta/llama-3.1-8b-instruct-fp8-fast` |
| Grounding and calculations | Shared Python recipe rules, request validation and proportional quantity handling |
| Data | Structured JSON catalogue of 48 recipes, provenance and photography manifests |
| Browser persistence | Local storage for favourites, pantry, ingredient checks and meal plans |
| Local runtime | Optional Python HTTP server with Ollama; separate from cloud inference |
| Verification | Python unit tests, HTTP contract checks and browser journey testing |

## Request architecture

1. The browser sends the question, selected recipe, recent conversation and serving context to `/api/assistant`.
2. The backend validates input and resolves explicit recipe references.
3. Source facts and supported calculations are answered directly through the grounding rules.
4. Open-ended questions are sent to Workers AI with the relevant recipe context and concise response instructions.
5. The frontend displays the answer and preserves conversation context for follow-ups.

The cloud backend includes same-origin checks, bounded request/history sizes, response security headers and per-isolate request throttling. Per-isolate throttling is best-effort, not a global abuse-prevention guarantee. Secrets and local model downloads are excluded from Git and public assets.

## Application features

- Three Explore pages with 16 recipes per page, search, regional/dietary filters and favourites.
- Recipe details with ingredient checklists, source references and serving adjustments where a base yield is available.
- Guided cooking, step tracking and cooking timers.
- Conversational ingredient quantities, substitutions, flavour explanations and cooking troubleshooting.
- Pantry-based recipe matching, a weekly meal planner and shopping-list generation.
- Locally hosted fonts and recipe-specific image assets with a separate photography credits view.

## Development and deployment

```sh
python3 build_cloud.py
uv sync
uv run pywrangler dev
```

To deploy to an authorized Cloudflare account:

```sh
uv run pywrangler login
uv run pywrangler deploy
```

The deployment configuration rebuilds the public frontend assets before publishing. The original local application can be started with `python3 run_app.py`; its optional local AI setup uses `setup_local_ai.py`.

## Verification

```sh
python3 -m unittest discover -s tests
uv run pywrangler deploy --dry-run
```

The existing regression suite contains 31 tests. Build and unit-test success do not establish model accuracy or an uptime guarantee; deployed assistant responses and visitor journeys require separate verification.

## Operational boundaries

The deployment uses Cloudflare's Free plan with a daily AI allowance and no paid-provider fallback. Inference may be unavailable when the allowance is exhausted. Personal collections are stored in the visitor's browser; the profile interface is not server-side user authentication. Source yields and cooking times retain their documented limitations.

## Data and image provenance

Recipe sources, measurements and yield notes are documented in `data/recipes.json`. Image provenance is retained in `data/photo_manifest.json`, `data/hero_photo.json` and the application's Sources & photography dialog.

The recipe catalogue contains 43 generated food illustrations, two attributed licensed photographs, two user-selected source photographs and one user-supplied photograph. The independent thali hero is a user-selected source photograph. Reuse permissions for selected/supplied photographs have not been verified. This repository does not grant blanket rights to third-party content; attribution must remain intact.
