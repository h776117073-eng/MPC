#!/usr/bin/env python3
"""Read-only inventory of models available to alternate Google AI Studio secrets."""
import json
import os
from pathlib import Path
import requests

API = "https://generativelanguage.googleapis.com/v1beta/models"
CANDIDATES = [
    ("GOOGLE_AI", os.environ.get("KEY_GOOGLE_AI", "").strip()),
    ("GOOGLE_AI_DUBBING", os.environ.get("KEY_GOOGLE_AI_DUBBING", "").strip()),
]
report = {"mode": "read_only_models_list", "generation_requests_sent": 0, "keys": {}}
for label, key in CANDIDATES:
    if not key:
        report["keys"][label] = {"status": "missing"}
        print(f"{label}: MISSING (no API call)", flush=True)
        continue
    rows, page_token = [], None
    try:
        while True:
            params = {"pageSize": 100}
            if page_token:
                params["pageToken"] = page_token
            response = requests.get(
                API, headers={"x-goog-api-key": key}, params=params, timeout=45
            )
            if not response.ok:
                report["keys"][label] = {
                    "status": "http_error", "http_status": response.status_code,
                    "detail": response.text[:500],
                }
                print(f"{label}: HTTP_{response.status_code} from read-only models.list", flush=True)
                break
            data = response.json()
            rows.extend(data.get("models", []))
            page_token = data.get("nextPageToken")
            if not page_token:
                break
        if label in report["keys"]:
            continue
        candidates = []
        for model in rows:
            name = str(model.get("name", ""))
            methods = model.get("supportedGenerationMethods", []) or []
            signal = (any(word in name.lower() for word in ("video", "veo", "omni", "movie"))
                      or any(word in str(method).lower() for method in methods
                             for word in ("video", "predictlongrunning", "generatevideos")))
            if signal:
                candidates.append({
                    "name": name,
                    "methods": methods,
                    "displayName": model.get("displayName"),
                    "description": model.get("description"),
                })
        report["keys"][label] = {
            "status": "ok", "model_count": len(rows),
            "video_related_or_possible_models": candidates,
            "all_models_have_no_generate_requests": True,
        }
        print(f"{label}: READ_ONLY_OK models={len(rows)}", flush=True)
        if candidates:
            for item in candidates:
                print("  MODEL", item["name"], "METHODS", ",".join(item["methods"]), flush=True)
        else:
            print("  NO_VIDEO_CAPABLE_MODEL_ADVERTISED_BY_MODELS_LIST", flush=True)
    except Exception as error:
        report["keys"][label] = {
            "status": "request_error", "error_type": type(error).__name__
        }
        print(f"{label}: READ_ONLY_REQUEST_ERROR {type(error).__name__}", flush=True)

Path("kids_shorts").mkdir(parents=True, exist_ok=True)
Path("kids_shorts/model_audit_results.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
)
print("READ_ONLY_AUDIT_FINISHED; generation_requests_sent=0", flush=True)
