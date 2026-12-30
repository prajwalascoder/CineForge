# Lensborne Director in CineForge

## Start a conversation

Use **Chat** in the same Studio as Generate, Worlds and Editor. Pick an example or enter a prompt. **Send and render** creates one new take. Chat displays the interpretation, live queue events, the latest available frame and the finished video. Use **Scene plan** to inspect the model choice, inferred settings, assets, caveats and job log. Follow up with “Change the lens to 35mm” or “Make it 4 seconds at night”. Earlier takes remain playable. Start a new conversation to change the subject or world.

A supported first prompt such as “A planet orbits a star for 1 second” works with the bundled procedural library. The compiler resolves local assets and checks capabilities. Review missing assets in **Assets**. Chat never buys or downloads models. Generic scene changes target one scene. Use Editor for multi-scene edits and Worlds for precise camera paths, weather selection and production exports.

### DXB

A Git checkout excludes the master scene. If **Worlds** already lists the V2 master, reuse it. Otherwise import the trusted `DXB-CineForge.world.zip` in **Worlds → Import** once, or place it in `data/inbox/` (under `CINEFORGE_HOME` if set). Leave the ZIP intact. Chat retries discovery on a DXB request. A matching master has SHA-256 `4451d27568bb9d98f0ba82b8dd5923ea07c39f562ce0e7efba61a85b0938c499`. The hash refers to master.blend inside the package. An isolated exported take cannot replace the master. Use only trusted files.

> Create a 10-second cinematic aerial shot of Dubai International Airport with realistic morning lighting, multiple Emirates and FlyDubai aircraft, moving ground vehicles and smooth descending camera movement.

Choose **Lensborne Director · Local ML** and **Auto world**. The chat motion study defaults to 384×216, 12 fps, Cycles draft. At ten seconds this requests 120 frames. Operations and manual weather are illustrative. Long takes can outlast finite ground actions. This preview does not carry production approval. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Preserve the attribution and package rights in downstream work.

## Run the updated checkout

On macOS or Linux, use Python 3.12, Node 24, FFmpeg with FFprobe and Blender 4.5 LTS. With a working virtual environment in the repository root run

```sh
git pull --ff-only origin main
.venv/bin/python -m pip install -r requirements.txt
npm --prefix apps/studio ci
npm --prefix apps/studio run build
.venv/bin/python -m engine probe
.venv/bin/python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 3000
```

Open http://127.0.0.1:3000 and choose Chat. If the virtual environment points at a removed interpreter, create a separate one using `python3.12 -m venv .venv-local` and substitute `.venv-local` for `.venv` above. See the [main guide](../README.md) for platform setup. On Windows use `.venv\Scripts\python.exe`. Use one server process per data directory. Optionally set `BLENDER_BIN` to the Blender executable before starting Studio.

Chat saves prompts, plans and job references in Studio’s existing SQLite store. Alembic adds the director_turns table at startup. Keep the same data directory across restarts and back it up with its outputs. The browser remembers the last conversation and Chat theme. System follows the operating system while Chat is open. Existing editing workspaces retain their own dark palette.

## Local access and inference

The default trusted loopback setup has no password. For single-operator access set `LENSBORNE_PASSWORD` privately in the server environment before launch. An HTTP-only, SameSite strict cookie protects Studio API requests, including previews. Sessions expire after 12 hours, on sign out, or when the server restarts. Use **Chat → Sign out**. Keep the app bound to loopback. This lock has no separate user accounts, tenant isolation or internet-facing protection.

* **Lensborne Director · Local ML** fits three small supervised text classifiers locally from the checked-in examples. They infer camera motion, lighting and activity. A deterministic planner resolves supported subjects, timing, lens, assets and world state. The model can miss ambiguous language. It has no general-purpose dialogue or video synthesis capabilities.
* **Offline rules** skips the classifiers. Both local paths accept up to 100,000 Unicode code points per message. A longer prompt does not expand the supported scene vocabulary.
* **Configured** uses the selected server-approved model for structured directions. Only select it if you consent to sending the current prompt to that endpoint. Context and cost limits depend on the provider. The model returns validated fields. Invalid output or unavailability stops submission. No model-generated code runs.

For example, with an existing local llama.cpp server exposing a model under the alias qwen-local, set these variables before starting Studio

```sh
export CINEFORGE_DIRECTOR_URL=http://127.0.0.1:8828/v1/chat/completions
export CINEFORGE_DIRECTOR_MODEL=qwen-local
export CINEFORGE_DIRECTOR_FORMAT=llamacpp
```

Use format `ollama` with an Ollama /api/chat URL or leave the format unset for OpenAI-compatible JSON object responses. Optional `LENSBORNE_MODELS` supplies additional comma-separated model names on the same endpoint. Keep `CINEFORGE_DIRECTOR_KEY` server-side if required. No weights or credentials ship in Git.

## Inspect a rendered DXB take

Run from the repository root. Set TAKE to the directory for the job shown in the chat log URL. Use the original directory containing the render manifest.

```sh
blender -b --factory-startup --disable-autoexec "$TAKE/scene.blend" --python-exit-code 1 --python scripts/check_chat_scene.py -- "$TAKE/motion.json"
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,avg_frame_rate,duration "$TAKE/movie.mp4"
```

The inspection checks the requested DXB descent, camera transforms, master identity, in-frame vehicle motion, fleet counts and render settings. Projected centres alone cannot establish readable livery, physical accuracy or artistic quality. Review the video itself.
