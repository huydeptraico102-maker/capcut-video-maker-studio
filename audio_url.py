"""Extract and normalize audio from direct media URLs or video platforms (YouTube, TikTok, SoundCloud, etc.)."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import uuid
from typing import Any, Dict, List, Optional

import imageio_ffmpeg
import numpy as np
import requests

DIRECT_MEDIA_EXTS = {
    ".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".opus", ".webm",
    ".mp4", ".mov", ".mkv", ".avi", ".flv", ".m4v",
}

PLATFORM_DOMAINS = (
    "youtube.com", "youtu.be", "music.youtube.com",
    "tiktok.com", "vm.tiktok.com", "vt.tiktok.com",
    "soundcloud.com", "on.soundcloud.com",
    "facebook.com", "fb.watch", "instagram.com",
    "vimeo.com", "dailymotion.com", "bilibili.com", "twitch.tv",
    "twitter.com", "x.com",
)


def validate_audio_url(raw_url: str) -> str:
    """Validate and normalize an HTTP/HTTPS media URL."""
    url = (raw_url or "").strip()
    if not url:
        raise ValueError("Vui lòng nhập đường dẫn (URL) nhạc hoặc video.")
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        raise ValueError("Đường dẫn URL không hợp lệ. URL phải bắt đầu bằng http:// hoặc https://.")
    return url


def _sanitize_label(text: str, fallback: str = "audio_from_url") -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', " ", (text or "").strip())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return (cleaned[:90] or fallback)


def _is_platform_domain(url: str) -> bool:
    host = urllib.parse.urlparse(url).netloc.lower().split(":")[0]
    return any(host == d or host.endswith("." + d) for d in PLATFORM_DOMAINS)


def _is_direct_media_path(url: str) -> bool:
    path = urllib.parse.urlparse(url).path.lower()
    _, ext = os.path.splitext(path)
    return ext in DIRECT_MEDIA_EXTS


def _convert_file_to_mp3(src_path: str, out_mp3_path: str) -> None:
    """Use ffmpeg to normalize/extract audio stream from any local media file into .mp3."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg_exe,
        "-y",
        "-i", src_path,
        "-vn",
        "-map", "0:a:0",
        "-c:a", "libmp3lame",
        "-q:a", "2",
        out_mp3_path,
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0 or not os.path.isfile(out_mp3_path) or os.path.getsize(out_mp3_path) < 256:
        if os.path.exists(out_mp3_path):
            os.remove(out_mp3_path)
        raise ValueError("File từ đường dẫn không chứa âm thanh hoặc định dạng không hỗ trợ.")


def _resolve_ytdlp_cmd() -> Optional[List[str]]:
    """Find available yt-dlp executable or Python module."""
    exe = shutil.which("yt-dlp")
    if exe:
        return [exe]
    try:
        import yt_dlp  # noqa: F401
        return [sys.executable, "-m", "yt_dlp"]
    except ImportError:
        return None


def _translate_ytdlp_error(stderr_text: str) -> str:
    low = (stderr_text or "").lower()
    if any(k in low for k in ("private video", "this video is private", "members-only", "login", "sign in", "cookies")):
        return "Video đang ở chế độ riêng tư hoặc yêu cầu đăng nhập nên không thể tách âm thanh."
    if any(k in low for k in ("video unavailable", "not available", "removed", "deleted", "404", "does not exist")):
        return "Video không tồn tại, đã bị xóa hoặc bị chặn ở khu vực này."
    if "unsupported url" in low:
        return "Đường dẫn URL không được hỗ trợ hoặc không chứa video/âm thanh."
    if "no video formats" in low or "requested format" in low:
        return "Không tìm thấy luồng âm thanh khả dụng ở đường dẫn này."
    first_line = next((ln.strip() for ln in (stderr_text or "").splitlines() if "ERROR:" in ln), "")
    if first_line:
        return f"Không thể lấy âm thanh từ link: {first_line[:220]}"
    return "Không thể tải hoặc tách âm thanh từ đường dẫn đã nhập."


def _download_direct_media(url: str, tmp_dir: str, out_mp3_path: str) -> str:
    """Download a direct audio/video URL and convert to MP3. Returns display stem."""
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) VideoMakerStudio/1.0"}
    resp = requests.get(url, headers=headers, stream=True, timeout=60, allow_redirects=True)
    if resp.status_code >= 400:
        raise ValueError(f"Không tải được file từ link (HTTP {resp.status_code}).")

    content_type = (resp.headers.get("Content-Type") or "").split(";")[0].strip().lower()
    if content_type.startswith("text/html"):
        raise ValueError("URL_IS_HTML_PAGE")

    parsed_path = urllib.parse.urlparse(resp.url or url).path
    raw_name = urllib.parse.unquote(os.path.basename(parsed_path)) or "audio_url"
    stem, ext = os.path.splitext(raw_name)
    if not ext:
        ext = {
            "audio/mpeg": ".mp3",
            "audio/mp3": ".mp3",
            "audio/wav": ".wav",
            "audio/x-wav": ".wav",
            "audio/mp4": ".m4a",
            "audio/m4a": ".m4a",
            "audio/ogg": ".ogg",
            "audio/webm": ".webm",
            "video/mp4": ".mp4",
            "video/webm": ".webm",
        }.get(content_type, ".bin")

    tmp_raw = os.path.join(tmp_dir, f"download{ext.lower()}")
    max_bytes = 250 * 1024 * 1024
    written = 0
    with open(tmp_raw, "wb") as f:
        for chunk in resp.iter_content(chunk_size=64 * 1024):
            if not chunk:
                continue
            written += len(chunk)
            if written > max_bytes:
                raise ValueError("File từ đường dẫn vượt quá giới hạn 250MB.")
            f.write(chunk)

    if written < 128:
        raise ValueError("File tải về từ đường dẫn rỗng hoặc không hợp lệ.")

    _convert_file_to_mp3(tmp_raw, out_mp3_path)
    return _sanitize_label(stem, "audio_url")


def _extract_with_ytdlp(url: str, tmp_dir: str, out_mp3_path: str) -> str:
    """Use yt-dlp + ffmpeg `-x --audio-format mp3` to extract audio from platform URLs."""
    ytdlp_cmd = _resolve_ytdlp_cmd()
    if not ytdlp_cmd:
        raise RuntimeError(
            "Hệ thống chưa cài đặt yt-dlp. Vui lòng cài đặt bằng lệnh: pip install -U yt-dlp"
        )

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    # Copy/point ffmpeg so yt-dlp detects binary named `ffmpeg.exe` when bundled exe has versioned name
    ffmpeg_bin = os.path.join(tmp_dir, "ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    if os.path.basename(ffmpeg_exe).lower() not in ("ffmpeg.exe", "ffmpeg"):
        try:
            shutil.copy2(ffmpeg_exe, ffmpeg_bin)
            ffmpeg_loc = tmp_dir
        except OSError:
            ffmpeg_loc = os.path.dirname(ffmpeg_exe)
    else:
        ffmpeg_loc = os.path.dirname(ffmpeg_exe)

    out_tmpl = os.path.join(tmp_dir, "%(title).75s [%(id)s].%(ext)s")
    cmd = [
        *ytdlp_cmd,
        "--no-playlist",
        "--no-warnings",
        "--ffmpeg-location", ffmpeg_loc,
        "-x",
        "--audio-format", "mp3",
        "--audio-quality", "2",
        "-o", out_tmpl,
        url,
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=180)
    if proc.returncode != 0:
        raise ValueError(_translate_ytdlp_error(proc.stderr or proc.stdout))

    mp3_candidates = [
        os.path.join(tmp_dir, fname)
        for fname in os.listdir(tmp_dir)
        if fname.lower().endswith(".mp3")
    ]
    if not mp3_candidates:
        raise ValueError("yt-dlp không tạo được file MP3 từ đường dẫn này.")

    mp3_candidates.sort(key=lambda p: os.path.getsize(p), reverse=True)
    chosen = mp3_candidates[0]
    shutil.move(chosen, out_mp3_path)

    raw_stem = os.path.splitext(os.path.basename(chosen))[0]
    return _sanitize_label(raw_stem, "platform_audio")


def extract_audio_from_url(raw_url: str, dest_dir: str) -> Dict[str, Any]:
    """Download & extract MP3 audio from either a direct media URL or a platform URL via yt-dlp."""
    url = validate_audio_url(raw_url)
    os.makedirs(dest_dir, exist_ok=True)

    audio_id = f"{uuid.uuid4().hex[:12]}.mp3"
    final_path = os.path.join(dest_dir, audio_id)

    with tempfile.TemporaryDirectory(prefix="vm_url_", dir=dest_dir) as tmp_dir:
        source_type = "url_platform"
        display_stem = "audio_from_url"

        if not _is_platform_domain(url) and _is_direct_media_path(url):
            try:
                display_stem = _download_direct_media(url, tmp_dir, final_path)
                source_type = "url_direct"
            except ValueError as exc:
                if str(exc) != "URL_IS_HTML_PAGE":
                    raise
                display_stem = _extract_with_ytdlp(url, tmp_dir, final_path)
                source_type = "url_platform"
        elif _is_platform_domain(url):
            display_stem = _extract_with_ytdlp(url, tmp_dir, final_path)
            source_type = "url_platform"
        else:
            # Unknown URL without explicit extension: probe direct stream first, fallback to yt-dlp if HTML page
            try:
                display_stem = _download_direct_media(url, tmp_dir, final_path)
                source_type = "url_direct"
            except ValueError as exc:
                if str(exc) != "URL_IS_HTML_PAGE":
                    raise
                display_stem = _extract_with_ytdlp(url, tmp_dir, final_path)
                source_type = "url_platform"

    if not os.path.isfile(final_path) or os.path.getsize(final_path) < 256:
        raise ValueError("Không thể tạo file âm thanh hợp lệ từ đường dẫn này.")

    wf = compute_audio_waveform(final_path)
    return {
        "id": audio_id,
        "name": f"{display_stem}.mp3",
        "sourceType": source_type,
        "sourceUrl": url,
        "url": f"/api/files/audio/{urllib.parse.quote(audio_id)}",
        "path": final_path,
        "duration": wf["duration"],
        "peaks": wf["peaks"],
    }


def compute_audio_waveform(audio_path: str, num_bars: int = 120) -> Dict[str, Any]:
    """Compute duration (sec) and normalized waveform amplitude bars [0..1] via ffmpeg PCM decode."""
    if not audio_path or not os.path.isfile(audio_path):
        return {"duration": 0.0, "peaks": [0.15] * num_bars}

    sample_rate = 2000
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-v", "error",
        "-i", audio_path,
        "-vn",
        "-ac", "1",
        "-ar", str(sample_rate),
        "-f", "s16le",
        "-",
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    raw = proc.stdout or b""
    n_samples = len(raw) // 2
    if n_samples <= 0:
        return {"duration": 0.0, "peaks": [0.15] * num_bars}

    samples = np.frombuffer(raw[: n_samples * 2], dtype=np.int16).astype(np.float32) / 32768.0
    duration = round(n_samples / float(sample_rate), 3)

    abs_s = np.abs(samples)
    peaks: List[float] = []
    for i in range(num_bars):
        i0 = int(i * n_samples / num_bars)
        i1 = int((i + 1) * n_samples / num_bars)
        if i1 <= i0:
            i1 = min(n_samples, i0 + 1)
        val = float(np.max(abs_s[i0:i1])) if i0 < n_samples else 0.0
        peaks.append(round(min(1.0, max(0.04, val)), 3))

    max_p = max(peaks) if peaks else 1.0
    if max_p > 0.05:
        peaks = [round(min(1.0, max(0.05, p / max_p)), 3) for p in peaks]
    return {"duration": duration, "peaks": peaks}


def analyze_audio_beats(
    audio_path: str,
    num_slides: int,
    start_sec: float = 0.0,
    end_sec: Optional[float] = None,
    transition_duration: float = 0.6,
    density: str = "normal",
) -> Dict[str, Any]:
    """Analyze audio onset energy & BPM via ffmpeg PCM + numpy to snap slide cuts to musical beats."""
    if not audio_path or not os.path.isfile(audio_path):
        raise FileNotFoundError("Không tìm thấy file âm thanh để phân tích nhịp.")

    n_slides = max(1, int(num_slides))
    st = max(0.0, float(start_sec))
    sr = 8000
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error"]
    if st > 0.0:
        cmd.extend(["-ss", f"{st:.3f}"])
    cmd.extend(["-i", audio_path])
    if end_sec is not None and float(end_sec) > st + 0.3:
        cmd.extend(["-t", f"{float(end_sec) - st:.3f}"])
    cmd.extend(["-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"])

    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    raw = proc.stdout or b""
    n_samples = len(raw) // 2
    if n_samples < sr // 4:
        raise ValueError("Đoạn âm thanh quá ngắn để phân tích nhịp.")

    samples = np.frombuffer(raw[: n_samples * 2], dtype=np.int16).astype(np.float32) / 32768.0
    clip_dur = round(n_samples / float(sr), 3)

    # 20ms hop = 50 Hz onset envelope
    hop = 160
    win = 320
    env_rate = sr / float(hop)  # 50.0 Hz
    n_frames = max(1, (n_samples - win) // hop + 1)
    energy = np.zeros(n_frames, dtype=np.float32)
    for fi in range(n_frames):
        seg = samples[fi * hop : fi * hop + win]
        energy[fi] = float(np.sqrt(np.mean(seg * seg) + 1e-12))

    # Local adaptive onset strength
    kernel_w = min(n_frames, 15)
    if kernel_w >= 3:
        local_avg = np.convolve(energy, np.ones(kernel_w, dtype=np.float32) / kernel_w, mode="same")
    else:
        local_avg = energy
    diff = np.maximum(0.0, np.diff(energy, prepend=energy[0]))
    onset = np.maximum(0.0, energy - local_avg) + 0.8 * diff
    if float(np.max(onset)) > 1e-6:
        onset = onset / float(np.max(onset))

    # Estimate BPM via autocorrelation (65..175 BPM -> lags 17..46 frames at 50 Hz)
    bpm = 120.0
    if n_frames > 60:
        min_lag = max(10, int(round(60.0 * env_rate / 175.0)))
        max_lag = min(n_frames // 2, int(round(60.0 * env_rate / 65.0)))
        if max_lag > min_lag:
            centered = onset - np.mean(onset)
            best_score = -1e9
            best_lag = min_lag
            for lag in range(min_lag, max_lag + 1):
                s = float(np.dot(centered[:-lag], centered[lag:]))
                if s > best_score:
                    best_score = s
                    best_lag = lag
            if best_score > 1e-4:
                bpm = round(60.0 * env_rate / float(best_lag), 1)

    # Peak-pick prominent beats
    thresh = float(np.mean(onset) + 0.45 * np.std(onset))
    min_gap_frames = max(6, int(round(0.32 * env_rate)))
    raw_beats: List[Tuple[float, float]] = []  # (time_sec, strength)
    last_f = -min_gap_frames
    for fi in range(1, n_frames - 1):
        val = float(onset[fi])
        if val >= thresh and val >= float(onset[fi - 1]) and val >= float(onset[fi + 1]):
            if fi - last_f >= min_gap_frames:
                raw_beats.append((round(fi / env_rate, 3), val))
                last_f = fi

    beat_times = [b[0] for b in raw_beats]
    beat_strengths = {b[0]: b[1] for b in raw_beats}

    # Estimate normalized low-frequency bass energy (< 220 Hz) and overall RMS energy
    bass_energy = 0.35
    avg_energy = float(np.clip(np.mean(energy) * 3.2, 0.0, 1.0)) if len(energy) else 0.35
    if n_samples >= 512:
        fft_win = 512
        fft_hop = 256
        freqs = np.fft.rfftfreq(fft_win, 1.0 / float(sr))
        bass_mask = (freqs >= 25.0) & (freqs <= 220.0)
        hann = np.hanning(fft_win).astype(np.float32)
        bass_ratios: List[float] = []
        bass_mags: List[float] = []
        step_chunks = max(1, (n_samples - fft_win) // fft_hop + 1)
        stride = max(1, step_chunks // 80)
        for ci in range(0, step_chunks, stride):
            chunk = samples[ci * fft_hop : ci * fft_hop + fft_win]
            if len(chunk) < fft_win:
                break
            spec = np.abs(np.fft.rfft(chunk * hann))
            tot_e = float(np.sum(spec * spec)) + 1e-9
            b_e = float(np.sum((spec[bass_mask]) ** 2))
            bass_ratios.append(b_e / tot_e)
            bass_mags.append(float(np.sqrt(b_e / max(1, int(np.sum(bass_mask))))))
        if bass_ratios and bass_mags:
            mean_ratio = float(np.mean(bass_ratios))
            p85_mag = float(np.percentile(bass_mags, 85))
            bass_energy = float(np.clip(0.55 * mean_ratio + 0.45 * min(1.0, p85_mag / 6.0), 0.0, 1.0))

    # Compute n_slides slots summing cleanly to clip_dur, snapping cuts to strongest nearby beats
    if n_slides == 1:
        cuts = [0.0, clip_dur]
    else:
        cuts = [0.0]
        base_step = clip_dur / float(n_slides)
        min_slot = max(0.55, min(1.0, base_step * 0.45))
        search_win = base_step * (0.48 if density == "energetic" else (0.35 if density == "chill" else 0.42))
        prev_cut = 0.0
        for i in range(1, n_slides):
            ideal = i * base_step
            lo = max(prev_cut + min_slot, ideal - search_win)
            hi = min(clip_dur - (n_slides - i) * min_slot, ideal + search_win)
            if hi < lo:
                chosen = min(clip_dur - (n_slides - i) * 0.4, prev_cut + min_slot)
            else:
                cands = [bt for bt in beat_times if lo <= bt <= hi]
                if cands:
                    # Prefer strong beat near ideal
                    chosen = max(
                        cands,
                        key=lambda bt: beat_strengths.get(bt, 0.5) - 0.15 * abs(bt - ideal) / max(0.1, search_win),
                    )
                else:
                    chosen = ideal
            chosen = round(max(prev_cut + 0.4, min(clip_dur - 0.4 * (n_slides - i), chosen)), 2)
            cuts.append(chosen)
            prev_cut = chosen
        cuts.append(round(clip_dur, 2))

    slots = [round(max(0.4, cuts[i + 1] - cuts[i]), 2) for i in range(n_slides)]

    # Suggest dynamic transitions & Ken Burns effects matched to density + beat strength
    d_mode = (density or "normal").strip().lower()
    if d_mode == "chill":
        tr_pool = ["cross_dissolve", "blur_dissolve", "cross_dissolve", "dip_to_black"]
        mot_pool = ["zoom_in_slow", "pan_left_to_right", "zoom_out_slow", "pan_right_to_left"]
    elif d_mode == "energetic":
        tr_pool = ["zoom_through_in", "flash_white", "slide_left", "zoom_through_out", "push_up"]
        mot_pool = ["zoom_in_rotate", "zoom_in_slow", "pan_left_to_right", "zoom_out_slow", "pan_bottom_to_top"]
    else:
        tr_pool = ["cross_dissolve", "slide_left", "zoom_through_in", "push_up", "blur_dissolve"]
        mot_pool = ["zoom_in_slow", "zoom_out_slow", "pan_left_to_right", "pan_right_to_left"]

    suggested_transitions = [tr_pool[i % len(tr_pool)] for i in range(max(0, n_slides - 1))]
    suggested_effects = [mot_pool[i % len(mot_pool)] for i in range(n_slides)]

    # Compensate per_slide durations for transition overlap so total output matches clip_dur!
    trans_d = max(0.0, float(transition_duration))
    slide_durations: List[float] = []
    for i in range(n_slides):
        if i < n_slides - 1:
            ov = min(trans_d, slots[i] / 3.0, slots[i + 1] / 3.0)
            slide_durations.append(round(slots[i] + ov, 2))
        else:
            slide_durations.append(round(slots[i], 2))

    return {
        "bpm": bpm,
        "bassEnergy": round(bass_energy, 3),
        "avgEnergy": round(avg_energy, 3),
        "clipDuration": clip_dur,
        "beatTimes": beat_times[:120],
        "cutTimes": cuts[1:-1],
        "slots": slots,
        "slideDurations": slide_durations,
        "suggestedEffects": suggested_effects,
        "suggestedTransitions": suggested_transitions,
        "density": d_mode,
    }
