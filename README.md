# ATC 2026

ATC 2026 is a small augmentative and alternative communication (AAC) web app. It combines a simple browser-based phrase board with a Python image-analysis backend so a user can upload a photo and generate a short AAC-friendly phrase from it.

## Frameworks, Tools, and Languages

### Languages
- Python
- JavaScript
- HTML
- CSS

### Frameworks and libraries used in this project
- Flask for the backend web server and API
- Ultralytics YOLO for object detection
- Hugging Face Hub for downloading the YOLO model weights
- Pillow for image processing and annotated output generation
- Werkzeug for secure uploaded filenames
- Browser Web Speech API for text-to-speech in the frontend
- Browser Fetch API and Local Storage API for client-side interactions and persistence

### Build and developer tools
- npm
- Parcel
- ESLint
- `babel-eslint`

## What the App Does

- Displays a quick-phrase AAC board in the browser
- Lets the user build a sentence from preset and custom phrases
- Accepts an uploaded image
- Runs object detection on that image
- Creates a short phrase based on the image content
- Saves uploaded images and annotated outputs locally

## Code Navigation

### Main files
- `server.py`
  - Flask application entry point
  - Serves the frontend
  - Handles image uploads
  - Runs object detection
  - Generates phrase output
  - Optionally generates backend audio output when Camb.ai is configured

- `src/index.html`
  - Main frontend markup
  - Defines the tabbed AAC interface and image upload form

- `src/index.mjs`
  - Frontend application logic
  - Handles tabs, sentence builder behavior, local storage, speech playback, and image upload requests

- `src/styles.css`
  - Visual styling for the AAC board and sentence builder

### Generated and local runtime folders
- `dist/`
  - Parcel build output

- `uploads/`
  - Uploaded images saved by the backend

- `standalone_output/`
  - Annotated output images and generated audio files

- `node_modules/`
  - Installed JavaScript dependencies

## Repository Layout

```text
ATC 2026/
├── server.py
├── package.json
├── package-lock.json
├── src/
│   ├── index.html
│   ├── index.mjs
│   ├── styles.css
│   └── test.html
├── uploads/
├── standalone_output/
├── dist/
└── node_modules/
```

## How to Run the Software

### 1. Prerequisites

Install:
- Python 3.12 or newer
- Node.js and npm

### 2. Install JavaScript dependencies

```bash
npm install
```

### 3. Install Python dependencies

This repository currently does not include a pinned Python dependency file, so install the packages used by `server.py` manually:

```bash
pip install Flask huggingface_hub Pillow ultralytics
```

Optional:
- Install the Camb.ai SDK if you want backend-generated WAV output
- Set the appropriate Camb.ai API key and package for your environment

### 4. Start the app

Optional: copy values from `.env.example` into your own local environment before starting the backend.

```bash
npm start
```

That command runs:

```bash
python server.py
```

By default the Flask server runs at:

```text
http://127.0.0.1:5000
```

Open that address in your browser.

### 5. Frontend development mode

If you want to run the frontend with Parcel directly:

```bash
npm run dev
```

### 6. Production-style frontend build

```bash
npm run build
```

## Environment Notes

`server.py` reads these environment variables:

- `HOST`
- `PORT`
- `FLASK_DEBUG`
- `GEMINI_API_KEY`
- `GEMINI_MODEL`
- `CAMB_API_KEY`

If those variables are not set, optional external integrations will stay disabled.

## Notes for Reviewers

- The Python dependency list above is based on imports found in `server.py`
- The repository currently mixes source files and generated/runtime folders
- For a cleaner long-term setup, it would be worth adding:
  - a pinned Python `requirements.txt` or `pyproject.toml`
  - removal of committed generated artifacts

## GitHub

Primary GitHub repository:

- `https://github.com/CaptanKRK/ATC-2026`

If you rename the repository or make it private later, update this README link to match.
