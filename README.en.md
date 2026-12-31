# AI Content Studio

**From a topic to a finished film in one app.** You write the idea — AI writes the script, draws an image or video
for every scene, records the narration, FFmpeg edits the film with transitions, music and subtitles, and you publish
it to YouTube and Instagram. Made for cartoons, fairy tales, explainers and Shorts/Reels.

[O'zbekcha README](https://github.com/Abror5555/ai-content-studio/blob/main/README.md) · [Changelog](https://github.com/Abror5555/ai-content-studio/blob/main/CHANGELOG.md) · [Security](https://github.com/Abror5555/ai-content-studio/blob/main/SECURITY.md) · MIT license

> **Status: beta.** Demo mode, montage and the security layer are tested automatically on Linux and Windows. The paid AI
> integrations follow the providers' documentation but have not been fully tested with real keys yet. Set a monthly
> spending limit with your provider.

<p align="center">
  <img src="https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/docs/images/pipeline.svg?sanitize=true" alt="How it works: idea → script → images, voice, video → montage → publish" width="100%">
</p>

## Install

Requires Python 3.11+. Node.js and FFmpeg are **not** needed: the web app ships inside the package and FFmpeg comes
with `imageio-ffmpeg`.

```bash
pip install ai-content-studio
ai-content-studio
```

The browser opens at `http://127.0.0.1:8000`. Without keys everything runs in **demo mode** (sample results, no cost),
so you can try script → scenes → voice → montage end to end. Enter API keys in the setup wizard or on the
**Settings** page for real results.

| Command | Purpose |
|---|---|
| `ai-content-studio --port 8766` | Use another port |
| `ai-content-studio --no-browser` | Do not open a browser |
| `ai-content-studio --data-dir D:\studio` | Keep data in another folder |
| `ai-content-studio --host 0.0.0.0` | Allow phones/other computers (requires `APP_ACCESS_TOKEN`) |
| `ai-content-studio --import-v02 ...\backend\storage` | Import v0.2 data |

**Where data lives:** files, projects, keys (`secrets.json`) and `.env` are stored in your user folder, not in the
folder you start from: Windows `%LOCALAPPDATA%\ai-content-studio`, macOS `~/Library/Application Support/ai-content-studio`,
Linux `~/.local/share/ai-content-studio`. Override with `ACS_DATA_DIR` or `--data-dir`.

## Screenshots

Taken from the app itself in **demo mode** (no keys: images and videos are sample colour gradients; UI in Uzbek).

| | |
|---|---|
| ![Home](https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/docs/video/screenshots/01-bosh-sahifa.png) | ![Topic](https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/docs/video/screenshots/02-studiya-mavzu.png) |
| Home: projects, files, services, jobs | Studio: topic, script model, format, language |
| ![Characters and scenes](https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/docs/video/screenshots/03-qahramonlar-sahnalar.png) | ![Price confirmation](https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/docs/video/screenshots/04-narx-tasdigi.png) |
| Character reference and scenes | Price estimate and confirmation before paid work |
| ![Finished film](https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/docs/video/screenshots/05-tayyor-film.png) | ![Models](https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/docs/video/screenshots/07-modellar.png) |
| Finished film with burned-in subtitles | Settings → Models: model, retirement date, price |

More (including the phone layout): [docs/video/screenshots](https://github.com/Abror5555/ai-content-studio/tree/main/docs/video/screenshots).

## Features

- **Studio:** topic → script (Claude, ChatGPT or Gemini) → scenes (narration, image and video prompts, transition,
  on-screen text) → regenerate any scene or upload your own file → film.
- **Consistent characters:** a reference image per character (drawn by the app or uploaded); it is sent with every
  scene image that features the character.
- **Image-to-video:** the scene image becomes the first frame of the video (Gemini Omni, Seedance).
- **Cost control:** an estimate and a confirmation dialog before any paid work; the amount spent at the end.
  Finished parts are never paid for twice.
- **Resumes after a crash:** jobs live in SQLite. If the server stops, the job continues from the scene where it
  stopped; finished steps and submitted video tasks are not paid again.
- **Montage:** transitions (fade, dissolve, slide, wipe), background music (looped to the end), burned-in subtitles.
  Fonts for Latin (incl. Uzbek ʻ), Cyrillic, Arabic and Chinese are bundled. A 20-minute film is assembled with
  constant memory (measured: 150 clips, 727 MB; see `docs/PROGRESS.md`).
- **Models in one place:** pick the model for each task under Settings → Models. Retired models cannot be selected,
  models retiring soon are flagged, and requests never go to a retired model — you get a clear message instead.
- **Publishing:** YouTube (Shorts and long videos), Instagram Reels; AI writes the title, description and tags.
- **Languages:** UI in Uzbek, Russian and English; content (script, voice, subtitles) in the language you choose.
- **Android app (APK)** — the same web app, connecting to the backend on your computer.

## API keys

Leave a key empty and that service runs in demo mode. Keys are stored only on the backend and are never sent back to
the browser.

| Key | Where to get it | Used for |
|---|---|---|
| `ANTHROPIC_API_KEY` | [console.anthropic.com](https://console.anthropic.com/) → API Keys | Claude: script, prompts, title and description |
| `OPENAI_API_KEY` | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) | ChatGPT script, GPT-Image images |
| `GEMINI_API_KEY` | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) | Gemini script, images, narration, Omni video |
| `BYTEPLUS_API_KEY` | [console.byteplus.com](https://console.byteplus.com/) → ModelArk → API Key | Seedance video |
| `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET` | [Google Cloud Console](https://console.cloud.google.com/) → YouTube Data API v3 → OAuth client ID (Web). Redirect URI: `http://localhost:8000/api/youtube/callback` (use your port if different) | Uploading to YouTube |
| `INSTAGRAM_ACCESS_TOKEN`, `INSTAGRAM_USER_ID` | [developers.facebook.com](https://developers.facebook.com/) → Instagram Graph API | Publishing to Instagram |

The model used for each task and its price are shown in **Settings → Models** (together with the date the list was
checked against the official docs).

## Limitations

- **Video is the expensive part.** Prepare a film in "Images" mode (image + slow camera move) first and turn only the
  key scenes into video. The price dialog shows the estimate every time.
- **Estimates are estimates:** they use registry prices and typical lengths; the exact amount is in your provider
  dashboard. Set a monthly limit in each provider's console.
- **YouTube:** videos uploaded by an unverified app stay **private**, and the daily quota is about 6 uploads. Shorts
  must be vertical (9:16) and up to 3 minutes.
- **Instagram:** Business/Creator account with a linked Facebook page only. Instagram fetches the file from a public
  **https** URL, so `PUBLIC_BASE_URL` (e.g. a tunnel) must be set in `.env`.
- **Subtitle fonts:** Latin, Cyrillic, Arabic and Chinese (plus Japanese kana) are bundled; Korean and Indic scripts
  depend on system fonts.

## Phone and network

1. Put a long random `APP_ACCESS_TOKEN=...` into `.env` in the data folder (without it the server refuses to listen
   on the network).
2. Run `ai-content-studio --host 0.0.0.0` — the browser opens with the token and remembers it.
3. In the APK: Settings → backend URL `http://<computer IP>:8000` and the same token.

No prebuilt APK ships with 0.3.0: build it from `web/android` (docs/RELEASE.md). To use it away from home, expose the backend through a VPS or a tunnel; the
token is mandatory. Details: [SECURITY.md](https://github.com/Abror5555/ai-content-studio/blob/main/SECURITY.md).

## Moving from v0.2

v0.2 ran from the `backend/` folder; v0.3 is an installable package. To copy old files, projects and keys (originals
are kept, existing files are not overwritten):

```bat
pip install ai-content-studio
ai-content-studio --import-v02 C:\path\to\ai-content-studio\backend\storage
```

A `backend\.env` next to it is copied too. Retired model names in an old `.env` (e.g. `gpt-5`, `gpt-image-1`) are
ignored in favour of the defaults shown in Settings → Models.

## Development

```bash
git clone https://github.com/Abror5555/ai-content-studio.git
cd ai-content-studio
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest -q                                            # no keys, no cost
cd web && npm ci && npx next build && cd ..          # web app (web/out)
ai-content-studio                                    # serves web/out from the repo
```

Package: `ACS_REQUIRE_WEB=1 python -m build`; clean-machine check: `python scripts/smoke.py`.
Architecture: [docs/ARCHITECTURE.md](https://github.com/Abror5555/ai-content-studio/blob/main/docs/ARCHITECTURE.md) (Uzbek), status: [docs/PROGRESS.md](https://github.com/Abror5555/ai-content-studio/blob/main/docs/PROGRESS.md),
releasing: [docs/RELEASE.md](https://github.com/Abror5555/ai-content-studio/blob/main/docs/RELEASE.md). API docs while the server runs: `http://127.0.0.1:8000/docs`.

## License

MIT — [LICENSE](https://github.com/Abror5555/ai-content-studio/blob/main/LICENSE). Subtitle fonts (Noto Sans) — SIL Open Font License 1.1
([src/ai_content_studio/fonts/OFL.txt](https://github.com/Abror5555/ai-content-studio/blob/main/src/ai_content_studio/fonts/OFL.txt)). Generated content and API usage are
subject to each provider's terms.
