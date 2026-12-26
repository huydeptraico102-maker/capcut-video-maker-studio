"""Local HTTP backend server for the Video Maker App."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import mimetypes
import os
import re
import subprocess
import threading
import time
import traceback
import urllib.parse
import uuid
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional

import imageio_ffmpeg
from PIL import Image, ImageOps

from audio_url import analyze_audio_beats, compute_audio_waveform, extract_audio_from_url
from transcriber import get_ai_config_status, save_env_keys, transcribe_audio_file

from lyrics import (
    FONTS_DIR,
    GOOGLE_FONT_URLS,
    LYRIC_ANIMATIONS_LIST,
    LYRIC_POSITIONS_LIST,
    LYRIC_SIZES,
    LYRIC_STYLES_LIST,
    TEXT_STYLE_PRESETS_LIST,
    LyricCue,
    ensure_font_downloaded,
    extract_font_family_name,
    parse_lyrics,
)
from renderer import (
    ASPECT_RATIOS,
    BLEND_OVERLAYS_LIST,
    COLOR_FILTERS_LIST,
    IMAGE_LAYOUTS_LIST,
    INTRO_OUTRO_LIST,
    KEN_BURNS_LIST,
    PARTICLE_EFFECTS_LIST,
    PARTICLES_MODES,
    PHOTO_EFFECTS,
    PRO_VFX_MODES,
    THEMED_FRAMES_LIST,
    TRANSITIONS,
    TRANSITIONS_LIST,
    RenderConfig,
    SlideSpec,
    compute_timeline,
    detect_best_video_encoder,
    probe_video_info,
    render_batch_videos,
    render_video,
)

APP_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(APP_DIR, "static")
DATA_DIR = os.path.join(APP_DIR, "data")
UPLOADS_DIR = os.path.join(DATA_DIR, "uploads")
THUMBS_DIR = os.path.join(DATA_DIR, "thumbs")
AUDIO_DIR = os.path.join(DATA_DIR, "audio")
OUTPUTS_DIR = os.path.join(APP_DIR, "outputs")
LYRICS_CACHE_DIR = os.path.join(APP_DIR, "lyrics_cache")
WORKSPACE_DIR = os.path.dirname(APP_DIR)  # e.g. E:\video

with open(os.path.join(APP_DIR, "quick_presets.json"), "r", encoding="utf-8") as _qf:
    QUICK_PRESETS_LIST = json.load(_qf)

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".flv", ".m4v"}


def extract_audio_from_video(video_path: str, out_audio_path: str) -> None:
    """Extract audio stream from a video file into .m4a using ffmpeg."""
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-y",
        "-i", video_path,
        "-vn",
        "-map", "0:a:0",
        "-c:a", "aac",
        "-b:a", "192k",
        out_audio_path,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not os.path.isfile(out_audio_path) or os.path.getsize(out_audio_path) < 256:
        if os.path.exists(out_audio_path):
            os.remove(out_audio_path)
        raise ValueError("Video tải lên không có âm thanh hoặc định dạng không hỗ trợ tách nhạc.")


def _has_scannable_workspace_dir() -> bool:
    if not WORKSPACE_DIR or not os.path.isdir(WORKSPACE_DIR):
        return False
    norm = os.path.abspath(WORKSPACE_DIR)
    # Never scan filesystem root (e.g. "/" inside Docker containers)
    return os.path.dirname(norm) != norm


def ensure_dirs() -> None:
    for d in (STATIC_DIR, UPLOADS_DIR, THUMBS_DIR, AUDIO_DIR, OUTPUTS_DIR, LYRICS_CACHE_DIR, FONTS_DIR):
        os.makedirs(d, exist_ok=True)


def _compute_file_sha1(file_path: str) -> str:
    h = hashlib.sha1()
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _format_lrc_ts(sec: float) -> str:
    s = max(0.0, float(sec))
    mins = int(s // 60)
    rem = s - mins * 60
    return f"[{mins:02d}:{rem:05.2f}]"


def get_lyrics_cache_paths(audio_path: str, display_name: str = "") -> tuple[str, str]:
    ensure_dirs()
    raw_stem = os.path.splitext(display_name or os.path.basename(audio_path))[0]
    safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", raw_stem).strip("_")[:48] or "audio"
    digest = _compute_file_sha1(audio_path)[:10]
    base = os.path.join(LYRICS_CACHE_DIR, f"{safe_stem}_{digest}")
    return f"{base}.lrc", f"{base}.words.json"


def save_lyrics_to_cache(
    audio_path: str,
    display_name: str,
    segments: list[Dict[str, Any]],
) -> tuple[str, str]:
    lrc_path, words_path = get_lyrics_cache_paths(audio_path, display_name)
    lrc_lines: list[str] = []
    for seg in segments or []:
        txt = str(seg.get("text", "")).strip()
        if not txt:
            continue
        st = max(0.0, float(seg.get("startTime", seg.get("start", 0.0))))
        lrc_lines.append(f"{_format_lrc_ts(st)} {txt}")
    lrc_text = "\n".join(lrc_lines) + ("\n" if lrc_lines else "")
    with open(lrc_path, "w", encoding="utf-8") as f:
        f.write(lrc_text)
    with open(words_path, "w", encoding="utf-8") as f:
        json.dump(segments or [], f, ensure_ascii=False, indent=2)
    return lrc_path, lrc_text


def load_lyrics_from_cache(
    audio_path: str,
    display_name: str = "",
    duration_sec: float = 300.0,
) -> Optional[Dict[str, Any]]:
    if not audio_path or not os.path.isfile(audio_path):
        return None
    lrc_path, words_path = get_lyrics_cache_paths(audio_path, display_name)
    if not os.path.isfile(lrc_path):
        return None
    try:
        with open(lrc_path, "r", encoding="utf-8") as f:
            lrc_text = f.read()
    except OSError:
        return None
    cues = parse_lyrics(lrc_text, max(float(duration_sec or 300.0), 10.0))
    if not cues:
        return None

    cached_words_list: Optional[list[Dict[str, Any]]] = None
    if os.path.isfile(words_path):
        try:
            with open(words_path, "r", encoding="utf-8") as wf:
                raw_w = json.load(wf)
            if isinstance(raw_w, list) and len(raw_w) == len(cues):
                if all(str(raw_w[i].get("text", "")).strip() == cues[i].text.strip() for i in range(len(cues))):
                    cached_words_list = raw_w
        except Exception:
            cached_words_list = None

    segments: list[Dict[str, Any]] = []
    for i, c in enumerate(cues):
        seg_obj: Dict[str, Any] = {
            "id": i + 1,
            "startTime": round(c.start, 3),
            "endTime": round(c.end, 3),
            "text": c.text,
        }
        if cached_words_list and isinstance(cached_words_list[i].get("words"), list):
            seg_obj["words"] = cached_words_list[i]["words"]
            if cached_words_list[i].get("endTime") is not None:
                seg_obj["endTime"] = round(float(cached_words_list[i]["endTime"]), 3)
        segments.append(seg_obj)

    return {
        "provider": "lrc_cache",
        "model": "lyrics_cache",
        "segments": segments,
        "fullSegments": segments,
        "lrcText": lrc_text.strip(),
        "segmentCount": len(segments),
        "cached": True,
        "cacheFile": os.path.basename(lrc_path),
    }


def filter_segments_by_trim(
    segments: list[Dict[str, Any]],
    trim_start: Optional[float] = None,
    trim_end: Optional[float] = None,
) -> list[Dict[str, Any]]:
    if trim_start is None and trim_end is None:
        return segments
    st_off = max(0.0, float(trim_start or 0.0))
    en_lim = float(trim_end) if trim_end is not None else float("inf")
    out: list[Dict[str, Any]] = []
    for seg in segments:
        s0 = float(seg.get("startTime", seg.get("start", 0.0)))
        s1 = float(seg.get("endTime", seg.get("end", s0 + 2.5)))
        if s1 <= st_off + 0.05 or s0 >= en_lim - 0.05:
            continue
        ns0 = round(max(0.0, s0 - st_off), 3)
        ns1 = round(max(ns0 + 0.1, min(en_lim - st_off, s1 - st_off) if math.isfinite(en_lim) else (s1 - st_off)), 3)
        item: Dict[str, Any] = {
            "id": len(out) + 1,
            "startTime": ns0,
            "endTime": ns1,
            "text": seg.get("text", ""),
        }
        if isinstance(seg.get("words"), list):
            w_list = []
            for w in seg["words"]:
                ws = float(w.get("start", 0.0))
                we = float(w.get("end", ws + 0.1))
                if we <= st_off + 0.02 or ws >= en_lim - 0.02:
                    continue
                w_list.append({
                    "word": w.get("word", ""),
                    "start": round(max(0.0, ws - st_off), 3),
                    "end": round(max(0.05, we - st_off), 3),
                })
            if w_list:
                item["words"] = w_list
        out.append(item)
    return out


_WIN_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *{f"COM{i}" for i in range(1, 10)},
    *{f"LPT{i}" for i in range(1, 10)},
}


def sanitize_filename(name: str, fallback: str = "file") -> str:
    raw = str(name or "").strip()
    if not raw:
        return fallback
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", raw).strip(" .")
    stem, ext = os.path.splitext(safe)
    if stem.upper() in _WIN_RESERVED_NAMES:
        stem = f"_{stem}"
        safe = f"{stem}{ext}"
    return safe[:120].strip(" .") or fallback


def _safe_float(
    val: Any,
    default: float,
    min_val: Optional[float] = 0.0,
    max_val: Optional[float] = None,
) -> float:
    try:
        num = float(val)
    except (TypeError, ValueError):
        num = float(default)
    if not math.isfinite(num):
        num = float(default)
    if min_val is not None:
        num = max(min_val, num)
    if max_val is not None:
        num = min(max_val, num)
    return num


def _format_exc_with_location(exc: BaseException) -> str:
    tb = traceback.extract_tb(exc.__traceback__) if exc.__traceback__ else []
    if tb:
        last = tb[-1]
        fname = os.path.basename(last.filename)
        return f"{type(exc).__name__}: {exc} (tại {last.name} @ {fname}:{last.lineno})"
    return f"{type(exc).__name__}: {exc}"


def generate_thumbnail(src_path: str, thumb_path: str, max_size: int = 360) -> Dict[str, int]:
    with Image.open(src_path) as im:
        im = ImageOps.exif_transpose(im)
        orig_w, orig_h = im.size
        thumb = im.convert("RGB")
        thumb.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        os.makedirs(os.path.dirname(thumb_path), exist_ok=True)
        thumb.save(thumb_path, format="JPEG", quality=85)
    return {"width": orig_w, "height": orig_h}


def generate_video_thumbnail(src_path: str, thumb_path: str, max_size: int = 360) -> Dict[str, Any]:
    info = probe_video_info(src_path)
    os.makedirs(os.path.dirname(thumb_path), exist_ok=True)
    seek_t = min(0.5, max(0.0, info["duration"] * 0.2))
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-y",
        "-ss", f"{seek_t:.3f}",
        "-i", src_path,
        "-vframes", "1",
        "-vf", f"scale='min({max_size},iw)':-2",
        thumb_path,
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if proc.returncode != 0 or not os.path.isfile(thumb_path) or os.path.getsize(thumb_path) < 128:
        Image.new("RGB", (320, 180), (24, 34, 54)).save(thumb_path, format="JPEG", quality=85)
    return info


class AppState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.images: Dict[str, Dict[str, Any]] = {}
        self.audios: Dict[str, Dict[str, Any]] = {}
        self.jobs: Dict[str, Dict[str, Any]] = {}
        self.cancel_events: Dict[str, threading.Event] = {}

    def register_media(
        self,
        src_path: str,
        display_name: str,
        media_type: str = "image",
        stored_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        ext = os.path.splitext(display_name)[1].lower() or (".mp4" if media_type == "video" else ".jpg")
        media_id = stored_id or f"{uuid.uuid4().hex[:12]}{ext}"
        thumb_name = f"{os.path.splitext(media_id)[0]}.jpg"
        thumb_path = os.path.join(THUMBS_DIR, thumb_name)
        if media_type == "video":
            info = generate_video_thumbnail(src_path, thumb_path)
            meta = {
                "id": media_id,
                "name": display_name,
                "mediaType": "video",
                "path": src_path,
                "width": info["width"],
                "height": info["height"],
                "duration": info["duration"],
                "hasAudio": info["has_audio"],
                "url": f"/api/files/media/{urllib.parse.quote(media_id)}",
                "thumbUrl": f"/api/files/thumb/{urllib.parse.quote(thumb_name)}",
            }
        else:
            dims = generate_thumbnail(src_path, thumb_path)
            meta = {
                "id": media_id,
                "name": display_name,
                "mediaType": "image",
                "path": src_path,
                "width": dims["width"],
                "height": dims["height"],
                "duration": None,
                "hasAudio": False,
                "url": f"/api/files/image/{urllib.parse.quote(media_id)}",
                "thumbUrl": f"/api/files/thumb/{urllib.parse.quote(thumb_name)}",
            }
        with self.lock:
            self.images[media_id] = meta
        return meta

    def register_image(self, src_path: str, display_name: str, stored_id: Optional[str] = None) -> Dict[str, Any]:
        return self.register_media(src_path, display_name, media_type="image", stored_id=stored_id)


STATE = AppState()


def _resolve_or_recover_image(img_id: str) -> Optional[Dict[str, Any]]:
    """Look up media in STATE.images or recover directly from UPLOADS_DIR / WORKSPACE_DIR after server restart."""
    raw_id = str(img_id or "").strip()
    if not raw_id:
        return None
    with STATE.lock:
        meta = STATE.images.get(raw_id)
    if meta and os.path.isfile(meta.get("path", "")):
        return meta

    base_name = os.path.basename(raw_id)
    candidates: List[Tuple[str, str, str]] = []
    if base_name:
        candidates.append((os.path.abspath(os.path.join(UPLOADS_DIR, base_name)), base_name, raw_id))
    if raw_id.startswith("ws_") and len(raw_id) > 3:
        ws_name = os.path.basename(raw_id[3:])
        if ws_name:
            candidates.append((os.path.abspath(os.path.join(WORKSPACE_DIR, ws_name)), ws_name, raw_id))

    for disk_path, disp_name, stored_id in candidates:
        if os.path.isfile(disk_path):
            ext = os.path.splitext(disk_path)[1].lower()
            if ext in VIDEO_EXTS:
                return STATE.register_media(disk_path, disp_name, media_type="video", stored_id=stored_id)
            if ext in IMAGE_EXTS:
                return STATE.register_media(disk_path, disp_name, media_type="image", stored_id=stored_id)
    return None


def _resolve_or_recover_audio(audio_id: str) -> Optional[Dict[str, Any]]:
    """Look up audio in STATE.audios or recover directly from AUDIO_DIR after server restart."""
    raw_id = str(audio_id or "").strip()
    if not raw_id:
        return None
    with STATE.lock:
        meta = STATE.audios.get(raw_id)
    if meta and os.path.isfile(meta.get("path", "")):
        return meta

    base_name = os.path.basename(raw_id)
    if not base_name:
        return None
    disk_path = os.path.abspath(os.path.join(AUDIO_DIR, base_name))
    if not os.path.isfile(disk_path):
        return None

    try:
        wf = compute_audio_waveform(disk_path)
        dur = float(wf.get("duration") or 0.0)
        peaks = list(wf.get("peaks") or [])
    except Exception:
        dur = 0.0
        peaks = []

    cached_lyr = load_lyrics_from_cache(disk_path, base_name, dur or 300.0)
    recovered = {
        "id": base_name,
        "name": base_name,
        "sourceType": "audio",
        "url": f"/api/files/audio/{urllib.parse.quote(base_name)}",
        "path": disk_path,
        "duration": dur,
        "peaks": peaks,
        "cachedLyrics": cached_lyr,
    }
    with STATE.lock:
        STATE.audios[base_name] = recovered
        if raw_id != base_name:
            STATE.audios[raw_id] = recovered
    return recovered


def run_render_job(job_id: str, config: RenderConfig, ratios: Optional[List[str]] = None) -> None:
    cancel_ev = STATE.cancel_events[job_id]
    started = time.time()
    target_ratios = [r for r in (ratios or [config.aspect_ratio]) if r in ASPECT_RATIOS] or [config.aspect_ratio]

    def on_progress(done: int, total: int) -> None:
        elapsed = max(0.01, time.time() - started)
        pct = min(99.5, (done / max(1, total)) * 100.0)
        fps_speed = done / elapsed
        eta = max(0.0, (total - done) / max(0.1, fps_speed))
        with STATE.lock:
            job = STATE.jobs.get(job_id)
            if job:
                job["doneFrames"] = done
                job["totalFrames"] = total
                job["progress"] = round(pct, 1)
                job["etaSeconds"] = round(eta, 1)

    try:
        with STATE.lock:
            STATE.jobs[job_id]["status"] = "running"

        if len(target_ratios) <= 1:
            plan = render_video(config, progress_cb=on_progress, cancel_event=cancel_ev)
            out_name = os.path.basename(config.output_path)
            size_bytes = os.path.getsize(config.output_path)
            outputs_meta = [{
                "aspectRatio": config.aspect_ratio,
                "outputName": out_name,
                "outputUrl": f"/api/files/output/{urllib.parse.quote(out_name)}",
                "sizeBytes": size_bytes,
            }]
            total_frames_done = plan.total_frames
            dur_val = round(plan.total_duration, 3)
        else:
            batch_res = render_batch_videos(config, target_ratios, progress_cb=on_progress, cancel_event=cancel_ev)
            outputs_meta = []
            for item in batch_res:
                oname = os.path.basename(item["outputPath"])
                outputs_meta.append({
                    "aspectRatio": item["aspectRatio"],
                    "outputName": oname,
                    "outputUrl": f"/api/files/output/{urllib.parse.quote(oname)}",
                    "sizeBytes": os.path.getsize(item["outputPath"]),
                })
            out_name = outputs_meta[0]["outputName"]
            size_bytes = outputs_meta[0]["sizeBytes"]
            total_frames_done = sum(int(item["totalFrames"]) for item in batch_res)
            dur_val = round(float(batch_res[0]["duration"]), 3)

        with STATE.lock:
            job = STATE.jobs[job_id]
            job["status"] = "done"
            job["progress"] = 100.0
            job["doneFrames"] = total_frames_done
            job["totalFrames"] = total_frames_done
            job["etaSeconds"] = 0.0
            job["duration"] = dur_val
            job["outputName"] = out_name
            job["outputUrl"] = f"/api/files/output/{urllib.parse.quote(out_name)}"
            job["sizeBytes"] = size_bytes
            job["outputs"] = outputs_meta
    except InterruptedError:
        with STATE.lock:
            if job_id in STATE.jobs:
                STATE.jobs[job_id]["status"] = "cancelled"
                STATE.jobs[job_id]["error"] = "Đã hủy theo yêu cầu."
    except Exception as exc:
        traceback.print_exc()
        err_detail = _format_exc_with_location(exc)
        with STATE.lock:
            if job_id in STATE.jobs:
                STATE.jobs[job_id]["status"] = "error"
                STATE.jobs[job_id]["error"] = err_detail


class VideoAppHandler(BaseHTTPRequestHandler):
    server_version = "VideoMakerServer/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        return  # Keep console clean

    def _send_json(self, data: Any, status: int = HTTPStatus.OK) -> None:
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _read_body(self, max_bytes: int = 200 * 1024 * 1024) -> bytes:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return b""
        if length > max_bytes:
            raise ValueError("File vượt quá dung lượng cho phép (200 MB).")
        return self.rfile.read(length)

    def _serve_file(self, file_path: str, content_type: Optional[str] = None, download_name: Optional[str] = None) -> None:
        if not os.path.isfile(file_path):
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return

        file_size = os.path.getsize(file_path)
        ctype = content_type or mimetypes.guess_type(file_path)[0] or "application/octet-stream"
        range_header = self.headers.get("Range")

        if range_header and range_header.startswith("bytes="):
            spec = range_header[6:].split(",")[0].strip()
            start_str, _, end_str = spec.partition("-")
            start = int(start_str) if start_str else 0
            end = int(end_str) if end_str else file_size - 1
            start = max(0, min(start, file_size - 1))
            end = max(start, min(end, file_size - 1))
            length = end - start + 1

            self.send_response(HTTPStatus.PARTIAL_CONTENT)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
            self.send_header("Content-Length", str(length))
            self.end_headers()

            with open(file_path, "rb") as f:
                f.seek(start)
                remaining = length
                while remaining > 0:
                    chunk = f.read(min(65536, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
            return

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(file_size))
        if download_name:
            self.send_header("Content-Disposition", f'attachment; filename="{sanitize_filename(download_name)}"')
        elif ctype.startswith(("text/", "application/javascript", "application/json")):
            self.send_header("Cache-Control", "no-store")
        self.end_headers()
        with open(file_path, "rb") as f:
            while True:
                chunk = f.read(65536)
                if not chunk:
                    break
                self.wfile.write(chunk)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            self._serve_file(os.path.join(STATIC_DIR, "index.html"), "text/html; charset=utf-8")
            return

        if path.startswith("/static/"):
            rel = os.path.normpath(path[len("/static/"):]).lstrip("\\/")
            target = os.path.abspath(os.path.join(STATIC_DIR, rel))
            if not target.startswith(os.path.abspath(STATIC_DIR)):
                self.send_error(HTTPStatus.FORBIDDEN)
                return
            self._serve_file(target)
            return

        if path == "/api/health":
            self._send_json({"ok": True})
            return

        if path == "/api/meta":
            self._send_json({
                "photoEffects": [{"id": m["id"], "label": m["name"], "description": m.get("description", "")} for m in KEN_BURNS_LIST],
                "transitions": [{"id": t["id"], "label": t["name"], "category": t.get("category", "")} for t in TRANSITIONS_LIST],
                "kenBurnsMotions": KEN_BURNS_LIST,
                "transitionConfigs": TRANSITIONS_LIST,
                "colorFilters": COLOR_FILTERS_LIST,
                "imageLayouts": IMAGE_LAYOUTS_LIST,
                "particleEffects": PARTICLE_EFFECTS_LIST,
                "introOutroEffects": INTRO_OUTRO_LIST,
                "quickPresets": QUICK_PRESETS_LIST,
                "particles": [{"id": k, "label": v} for k, v in PARTICLES_MODES.items()],
                "proVfxModes": [{"id": k, "label": v} for k, v in PRO_VFX_MODES.items()],
                "aspectRatios": [{"id": k, "width": w, "height": h} for k, (w, h) in ASPECT_RATIOS.items()],
                "lyricAnimations": LYRIC_ANIMATIONS_LIST,
                "lyricStyles": LYRIC_STYLES_LIST,
                "lyricPositions": LYRIC_POSITIONS_LIST,
                "lyricSizes": [{"id": k, "label": v} for k, v in LYRIC_SIZES.items()],
                "textStylePresets": TEXT_STYLE_PRESETS_LIST,
                "themedFrames": THEMED_FRAMES_LIST,
                "blendOverlays": BLEND_OVERLAYS_LIST,
                "videoEncoder": detect_best_video_encoder(),
                "aiConfig": get_ai_config_status(),
            })
            return

        if path == "/api/ai-config":
            self._send_json(get_ai_config_status())
            return

        if path == "/api/workspace-images":
            items = []
            if _has_scannable_workspace_dir():
                for fname in sorted(os.listdir(WORKSPACE_DIR)):
                    ext = os.path.splitext(fname)[1].lower()
                    full = os.path.join(WORKSPACE_DIR, fname)
                    if ext in IMAGE_EXTS and os.path.isfile(full):
                        items.append({"name": fname, "sizeBytes": os.path.getsize(full)})
            self._send_json({"workspaceDir": WORKSPACE_DIR, "images": items})
            return

        if path == "/api/outputs":
            outputs = []
            for fname in sorted(os.listdir(OUTPUTS_DIR), reverse=True):
                if fname.lower().endswith(".mp4"):
                    full = os.path.join(OUTPUTS_DIR, fname)
                    outputs.append({
                        "name": fname,
                        "sizeBytes": os.path.getsize(full),
                        "mtime": os.path.getmtime(full),
                        "url": f"/api/files/output/{urllib.parse.quote(fname)}",
                    })
            outputs.sort(key=lambda x: x["mtime"], reverse=True)
            self._send_json({"outputs": outputs})
            return

        if path == "/api/render-progress" or path.startswith("/api/render-progress/"):
            qs = urllib.parse.parse_qs(parsed.query)
            job_id = (
                path[len("/api/render-progress/"):].strip("/")
                if path.startswith("/api/render-progress/")
                else str((qs.get("jobId") or [""])[0]).strip()
            )
            with STATE.lock:
                exists = job_id in STATE.jobs
            if not job_id or not exists:
                self._send_json({"error": "Không tìm thấy job."}, HTTPStatus.NOT_FOUND)
                return

            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.end_headers()

            try:
                last_sig = None
                while True:
                    with STATE.lock:
                        job = STATE.jobs.get(job_id)
                        data = dict(job) if job else None
                    if not data:
                        break
                    sig = (data.get("status"), data.get("progress"), data.get("doneFrames"), data.get("etaSeconds"))
                    if sig != last_sig:
                        last_sig = sig
                        msg = f"data: {json.dumps(data, ensure_ascii=False)}\n\n".encode("utf-8")
                        self.wfile.write(msg)
                        self.wfile.flush()
                    if data.get("status") in ("done", "error", "cancelled"):
                        break
                    time.sleep(0.35)
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            return

        if path.startswith("/api/jobs/"):
            job_id = path[len("/api/jobs/"):].strip("/")
            with STATE.lock:
                job = STATE.jobs.get(job_id)
                data = dict(job) if job else None
            if not data:
                self._send_json({"error": "Không tìm thấy job."}, HTTPStatus.NOT_FOUND)
                return
            self._send_json(data)
            return

        if path.startswith("/api/files/"):
            parts = path[len("/api/files/"):].split("/", 1)
            if len(parts) != 2:
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            kind, raw_name = parts
            fname = urllib.parse.unquote(raw_name)
            if kind == "thumb":
                target = os.path.abspath(os.path.join(THUMBS_DIR, os.path.basename(fname)))
                self._serve_file(target, "image/jpeg")
                return
            if kind == "output":
                qs = urllib.parse.parse_qs(parsed.query)
                dl = fname if qs.get("download", ["0"])[0] == "1" else None
                target = os.path.abspath(os.path.join(OUTPUTS_DIR, os.path.basename(fname)))
                self._serve_file(target, "video/mp4", download_name=dl)
                return
            if kind == "audio":
                meta = _resolve_or_recover_audio(fname)
                target = (
                    meta["path"]
                    if (meta and os.path.isfile(meta["path"]))
                    else os.path.abspath(os.path.join(AUDIO_DIR, os.path.basename(fname)))
                )
                ext = os.path.splitext(target)[1].lower()
                audio_ctypes = {
                    ".mp3": "audio/mpeg",
                    ".wav": "audio/wav",
                    ".m4a": "audio/mp4",
                    ".aac": "audio/aac",
                    ".ogg": "audio/ogg",
                    ".flac": "audio/flac",
                    ".webm": "audio/webm",
                    ".opus": "audio/opus",
                }
                self._serve_file(target, audio_ctypes.get(ext))
                return
            if kind in ("image", "media"):
                meta = _resolve_or_recover_image(fname)
                target = (
                    meta["path"]
                    if (meta and os.path.isfile(meta["path"]))
                    else os.path.abspath(os.path.join(UPLOADS_DIR, os.path.basename(fname)))
                )
                ext = os.path.splitext(target)[1].lower()
                media_ctypes = {
                    ".mp4": "video/mp4",
                    ".mov": "video/quicktime",
                    ".webm": "video/webm",
                    ".mkv": "video/x-matroska",
                    ".m4v": "video/mp4",
                    ".avi": "video/x-msvideo",
                    ".jpg": "image/jpeg",
                    ".jpeg": "image/jpeg",
                    ".png": "image/png",
                    ".webp": "image/webp",
                    ".bmp": "image/bmp",
                }
                self._serve_file(target, media_ctypes.get(ext))
                return

        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        try:
            if path in ("/api/upload-image", "/api/upload-media"):
                raw_name = urllib.parse.unquote(self.headers.get("X-Filename", "media.jpg"))
                safe_name = sanitize_filename(raw_name, "media.jpg")
                ext = os.path.splitext(safe_name)[1].lower()
                is_img = ext in IMAGE_EXTS
                is_vid = ext in VIDEO_EXTS
                if not is_img and not is_vid:
                    self._send_json({"error": f"Định dạng media không hỗ trợ: {ext}"}, HTTPStatus.BAD_REQUEST)
                    return
                if path == "/api/upload-image" and not is_img:
                    # Still allow /api/upload-media for videos, or allow videos on upload-media
                    pass
                body = self._read_body()
                if not body:
                    self._send_json({"error": "File media rỗng."}, HTTPStatus.BAD_REQUEST)
                    return
                media_id = f"{uuid.uuid4().hex[:12]}{ext}"
                save_path = os.path.join(UPLOADS_DIR, media_id)
                with open(save_path, "wb") as f:
                    f.write(body)
                try:
                    meta = STATE.register_media(
                        save_path, safe_name,
                        media_type=("video" if is_vid else "image"),
                        stored_id=media_id,
                    )
                except Exception as exc:
                    if os.path.exists(save_path):
                        os.remove(save_path)
                    self._send_json({"error": f"File media không hợp lệ: {exc}"}, HTTPStatus.BAD_REQUEST)
                    return
                self._send_json(meta, HTTPStatus.CREATED)
                return

            if path == "/api/import-workspace":
                imported = []
                if _has_scannable_workspace_dir():
                    for fname in sorted(os.listdir(WORKSPACE_DIR)):
                        ext = os.path.splitext(fname)[1].lower()
                        full = os.path.join(WORKSPACE_DIR, fname)
                        if ext in IMAGE_EXTS and os.path.isfile(full):
                            img_id = f"ws_{sanitize_filename(fname)}"
                            meta = STATE.register_image(full, fname, stored_id=img_id)
                            imported.append(meta)
                self._send_json({"images": imported})
                return

            if path == "/api/upload-audio":
                raw_name = urllib.parse.unquote(self.headers.get("X-Filename", "audio.mp3"))
                safe_name = sanitize_filename(raw_name, "audio.mp3")
                ext = os.path.splitext(safe_name)[1].lower()
                if ext not in AUDIO_EXTS and ext not in VIDEO_EXTS:
                    self._send_json({"error": f"Định dạng file không hỗ trợ: {ext}"}, HTTPStatus.BAD_REQUEST)
                    return
                body = self._read_body()
                if not body:
                    self._send_json({"error": "File rỗng."}, HTTPStatus.BAD_REQUEST)
                    return

                if ext in VIDEO_EXTS:
                    tmp_vid = os.path.join(AUDIO_DIR, f"tmp_{uuid.uuid4().hex[:10]}{ext}")
                    audio_id = f"{uuid.uuid4().hex[:12]}.m4a"
                    save_path = os.path.join(AUDIO_DIR, audio_id)
                    with open(tmp_vid, "wb") as f:
                        f.write(body)
                    try:
                        extract_audio_from_video(tmp_vid, save_path)
                    except ValueError as exc:
                        self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
                        return
                    finally:
                        if os.path.exists(tmp_vid):
                            os.remove(tmp_vid)
                    display_name = f"{os.path.splitext(safe_name)[0]} (tách từ video).m4a"
                    source_type = "video"
                else:
                    audio_id = f"{uuid.uuid4().hex[:12]}{ext}"
                    save_path = os.path.join(AUDIO_DIR, audio_id)
                    with open(save_path, "wb") as f:
                        f.write(body)
                    display_name = safe_name
                    source_type = "audio"

                wf = compute_audio_waveform(save_path)
                cached_lyr = load_lyrics_from_cache(save_path, display_name, wf["duration"])
                meta = {
                    "id": audio_id,
                    "name": display_name,
                    "sourceType": source_type,
                    "url": f"/api/files/audio/{urllib.parse.quote(audio_id)}",
                    "path": save_path,
                    "duration": wf["duration"],
                    "peaks": wf["peaks"],
                    "cachedLyrics": cached_lyr,
                }
                with STATE.lock:
                    STATE.audios[audio_id] = meta
                self._send_json(meta, HTTPStatus.CREATED)
                return

            if path == "/api/extract-audio-url":
                body = self._read_body(max_bytes=32 * 1024)
                payload = json.loads(body.decode("utf-8"))
                raw_url = str(payload.get("url", "")).strip()
                try:
                    meta = extract_audio_from_url(raw_url, AUDIO_DIR)
                except ValueError as exc:
                    self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
                    return
                except RuntimeError as exc:
                    self._send_json({"error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)
                    return
                except Exception as exc:
                    self._send_json({"error": f"Lỗi khi tải âm thanh từ đường dẫn: {exc}"}, HTTPStatus.BAD_GATEWAY)
                    return
                with STATE.lock:
                    STATE.audios[meta["id"]] = meta
                meta["cachedLyrics"] = load_lyrics_from_cache(meta["path"], meta.get("name", ""), meta.get("duration") or 300.0)
                self._send_json(meta, HTTPStatus.CREATED)
                return

            if path == "/api/prepare-font":
                body = self._read_body(max_bytes=32 * 1024)
                payload = json.loads(body.decode("utf-8")) if body else {}
                raw_font = str(payload.get("fontName") or payload.get("fontFamily") or "").strip()
                canonical = extract_font_family_name(raw_font)
                font_path = ensure_font_downloaded(canonical) if canonical else ""
                self._send_json({
                    "ok": True,
                    "fontName": canonical,
                    "downloaded": bool(font_path and os.path.isfile(font_path)),
                    "fontPath": font_path,
                })
                return

            if path == "/api/ai-config":
                body = self._read_body(max_bytes=64 * 1024)
                payload = json.loads(body.decode("utf-8"))
                updates: Dict[str, Optional[str]] = {}
                if "geminiApiKey" in payload:
                    updates["GEMINI_API_KEY"] = str(payload.get("geminiApiKey") or "").strip()
                if "openaiApiKey" in payload:
                    updates["OPENAI_API_KEY"] = str(payload.get("openaiApiKey") or "").strip()
                if "defaultProvider" in payload:
                    updates["STT_PROVIDER"] = str(payload.get("defaultProvider") or "").strip()
                save_env_keys(updates)
                self._send_json(get_ai_config_status())
                return

            if path == "/api/transcribe-audio":
                body = self._read_body(max_bytes=128 * 1024)
                payload = json.loads(body.decode("utf-8"))
                lyric_source = str(payload.get("lyricSource", payload.get("lyric_source", "audio1")) or "audio1").lower()
                if lyric_source == "audio2":
                    a2_obj = payload.get("audio2") if isinstance(payload.get("audio2"), dict) else {}
                    audio_id = str(
                        a2_obj.get("audioId")
                        or payload.get("audio2Id")
                        or payload.get("audioId")
                        or ""
                    ).strip()
                    trim_start_raw = payload.get("trimStart", a2_obj.get("startSec", payload.get("audio2StartSec", payload.get("startSec"))))
                    trim_end_raw = payload.get("trimEnd", a2_obj.get("endSec", payload.get("audio2EndSec", payload.get("endSec"))))
                else:
                    a1_obj = payload.get("audio1") if isinstance(payload.get("audio1"), dict) else {}
                    audio_id = str(
                        a1_obj.get("audioId")
                        or payload.get("audioId")
                        or ""
                    ).strip()
                    trim_start_raw = payload.get("trimStart", a1_obj.get("startSec", payload.get("audioStartSec", payload.get("startSec"))))
                    trim_end_raw = payload.get("trimEnd", a1_obj.get("endSec", payload.get("audioEndSec", payload.get("endSec"))))

                if not audio_id:
                    self._send_json({"error": f"Chưa chọn file nhạc cho nguồn Lyric ({lyric_source})."}, HTTPStatus.BAD_REQUEST)
                    return
                a_meta = _resolve_or_recover_audio(audio_id)
                if not a_meta or not os.path.isfile(a_meta["path"]):
                    self._send_json({"error": "Không tìm thấy file âm thanh đã tải lên."}, HTTPStatus.NOT_FOUND)
                    return

                provider = str(payload.get("provider", "auto"))
                api_key = str(payload.get("apiKey", "") or "").strip() or None
                language = str(payload.get("language", "auto"))
                force_regen = bool(payload.get("forceRegenerate", False))
                trim_start_val = max(0.0, float(trim_start_raw)) if trim_start_raw is not None else None
                trim_end_val = max(0.0, float(trim_end_raw)) if trim_end_raw is not None else None

                if not force_regen:
                    cached = load_lyrics_from_cache(
                        a_meta["path"],
                        a_meta.get("name", ""),
                        a_meta.get("duration") or 300.0,
                    )
                    if cached is not None:
                        if trim_start_val is not None or trim_end_val is not None:
                            cached["trimmedSegments"] = filter_segments_by_trim(
                                cached["fullSegments"], trim_start_val, trim_end_val
                            )
                        self._send_json(cached)
                        return

                try:
                    # Always transcribe the full original audio file from 00:00 so .lrc cache is complete
                    result = transcribe_audio_file(
                        Path(a_meta["path"]),
                        provider=provider,
                        api_key=api_key,
                        language=language,
                        start_sec=None,
                        end_sec=None,
                    )
                except ValueError as exc:
                    self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
                    return
                except Exception as exc:
                    self._send_json({"error": str(exc)}, HTTPStatus.BAD_GATEWAY)
                    return

                segs = result.get("segments") or []
                result["fullSegments"] = segs
                result["cached"] = False
                if segs:
                    lrc_path, lrc_text = save_lyrics_to_cache(
                        a_meta["path"], a_meta.get("name", ""), segs
                    )
                    result["lrcText"] = lrc_text.strip()
                    result["cacheFile"] = os.path.basename(lrc_path)
                if trim_start_val is not None or trim_end_val is not None:
                    result["trimmedSegments"] = filter_segments_by_trim(
                        segs, trim_start_val, trim_end_val
                    )
                self._send_json(result)
                return

            if path == "/api/analyze-beats":
                body = self._read_body(max_bytes=64 * 1024)
                payload = json.loads(body.decode("utf-8"))
                audio_id = str(payload.get("audioId", "")).strip()
                if not audio_id:
                    self._send_json({"error": "Vui lòng chọn hoặc tải nhạc nền trước khi Auto Mix theo nhạc."}, HTTPStatus.BAD_REQUEST)
                    return
                a_meta = _resolve_or_recover_audio(audio_id)
                if not a_meta or not os.path.isfile(a_meta["path"]):
                    self._send_json({"error": "Không tìm thấy file âm thanh đã tải lên."}, HTTPStatus.NOT_FOUND)
                    return

                num_slides = max(1, int(payload.get("numSlides", 1)))
                start_sec = max(0.0, float(payload.get("startSec", 0.0)))
                end_raw = payload.get("endSec")
                end_sec = max(start_sec + 0.5, float(end_raw)) if end_raw is not None else None
                trans_dur = max(0.1, min(2.0, float(payload.get("transitionDuration", 0.6))))
                density = str(payload.get("density", "normal"))
                try:
                    info = analyze_audio_beats(
                        a_meta["path"],
                        num_slides=num_slides,
                        start_sec=start_sec,
                        end_sec=end_sec,
                        transition_duration=trans_dur,
                        density=density,
                    )
                except ValueError as exc:
                    self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
                    return
                except Exception as exc:
                    self._send_json({"error": f"Lỗi phân tích nhịp nhạc: {exc}"}, HTTPStatus.INTERNAL_SERVER_ERROR)
                    return
                self._send_json(info)
                return

            if path == "/api/render":
                body = self._read_body(max_bytes=5 * 1024 * 1024)
                payload = json.loads(body.decode("utf-8"))
                raw_slides = payload.get("slides", [])
                if not raw_slides:
                    self._send_json({"error": "Vui lòng chọn ít nhất 1 ảnh."}, HTTPStatus.BAD_REQUEST)
                    return

                slides = []
                for item in raw_slides:
                    img_id = item.get("imageId", "")
                    img_meta = _resolve_or_recover_image(img_id)
                    if not img_meta or not os.path.isfile(img_meta["path"]):
                        self._send_json({"error": f"Không tìm thấy ảnh: {img_id}"}, HTTPStatus.BAD_REQUEST)
                        return
                    raw_trim_en = item.get("trimEnd")
                    slides.append(
                        SlideSpec(
                            image_path=os.path.abspath(img_meta["path"]),
                            photo_effect=str(item.get("photoEffect", "zoom_in")),
                            transition_after=str(item.get("transitionAfter", "default")),
                            duration=_safe_float(item.get("duration", 4.0), 4.0, min_val=0.5, max_val=600.0),
                            media_type=str(item.get("mediaType") or img_meta.get("mediaType") or "image"),
                            trim_start=_safe_float(item.get("trimStart", 0.0), 0.0, min_val=0.0),
                            trim_end=(
                                _safe_float(raw_trim_en, 0.2, min_val=0.2)
                                if raw_trim_en is not None
                                else None
                            ),
                            keep_audio=bool(item.get("keepAudio", True)),
                        )
                    )

                a1_obj = payload.get("audio1") if isinstance(payload.get("audio1"), dict) else {}
                a2_obj = payload.get("audio2") if isinstance(payload.get("audio2"), dict) else {}
                lyric_source = str(payload.get("lyricSource", payload.get("lyric_source", "audio1")) or "audio1").lower()

                audio_path = None
                audio_id = a1_obj.get("audioId") or payload.get("audioId")
                if audio_id:
                    a_meta = _resolve_or_recover_audio(audio_id)
                    if a_meta and os.path.isfile(a_meta["path"]):
                        audio_path = os.path.abspath(a_meta["path"])

                audio2_path = None
                audio2_id = a2_obj.get("audioId") or payload.get("audio2Id")
                if audio2_id:
                    a2_meta = _resolve_or_recover_audio(audio2_id)
                    if a2_meta and os.path.isfile(a2_meta["path"]):
                        audio2_path = os.path.abspath(a2_meta["path"])

                raw_out = sanitize_filename(str(payload.get("outputName", "")).strip(), "")
                if raw_out:
                    stem = sanitize_filename(os.path.splitext(raw_out)[0], "")
                    out_name = f"{stem}.mp4" if stem else f"video_{time.strftime('%Y%m%d_%H%M%S')}.mp4"
                else:
                    out_name = f"video_{time.strftime('%Y%m%d_%H%M%S')}.mp4"
                output_path = os.path.abspath(os.path.join(OUTPUTS_DIR, out_name))

                raw_cues = payload.get("lyricsCues")
                parsed_cues = None
                if isinstance(raw_cues, list) and raw_cues:
                    parsed_cues = []
                    for item in raw_cues:
                        txt = str(item.get("text", "")).strip()
                        st = _safe_float(item.get("startTime", item.get("start", 0.0)), 0.0, min_val=0.0)
                        en = _safe_float(item.get("endTime", item.get("end", st + 3.0)), st + 3.0, min_val=st + 0.2)
                        words = item.get("words") if isinstance(item.get("words"), list) else None
                        if txt:
                            parsed_cues.append(LyricCue(start=st, end=en, text=txt, words=words))

                raw_beats = payload.get("beat_timestamps")
                if raw_beats is None:
                    raw_beats = payload.get("beatTimestamps")
                beat_timestamps: List[float] = []
                if isinstance(raw_beats, list):
                    for rb in raw_beats:
                        try:
                            bt = float(rb)
                            if math.isfinite(bt) and bt >= 0.0:
                                beat_timestamps.append(bt)
                        except (TypeError, ValueError):
                            pass

                pro_vfx = str(payload.get("pro_vfx", payload.get("proVfx", "none")) or "none")
                raw_vfx_int = payload.get("proVfxIntensity", payload.get("pro_vfx_intensity", 80.0))
                pro_vfx_intensity = _safe_float(80.0 if raw_vfx_int is None else raw_vfx_int, 80.0, min_val=0.0, max_val=150.0)
                total_dur_val = _safe_float(payload.get("totalDuration", 30.0), 30.0, min_val=1.0, max_val=600.0)

                a1_st_raw = payload.get("audioStartSec", a1_obj.get("startSec", 0.0))
                a1_en_raw = payload.get("audioEndSec", a1_obj.get("endSec"))
                a1_vol_raw = payload.get("audioVolume", a1_obj.get("volume", 1.0))
                a1_muted = bool(payload.get("audio1Muted", a1_obj.get("muted", False)))

                a2_st_raw = payload.get("audio2StartSec", a2_obj.get("startSec", 0.0))
                a2_en_raw = payload.get("audio2EndSec", a2_obj.get("endSec"))
                a2_vol_raw = payload.get("audio2Volume", a2_obj.get("volume", 0.5))
                a2_muted = bool(payload.get("audio2Muted", a2_obj.get("muted", False)))

                audio_st_val = _safe_float(0.0 if a1_st_raw is None else a1_st_raw, 0.0, min_val=0.0)
                audio_en_val = _safe_float(a1_en_raw, 0.1, min_val=0.1) if a1_en_raw is not None else None
                audio2_st_val = _safe_float(0.0 if a2_st_raw is None else a2_st_raw, 0.0, min_val=0.0)
                audio2_en_val = _safe_float(a2_en_raw, 0.1, min_val=0.1) if a2_en_raw is not None else None

                beat_src_path = audio2_path if (lyric_source == "audio2" and audio2_path) else (audio_path or audio2_path)
                beat_st = audio2_st_val if beat_src_path == audio2_path else audio_st_val
                beat_en = audio2_en_val if beat_src_path == audio2_path else audio_en_val
                if pro_vfx != "none" and not beat_timestamps and beat_src_path:
                    try:
                        binfo = analyze_audio_beats(
                            beat_src_path,
                            num_slides=max(1, len(slides)),
                            start_sec=beat_st,
                            end_sec=beat_en if beat_en is not None else (beat_st + total_dur_val),
                        )
                        beat_timestamps = [
                            float(x) for x in (binfo.get("beatTimes") or [])
                            if math.isfinite(float(x)) and float(x) >= 0.0
                        ]
                    except Exception:
                        beat_timestamps = []

                lyric_box_raw = payload.get("lyric_box", payload.get("lyricBox"))
                visualizer_box_raw = payload.get("visualizer_box", payload.get("visualizerBox"))
                vinyl_box_raw = payload.get("vinyl_box", payload.get("vinylBox"))
                song_badge_box_raw = payload.get("song_badge_box", payload.get("songBadgeBox"))

                config = RenderConfig(
                    slides=slides,
                    output_path=output_path,
                    timing_mode=str(payload.get("timingMode", "auto")),
                    total_duration=total_dur_val,
                    default_photo_effect=str(payload.get("defaultPhotoEffect", "auto_mix")),
                    default_transition=str(payload.get("defaultTransition", "cross_dissolve")),
                    transition_duration=_safe_float(payload.get("transitionDuration", 0.6), 0.6, min_val=0.1, max_val=3.0),
                    aspect_ratio=str(payload.get("aspectRatio", "9:16")),
                    layout_mode=str(payload.get("layoutMode", "blur_bg_rounded")),
                    color_filter=str(payload.get("colorFilter", "original")),
                    filter_intensity=_safe_float(payload.get("filterIntensity", 100.0), 100.0, min_val=0.0, max_val=100.0),
                    particles=str(payload.get("particles", "none")),
                    fps=int(_safe_float(payload.get("fps", 30), 30.0, min_val=24.0, max_val=60.0)),
                    audio_path=audio_path,
                    audio_start_sec=audio_st_val,
                    audio_end_sec=audio_en_val,
                    audio_volume=_safe_float(1.0 if a1_vol_raw is None else a1_vol_raw, 1.0, min_val=0.0, max_val=1.5),
                    audio1_muted=a1_muted,
                    audio2_path=audio2_path,
                    audio2_start_sec=audio2_st_val,
                    audio2_end_sec=audio2_en_val,
                    audio2_volume=_safe_float(0.5 if a2_vol_raw is None else a2_vol_raw, 0.5, min_val=0.0, max_val=1.5),
                    audio2_muted=a2_muted,
                    lyric_source=lyric_source,
                    auto_sync_duration=bool(payload.get("autoSyncDuration", payload.get("auto_sync_duration", False))),
                    video_volume=_safe_float(payload.get("videoVolume", 1.0), 1.0, min_val=0.0, max_val=1.5),
                    audio_fade=bool(payload.get("audioFade", True)),
                    fade_in_out=bool(payload.get("fadeInOut", True)),
                    intro_outro=payload.get("introOutro"),
                    resolution_scale=_safe_float(payload.get("resolutionScale", 1.0), 1.0, min_val=0.25, max_val=1.0),
                    lyrics_enabled=bool(payload.get("lyricsEnabled", False)),
                    lyrics_text=str(payload.get("lyricsText", "")),
                    lyrics_cues=parsed_cues,
                    lyrics_animation=str(payload.get("lyricsAnimation", "karaoke_word_highlight")),
                    lyrics_style=str(payload.get("lyricsStyle", "modern_clean")),
                    lyrics_position=str(payload.get("lyricsPosition", "bottom_safe")),
                    lyrics_size=str(payload.get("lyricsSize", "medium")),
                    lyrics_offset=_safe_float(payload.get("lyricsOffset", 0.0), 0.0, min_val=-30.0, max_val=30.0),
                    lyrics_style_overrides=(
                        payload.get("lyricsStyleOverrides")
                        if isinstance(payload.get("lyricsStyleOverrides"), dict)
                        else None
                    ),
                    lyric_box=lyric_box_raw if isinstance(lyric_box_raw, dict) else None,
                    visualizer_box=visualizer_box_raw if isinstance(visualizer_box_raw, dict) else None,
                    vinyl_box=vinyl_box_raw if isinstance(vinyl_box_raw, dict) else None,
                    pro_vfx=pro_vfx,
                    pro_vfx_intensity=pro_vfx_intensity,
                    beat_timestamps=beat_timestamps,
                    waveform_enabled=bool(payload.get("waveformEnabled", payload.get("waveform_enabled", False))),
                    vinyl_enabled=bool(payload.get("vinylEnabled", payload.get("vinyl_enabled", False))),
                    song_title=str(payload.get("songTitle", payload.get("song_title", "")) or ""),
                    artist_name=str(payload.get("artistName", payload.get("artist_name", "")) or ""),
                    themed_frame=str(payload.get("themedFrame", payload.get("themed_frame", "none")) or "none"),
                    blend_overlay=str(payload.get("blendOverlay", payload.get("blend_overlay", "none")) or "none"),
                    blend_overlay_opacity=_safe_float(payload.get("blendOverlayOpacity", payload.get("blend_overlay_opacity", 65.0)), 65.0, min_val=0.0, max_val=100.0),
                    multi_line_lyric=bool(payload.get("multiLineLyric", payload.get("multi_line_lyric", False))),
                    text_style_preset=str(payload.get("textStylePreset", payload.get("text_style_preset", "clean_shadow")) or "clean_shadow"),
                    song_badge_enabled=bool(payload.get("songBadgeEnabled", payload.get("song_badge_enabled", False))),
                    song_badge_title=str(payload.get("songBadgeTitle", payload.get("song_badge_title", "")) or ""),
                    song_badge_artist=str(payload.get("songBadgeArtist", payload.get("song_badge_artist", "")) or ""),
                    song_badge_box=song_badge_box_raw if isinstance(song_badge_box_raw, dict) else None,
                )

                raw_extra = payload.get("extraAspectRatios", payload.get("batchRatios")) or []
                batch_ratios = [config.aspect_ratio]
                if isinstance(raw_extra, list):
                    for er in raw_extra:
                        er_s = str(er).strip()
                        if er_s in ASPECT_RATIOS and er_s not in batch_ratios:
                            batch_ratios.append(er_s)

                plan = compute_timeline(config)
                total_all = plan.total_frames * len(batch_ratios)
                enc_info = detect_best_video_encoder()
                job_id = uuid.uuid4().hex[:12]
                cancel_ev = threading.Event()
                with STATE.lock:
                    STATE.cancel_events[job_id] = cancel_ev
                    STATE.jobs[job_id] = {
                        "jobId": job_id,
                        "status": "queued",
                        "progress": 0.0,
                        "doneFrames": 0,
                        "totalFrames": total_all,
                        "etaSeconds": None,
                        "encoder": enc_info,
                        "duration": round(plan.total_duration, 3),
                        "outputName": out_name,
                        "outputUrl": None,
                        "outputs": [],
                        "error": None,
                    }

                t = threading.Thread(target=run_render_job, args=(job_id, config, batch_ratios), daemon=True)
                t.start()
                self._send_json({
                    "jobId": job_id,
                    "totalFrames": total_all,
                    "ratios": batch_ratios,
                    "duration": round(plan.total_duration, 3),
                    "encoder": enc_info,
                }, HTTPStatus.ACCEPTED)
                return

            if path.startswith("/api/jobs/") and path.endswith("/cancel"):
                job_id = path[len("/api/jobs/"):-len("/cancel")].strip("/")
                with STATE.lock:
                    ev = STATE.cancel_events.get(job_id)
                if not ev:
                    self._send_json({"error": "Không tìm thấy job."}, HTTPStatus.NOT_FOUND)
                    return
                ev.set()
                self._send_json({"ok": True})
                return

            self.send_error(HTTPStatus.NOT_FOUND)
        except Exception as exc:
            traceback.print_exc()
            self._send_json({"error": _format_exc_with_location(exc)}, HTTPStatus.BAD_REQUEST)

    def do_DELETE(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path.startswith("/api/outputs/"):
            fname = urllib.parse.unquote(path[len("/api/outputs/"):].strip("/"))
            target = os.path.abspath(os.path.join(OUTPUTS_DIR, os.path.basename(fname)))
            if os.path.isfile(target) and target.lower().endswith(".mp4"):
                os.remove(target)
                self._send_json({"ok": True})
                return
            self._send_json({"error": "Không tìm thấy file."}, HTTPStatus.NOT_FOUND)
            return
        self.send_error(HTTPStatus.NOT_FOUND)


class LocalVideoHTTPServer(ThreadingHTTPServer):
    # On Windows, SO_REUSEADDR allows multiple processes to bind the same port simultaneously.
    allow_reuse_address = os.name != "nt"


def create_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    ensure_dirs()
    return LocalVideoHTTPServer((host, port), VideoAppHandler)


def main() -> None:
    env_port_raw = (os.environ.get("PORT") or "").strip()
    default_host = (os.environ.get("HOST") or ("0.0.0.0" if env_port_raw else "127.0.0.1")).strip()
    try:
        default_port = int(env_port_raw) if env_port_raw else 8765
    except ValueError:
        default_port = 8765

    parser = argparse.ArgumentParser(description="Video Maker App HTTP server")
    parser.add_argument("--host", default=default_host)
    parser.add_argument("--port", type=int, default=default_port)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    # If default port is busy, fall back cleanly to an ephemeral port
    try:
        server = create_server(args.host, args.port)
    except OSError:
        server = create_server(args.host, 0)

    actual_port = server.server_address[1]
    display_host = "127.0.0.1" if args.host in ("0.0.0.0", "::") else args.host
    url = f"http://{display_host}:{actual_port}/"
    print(f"Video Maker App đang chạy tại: {url} (bind={args.host}:{actual_port})", flush=True)

    if not args.no_browser and not env_port_raw:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐang tắt server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
