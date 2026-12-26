"""Speech-to-Text lyric generation module for Video Maker Studio.

Supports:
- Auto-loading & saving API keys from `.env` files (`GEMINI_API_KEY`, `GOOGLE_API_KEY`, `OPENAI_API_KEY`).
- Gemini API via `/v1beta/interactions`:
  - `gemini-4-hydrogen` (multimodal audio + JSON schema structured lyric output, replaces deprecated `gemini-2.5-flash`).
  - `gemini-3.5-transcribe` (dedicated ASR with `timestamp_granularities: ["word"]` WordInfo annotations).
- OpenAI Whisper API (`whisper-1` with `response_format="verbose_json"` and `timestamp_granularities[]=["word","segment"]`).
- Normalizing outputs to the standard JSON Lyric Schema (`id`, `startTime`, `endTime`, `text`, `words`) + LRC export.
"""

from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import imageio_ffmpeg
import requests

APP_DIR = Path(__file__).resolve().parent
PARENT_DIR = APP_DIR.parent
DEFAULT_ENV_PATH = APP_DIR / ".env"

GEMINI_DEFAULT_MODEL = "gemini-4-hydrogen"
GEMINI_FALLBACK_MODELS = ["gemini-4-hydrogen", "gemini-3.8-flash", "gemini-flash-latest"]
GEMINI_TRANSCRIBE_MODEL = "gemini-3.5-transcribe"
OPENAI_WHISPER_MODEL = "whisper-1"
TRANSIENT_HTTP_STATUSES = {429, 500, 502, 503, 504}

GEMINI_INTERACTIONS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
OPENAI_TRANSCRIPTIONS_URL = "https://api.openai.com/v1/audio/transcriptions"


def _strip_quotes(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
        return val[1:-1]
    return val


def parse_env_file(env_path: Path) -> Dict[str, str]:
    """Parse key=value pairs from a .env file without external dependencies."""
    if not env_path.exists() or not env_path.is_file():
        return {}
    result: Dict[str, str] = {}
    try:
        content = env_path.read_text(encoding="utf-8")
    except OSError:
        return {}
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        if not key:
            continue
        # Strip inline comment if unquoted
        val_stripped = val.strip()
        if val_stripped and val_stripped[0] not in ('"', "'"):
            if " #" in val_stripped:
                val_stripped = val_stripped.split(" #", 1)[0].strip()
        result[key] = _strip_quotes(val_stripped)
    return result


def load_env_keys(env_paths: Optional[List[Path]] = None) -> Dict[str, str]:
    """Resolve API keys from process environment and .env files."""
    if env_paths is None:
        env_paths = [DEFAULT_ENV_PATH, PARENT_DIR / ".env"]

    merged: Dict[str, str] = {}
    # Read parent .env first, then app-local .env overrides
    for path in reversed(env_paths):
        merged.update(parse_env_file(path))

    # Process environment overrides .env
    for key in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "STT_PROVIDER"):
        env_val = os.environ.get(key)
        if env_val:
            merged[key] = env_val.strip()

    gemini_key = merged.get("GEMINI_API_KEY") or merged.get("GOOGLE_API_KEY") or ""
    openai_key = merged.get("OPENAI_API_KEY") or ""
    default_provider = merged.get("STT_PROVIDER") or (
        "gemini" if gemini_key else ("openai" if openai_key else "gemini")
    )
    return {
        "GEMINI_API_KEY": gemini_key,
        "OPENAI_API_KEY": openai_key,
        "STT_PROVIDER": default_provider,
    }


def save_env_keys(updates: Dict[str, Optional[str]], env_path: Path = DEFAULT_ENV_PATH) -> Path:
    """Safely update or insert keys in `.env` preserving unrelated comments/lines."""
    env_path.parent.mkdir(parents=True, exist_ok=True)
    lines: List[str] = []
    if env_path.exists():
        lines = env_path.read_text(encoding="utf-8").splitlines()

    remaining = {k: v for k, v in updates.items() if v is not None}
    new_lines: List[str] = []

    for line in lines:
        stripped = line.strip()
        matched_key = None
        if stripped and not stripped.startswith("#") and "=" in stripped:
            candidate = stripped.split("=", 1)[0].strip()
            if candidate.startswith("export "):
                candidate = candidate[7:].strip()
            if candidate in remaining:
                matched_key = candidate
        if matched_key is not None:
            val = (remaining.pop(matched_key) or "").strip()
            if val:
                new_lines.append(f'{matched_key}="{val}"')
            # Empty string deletes the key line
        else:
            new_lines.append(line)

    for key, val in remaining.items():
        clean_val = (val or "").strip()
        if clean_val:
            new_lines.append(f'{key}="{clean_val}"')

    env_path.write_text("\n".join(new_lines) + ("\n" if new_lines else ""), encoding="utf-8")
    return env_path


def get_ai_config_status() -> Dict[str, Any]:
    """Return safe configuration status without leaking secret API keys."""
    keys = load_env_keys()
    has_gemini = bool(keys["GEMINI_API_KEY"])
    has_openai = bool(keys["OPENAI_API_KEY"])
    return {
        "hasGeminiKey": has_gemini,
        "hasOpenAIKey": has_openai,
        "defaultProvider": keys["STT_PROVIDER"],
        "envPath": str(DEFAULT_ENV_PATH),
        "models": {
            "gemini": GEMINI_DEFAULT_MODEL,
            "gemini_transcribe": GEMINI_TRANSCRIBE_MODEL,
            "openai": OPENAI_WHISPER_MODEL,
        },
    }


def _parse_duration_sec(val: Any, default: float = 0.0) -> float:
    """Parse duration in seconds from float/int or Google duration strings like '1.25s'."""
    if val is None:
        return default
    if isinstance(val, (int, float)):
        return max(0.0, float(val))
    s = str(val).strip()
    if not s:
        return default
    if s.endswith("s"):
        s = s[:-1].strip()
    # Support MM:SS.xx or HH:MM:SS.xx
    if ":" in s:
        parts = s.split(":")
        try:
            if len(parts) == 2:
                return max(0.0, float(parts[0]) * 60.0 + float(parts[1]))
            if len(parts) == 3:
                return max(0.0, float(parts[0]) * 3600.0 + float(parts[1]) * 60.0 + float(parts[2]))
        except ValueError:
            return default
    try:
        return max(0.0, float(s))
    except ValueError:
        return default


def _build_uniform_words(text: str, start_t: float, end_t: float) -> List[Dict[str, Any]]:
    tokens = [w for w in str(text).strip().split() if w]
    if not tokens:
        return []
    dur = max(0.2, end_t - start_t)
    step = dur / len(tokens)
    words: List[Dict[str, Any]] = []
    for idx, tok in enumerate(tokens):
        ws = round(start_t + idx * step, 3)
        we = round(start_t + (idx + 1) * step, 3)
        words.append({"word": tok, "start": ws, "end": max(ws + 0.05, we)})
    return words


def normalize_lyric_segments(raw_segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Normalize arbitrary STT segments into the strict JSON Lyric Schema:
    [{id, startTime, endTime, text, words: [{word, start, end}]}].
    """
    normalized: List[Dict[str, Any]] = []
    for item in raw_segments or []:
        if not isinstance(item, dict):
            continue
        text = re.sub(r"\s+", " ", str(item.get("text", "")).strip())
        if not text:
            continue

        start_t = _parse_duration_sec(item.get("startTime", item.get("start")), 0.0)
        end_t = _parse_duration_sec(item.get("endTime", item.get("end")), start_t + 2.5)
        if end_t <= start_t:
            end_t = start_t + 0.4

        raw_words = item.get("words")
        norm_words: List[Dict[str, Any]] = []
        if isinstance(raw_words, list) and raw_words:
            prev_end = start_t
            for w in raw_words:
                if not isinstance(w, dict):
                    continue
                word_txt = str(w.get("word", w.get("text", ""))).strip()
                if not word_txt:
                    continue
                ws = _parse_duration_sec(
                    w.get("start", w.get("startTime", w.get("start_offset"))),
                    prev_end,
                )
                we = _parse_duration_sec(
                    w.get("end", w.get("endTime", w.get("end_offset"))),
                    ws + 0.25,
                )
                ws = max(0.0, ws)
                we = max(ws + 0.04, we)
                norm_words.append(
                    {
                        "word": word_txt,
                        "start": round(ws, 3),
                        "end": round(we, 3),
                    }
                )
                prev_end = we

        if not norm_words:
            norm_words = _build_uniform_words(text, start_t, end_t)
        else:
            start_t = min(start_t, norm_words[0]["start"])
            end_t = max(end_t, norm_words[-1]["end"])

        normalized.append(
            {
                "id": len(normalized) + 1,
                "startTime": round(start_t, 3),
                "endTime": round(end_t, 3),
                "text": text,
                "words": norm_words,
            }
        )

    # Sort chronologically and reassign sequential IDs
    normalized.sort(key=lambda seg: (seg["startTime"], seg["endTime"]))
    for idx, seg in enumerate(normalized, start=1):
        seg["id"] = idx
    return normalized


def group_words_into_segments(
    words: List[Dict[str, Any]],
    max_words_per_line: int = 8,
    pause_gap_sec: float = 0.65,
) -> List[Dict[str, Any]]:
    """Group a flat stream of word timestamps into natural lyric lines."""
    clean_words: List[Dict[str, Any]] = []
    for w in words or []:
        if not isinstance(w, dict):
            continue
        txt = str(w.get("word", w.get("text", ""))).strip()
        if not txt:
            continue
        ws = _parse_duration_sec(w.get("start", w.get("start_offset")), 0.0)
        we = _parse_duration_sec(w.get("end", w.get("end_offset")), ws + 0.25)
        we = max(ws + 0.04, we)
        clean_words.append({"word": txt, "start": round(ws, 3), "end": round(we, 3)})

    if not clean_words:
        return []

    groups: List[List[Dict[str, Any]]] = []
    current: List[Dict[str, Any]] = []
    for w in clean_words:
        if current:
            prev = current[-1]
            gap = w["start"] - prev["end"]
            ends_sentence = prev["word"][-1:] in (".", "!", "?", "\n")
            if gap >= pause_gap_sec or len(current) >= max_words_per_line or ends_sentence:
                groups.append(current)
                current = []
        current.append(w)
    if current:
        groups.append(current)

    segments: List[Dict[str, Any]] = []
    for idx, grp in enumerate(groups, start=1):
        segments.append(
            {
                "id": idx,
                "startTime": grp[0]["start"],
                "endTime": grp[-1]["end"],
                "text": " ".join(x["word"] for x in grp),
                "words": grp,
            }
        )
    return normalize_lyric_segments(segments)


def segments_to_lrc(segments: List[Dict[str, Any]]) -> str:
    """Convert normalized lyric segments into LRC format text."""
    lines: List[str] = []
    for seg in segments:
        t = max(0.0, float(seg.get("startTime", seg.get("start", 0.0))))
        mins = int(t // 60)
        secs = t - mins * 60
        txt = str(seg.get("text", "")).strip()
        if txt:
            lines.append(f"[{mins:02d}:{secs:05.2f}] {txt}")
    return "\n".join(lines)


def _guess_audio_mime(path: Path) -> str:
    ext = path.suffix.lower()
    return {
        ".mp3": "audio/mp3",
        ".wav": "audio/wav",
        ".m4a": "audio/m4a",
        ".aac": "audio/aac",
        ".ogg": "audio/ogg",
        ".flac": "audio/flac",
        ".webm": "audio/webm",
        ".opus": "audio/opus",
    }.get(ext, "audio/mp3")


def prepare_compact_audio(
    audio_path: Path,
    max_inline_bytes: int = 2 * 1024 * 1024,
    start_sec: Optional[float] = None,
    end_sec: Optional[float] = None,
) -> Tuple[Path, str, bool]:
    """Always transcode audio > 2MB (or non-mp3) into lightweight 16kHz mono 48kbps MP3 for fast AI STT."""
    mime = _guess_audio_mime(audio_path)
    ext = audio_path.suffix.lower()
    size = audio_path.stat().st_size if audio_path.exists() else 0
    has_trim = start_sec is not None and end_sec is not None and float(end_sec) > float(start_sec) + 0.2

    # Chỉ giữ nguyên nếu đã là file .mp3 siêu nhẹ (< 2MB) và không cắt đoạn
    if not has_trim and ext == ".mp3" and 0 < size <= max_inline_bytes:
        return audio_path, mime, False

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
    tmp.close()
    tmp_path = Path(tmp.name)

    cmd = [ffmpeg_exe, "-y"]
    if has_trim:
        st = max(0.0, float(start_sec))
        dur = max(0.5, float(end_sec) - st)
        cmd.extend(["-ss", f"{st:.3f}"])
    cmd.extend(["-i", str(audio_path)])
    if has_trim:
        cmd.extend(["-t", f"{dur:.3f}"])
    cmd.extend([
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-b:a", "48k",
        str(tmp_path),
    ])
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if proc.returncode != 0 or not tmp_path.exists() or tmp_path.stat().st_size == 0:
        tmp_path.unlink(missing_ok=True)
        return audio_path, mime, False

    return tmp_path, "audio/mp3", True


def _extract_gemini_text_and_annotations(resp_json: Dict[str, Any]) -> Tuple[str, List[Dict[str, Any]]]:
    """Extract text content and WordInfo annotations from Gemini Interactions API response."""
    texts: List[str] = []
    word_infos: List[Dict[str, Any]] = []

    def _collect_blocks(blocks: Any) -> None:
        if isinstance(blocks, str):
            texts.append(blocks)
            return
        if not isinstance(blocks, list):
            return
        for block in blocks:
            if isinstance(block, dict):
                if block.get("type") == "text" or "text" in block:
                    t = block.get("text")
                    if isinstance(t, str) and t:
                        texts.append(t)
                anns = block.get("annotations")
                if isinstance(anns, list):
                    for ann in anns:
                        if isinstance(ann, dict) and (
                            ann.get("type") == "word_info" or "start_offset" in ann
                        ):
                            word_infos.append(ann)

    # Interactions REST API uses `steps` (and sometimes `outputs` in older previews)
    for step in resp_json.get("steps", []) or []:
        if isinstance(step, dict) and step.get("type") in ("model_output", None):
            _collect_blocks(step.get("content"))
    if not texts and not word_infos:
        _collect_blocks(resp_json.get("outputs"))

    return "\n".join(texts).strip(), word_infos


def _extract_json_array_or_object(raw_text: str) -> Any:
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def _post_gemini_with_retry(
    headers: Dict[str, str],
    payload: Dict[str, Any],
    max_attempts: int = 2,
    read_timeout: int = 90,
) -> requests.Response:
    """POST to Gemini Interactions API with short backoff on transient 429/503 spikes."""
    last_resp: Optional[requests.Response] = None
    for attempt in range(max_attempts):
        try:
            resp = requests.post(
                GEMINI_INTERACTIONS_URL,
                headers=headers,
                json=payload,
                timeout=(15, read_timeout),
            )
        except requests.exceptions.Timeout as exc:
            raise RuntimeError(
                "Kết nối tới Google Gemini quá thời gian chờ (Timeout). "
                "Nếu bài nhạc quá dài (>10 phút), hãy chọn đoạn nhạc ngắn hơn hoặc thử lại sau vài giây."
            ) from exc
        last_resp = resp
        if resp.status_code not in TRANSIENT_HTTP_STATUSES:
            return resp
        if attempt + 1 < max_attempts:
            time.sleep(0.8 * (attempt + 1))
    assert last_resp is not None
    return last_resp


def transcribe_with_gemini(
    audio_path: Path,
    api_key: str,
    model: str = GEMINI_DEFAULT_MODEL,
    language: str = "auto",
    start_sec: Optional[float] = None,
    end_sec: Optional[float] = None,
) -> Tuple[List[Dict[str, Any]], str]:
    """Transcribe audio into timestamped lyric segments + words using Gemini Interactions API v1beta.
    Automatically retries transient 429/503 errors and falls back across capable models.
    """
    if not api_key:
        raise ValueError("Thiếu GEMINI_API_KEY. Vui lòng nhập API key hoặc cấu hình trong file .env.")

    prepared_path, mime_type, is_temp = prepare_compact_audio(audio_path, start_sec=start_sec, end_sec=end_sec)
    try:
        audio_b64 = base64.b64encode(prepared_path.read_bytes()).decode("ascii")
        headers = {
            "x-goog-api-key": api_key,
            "Content-Type": "application/json",
            "API-Revision": "2026-05-20",
        }

        def _call_asr_model(attempts: int = 2, read_timeout: int = 110) -> Tuple[List[Dict[str, Any]], str]:
            tx_mode: Dict[str, Any] = {
                "type": "verbatim",
                "timestamp_granularities": ["word"],
            }
            tx_config: Dict[str, Any] = {"mode": tx_mode}
            if language and language != "auto":
                tx_config["language_codes"] = [language]

            payload = {
                "model": f"models/{GEMINI_TRANSCRIBE_MODEL}",
                "input": [
                    {
                        "type": "audio",
                        "data": audio_b64,
                        "mime_type": mime_type,
                    }
                ],
                "generation_config": {
                    "transcription_config": tx_config,
                },
            }
            resp = _post_gemini_with_retry(headers, payload, max_attempts=attempts, read_timeout=read_timeout)
            if resp.status_code >= 400:
                raise RuntimeError(f"Gemini Transcribe lỗi ({resp.status_code}): {resp.text[:400]}")

            data = resp.json()
            text, word_infos = _extract_gemini_text_and_annotations(data)
            if word_infos:
                segments = group_words_into_segments(word_infos)
            elif text:
                segments = normalize_lyric_segments(
                    [{"id": 1, "startTime": 0.0, "endTime": 4.0, "text": line} for line in text.splitlines() if line.strip()]
                )
            else:
                segments = []
            return segments, GEMINI_TRANSCRIBE_MODEL

        def _call_multimodal_model(model_name: str, attempts: int = 1, read_timeout: int = 55) -> Tuple[List[Dict[str, Any]], str]:
            lang_hint = (
                "Ưu tiên nhận diện chính xác lời tiếng Việt có dấu hoặc tiếng Anh theo đúng âm thanh."
                if language in ("auto", "vi")
                else f"Ngôn ngữ chính của âm thanh: {language}."
            )
            prompt = (
                "Hãy nghe kỹ toàn bộ file âm thanh / bài hát này và chép lại lời bài hát / lời thoại chính xác từng câu "
                "cùng mốc thời gian chính xác theo giây (startTime, endTime) và mốc từng từ (words: word, start, end).\n"
                f"{lang_hint}\n"
                "Quy tắc:\n"
                "- Chia thành các câu ngắn tự nhiên (khoảng 4-9 từ mỗi câu).\n"
                "- Mốc thời gian tính bằng giây dạng số thực (ví dụ 1.25), tăng dần liên tục và khớp âm thanh.\n"
                "- Nếu đoạn nhạc dạo không có lời thì bỏ qua, chỉ ghi các câu có hát hoặc nói.\n"
                "- Với mỗi câu, cung cấp mảng words chứa từng từ và start, end của từ đó."
            )

            lyric_schema = {
                "type": "object",
                "properties": {
                    "segments": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "integer"},
                                "startTime": {"type": "number"},
                                "endTime": {"type": "number"},
                                "text": {"type": "string"},
                                "words": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "word": {"type": "string"},
                                            "start": {"type": "number"},
                                            "end": {"type": "number"},
                                        },
                                        "required": ["word", "start", "end"],
                                    },
                                },
                            },
                            "required": ["id", "startTime", "endTime", "text", "words"],
                        },
                    }
                },
                "required": ["segments"],
            }

            payload = {
                "model": model_name,
                "input": [
                    {"type": "audio", "data": audio_b64, "mime_type": mime_type},
                    {"type": "text", "text": prompt},
                ],
                "response_format": {
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": lyric_schema,
                },
            }
            resp = _post_gemini_with_retry(headers, payload, max_attempts=attempts, read_timeout=read_timeout)
            if resp.status_code >= 400:
                raise RuntimeError(f"Gemini API lỗi ({resp.status_code}): {resp.text[:400]}")

            data = resp.json()
            raw_text, _ = _extract_gemini_text_and_annotations(data)
            if not raw_text:
                raise RuntimeError("Gemini không trả về nội dung văn bản.")

            parsed = _extract_json_array_or_object(raw_text)
            raw_segments = parsed.get("segments", []) if isinstance(parsed, dict) else parsed
            return normalize_lyric_segments(raw_segments), model_name

        # Build candidate chain: prioritize fast dedicated ASR right after primary so slow legacy fallbacks don't stall
        if model == GEMINI_TRANSCRIBE_MODEL:
            candidates = [GEMINI_TRANSCRIBE_MODEL, *GEMINI_FALLBACK_MODELS]
        else:
            candidates = [model, GEMINI_TRANSCRIBE_MODEL] + [
                m for m in GEMINI_FALLBACK_MODELS if m not in (model, GEMINI_TRANSCRIBE_MODEL)
            ]

        last_error: Optional[Exception] = None
        for idx, cand in enumerate(candidates):
            is_last = idx == len(candidates) - 1
            attempts = 2 if (cand == GEMINI_TRANSCRIBE_MODEL or is_last) else 1
            r_timeout = 110 if (cand == GEMINI_TRANSCRIBE_MODEL or is_last) else 55
            try:
                if cand == GEMINI_TRANSCRIBE_MODEL:
                    return _call_asr_model(attempts=attempts, read_timeout=r_timeout)
                return _call_multimodal_model(cand, attempts=attempts, read_timeout=r_timeout)
            except RuntimeError as exc:
                last_error = exc
                msg = str(exc)
                is_retryable = any(f"({code})" in msg for code in (*TRANSIENT_HTTP_STATUSES, 404)) or "(Timeout)" in msg
                if not is_retryable:
                    raise

        if last_error is not None:
            msg = str(last_error)
            if "(503)" in msg or "service_unavailable" in msg:
                raise RuntimeError(
                    "Máy chủ Gemini AI đang quá tải tạm thời (503) trên tất cả các model dự phòng. "
                    "Vui lòng đợi vài giây rồi bấm 'Tự động tạo Lyric bằng AI' lại."
                )
            raise last_error
        raise RuntimeError("Không thể kết nối tới Gemini API.")
    finally:
        if is_temp:
            prepared_path.unlink(missing_ok=True)


def transcribe_with_openai_whisper(
    audio_path: Path,
    api_key: str,
    language: str = "auto",
    start_sec: Optional[float] = None,
    end_sec: Optional[float] = None,
) -> Tuple[List[Dict[str, Any]], str]:
    """Transcribe audio with OpenAI Whisper API (`whisper-1`, `verbose_json`, word + segment timestamps)."""
    if not api_key:
        raise ValueError("Thiếu OPENAI_API_KEY. Vui lòng nhập API key hoặc cấu hình trong file .env.")

    prepared_path, mime_type, is_temp = prepare_compact_audio(
        audio_path, max_inline_bytes=22 * 1024 * 1024, start_sec=start_sec, end_sec=end_sec
    )
    try:
        headers = {"Authorization": f"Bearer {api_key}"}
        form_data: List[Tuple[str, str]] = [
            ("model", OPENAI_WHISPER_MODEL),
            ("response_format", "verbose_json"),
            ("timestamp_granularities[]", "word"),
            ("timestamp_granularities[]", "segment"),
        ]
        if language and language != "auto":
            form_data.append(("language", language))

        with open(prepared_path, "rb") as f:
            files = {"file": (prepared_path.name, f, mime_type)}
            resp = requests.post(
                OPENAI_TRANSCRIPTIONS_URL,
                headers=headers,
                data=form_data,
                files=files,
                timeout=180,
            )

        if resp.status_code >= 400:
            raise RuntimeError(f"OpenAI Whisper lỗi ({resp.status_code}): {resp.text[:400]}")

        data = resp.json()
        top_words = data.get("words") or []
        raw_segments = data.get("segments") or []

        if raw_segments:
            enriched_segments: List[Dict[str, Any]] = []
            for idx, seg in enumerate(raw_segments, start=1):
                st = _parse_duration_sec(seg.get("start"), 0.0)
                en = _parse_duration_sec(seg.get("end"), st + 2.0)
                txt = str(seg.get("text", "")).strip()
                if not txt:
                    continue
                seg_words = seg.get("words")
                if not seg_words and top_words:
                    seg_words = [
                        w
                        for w in top_words
                        if _parse_duration_sec(w.get("end"), 0.0) >= st - 0.08
                        and _parse_duration_sec(w.get("start"), 0.0) <= en + 0.08
                    ]
                enriched_segments.append(
                    {
                        "id": idx,
                        "startTime": st,
                        "endTime": en,
                        "text": txt,
                        "words": seg_words or [],
                    }
                )
            return normalize_lyric_segments(enriched_segments), OPENAI_WHISPER_MODEL

        if top_words:
            return group_words_into_segments(top_words), OPENAI_WHISPER_MODEL

        text = str(data.get("text", "")).strip()
        if text:
            return normalize_lyric_segments([{"id": 1, "startTime": 0.0, "endTime": 4.0, "text": text}]), OPENAI_WHISPER_MODEL
        return [], OPENAI_WHISPER_MODEL
    finally:
        if is_temp:
            prepared_path.unlink(missing_ok=True)


def transcribe_audio_file(
    audio_path: Path,
    provider: str = "auto",
    api_key: Optional[str] = None,
    language: str = "auto",
    start_sec: Optional[float] = None,
    end_sec: Optional[float] = None,
) -> Dict[str, Any]:
    """Unified Speech-to-Text entry point resolving `.env` keys, calling Gemini/Whisper, and returning standard schema."""
    if not audio_path.exists():
        raise FileNotFoundError(f"Không tìm thấy file âm thanh: {audio_path}")

    env_keys = load_env_keys()
    chosen = (provider or "auto").strip().lower()
    inline_key = (api_key or "").strip()

    if chosen == "auto":
        if inline_key:
            # Guess provider from key prefix if possible
            chosen = "openai" if inline_key.startswith("sk-") else "gemini"
        elif env_keys["GEMINI_API_KEY"]:
            chosen = "gemini"
        elif env_keys["OPENAI_API_KEY"]:
            chosen = "openai"
        else:
            chosen = "gemini"

    if chosen in ("openai", "whisper"):
        key = inline_key or env_keys["OPENAI_API_KEY"]
        segments, used_model = transcribe_with_openai_whisper(
            audio_path, key, language=language, start_sec=start_sec, end_sec=end_sec
        )
        used_provider = "openai"
    elif chosen == "gemini_transcribe":
        key = inline_key or env_keys["GEMINI_API_KEY"]
        segments, used_model = transcribe_with_gemini(
            audio_path, key, model=GEMINI_TRANSCRIBE_MODEL, language=language, start_sec=start_sec, end_sec=end_sec
        )
        used_provider = "gemini_transcribe"
    else:
        key = inline_key or env_keys["GEMINI_API_KEY"]
        segments, used_model = transcribe_with_gemini(
            audio_path, key, model=GEMINI_DEFAULT_MODEL, language=language, start_sec=start_sec, end_sec=end_sec
        )
        used_provider = "gemini"

    return {
        "provider": used_provider,
        "model": used_model,
        "segments": segments,
        "lrcText": segments_to_lrc(segments),
        "segmentCount": len(segments),
        "clipStartSec": float(start_sec) if start_sec is not None else 0.0,
        "clipEndSec": float(end_sec) if end_sec is not None else None,
    }
