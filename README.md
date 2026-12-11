# ClassMode AI — OS-Level Classroom & Exam Co-Pilot

> Built for the **iQOO Hackathon (Smart Education Track)** — a 30-hour end-to-end mobile + AI + Office Kit solution.

## Project Structure

- `backend/` — **Python FastAPI + PyMuPDF Syllabus RAG + 3 AI Agents + WebSocket Sync**
  - `app/main.py`: REST API + `/ws/office-kit` real-time WebSocket hub
  - `app/agents.py`: Capture & Summarizer Agent, Online Catch-Me-Up Agent, Exam Scheduler Agent, Grounded ELI5/Hinglish Tutor Agent
  - `app/rag.py`: PyMuPDF PDF ingestion + TF-IDF cosine retrieval across PDFs & lecture notes
  - `app/ai_client.py`: OpenRouter Multimodal AI client with deterministic local fallback when `OPENROUTER_API_KEY` is unset
  - `tests/test_api.py`: `pytest` integration suite
- `android/` — **Native Android (Kotlin + Jetpack Compose + ML Kit)**
  - `ClassModeTileService.kt`: Quick Settings Tile + DND toggle
  - `FloatingPillService.kt`: `SYSTEM_ALERT_WINDOW` Floating Smart Pill over Zoom/Meet/YouTube
  - `OnDeviceOcrHelper.kt`: Google ML Kit on-device whiteboard/slide OCR
  - `MainActivity.kt`: 4-tab Jetpack Compose UI (`Offline`, `Overlay`, `Planner`, `Tutor`)
- `office-kit-web/` — **iQOO Office Kit Laptop Companion + Interactive Phone OS Simulator (React + Vite)**
- `docs/` — Pitch deck (`ClassMode_AI_iQOO_Hackathon.pptx`) and submission summary (`iqoo_classmode_idea.txt`)

## Quick Start (1-Command Launch)

```powershell
.\start.ps1
```

This launches:
1. FastAPI Backend on `http://127.0.0.1:8000` (Swagger docs at `http://127.0.0.1:8000/docs`)
2. iQOO Office Kit Companion + Phone Simulator on `http://localhost:5173`

### Optional: Enable Live OpenRouter AI
Copy `backend\.env.example` to `backend\.env` and add your `OPENROUTER_API_KEY`.

## Running Backend Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

## Building the Android App
Open `android/` in **Android Studio** (or install Android SDK Platform 35) and run `./gradlew assembleDebug`.
