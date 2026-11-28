#!/usr/bin/env python3
"""Generate reference-guided preschool scenes through Google AI Studio Gemini Interactions."""
from __future__ import annotations
import base64, hashlib, json, os, re, subprocess, sys, time
from pathlib import Path
from typing import Any
import requests

ROOT = Path(__file__).resolve().parent
ASSET_SVG = ROOT / "assets" / "pip_pals_character_reference.svg"
PROMPTS = ROOT / "generation_prompts.json"
OUT = ROOT / "google_studio_output"
SCENES = OUT / "scenes"
MANIFEST = OUT / "manifest.json"
API = "https://generativelanguage.googleapis.com/v1beta"
MODEL = os.environ.get("GOOGLE_VIDEO_MODEL", "").strip()
SCENE_SECONDS = 4
MAX_WAIT = 20 * 60

def atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)

def ffprobe(path: Path) -> dict[str, Any]:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        check=True, capture_output=True, text=True
    )
    data = json.loads(result.stdout)
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    if not video:
        raise RuntimeError(f"{path.name}: no video stream")
    return {
        "duration": float(data.get("format", {}).get("duration", 0)),
        "width": int(video.get("width", 0)), "height": int(video.get("height", 0)),
        "codec": video.get("codec_name"), "fps": video.get("r_frame_rate"),
        "has_audio": any(s.get("codec_type") == "audio" for s in data.get("streams", [])),
        "bytes": path.stat().st_size,
    }

def load_manifest() -> dict[str, Any]:
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {"model": MODEL, "status": "initialized", "scenes": {}, "notes": []}

def response_video(response: dict[str, Any]) -> tuple[str | None, str | None]:
    for step in response.get("steps", []):
        if step.get("type") == "model_output":
            for part in step.get("content", []):
                if part.get("type") == "video":
                    return part.get("data"), part.get("uri")
    output_video = response.get("output_video") or {}
    return output_video.get("data"), output_video.get("uri")

def download_uri(uri: str, key: str, target: Path) -> None:
    match = re.search(r"/files/([A-Za-z0-9_-]+)", uri)
    if not match:
        raise RuntimeError("Google returned a URI outside the Gemini Files API; no guessed download path was attempted.")
    file_id = match.group(1)
    headers = {"x-goog-api-key": key}
    started = time.time()
    while time.time() - started < MAX_WAIT:
        check = requests.get(f"{API}/files/{file_id}", headers=headers, timeout=45)
        if not check.ok:
            raise RuntimeError(f"Google Files status check failed with HTTP {check.status_code}: {check.text[:400]}")
        state = check.json().get("state")
        if state == "FAILED":
            raise RuntimeError("Google Files API reported FAILED for this generated clip.")
        if state == "ACTIVE":
            result = requests.get(
                f"{API}/files/{file_id}:download", params={"alt": "media"},
                headers=headers, timeout=(30, 180)
            )
            if not result.ok:
                raise RuntimeError(f"Google video download failed with HTTP {result.status_code}: {result.text[:400]}")
            target.write_bytes(result.content)
            return
        time.sleep(5)
    raise TimeoutError("Generated scene file did not become ACTIVE within 20 minutes.")

def save_video(data: str | None, uri: str | None, key: str, target: Path) -> None:
    if data:
        target.write_bytes(base64.b64decode(data))
    elif uri:
        download_uri(uri, key, target)
    else:
        raise RuntimeError("Google response contained no video data or downloadable URI.")

def preflight(key: str) -> None:
    # Read-only model-list request: verifies the Actions secret without generating media.
    response = requests.get(f"{API}/models", headers={"x-goog-api-key": key}, timeout=45)
    if response.status_code in (401, 403):
        raise RuntimeError(f"Read-only Google AI Studio preflight rejected the configured key (HTTP {response.status_code}). No video generation request was sent.")
    if not response.ok:
        raise RuntimeError(f"Read-only Google AI Studio model-list preflight failed (HTTP {response.status_code}). No video generation request was sent.")
    models = response.json().get("models", [])
    visible = any(str(item.get("name", "")).endswith(MODEL) for item in models)
    print(f"READ_ONLY_PREFLIGHT_OK; preview_model_listed={visible}; no media generated during preflight", flush=True)

def generate_one(scene: dict[str, Any], reference_b64: str, key: str, manifest: dict[str, Any]) -> None:
    sid = scene["id"]
    target = SCENES / scene["file"]
    previous = manifest["scenes"].get(sid, {})
    if target.exists() and target.stat().st_size > 20_000:
        metadata = ffprobe(target)
        if metadata["duration"] >= 3.0 and metadata["width"] > 0 and metadata["height"] > 0:
            manifest["scenes"][sid] = {**previous, "status": "complete", "file": str(target.relative_to(ROOT)), "verified": metadata}
            print(f"SKIP_ALREADY_COMPLETE {sid}", flush=True)
            atomic_json(MANIFEST, manifest)
            return
    if previous.get("status") in {"request_started", "outcome_unknown"}:
        raise RuntimeError(
            f"{sid} already has a paid request with an uncertain outcome. It is not being resubmitted automatically, to prevent duplicate billing."
        )
    prompt = scene["prompt"]
    if "<IMAGE_REF_0>" not in prompt:
        raise RuntimeError(f"{sid}: missing the reference-image tag.")
    payload = {
        "model": MODEL,
        "input": [
            {"type": "text", "text": prompt},
            {"type": "image", "data": reference_b64, "mime_type": "image/png"},
        ],
        "generation_config": {"video_config": {"task": "reference_to_video"}},
        "response_format": {"type": "video", "aspect_ratio": "9:16", "resolution": "720p", "duration": f"{SCENE_SECONDS}s"},
        "background": False,
        "store": False,
        "stream": False,
    }
    request_hash = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    manifest["scenes"][sid] = {
        "status": "request_started", "request_hash": request_hash,
        "requested_duration_seconds": SCENE_SECONDS, "model": MODEL,
        "reference_image": "pip_pals_character_reference.png",
        "interaction_id": None,
    }
    manifest["status"] = "generating"
    atomic_json(MANIFEST, manifest)
    print(f"SUBMITTING {sid}; same character reference attached; no automatic paid retries", flush=True)
    try:
        response = requests.post(
            f"{API}/interactions",
            headers={"x-goog-api-key": key, "Content-Type": "application/json"},
            json=payload, timeout=(30, 1200)
        )
    except requests.RequestException as exc:
        manifest["scenes"][sid]["status"] = "outcome_unknown"
        manifest["scenes"][sid]["error_type"] = type(exc).__name__
        atomic_json(MANIFEST, manifest)
        raise RuntimeError(f"{sid}: connection ended before a definitive result; marked outcome_unknown so it cannot be charged twice automatically.") from exc
    if not response.ok:
        manifest["scenes"][sid]["status"] = "failed"
        manifest["scenes"][sid]["http_status"] = response.status_code
        manifest["scenes"][sid]["error"] = response.text[:900]
        atomic_json(MANIFEST, manifest)
        raise RuntimeError(f"{sid}: Google API returned HTTP {response.status_code}. No retry was attempted. Details: {response.text[:700]}")
    result = response.json()
    manifest["scenes"][sid]["interaction_id"] = result.get("id")
    manifest["scenes"][sid]["api_status"] = result.get("status")
    atomic_json(MANIFEST, manifest)
    data, uri = response_video(result)
    save_video(data, uri, key, target)
    if not target.exists() or target.stat().st_size < 20_000:
        raise RuntimeError(f"{sid}: returned MP4 is missing or too small.")
    metadata = ffprobe(target)
    ratio = metadata["width"] / metadata["height"]
    if metadata["duration"] < 3.0 or abs(ratio - 9/16) > 0.025:
        raise RuntimeError(f"{sid}: video failed duration or 9:16 aspect validation: {metadata}")
    manifest["scenes"][sid] = {
        **manifest["scenes"][sid], "status": "complete",
        "file": str(target.relative_to(ROOT)), "verified": metadata,
        "estimated_video_cost_usd": round(metadata["duration"] * 0.10, 3),
    }
    atomic_json(MANIFEST, manifest)
    print(f"SCENE_COMPLETE {sid} duration={metadata['duration']:.2f}s {metadata['width']}x{metadata['height']} bytes={metadata['bytes']}", flush=True)

def finalise(prompt_doc: dict[str, Any], manifest: dict[str, Any]) -> None:
    scene_ids = [scene["id"] for scene in prompt_doc["scenes"]]
    incomplete = [sid for sid in scene_ids if manifest["scenes"].get(sid, {}).get("status") != "complete"]
    if incomplete:
        manifest["status"] = "partial"
        atomic_json(MANIFEST, manifest)
        print("PARTIAL_OUTPUT; scenes not completed: " + ", ".join(incomplete), flush=True)
        return
    normalized = OUT / "normalized"
    normalized.mkdir(parents=True, exist_ok=True)
    lines = []
    for scene in prompt_doc["scenes"]:
        source = SCENES / scene["file"]
        target = normalized / scene["file"]
        metadata = ffprobe(source)
        common = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(source),
        ]
        vf = "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,fps=24,setsar=1,format=yuv420p"
        if metadata["has_audio"]:
            cmd = common + [
                "-t", "4", "-vf", vf, "-af", "aresample=48000,alimiter=limit=0.94",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
                "-movflags", "+faststart", str(target)
            ]
        else:
            cmd = common + [
                "-f", "lavfi", "-t", "4", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                "-t", "4", "-map", "0:v:0", "-map", "1:a:0", "-vf", vf,
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
                "-movflags", "+faststart", str(target)
            ]
        subprocess.run(cmd, check=True)
        check = ffprobe(target)
        if abs(check["duration"] - 4.0) > 0.25:
            raise RuntimeError(f"Normalised duration validation failed for {scene['id']}: {check['duration']:.2f}s")
        lines.append(f"file '{target.resolve()}'")
    concat = OUT / "concat.txt"
    concat.write_text("\n".join(lines) + "\n", encoding="utf-8")
    final = OUT / "Farmyard_Freeze_Dance_GoogleStudio.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat),
        "-c", "copy", "-movflags", "+faststart", str(final)
    ], check=True)
    total = ffprobe(final)
    if total["duration"] < 30 or total["width"] != 720 or total["height"] != 1280:
        raise RuntimeError(f"Final video failed validation: {total}")
    manifest["status"] = "complete"
    manifest["final_video"] = {"file": str(final.relative_to(ROOT)), **total}
    manifest["estimated_total_video_cost_usd"] = round(
        sum(s["verified"]["duration"] * 0.10 for s in manifest["scenes"].values()), 2
    )
    atomic_json(MANIFEST, manifest)
    print(f"FINAL_VIDEO_COMPLETE duration={total['duration']:.2f}s bytes={total['bytes']}", flush=True)

def main() -> int:
    if not MODEL or "omni" in MODEL.lower():
        raise SystemExit(
            "BLOCKED: no non-Omni video-generation model is available through this Google AI Studio Developer API key. "
            "This generator will not submit Omni requests. Use the Vertex AI Veo 3.1 workflow instead."
        )
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise SystemExit("GEMINI_API_KEY is missing. No generation request was sent.")
    OUT.mkdir(parents=True, exist_ok=True)
    SCENES.mkdir(parents=True, exist_ok=True)
    prompt_doc = json.loads(PROMPTS.read_text(encoding="utf-8"))
    if not ASSET_SVG.exists():
        raise SystemExit("Character reference SVG is missing. No generation request was sent.")
    reference_png = OUT / "pip_pals_character_reference.png"
    render = subprocess.run(
        ["rsvg-convert", "-w", "1024", "-h", "680", str(ASSET_SVG), "-o", str(reference_png)],
        capture_output=True, text=True
    )
    if render.returncode != 0:
        raise SystemExit("Could not render the character reference SVG; no paid generation request was sent: " + render.stderr[:500])
    reference_bytes = reference_png.read_bytes()
    if not reference_bytes.startswith(bytes([137, 80, 78, 71, 13, 10, 26, 10])) or len(reference_bytes) < 10_000:
        raise SystemExit("Rendered character reference failed PNG integrity checks; no generation request was sent.")
    image_info = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", str(reference_png)],
        check=True, capture_output=True, text=True
    )
    image_streams = json.loads(image_info.stdout).get("streams", [])
    if not image_streams or int(image_streams[0].get("width", 0)) < 900 or int(image_streams[0].get("height", 0)) < 600:
        raise SystemExit("Character reference resolution is below the required threshold; no generation request was sent.")
    reference_b64 = base64.b64encode(reference_bytes).decode("ascii")
    decoded = base64.b64decode(reference_b64, validate=True)
    if decoded != reference_bytes:
        raise SystemExit("Character reference Base64 round-trip failed; no generation request was sent.")
    print(f"CHARACTER_REFERENCE_READY {image_streams[0]['width']}x{image_streams[0]['height']} bytes={len(reference_bytes)}", flush=True)
    manifest = load_manifest()
    preflight(key)
    manifest["status"] = "running"
    atomic_json(MANIFEST, manifest)
    for scene in prompt_doc["scenes"]:
        generate_one(scene, reference_b64, key, manifest)
    finalise(prompt_doc, manifest)
    return 0 if manifest["status"] == "complete" else 2

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"GENERATION_STOPPED: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
        raise
