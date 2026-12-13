# CineForge development

- Before modifying files, run `git rev-parse --show-toplevel`, inspect branch, remotes and status, change to that root and verify `.cineforge-root`. Run `python scripts/check_repository_integrity.py` before and after every phase.
- Inspect existing behavior and implementations before replacing anything. Extend the canonical application. Preserve working features and all user changes. Never overwrite a working module without reviewing it.
- Never create a nested CineForge project, run scaffolding that duplicates the application, or duplicate frontend, backend or engine directories. Never initialize another Git repository without explicit authorization.
- The FastAPI service is `apps/api/main.py`, the React entry is `apps/studio/src/main.tsx`, and the CLI is `engine/__main__.py`. Use the existing models, compiler, compositor and Blender stage. Always run Blender in background mode with auto-execution disabled.
- Follow README setup from the root with Python 3.12 and Node 24. Use `npm --prefix apps/studio run build`, then `python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 3000`. Check dependencies with `python -m engine probe`.
- Run regression tests before committing. Use `python -m pytest -q`, `npm --prefix apps/studio test`, build and `npm --prefix apps/studio run e2e`. Inspect the staged diff and branch. Never force-push or rewrite history.
- Keep generated media, caches, databases and credentials outside tracked source directories. Use a separate CINEFORGE_HOME for verification. Document incomplete features, skipped tests and actual render results honestly.
- The repository owner selected `main` at `https://github.com/prajwalascoder/CineForge.git`. Keep one branch unless the owner changes that instruction. Check for remote divergence, review the staged diff and verify each authorized fast-forward push.
- The cinematic director lives in `engine/director/universal.py`. The supported route is `python -m engine direct templates/universal/C.json scratch-outputs/C.json` followed by `python -m engine scratch-outputs/C.json scratch-outputs/C.mp4`. Regenerate schemas with `python -m scripts.contracts --schemas-only`.
