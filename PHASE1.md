# Smart-File-AI — Phase 1

## What was fixed

- Replaced the broken/duplicated `schemas/ai.py`.
- Added the missing `GeminiService.analyze_text()`.
- Made Gemini calls properly asynchronous using `client.aio`.
- Switched from the legacy Gemini package to `google-genai`.
- Made the Gemini model configurable via `GEMINI_MODEL`.
- Default model: `gemini-2.5-flash`.
- Fixed the `await` bug around `process_file_content()`.
- Added upload-size protection.
- Preserved `HTTPException` status codes instead of converting them all to 500.
- Removed the duplicated router from the schema layer.
- Removed `Base.metadata.create_all()` from `files.py`.
- Fixed the broken `app.services.google_drive` import.
- Added Google Drive download support.
- Added `GOOGLE_DRIVE_FOLDER_ID` to settings.
- Replaced predictable temporary filenames with `tempfile`.
- Added `.venv/`, `venv/`, Python cache files, and logs to `.gitignore`.

## Apply

Copy the files in this package over the matching paths in your repository.

Then:

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

Create `.env` from `.env.example`.

Run:

```bash
uvicorn app.main:app --reload
```

Then open:

```text
http://127.0.0.1:8000/docs
```

## First tests

### Health

```bash
curl http://127.0.0.1:8000/
```

### Text AI

```bash
curl -X POST http://127.0.0.1:8000/api/v1/ai/analyze ^
  -H "Content-Type: application/json" ^
  -d "{\"prompt\":\"Giải thích ngắn gọn machine learning là gì.\"}"
```

On Linux/macOS, replace `^` with `\`.

### File AI

Use Swagger `/docs` and call:

```text
POST /api/v1/ai/analyze-file
```

with a small PDF/image/text file.

## Important

Do not commit `.env` or `google-credentials.json`.

The modern Google Gen AI Python SDK is `google-genai`; Google's SDK documentation identifies `google-generativeai` as the legacy package and recommends `google-genai`.
