from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
import uuid
from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING

from flask import Flask, jsonify, request, send_from_directory
from huggingface_hub import hf_hub_download
from PIL import Image
from werkzeug.utils import secure_filename

if TYPE_CHECKING:
    from ultralytics import YOLO

try:
    from camb.client import CambAI, save_stream_to_file
    from camb.types import StreamTtsOutputConfiguration
except ImportError:
    CambAI = None
    save_stream_to_file = None
    StreamTtsOutputConfiguration = None


CONFIDENCE_THRESHOLD = 0.25
IMAGE_SIZE = 640
REPO_ID = "NRtred/yolo11n_object365"
MODEL_FILENAME = "yolo11n_object365.pt"
GEMINI_API_KEY = os.getenv(
    "GEMINI_API_KEY",
    "AIzaSyB_GURHXYMISNU7j6Ea9wGizeNu2icATXc",
)
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemma-3-27b-it")
CAMB_API_KEY = os.getenv(
    "CAMB_API_KEY",
    "38537336-760a-4648-bd24-de4d91696425",
)
CAMB_LANGUAGE = "en-us"
CAMB_VOICE_ID = 147320
CAMB_SPEECH_MODEL = "mars-flash"
RELAUNCH_ENV_VAR = "STANDALONE_IMAGE_RUNNER_RELAUNCHED"

BASE_DIR = Path(__file__).resolve().parent
SRC_DIR = BASE_DIR / "src"
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "standalone_output"
ALLOWED_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}

app = Flask(__name__, static_folder=str(SRC_DIR), static_url_path="")
model: "YOLO | None" = None


def build_phrase_fallback(selected_label: str | None, detections: list[dict]) -> str:
    if selected_label:
        label = selected_label.replace("_", " ").strip().title()
        return f"{label} 💧" if label.lower() == "water bottle" else f"{label} 🙂"

    if detections:
        label = detections[0]["label"].replace("_", " ").strip().title()
        return f"{label} 🙂"

    return "Something here 🙂"


def generate_aac_phrase(image_path: Path, selected_label: str | None, detections: list[dict]) -> str:
    fallback = build_phrase_fallback(selected_label, detections)
    if not GEMINI_API_KEY:
        return fallback

    mime_type = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }.get(image_path.suffix.lower(), "image/jpeg")

    detection_summary = ", ".join(
        detection["label"].replace("_", " ") for detection in detections[:5]
    ) or "none"

    with image_path.open("rb") as image_file:
        image_base64 = base64.b64encode(image_file.read()).decode("ascii")

    body = {
        "contents": [
            {
                "parts": [
                    {
                        "text": (
                            "You are an assistant for AAC software. "
                            "Respond only with one super short phrase describing the image, "
                            "followed by one appropriate emoji. "
                            f"Computer vision labels: {detection_summary}. "
                            f"Top label: {selected_label or 'none'}."
                        )
                    },
                    {
                        "inlineData": {
                            "mimeType": mime_type,
                            "data": image_base64,
                        }
                    },
                ]
            }
        ]
    }

    request = urllib.request.Request(
        (
            "https://generativelanguage.googleapis.com/v1beta/"
            f"models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
        ),
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return fallback

    parts = payload.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    for part in parts:
        text = part.get("text", "").strip().replace("\n", " ")
        text = text.strip("`\"' ")
        if text:
            return text

    return fallback


def relaunch_with_project_venv_if_needed() -> None:
    if CambAI is not None:
        return

    if os.getenv(RELAUNCH_ENV_VAR) == "1":
        return

    venv_python = BASE_DIR / ".venv" / "Scripts" / "python.exe"
    if not venv_python.exists():
        return

    current_python = Path(sys.executable).resolve()
    if current_python == venv_python.resolve():
        return

    print("Camb.ai SDK not found in the current interpreter.")
    print(f"Relaunching with project venv: {venv_python}")

    relaunched_env = os.environ.copy()
    relaunched_env[RELAUNCH_ENV_VAR] = "1"
    completed = subprocess.run(
        [str(venv_python), str(Path(__file__).resolve()), *sys.argv[1:]],
        cwd=str(BASE_DIR),
        env=relaunched_env,
        check=False,
    )
    raise SystemExit(completed.returncode)


def get_model() -> "YOLO":
    global model
    if model is None:
        from ultralytics import YOLO

        weights_path = hf_hub_download(repo_id=REPO_ID, filename=MODEL_FILENAME)
        model = YOLO(weights_path)
    return model


def generate_tts_audio(text: str, output_path: Path) -> bool:
    if CambAI is None or save_stream_to_file is None or StreamTtsOutputConfiguration is None:
        return False

    client = CambAI(api_key=CAMB_API_KEY)
    stream = client.text_to_speech.tts(
        text=text,
        language=CAMB_LANGUAGE,
        voice_id=CAMB_VOICE_ID,
        speech_model=CAMB_SPEECH_MODEL,
        output_configuration=StreamTtsOutputConfiguration(format="wav"),
    )
    save_stream_to_file(stream, str(output_path))
    return True


def analyze_image(image_path: Path) -> dict:
    OUTPUT_DIR.mkdir(exist_ok=True)

    results = get_model().predict(
        source=str(image_path),
        conf=CONFIDENCE_THRESHOLD,
        imgsz=IMAGE_SIZE,
        save=False,
        verbose=False,
    )

    result = results[0]
    plotted = result.plot()
    output_image = Image.fromarray(plotted[:, :, ::-1])

    stem = image_path.stem
    annotated_name = f"{stem}_detected.png"
    annotated_path = OUTPUT_DIR / annotated_name
    output_image.save(annotated_path)

    detections = []
    label_counter: Counter[str] = Counter()
    for box in result.boxes:
        class_id = int(box.cls.item())
        label = result.names[class_id]
        label_counter[label] += 1
        detections.append(
            {
                "label": label,
                "confidence": round(float(box.conf.item()), 3),
                "box": [round(float(value), 1) for value in box.xyxy[0].tolist()],
            }
        )

    response = {
        "detections": detections,
        "audio_url": None,
        "selected_label": None,
        "phrase": None,
    }

    if label_counter:
        selected_label = label_counter.most_common(1)[0][0]
        response["selected_label"] = selected_label
        audio_name = f"{stem}_{selected_label}_tts.wav"
        audio_path = OUTPUT_DIR / audio_name
        if generate_tts_audio(f"Detected object: {selected_label}", audio_path):
            response["audio_url"] = f"/files/{audio_name}"

    response["phrase"] = generate_aac_phrase(
        image_path=image_path,
        selected_label=response["selected_label"],
        detections=detections,
    )

    return response


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


@app.route("/analyze", methods=["POST", "OPTIONS"])
def analyze():
    if request.method == "OPTIONS":
        return ("", 204)

    uploaded_file = request.files.get("image")
    if uploaded_file is None or not uploaded_file.filename:
        return jsonify({"error": "No image uploaded."}), 400

    suffix = Path(uploaded_file.filename).suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        return jsonify({"error": "Unsupported image type."}), 400

    UPLOAD_DIR.mkdir(exist_ok=True)
    safe_name = secure_filename(uploaded_file.filename)
    stored_name = f"{uuid.uuid4().hex}_{safe_name}"
    upload_path = UPLOAD_DIR / stored_name
    uploaded_file.save(upload_path)

    try:
        return jsonify(analyze_image(upload_path))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/files/<path:filename>")
def files(filename: str):
    return send_from_directory(OUTPUT_DIR, filename)


@app.route("/")
def index():
    return send_from_directory(SRC_DIR, "index.html")


if __name__ == "__main__":
    relaunch_with_project_venv_if_needed()
    print(f"Python interpreter: {sys.executable}")
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "").lower() in {"1", "true", "yes", "on"}
    app.run(host=host, port=port, debug=debug)
