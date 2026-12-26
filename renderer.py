"""Video slideshow rendering engine for Video Maker App."""

from __future__ import annotations

import json
import math
import os
import random
import re
import subprocess
import tempfile
import threading
from dataclasses import dataclass, field, replace
from typing import Any, Callable, Dict, List, Optional, Tuple

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageOps

from lyrics import (
    FONTS_DIR,
    GOOGLE_FONT_URLS,
    LYRIC_STYLES_BY_ID,
    TEXT_STYLE_PRESETS_LIST,
    LyricCue,
    LyricOverlayRenderer,
    build_ass_subtitle,
    ensure_font_downloaded,
    extract_font_family_name,
    find_active_lyric,
    normalize_box_dict,
    parse_lyrics,
)
from overlays import (
    BLEND_OVERLAYS_LIST,
    INTRO_OUTRO_LIST,
    PARTICLE_EFFECTS_LIST,
    THEMED_FRAMES_LIST,
    ParticleOverlayRenderer,
    ThemedFrameRenderer,
    VinylOverlayRenderer,
    apply_intro_outro,
    generate_blend_overlay_clip,
)

ASPECT_RATIOS: Dict[str, Tuple[int, int]] = {
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
    "1:1": (1080, 1080),
    "4:5": (1080, 1350),
    "21:9": (2520, 1080),
}

VIDEO_ENCODER_PRIORITY: List[Dict[str, Any]] = [
    {
        "codec": "h264_nvenc",
        "label": "🚀 GPU NVIDIA NVENC",
        "isGpu": True,
        "args": ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "23", "-pix_fmt", "yuv420p"],
    },
    {
        "codec": "h264_qsv",
        "label": "🚀 GPU Intel QuickSync",
        "isGpu": True,
        "args": ["-c:v", "h264_qsv", "-preset", "fast", "-global_quality", "23", "-pix_fmt", "yuv420p"],
    },
    {
        "codec": "h264_amf",
        "label": "🚀 GPU AMD AMF",
        "isGpu": True,
        "args": ["-c:v", "h264_amf", "-quality", "speed", "-rc", "cqp", "-qp_i", "23", "-qp_p", "23", "-pix_fmt", "yuv420p"],
    },
    {
        "codec": "libx264",
        "label": "⚡ CPU Fast (libx264)",
        "isGpu": False,
        "args": ["-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p"],
    },
]
_ENCODER_CACHE_LOCK = threading.Lock()
_CACHED_VIDEO_ENCODER: Optional[Dict[str, Any]] = None


def detect_best_video_encoder(
    ffmpeg_exe: Optional[str] = None,
    force_refresh: bool = False,
) -> Dict[str, Any]:
    """Detect & driver-test the fastest H.264 encoder (NVENC -> QSV -> AMF -> libx264 CPU fallback)."""
    global _CACHED_VIDEO_ENCODER
    with _ENCODER_CACHE_LOCK:
        if _CACHED_VIDEO_ENCODER is not None and not force_refresh and ffmpeg_exe is None:
            return dict(_CACHED_VIDEO_ENCODER)

        exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
        encoders_out = ""
        try:
            res_list = subprocess.run(
                [exe, "-hide_banner", "-encoders"],
                capture_output=True,
                text=True,
                timeout=6,
            )
            encoders_out = (res_list.stdout or "") + "\n" + (res_list.stderr or "")
        except Exception:
            encoders_out = ""

        fallback = dict(VIDEO_ENCODER_PRIORITY[-1])
        chosen: Optional[Dict[str, Any]] = None

        for prof in VIDEO_ENCODER_PRIORITY:
            codec = prof["codec"]
            if codec != "libx264" and codec not in encoders_out:
                continue
            try:
                test_cmd = [
                    exe, "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.1:r=24",
                    *prof["args"],
                    "-frames:v", "1", "-f", "null", "-",
                ]
                res_test = subprocess.run(test_cmd, capture_output=True, text=True, timeout=6)
                if res_test.returncode == 0:
                    chosen = {
                        "codec": codec,
                        "label": prof["label"],
                        "isGpu": bool(prof["isGpu"]),
                        "args": list(prof["args"]),
                        "tested": True,
                    }
                    break
            except Exception:
                continue

        if chosen is None:
            chosen = {
                "codec": fallback["codec"],
                "label": fallback["label"],
                "isGpu": False,
                "args": list(fallback["args"]),
                "tested": False,
            }

        if ffmpeg_exe is None:
            _CACHED_VIDEO_ENCODER = dict(chosen)
        return dict(chosen)


_PROGRESS_TIME_RE = re.compile(r"(\d+):(\d{2}):(\d{2}(?:\.\d+)?)")


def _parse_ffmpeg_progress_line(line: str) -> Optional[float]:
    """Parse seconds elapsed from an FFmpeg `-progress pipe:1` or stderr line (`out_time_us`, `out_time_ms`, `out_time`, `time=`)."""
    txt = (line or "").strip()
    if not txt:
        return None
    if txt.startswith("out_time_us=") or txt.startswith("out_time_ms="):
        _, _, raw_v = txt.partition("=")
        try:
            us_val = int(raw_v.strip())
            if us_val >= 0:
                return us_val / 1_000_000.0
        except ValueError:
            return None
    if txt.startswith("out_time=") or "time=" in txt:
        m = _PROGRESS_TIME_RE.search(txt)
        if m:
            try:
                return int(m.group(1)) * 3600.0 + int(m.group(2)) * 60.0 + float(m.group(3))
            except ValueError:
                return None
    return None

PHOTO_EFFECTS: Dict[str, Dict] = {
    "none": {
        "label": "Tĩnh (Không chuyển động)",
        "z0": 1.00, "z1": 1.00, "ang0": 0.0, "ang1": 0.0,
        "px0": 0.0, "px1": 0.0, "py0": 0.0, "py1": 0.0,
        "impact": 0.0, "pulse": 0.0, "sway": 0.0,
    },
    "zoom_in": {
        "label": "Phóng to dần",
        "z0": 1.00, "z1": 1.16, "ang0": 0.0, "ang1": 0.0,
        "px0": 0.0, "px1": 0.0, "py0": 0.0, "py1": 0.0,
        "impact": 0.0, "pulse": 0.0, "sway": 0.0,
    },
    "zoom_out": {
        "label": "Thu nhỏ dần",
        "z0": 1.16, "z1": 1.00, "ang0": 0.0, "ang1": 0.0,
        "px0": 0.0, "px1": 0.0, "py0": 0.0, "py1": 0.0,
        "impact": 0.0, "pulse": 0.0, "sway": 0.0,
    },
    "pan_left": {
        "label": "Lia sang trái",
        "z0": 1.10, "z1": 1.12, "ang0": 0.0, "ang1": 0.0,
        "px0": 0.75, "px1": -0.75, "py0": 0.0, "py1": 0.0,
        "impact": 0.0, "pulse": 0.0, "sway": 0.0,
    },
    "pan_right": {
        "label": "Lia sang phải",
        "z0": 1.10, "z1": 1.12, "ang0": 0.0, "ang1": 0.0,
        "px0": -0.75, "px1": 0.75, "py0": 0.0, "py1": 0.0,
        "impact": 0.0, "pulse": 0.0, "sway": 0.0,
    },
    "pan_up": {
        "label": "Lia lên trên",
        "z0": 1.10, "z1": 1.12, "ang0": 0.0, "ang1": 0.0,
        "px0": 0.0, "px1": 0.0, "py0": 0.75, "py1": -0.75,
        "impact": 0.0, "pulse": 0.0, "sway": 0.0,
    },
    "pan_down": {
        "label": "Lia xuống dưới",
        "z0": 1.10, "z1": 1.12, "ang0": 0.0, "ang1": 0.0,
        "px0": 0.0, "px1": 0.0, "py0": -0.75, "py1": 0.75,
        "impact": 0.0, "pulse": 0.0, "sway": 0.0,
    },
    "dynamic_tilt": {
        "label": "Zoom + Nghiêng mạnh mẽ",
        "z0": 1.03, "z1": 1.24, "ang0": -2.2, "ang1": 2.0,
        "px0": -0.55, "px1": 0.55, "py0": -0.25, "py1": 0.25,
        "impact": 0.07, "pulse": 0.015, "sway": 1.0,
    },
    "beat_pulse": {
        "label": "Nhịp đập (Pulse)",
        "z0": 1.03, "z1": 1.14, "ang0": -0.6, "ang1": 0.6,
        "px0": 0.0, "px1": 0.0, "py0": 0.0, "py1": 0.0,
        "impact": 0.05, "pulse": 0.025, "sway": 0.4,
    },
}

TRANSITIONS: Dict[str, str] = {
    "none": "Cắt thẳng (Không hiệu ứng)",
    "crossfade": "Mờ dần (Crossfade)",
    "slide_left": "Trượt sang trái",
    "slide_right": "Trượt sang phải",
    "slide_up": "Trượt lên trên",
    "slide_down": "Trượt xuống dưới",
    "whip_left": "Lướt nhanh trái (Motion Blur)",
    "whip_right": "Lướt nhanh phải (Motion Blur)",
    "zoom_in": "Phóng to chuyển cảnh",
    "zoom_out": "Thu nhỏ chuyển cảnh",
    "flash": "Chớp sáng chuyển cảnh",
    "spin": "Xoay nghiêng chuyển cảnh",
}

_MOTION_TRANSITIONS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "motion_transitions.json")
with open(_MOTION_TRANSITIONS_PATH, "r", encoding="utf-8") as _f:
    _MT_DATA = json.load(_f)

KEN_BURNS_LIST: List[Dict] = _MT_DATA["kenBurnsMotions"]
KEN_BURNS_BY_ID: Dict[str, Dict] = {item["id"]: item for item in KEN_BURNS_LIST}

TRANSITIONS_LIST: List[Dict] = _MT_DATA["transitions"]
TRANSITIONS_BY_ID: Dict[str, Dict] = {item["id"]: item for item in TRANSITIONS_LIST}

MOTION_ALIASES: Dict[str, str] = {
    "zoom_in": "zoom_in_slow",
    "zoom_out": "zoom_out_slow",
    "pan_left": "pan_right_to_left",
    "pan_right": "pan_left_to_right",
    "pan_up": "pan_bottom_to_top",
    "pan_down": "pan_bottom_to_top",
    "dynamic_tilt": "tilt_3d",
    "beat_pulse": "beat_bounce",
}

TRANSITION_ALIASES: Dict[str, str] = {
    "none": "cut_none",
    "crossfade": "cross_dissolve",
    "whip_left": "slide_left",
    "whip_right": "slide_right",
    "slide_up": "push_up",
    "slide_down": "push_up",
    "zoom_in": "zoom_through_in",
    "zoom_out": "zoom_through_out",
    "flash": "flash_white",
    "spin": "blur_dissolve",
    "smooth_left": "xfade_smooth_left",
    "smooth_right": "xfade_smooth_right",
    "smooth_up": "xfade_smooth_up",
    "horz_open": "xfade_horz_open",
    "vert_open": "xfade_vert_open",
    "pixelize": "xfade_pixelize",
    "radial": "xfade_radial",
    "circle_open": "xfade_circle_open",
    "diag_tl": "xfade_diag_tl",
    "dissolve": "xfade_dissolve",
}

ADVANCED_TRANSITIONS: Dict[str, str] = {
    "zoom_in": "zoomin",
    "flash_white": "fadewhite",
    "smooth_left": "smoothleft",
    "smooth_right": "smoothright",
    "smooth_up": "smoothup",
    "horz_open": "horzopen",
    "vert_open": "vertopen",
    "pixelize": "pixelize",
    "radial": "radial",
    "circle_open": "circleopen",
    "diag_tl": "diagtl",
    "dissolve": "dissolve",
}


def build_xfade_filter_chain(
    clip_durations: List[float],
    transition_type: str = "random_mix",
    trans_duration: float = 0.6,
) -> Tuple[str, str]:
    """Build an FFmpeg filter_complex xfade chain joining N clips without consecutive repeats."""
    num_clips = len(clip_durations)
    if num_clips == 0:
        return "", ""
    if num_clips == 1:
        return "[0:v]null[vout]", "[0:v]"

    filter_parts: List[str] = []
    min_clip = min(clip_durations)
    safe_trans = min(float(trans_duration), min_clip * 0.45)

    pool = list(ADVANCED_TRANSITIONS.values())
    last_used: Optional[str] = None

    current_stream = "[0:v]"
    cumulative_offset = clip_durations[0] - safe_trans

    for i in range(1, num_clips):
        next_stream = f"[{i}:v]"
        out_stream = "[vout]" if i == num_clips - 1 else f"[vt{i}]"

        if transition_type == "random_mix":
            choices = [t for t in pool if t != last_used]
            xfade_name = random.choice(choices)
            last_used = xfade_name
        else:
            xfade_name = ADVANCED_TRANSITIONS.get(transition_type, "fade")

        filter_parts.append(
            f"{current_stream}{next_stream}xfade=transition={xfade_name}:"
            f"duration={safe_trans:.3f}:offset={cumulative_offset:.3f}{out_stream}"
        )

        current_stream = out_stream
        if i < num_clips - 1:
            cumulative_offset += clip_durations[i] - safe_trans

    return ";".join(filter_parts), "[vout]"

_COLOR_FILTERS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "color_filters.json")
with open(_COLOR_FILTERS_PATH, "r", encoding="utf-8") as _f:
    COLOR_FILTERS_LIST: List[Dict[str, str]] = json.load(_f)

COLOR_FILTERS_BY_ID: Dict[str, Dict[str, str]] = {item["id"]: item for item in COLOR_FILTERS_LIST}
COLOR_FILTERS: Dict[str, str] = {item["id"]: item["name"] for item in COLOR_FILTERS_LIST}

_IMAGE_LAYOUTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "image_layouts.json")
with open(_IMAGE_LAYOUTS_PATH, "r", encoding="utf-8") as _f:
    IMAGE_LAYOUTS_LIST: List[Dict] = json.load(_f)

IMAGE_LAYOUTS_BY_ID: Dict[str, Dict] = {item["id"]: item for item in IMAGE_LAYOUTS_LIST}
LAYOUT_ALIASES: Dict[str, str] = {
    "blur_card": "blur_bg_rounded",
    "cover": "full_fill_crop",
}

PARTICLES_MODES: Dict[str, str] = {
    "none": "Không có",
    "bokeh": "Bokeh nhẹ (Chill)",
    "sparks": "Tia sáng bay (Sôi động)",
}

_WIN_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *{f"COM{i}" for i in range(1, 10)},
    *{f"LPT{i}" for i in range(1, 10)},
}


def _safe_finite_float(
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


def _sanitize_windows_filename(name: str, fallback: str = "output") -> str:
    base = os.path.basename(str(name or "").strip()) or fallback
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", base).strip(" .")
    stem, ext = os.path.splitext(safe)
    if stem.upper() in _WIN_RESERVED_NAMES:
        stem = f"_{stem}"
        safe = f"{stem}{ext}"
    return safe[:140].strip(" .") or fallback


def _sanitize_output_path(path: str) -> str:
    abs_p = os.path.abspath(os.path.normpath(str(path or "output.mp4")))
    parent = os.path.dirname(abs_p) or os.getcwd()
    fname = _sanitize_windows_filename(os.path.basename(abs_p), fallback="output.mp4")
    if not fname.lower().endswith(".mp4"):
        stem = os.path.splitext(fname)[0] or "output"
        fname = f"{stem}.mp4"
    return os.path.abspath(os.path.join(parent, fname))


def _normalize_abs_path(path: str) -> str:
    return os.path.abspath(os.path.normpath(str(path)))


_FILTER_SCRIPT_FLAGS_CACHE: Dict[str, Tuple[str, str]] = {}


def _get_filter_script_flags(ffmpeg_exe: str) -> Tuple[str, str]:
    """Return (filter_complex_script_flag, vf_script_flag) compatible with installed FFmpeg (supports FFmpeg 9 -/filter_complex and legacy -filter_complex_script)."""
    cached = _FILTER_SCRIPT_FLAGS_CACHE.get(ffmpeg_exe)
    if cached is not None:
        return cached
    flags = ("-/filter_complex", "-/filter:v")
    try:
        res = subprocess.run([ffmpeg_exe, "-hide_banner", "-h"], capture_output=True, text=True, timeout=5)
        txt = (res.stdout or "") + "\n" + (res.stderr or "")
        if "-filter_complex_script" in txt:
            flags = ("-filter_complex_script", "-filter_script:v")
    except Exception:
        pass
    _FILTER_SCRIPT_FLAGS_CACHE[ffmpeg_exe] = flags
    return flags


def _write_filter_script(filter_str: str) -> str:
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".txt", encoding="utf-8", delete=False)
    tmp.write(filter_str)
    script_path = os.path.abspath(tmp.name)
    tmp.close()
    return script_path


PRO_VFX_MODES: Dict[str, str] = {
    "none": "Không bật (Tắt)",
    "bass_zoom": "Bass Zoom (Phóng to đập theo Bass)",
    "heartbeat_pulse": "Double-Pulse (Nhịp tim đập đôi)",
    "bass_swing": "Bass Swing (Nghiêng lắc nhẹ ±1.8°)",
    "bass_glow": "Bass Glow (Bừng sáng ấm áp)",
    "dolly_punch": "Dolly Punch (Đẩy máy điện ảnh)",
    "chromatic_edge": "Chromatic Edge (Tách viền quang học)",
    "vignette_pump": "Vignette Pump (Co giãn viền tối)",
    "rgb_glitch": "RGB Glitch (Tách kênh màu RGB theo Bass)",
    "camera_shake": "Camera Shake (Rung máy cực căng)",
    "flash_strobe": "Flash Strobe (Chớp sáng Sân khấu / Club)",
    "bass_combo": "Pro Combo (Zoom + RGB + Flash theo Bass)",
}


def apply_pro_vfx(
    vfx_type: str,
    beat_timestamps: Optional[List[float]],
    out_w: int = 1080,
    out_h: int = 1920,
    total_duration: float = 0.0,
    pulse_sec: float = 0.14,
    intensity: float = 80.0,
) -> Optional[str]:
    """Build an FFmpeg -vf filter string reacting to musical bass beat timestamps."""
    vfx = str(vfx_type or "none").strip()
    if vfx == "beat_strobe":
        vfx = "flash_strobe"
    if vfx in ("", "none") or vfx not in PRO_VFX_MODES:
        return None

    amp = _safe_finite_float(intensity, 80.0, min_val=0.0, max_val=150.0) / 100.0
    if amp <= 0.001:
        return None
    total_duration = _safe_finite_float(total_duration, 0.0, min_val=0.0)
    pw = _safe_finite_float(pulse_sec, 0.14, min_val=0.08, max_val=0.30)

    clean_beats: List[float] = []
    for raw_b in beat_timestamps or []:
        try:
            bt = float(raw_b)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(bt) or bt < 0.0:
            continue
        if total_duration > 0.0 and bt >= total_duration:
            continue
        clean_beats.append(round(bt, 2))

    clean_beats.sort()
    min_gap = 0.27 if vfx == "heartbeat_pulse" else 0.24
    filtered_beats: List[float] = []
    for bt in clean_beats:
        if not filtered_beats or (bt - filtered_beats[-1]) >= min_gap:
            filtered_beats.append(bt)
        if len(filtered_beats) >= 96:
            break

    if not filtered_beats:
        return None

    pulse_expr = "+".join(
        f"between(t,{b:.2f},{b + pw:.2f})*(1-(t-{b:.2f})/{pw:.2f})"
        for b in filtered_beats
    )
    enable_expr = "+".join(
        f"between(t,{b:.2f},{b + pw:.2f})"
        for b in filtered_beats
    )
    rgb_shift = max(1, min(30, int(round(min(out_w, out_h) * 0.012 * amp))))
    edge_shift = max(1, min(20, int(round(min(out_w, out_h) * 0.008 * amp))))
    shake_px = max(1, min(36, int(round(min(out_w, out_h) * 0.022 * amp))))

    if vfx == "bass_zoom":
        z_amp = 0.13 * amp
        return (
            f"scale=w='iw*(1+{z_amp:.4f}*({pulse_expr}))':h='ih*(1+{z_amp:.4f}*({pulse_expr}))':eval=frame:flags=bilinear,"
            f"crop=w={out_w}:h={out_h}:x='(iw-ow)/2':y='(ih-oh)/2'"
        )
    if vfx == "heartbeat_pulse":
        # Double-pulse in 0.25s: 1.06x -> 1.02x (0..0.08s) -> 1.05x (0.08..0.14s) -> 1.0x (0.14..0.25s) scaled by amp
        p1 = 0.06 * amp
        d1 = 0.04 * amp
        p2 = 0.02 * amp
        u2 = 0.03 * amp
        p3 = 0.05 * amp
        hb_expr = "+".join(
            f"(gte(t,{b:.2f})*lt(t,{b + 0.08:.2f})*({p1:.4f}-{d1:.4f}*(t-{b:.2f})/0.08)"
            f"+gte(t,{b + 0.08:.2f})*lt(t,{b + 0.14:.2f})*({p2:.4f}+{u2:.4f}*(t-{b + 0.08:.2f})/0.06)"
            f"+gte(t,{b + 0.14:.2f})*lte(t,{b + 0.25:.2f})*({p3:.4f}*(1-(t-{b + 0.14:.2f})/0.11)))"
            for b in filtered_beats
        )
        return (
            f"scale=w='iw*(1+({hb_expr}))':h='ih*(1+({hb_expr}))':eval=frame:flags=bilinear,"
            f"crop=w={out_w}:h={out_h}:x='(iw-ow)/2':y='(ih-oh)/2'"
        )
    if vfx == "bass_swing":
        swing_zoom = "+".join(
            f"between(t,{b:.2f},{b + 0.22:.2f})*(1-(t-{b:.2f})/0.22)"
            for b in filtered_beats
        )
        rot_rad = 0.031416 * amp
        swing_rot = "+".join(
            f"({1 if i % 2 == 0 else -1})*{rot_rad:.6f}*between(t,{b:.2f},{b + 0.22:.2f})*(1-(t-{b:.2f})/0.22)"
            for i, b in enumerate(filtered_beats)
        )
        base_scale = 1.0 + 0.07 * amp
        z_amp = 0.04 * amp
        return (
            f"scale=w='iw*({base_scale:.4f}+{z_amp:.4f}*({swing_zoom}))':h='ih*({base_scale:.4f}+{z_amp:.4f}*({swing_zoom}))':eval=frame:flags=bilinear,"
            f"rotate=a='({swing_rot})':ow='iw':oh='ih':fillcolor=black,"
            f"crop=w={out_w}:h={out_h}:x='(iw-ow)/2':y='(ih-oh)/2'"
        )
    if vfx == "bass_glow":
        glow_expr = "+".join(
            f"between(t,{b:.2f},{b + 0.18:.2f})*(1-(t-{b:.2f})/0.18)"
            for b in filtered_beats
        )
        br_amp = 0.08 * amp
        sat_amp = 0.15 * amp
        return f"eq=brightness='{br_amp:.4f}*({glow_expr})':saturation='1+{sat_amp:.4f}*({glow_expr})':eval=frame"
    if vfx == "dolly_punch":
        dolly_expr = "+".join(
            f"between(t,{b:.2f},{b + 0.24:.2f})*pow(1-(t-{b:.2f})/0.24,2)"
            for b in filtered_beats
        )
        z_amp = 0.07 * amp
        ct_amp = 0.10 * amp
        return (
            f"scale=w='iw*(1+{z_amp:.4f}*({dolly_expr}))':h='ih*(1+{z_amp:.4f}*({dolly_expr}))':eval=frame:flags=bilinear,"
            f"crop=w={out_w}:h={out_h}:x='(iw-ow)/2':y='(ih-oh)/2',"
            f"eq=contrast='1+{ct_amp:.4f}*({dolly_expr})':eval=frame"
        )
    if vfx == "chromatic_edge":
        ce_enable = "+".join(
            f"between(t,{b:.2f},{b + 0.16:.2f})"
            for b in filtered_beats
        )
        radial_w = "min(1,pow((X-W/2)/(W*0.48),2)+pow((Y-H/2)/(H*0.48),2))"
        return (
            f"format=rgba,split[ce_a][ce_b];"
            f"[ce_b]rgbashift=rh={edge_shift}:bh=-{edge_shift}:enable='{ce_enable}'[ce_sh];"
            f"[ce_a][ce_sh]blend=all_expr='A*(1-{radial_w})+B*{radial_w}':enable='{ce_enable}',format=yuv420p"
        )
    if vfx == "vignette_pump":
        vig_expr = "+".join(
            f"between(t,{b:.2f},{b + 0.20:.2f})*(1-(t-{b:.2f})/0.20)"
            for b in filtered_beats
        )
        vig_amp = 0.28 * amp
        return f"vignette=angle='PI/6+{vig_amp:.4f}*({vig_expr})':eval=frame"
    if vfx == "rgb_glitch":
        return f"format=rgba,rgbashift=rh={rgb_shift}:bh=-{rgb_shift}:enable='{enable_expr}',format=yuv420p"
    if vfx == "camera_shake":
        shake_crop = min(0.14, 0.08 * amp)
        keep_frac = 1.0 - shake_crop
        pad_frac = shake_crop * 0.5
        amp_xy = shake_crop * 0.375
        return (
            f"crop=w='iw*{keep_frac:.4f}':h='ih*{keep_frac:.4f}':"
            f"x='iw*{pad_frac:.4f}+sin(t*45)*iw*{amp_xy:.4f}*({pulse_expr})':"
            f"y='ih*{pad_frac:.4f}+cos(t*37)*ih*{amp_xy:.4f}*({pulse_expr})',"
            f"scale={out_w}:{out_h}:flags=bilinear"
        )
    if vfx == "flash_strobe":
        br_amp = 0.22 * amp
        ct_amp = 0.16 * amp
        return f"eq=brightness='{br_amp:.4f}*({pulse_expr})':contrast='1+{ct_amp:.4f}*({pulse_expr})':eval=frame"
    if vfx == "bass_combo":
        z_amp = 0.12 * amp
        br_amp = 0.16 * amp
        ct_amp = 0.12 * amp
        return (
            f"scale=w='iw*(1+{z_amp:.4f}*({pulse_expr}))':h='ih*(1+{z_amp:.4f}*({pulse_expr}))':eval=frame:flags=bilinear,"
            f"crop=w={out_w}:h={out_h}:"
            f"x='(iw-ow)/2+sin(t*45)*{shake_px}*({pulse_expr})':"
            f"y='(ih-oh)/2+cos(t*37)*{shake_px}*({pulse_expr})',"
            f"format=rgba,rgbashift=rh={rgb_shift}:bh=-{rgb_shift}:enable='{enable_expr}',format=yuv420p,"
            f"eq=brightness='{br_amp:.4f}*({pulse_expr})':contrast='1+{ct_amp:.4f}*({pulse_expr})':eval=frame"
        )
    return None


@dataclass
class SlideSpec:
    image_path: str
    photo_effect: str = "zoom_in"
    transition_after: str = "default"
    duration: float = 4.0
    media_type: str = "image"  # "image" | "video"
    trim_start: float = 0.0
    trim_end: Optional[float] = None
    keep_audio: bool = True


@dataclass
class RenderConfig:
    slides: List[SlideSpec]
    output_path: str
    timing_mode: str = "auto"  # "auto" | "per_slide"
    total_duration: float = 30.0
    default_photo_effect: str = "auto_mix"
    default_transition: str = "cross_dissolve"
    transition_duration: float = 0.6
    aspect_ratio: str = "9:16"
    layout_mode: str = "blur_bg_rounded"
    color_filter: str = "original"
    filter_intensity: float = 100.0
    particles: str = "none"
    fps: int = 30
    audio_path: Optional[str] = None
    audio_start_sec: float = 0.0
    audio_end_sec: Optional[float] = None
    audio_volume: float = 1.0
    audio1_muted: bool = False
    audio2_path: Optional[str] = None
    audio2_start_sec: float = 0.0
    audio2_end_sec: Optional[float] = None
    audio2_volume: float = 0.5
    audio2_muted: bool = False
    lyric_source: str = "audio1"
    auto_sync_duration: bool = False
    video_volume: float = 1.0
    audio_fade: bool = True
    fade_in_out: bool = True
    intro_outro: Optional[str] = None
    resolution_scale: float = 1.0  # Allows fast preview/test renders if < 1.0
    lyrics_enabled: bool = False
    lyrics_text: str = ""
    lyrics_cues: Optional[List[LyricCue]] = None
    lyrics_animation: str = "karaoke_word_highlight"
    lyrics_style: str = "modern_clean"
    lyrics_position: str = "bottom_safe"
    lyrics_size: str = "medium"
    lyrics_offset: float = 0.0
    lyrics_style_overrides: Optional[Dict[str, Any]] = None
    lyric_box: Optional[Dict[str, float]] = None
    visualizer_box: Optional[Dict[str, float]] = None
    vinyl_box: Optional[Dict[str, float]] = None
    pro_vfx: str = "none"
    pro_vfx_intensity: float = 80.0
    beat_timestamps: Optional[List[float]] = None
    waveform_enabled: bool = False
    vinyl_enabled: bool = False
    song_title: str = ""
    artist_name: str = ""
    themed_frame: str = "none"
    blend_overlay: str = "none"
    blend_overlay_opacity: float = 65.0
    multi_line_lyric: bool = False
    text_style_preset: str = "clean_shadow"
    song_badge_enabled: bool = False
    song_badge_title: str = ""
    song_badge_artist: str = ""
    song_badge_box: Optional[Dict[str, float]] = None


@dataclass
class TimelineSegment:
    slide_index: int
    start_frame: int
    clip_frames: int
    overlap_after: int
    transition_after: str
    photo_effect: str


@dataclass
class TimelinePlan:
    segments: List[TimelineSegment]
    total_frames: int
    fps: int

    @property
    def total_duration(self) -> float:
        return self.total_frames / float(self.fps)


def smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_quint(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 16.0 * (t ** 5) if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 5) / 2.0


def _eval_easing(t: float, name: str = "linear") -> float:
    t = max(0.0, min(1.0, t))
    if name == "easeInOutSine":
        return -(math.cos(math.pi * t) - 1.0) / 2.0
    if name == "easeOutQuad":
        return 1.0 - (1.0 - t) ** 2
    if name == "easeInOutQuad":
        return 2.0 * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 2) / 2.0
    if name == "easeOutCubic":
        return 1.0 - (1.0 - t) ** 3
    if name == "easeInOutCubic":
        return 4.0 * (t ** 3) if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0
    if name == "easeInOutExpo":
        if t <= 0.0:
            return 0.0
        if t >= 1.0:
            return 1.0
        return (2.0 ** (20.0 * t - 10.0)) / 2.0 if t < 0.5 else (2.0 - (2.0 ** (-20.0 * t + 10.0))) / 2.0
    return t


def _resolve_motion_id(raw_id: str, slide_index: int) -> str:
    mid = MOTION_ALIASES.get(raw_id, raw_id)
    if mid in KEN_BURNS_BY_ID:
        item = KEN_BURNS_BY_ID[mid]
        cfg = item.get("config", {})
        if cfg.get("type") == "sequence":
            pool = cfg.get("pool") or ["zoom_in_slow"]
            return pool[slide_index % len(pool)]
        return mid
    if raw_id in PHOTO_EFFECTS:
        return raw_id
    return "zoom_in_slow"


def _resolve_transition_id(raw_id: str, boundary_index: int) -> str:
    tid = TRANSITION_ALIASES.get(raw_id, raw_id)
    if tid in TRANSITIONS_BY_ID:
        item = TRANSITIONS_BY_ID[tid]
        cfg = item.get("config", {})
        if cfg.get("type") == "sequence":
            pool = cfg.get("pool") or ["cross_dissolve"]
            if cfg.get("noRepeat") and len(pool) > 1:
                last_idx = -1
                pick_idx = 0
                for k in range(boundary_index + 1):
                    pick_idx = (k * 5 + 3) % len(pool)
                    if pick_idx == last_idx:
                        pick_idx = (pick_idx + 1) % len(pool)
                    last_idx = pick_idx
                return pool[pick_idx]
            return pool[boundary_index % len(pool)]
        return tid
    return "cross_dissolve"


def compute_synced_audio_duration(config: RenderConfig) -> Optional[float]:
    """Return final_duration = max(audio_end - audio_start) in seconds when auto_sync_duration is active."""
    if not config.auto_sync_duration:
        return None
    durs: List[float] = []
    if (
        config.audio_path
        and os.path.isfile(config.audio_path)
        and not config.audio1_muted
        and _safe_finite_float(config.audio_volume, 1.0, min_val=0.0) > 0.001
        and config.audio_end_sec is not None
    ):
        a1_st = _safe_finite_float(config.audio_start_sec, 0.0, min_val=0.0)
        a1_en = _safe_finite_float(config.audio_end_sec, a1_st, min_val=0.0)
        d1 = a1_en - a1_st
        if d1 > 0.1:
            durs.append(round(d1, 3))
    if (
        config.audio2_path
        and os.path.isfile(config.audio2_path)
        and not config.audio2_muted
        and _safe_finite_float(config.audio2_volume, 0.5, min_val=0.0) > 0.001
        and config.audio2_end_sec is not None
    ):
        a2_st = _safe_finite_float(config.audio2_start_sec, 0.0, min_val=0.0)
        a2_en = _safe_finite_float(config.audio2_end_sec, a2_st, min_val=0.0)
        d2 = a2_en - a2_st
        if d2 > 0.1:
            durs.append(round(d2, 3))
    if not durs:
        return None
    return max(0.5, round(max(durs), 3))


def compute_timeline(config: RenderConfig) -> TimelinePlan:
    """Compute exact per-slide start frames, durations, and transition overlaps."""
    n = len(config.slides)
    if n == 0:
        raise ValueError("Cần ít nhất 1 ảnh để tạo video.")

    fps = int(config.fps)
    if fps not in (24, 30, 60):
        raise ValueError(f"FPS không hợp lệ: {fps}")

    synced_dur = compute_synced_audio_duration(config)
    safe_trans_dur = _safe_finite_float(config.transition_duration, 0.6, min_val=0.0, max_val=3.0)
    trans_nom = max(0, int(round(safe_trans_dur * fps)))
    transitions = []
    photo_effects = []
    for i, s in enumerate(config.slides):
        raw_eff = s.photo_effect if (s.photo_effect in KEN_BURNS_BY_ID or s.photo_effect in MOTION_ALIASES or s.photo_effect in PHOTO_EFFECTS) else config.default_photo_effect
        photo_effects.append(_resolve_motion_id(raw_eff, i))

        if i < n - 1:
            raw_tr = config.default_transition if s.transition_after == "default" else s.transition_after
            transitions.append(_resolve_transition_id(raw_tr, i))
        else:
            transitions.append("cut_none")

    def is_cut(tid: str) -> bool:
        tcfg = TRANSITIONS_BY_ID.get(tid, {}).get("config", {})
        return tcfg.get("type") == "cut" or tid == "cut_none"

    if config.timing_mode == "auto":
        raw_total_dur = _safe_finite_float(config.total_duration, 30.0, min_val=0.5, max_val=600.0)
        final_duration = round(synced_dur if synced_dur is not None else raw_total_dur, 3)
        total_frames = max(n * 4, int(round(final_duration * fps)))
        max_safe_trans = max(0, (total_frames // max(1, n)) // 2 - 1)
        eff_trans = min(trans_nom, max_safe_trans) if n > 1 else 0
        overlaps = [0 if is_cut(transitions[i]) else eff_trans for i in range(n - 1)]

        sum_clip_frames = total_frames + sum(overlaps)
        base_clip = sum_clip_frames // n
        rem = sum_clip_frames % n
        clip_frames_list = [base_clip + (1 if i < rem else 0) for i in range(n)]
    else:
        clip_frames_list = [max(8, int(round(_safe_finite_float(s.duration, 4.0, min_val=0.5, max_val=600.0) * fps))) for s in config.slides]
        overlaps = []
        for i in range(n - 1):
            if is_cut(transitions[i]):
                overlaps.append(0)
            else:
                cap = min(clip_frames_list[i] // 3, clip_frames_list[i + 1] // 3)
                overlaps.append(min(trans_nom, max(0, cap)))
        if synced_dur is not None:
            target_frames = max(n * 4, int(round(synced_dur * fps)))
            raw_total = max(1, sum(clip_frames_list) - sum(overlaps))
            if abs(raw_total - target_frames) > 1:
                scale_f = target_frames / float(raw_total)
                clip_frames_list = [max(8, int(round(cf * scale_f))) for cf in clip_frames_list]
                overlaps = []
                for i in range(n - 1):
                    if is_cut(transitions[i]):
                        overlaps.append(0)
                    else:
                        cap = min(clip_frames_list[i] // 3, clip_frames_list[i + 1] // 3)
                        overlaps.append(min(trans_nom, max(0, cap)))
                cur_total = sum(clip_frames_list) - sum(overlaps)
                diff = target_frames - cur_total
                if diff != 0:
                    clip_frames_list[-1] = max(8, clip_frames_list[-1] + diff)

    segments: List[TimelineSegment] = []
    cursor = 0
    for i in range(n):
        ov = overlaps[i] if i < n - 1 else 0
        segments.append(
            TimelineSegment(
                slide_index=i,
                start_frame=cursor,
                clip_frames=clip_frames_list[i],
                overlap_after=ov,
                transition_after=transitions[i],
                photo_effect=photo_effects[i],
            )
        )
        if i < n - 1:
            cursor += clip_frames_list[i] - ov

    total_frames_out = segments[-1].start_frame + segments[-1].clip_frames
    return TimelinePlan(segments=segments, total_frames=total_frames_out, fps=fps)


def load_image_bgr(path: str) -> np.ndarray:
    """Load an image using Pillow (handles EXIF orientation, RGBA, and Unicode paths)."""
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im)
        rgb = im.convert("RGB")
        arr = np.asarray(rgb, dtype=np.uint8)
        return arr[:, :, ::-1].copy()


def probe_video_info(path: str) -> Dict[str, Any]:
    """Probe video dimensions, duration (sec), and audio presence via ffmpeg & OpenCV."""
    import re
    width = 0
    height = 0
    duration = 0.0
    has_audio = False

    cap = cv2.VideoCapture(path)
    if cap.isOpened():
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        fc = float(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0)
        if fps > 0 and fc > 0:
            duration = fc / fps
        cap.release()

    proc = subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-i", path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )
    err = proc.stderr or ""
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err)
    if m_dur:
        duration = int(m_dur.group(1)) * 3600.0 + int(m_dur.group(2)) * 60.0 + float(m_dur.group(3))
    m_dim = re.search(r"Video:.*?,\s*(\d{2,5})x(\d{2,5})", err)
    if m_dim and (width <= 0 or height <= 0):
        width = int(m_dim.group(1))
        height = int(m_dim.group(2))
    has_audio = bool(re.search(r"Stream\s+#\d+:\d+.*?Audio:", err))
    return {
        "width": max(16, width or 1280),
        "height": max(16, height or 720),
        "duration": round(max(0.2, duration), 3),
        "has_audio": has_audio,
    }


class _VideoFramePipe:
    """Streams decoded, scaled, color-graded BGR frames sequentially from a trimmed video clip."""

    def __init__(
        self,
        video_path: str,
        fg_w: int,
        fg_h: int,
        fps: int,
        trim_start: float = 0.0,
        trim_end: Optional[float] = None,
        color_filter: str = "original",
        filter_intensity: float = 100.0,
    ) -> None:
        self.video_path = video_path
        self.fps = fps
        self.fg_w = max(16, int(fg_w))
        self.fg_h = max(16, int(fg_h))
        self.frame_bytes = self.fg_w * self.fg_h * 3
        self.trim_start = max(0.0, float(trim_start))
        self.trim_end = float(trim_end) if trim_end is not None else None
        self.color_filter = color_filter
        self.filter_intensity = float(filter_intensity)
        self.next_idx = 0
        self.cycle_frames = 0
        self.restarts = 0
        self.last_frame: Optional[np.ndarray] = None
        self.eof = False

        vf_str = f"scale={self.fg_w}:{self.fg_h}:flags=bilinear"
        flt = COLOR_FILTERS_BY_ID.get(color_filter)
        k = max(0.0, min(1.0, self.filter_intensity / 100.0))
        if flt and flt["ffmpegFilter"] != "null" and k > 0.0:
            if k >= 0.99:
                vf_str = f"{vf_str},format=rgb24,{flt['ffmpegFilter']},format=bgr24"
            else:
                vf_str = (
                    f"{vf_str},format=rgb24,split[o0][f0];"
                    f"[o0]format=gbrp[o];"
                    f"[f0]{flt['ffmpegFilter']},format=gbrp[fx];"
                    f"[o][fx]blend=all_expr='A*{1.0 - k:.3f}+B*{k:.3f}',format=bgr24"
                )
        self._vf_str = vf_str
        self.proc: Optional[subprocess.Popen] = None
        self._open_pipe()

    def _open_pipe(self) -> None:
        if self.proc is not None:
            self.close()
        cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error"]
        if self.trim_start > 0.0:
            cmd.extend(["-ss", f"{self.trim_start:.3f}"])
        if self.trim_end is not None and self.trim_end > self.trim_start + 0.1:
            cmd.extend(["-t", f"{self.trim_end - self.trim_start:.3f}"])
        cmd.extend([
            "-i", self.video_path,
            "-an",
            "-vf", self._vf_str,
            "-r", str(self.fps),
            "-f", "rawvideo",
            "-pix_fmt", "bgr24",
            "-",
        ])
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.eof = False
        self.cycle_frames = 0

    def _read_one(self) -> Optional[np.ndarray]:
        if self.eof or self.proc is None or self.proc.stdout is None:
            return None
        buf = bytearray()
        while len(buf) < self.frame_bytes:
            chunk = self.proc.stdout.read(self.frame_bytes - len(buf))
            if not chunk:
                break
            buf.extend(chunk)
        if len(buf) < self.frame_bytes:
            if self.cycle_frames > 0 and self.restarts < 60:
                self.restarts += 1
                self._open_pipe()
                return self._read_one()
            self.eof = True
            return None
        arr = np.frombuffer(bytes(buf), dtype=np.uint8).reshape((self.fg_h, self.fg_w, 3)).copy()
        self.last_frame = arr
        self.cycle_frames += 1
        return arr

    def get_frame(self, local_frame: int) -> np.ndarray:
        while self.next_idx <= local_frame and not self.eof:
            fr = self._read_one()
            self.next_idx += 1
            if fr is None:
                break
        if self.last_frame is not None:
            return self.last_frame
        return np.zeros((self.fg_h, self.fg_w, 3), dtype=np.uint8)

    def close(self) -> None:
        if self.proc is not None:
            try:
                if self.proc.stdout and not self.proc.stdout.closed:
                    self.proc.stdout.close()
                if self.proc.poll() is None:
                    self.proc.kill()
                self.proc.wait(timeout=2)
            except Exception:
                pass
            self.proc = None


def apply_color_filter(img_bgr: np.ndarray, color_filter: str, intensity: float = 100.0) -> np.ndarray:
    """Apply an FFmpeg color filter expression from color_filters.json at 0-100% intensity."""
    flt = COLOR_FILTERS_BY_ID.get(color_filter)
    k = max(0.0, min(1.0, float(intensity) / 100.0))
    if not flt or flt["ffmpegFilter"] == "null" or k <= 0.0:
        return img_bgr

    h, w = img_bgr.shape[:2]
    vf = f"format=rgb24,{flt['ffmpegFilter']},format=bgr24"
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24",
        "-s", f"{w}x{h}",
        "-r", "1",
        "-i", "-",
        "-vf", vf,
        "-f", "rawvideo",
        "-pix_fmt", "bgr24",
        "-",
    ]
    proc = subprocess.run(cmd, input=img_bgr.tobytes(), capture_output=True)
    if proc.returncode != 0 or len(proc.stdout) != h * w * 3:
        err = proc.stderr.decode("utf-8", errors="replace")[-300:]
        raise RuntimeError(f"FFmpeg color filter '{color_filter}' lỗi: {err}")

    filtered = np.frombuffer(proc.stdout, dtype=np.uint8).reshape((h, w, 3)).copy()
    if k >= 0.999:
        return filtered
    return cv2.addWeighted(img_bgr, 1.0 - k, filtered, k, 0.0)


def make_vignette(w: int, h: int, strength: float = 0.30) -> np.ndarray:
    y, x = np.ogrid[:h, :w]
    cx, cy = w / 2.0, h / 2.0
    nx = (x - cx) / max(1.0, cx)
    ny = (y - cy) / max(1.0, cy)
    r2 = nx * nx + ny * ny
    mask = 1.0 - strength * np.clip(r2 * 0.65, 0.0, 1.0)
    return mask[:, :, None].astype(np.float32)


def make_rounded_mask(w: int, h: int, radius: int) -> np.ndarray:
    r = max(1, min(radius, min(w, h) // 4))
    mask = np.zeros((h, w), dtype=np.uint8)
    cv2.rectangle(mask, (r, 0), (w - r, h), 255, -1)
    cv2.rectangle(mask, (0, r), (w, h - r), 255, -1)
    cv2.circle(mask, (r, r), r, 255, -1)
    cv2.circle(mask, (w - r, r), r, 255, -1)
    cv2.circle(mask, (r, h - r), r, 255, -1)
    cv2.circle(mask, (w - r, h - r), r, 255, -1)
    mask = cv2.GaussianBlur(mask, (5, 5), 1.0)
    return (mask.astype(np.float32) / 255.0)[:, :, None]


def crop_rotate_zoom_pan(
    img: np.ndarray,
    out_w: int,
    out_h: int,
    zoom: float,
    angle_deg: float,
    pan_x: float,
    pan_y: float,
    pan_is_view_frac: bool = False,
) -> np.ndarray:
    ih, iw = img.shape[:2]
    rad = abs(math.radians(angle_deg))
    c, s_ang = math.cos(rad), math.sin(rad)
    rot_w = out_w * c + out_h * s_ang
    rot_h = out_w * s_ang + out_h * c

    min_scale = max(rot_w / iw, rot_h / ih)
    scale = min_scale * max(1.0, zoom)

    half_req_w = rot_w / (2.0 * scale)
    half_req_h = rot_h / (2.0 * scale)
    max_dx = max(0.0, iw / 2.0 - half_req_w)
    max_dy = max(0.0, ih / 2.0 - half_req_h)

    if pan_is_view_frac:
        dx = max(-max_dx, min(max_dx, pan_x * (half_req_w * 2.0)))
        dy = max(-max_dy, min(max_dy, pan_y * (half_req_h * 2.0)))
    else:
        dx = max(-1.0, min(1.0, pan_x)) * max_dx
        dy = max(-1.0, min(1.0, pan_y)) * max_dy

    cx_in = iw / 2.0 + dx
    cy_in = ih / 2.0 + dy

    M = cv2.getRotationMatrix2D((cx_in, cy_in), angle_deg, scale)
    M[0, 2] += (out_w / 2.0 - cx_in)
    M[1, 2] += (out_h / 2.0 - cy_in)

    return cv2.warpAffine(img, M, (out_w, out_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def directional_blur(img: np.ndarray, ksize: int, horizontal: bool = True) -> np.ndarray:
    if ksize <= 1:
        return img
    ksize = ksize if ksize % 2 == 1 else ksize + 1
    kernel = np.zeros((ksize, ksize), dtype=np.float32)
    if horizontal:
        kernel[ksize // 2, :] = 1.0 / ksize
    else:
        kernel[:, ksize // 2] = 1.0 / ksize
    return cv2.filter2D(img, -1, kernel)


def _parse_hex_bgr(color_str: str, default: Tuple[int, int, int] = (0, 0, 0)) -> Tuple[int, int, int]:
    s = (color_str or "").strip().lstrip("#")
    if len(s) == 6:
        try:
            r = int(s[0:2], 16)
            g = int(s[2:4], 16)
            b = int(s[4:6], 16)
            return (b, g, r)
        except ValueError:
            pass
    return default


def _parse_border(border_str: Optional[str]) -> Optional[Tuple[float, Tuple[int, int, int], float]]:
    if not border_str:
        return None
    import re
    m_w = re.search(r"(\d+(?:\.\d+)?)px", border_str)
    width = float(m_w.group(1)) if m_w else 1.5
    m_rgba = re.search(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*([\d.]+))?\s*\)", border_str)
    if m_rgba:
        r, g, b = int(m_rgba.group(1)), int(m_rgba.group(2)), int(m_rgba.group(3))
        a = float(m_rgba.group(4)) if m_rgba.group(4) is not None else 1.0
        return (width, (b, g, r), max(0.0, min(1.0, a)))
    return (width, (255, 255, 255), 0.85)


def _resolve_layout(layout_id: str) -> Dict:
    resolved = LAYOUT_ALIASES.get(layout_id, layout_id)
    return IMAGE_LAYOUTS_BY_ID.get(resolved, IMAGE_LAYOUTS_BY_ID["blur_bg_rounded"])


def _compute_collage_slots(cfg: Dict, out_w: int, out_h: int, scale_s: float) -> List[Tuple[int, int, int, int]]:
    gap = max(2, int(round(float(cfg.get("gap", 8)) * scale_s)))
    if cfg.get("pattern") == "1_top_2_bottom" or cfg.get("slots") == 3:
        top_h = max(16, int(round((out_h - gap) * 0.60)))
        bot_h = max(16, out_h - gap - top_h)
        w1 = max(16, (out_w - gap) // 2)
        w2 = max(16, out_w - gap - w1)
        return [(0, 0, out_w, top_h), (0, top_h + gap, w1, bot_h), (w1 + gap, top_h + gap, w2, bot_h)]
    if cfg.get("direction") == "horizontal":
        w1 = max(16, (out_w - gap) // 2)
        w2 = max(16, out_w - gap - w1)
        return [(0, 0, w1, out_h), (w1 + gap, 0, w2, out_h)]
    h1 = max(16, (out_h - gap) // 2)
    h2 = max(16, out_h - gap - h1)
    return [(0, 0, out_w, h1), (0, h1 + gap, out_w, h2)]


def _build_sprocket_overlay(out_w: int, out_h: int, hole_bgr: Tuple[int, int, int]) -> np.ndarray:
    """Create a mask of 35mm sprocket holes along left and right edges."""
    strip_w = max(8, int(round(min(out_w, out_h) * 0.068)))
    hole_w = max(4, int(round(strip_w * 0.56)))
    hole_h = max(6, int(round(hole_w * 1.35)))
    step = max(hole_h + 6, int(round(hole_h * 1.9)))
    hx_l = (strip_w - hole_w) // 2
    hx_r = out_w - strip_w + (strip_w - hole_w) // 2

    mask = np.zeros((out_h, out_w), dtype=np.uint8)
    y = max(4, (out_h % step) // 2)
    while y + hole_h <= out_h - 4:
        cv2.rectangle(mask, (hx_l, y), (hx_l + hole_w, y + hole_h), 255, -1)
        cv2.rectangle(mask, (hx_r, y), (hx_r + hole_w, y + hole_h), 255, -1)
        y += step
    return mask


def _prepare_slide_asset(
    slides: List[SlideSpec],
    segment: TimelineSegment,
    out_w: int,
    out_h: int,
    config: RenderConfig,
    graded_cache: Dict[str, np.ndarray],
    fps: int = 30,
) -> Dict:
    def get_graded(path: str) -> np.ndarray:
        if path not in graded_cache:
            raw = load_image_bgr(path)
            graded_cache[path] = apply_color_filter(raw, config.color_filter, config.filter_intensity)
        return graded_cache[path]

    layout_def = _resolve_layout(config.layout_mode)
    lcfg = layout_def["config"]
    scale_s = min(out_w, out_h) / 1080.0

    # 1. Multi-image collage layouts
    if lcfg.get("layoutMode") == "multi_image":
        slots_rects = _compute_collage_slots(lcfg, out_w, out_h, scale_s)
        bg_bgr = _parse_hex_bgr(lcfg.get("background", {}).get("color", "#000000"))
        slot_assets = []
        n_slides = len(slides)
        for k, (sx, sy, sw, sh) in enumerate(slots_rects):
            s_spec = slides[(segment.slide_index + k) % n_slides]
            if s_spec.media_type == "video":
                vinfo = probe_video_info(s_spec.image_path)
                iw, ih = vinfo["width"], vinfo["height"]
                scale_up = max((sw * 1.28) / iw, (sh * 1.28) / ih)
                fg_w = max(16, (max(sw, int(round(iw * scale_up))) // 2) * 2)
                fg_h = max(16, (max(sh, int(round(ih * scale_up))) // 2) * 2)
                vpipe = _VideoFramePipe(
                    s_spec.image_path, fg_w, fg_h, fps,
                    trim_start=s_spec.trim_start, trim_end=s_spec.trim_end,
                    color_filter=config.color_filter, filter_intensity=config.filter_intensity,
                )
                slot_assets.append({"x": sx, "y": sy, "w": sw, "h": sh, "is_video": True, "video_pipe": vpipe})
            else:
                g_img = get_graded(s_spec.image_path)
                ih, iw = g_img.shape[:2]
                scale_up = max((sw * 1.28) / iw, (sh * 1.28) / ih)
                fg_base = cv2.resize(
                    g_img,
                    (max(sw, int(round(iw * scale_up))), max(sh, int(round(ih * scale_up)))),
                    interpolation=cv2.INTER_CUBIC if scale_up > 1.0 else cv2.INTER_AREA,
                )
                slot_assets.append({"x": sx, "y": sy, "w": sw, "h": sh, "is_video": False, "fg_base": fg_base})
        return {
            "mode": "multi_image",
            "bg_bgr": bg_bgr,
            "slots": slot_assets,
            "effect": segment.photo_effect,
            "clip_frames": segment.clip_frames,
        }

    # 2. Single-media layouts (Image or Video, or locked Slide #1 for cover_art_mode)
    is_cover_art = lcfg.get("layoutMode") == "cover_art"
    s_spec = slides[0] if is_cover_art else slides[segment.slide_index]
    is_video = s_spec.media_type == "video"
    if is_video:
        vinfo = probe_video_info(s_spec.image_path)
        iw, ih = vinfo["width"], vinfo["height"]
        graded = None
    else:
        graded = get_graded(s_spec.image_path)
        ih, iw = graded.shape[:2]

    bg_cfg = lcfg.get("background", {})
    fg_cfg = lcfg.get("foreground", {})
    ov_cfg = lcfg.get("overlay") or {}

    bg_type = bg_cfg.get("type", "solid")
    bg_data: Dict = {"type": bg_type}
    if bg_type in ("blur_image", "cover_image"):
        bg_w, bg_h = max(120, out_w // 2), max(120, out_h // 2)
        bg_scale_cfg = float(bg_cfg.get("scale", 1.2))
        bg_scale = max((bg_w * bg_scale_cfg * 1.1) / iw, (bg_h * bg_scale_cfg * 1.1) / ih)
        blur_r = float(bg_cfg.get("blurRadius", 0))
        sigma = max(1.5, blur_r * 0.55 * scale_s) if blur_r > 0 else 0.0
        brightness = float(bg_cfg.get("brightness", 0.75))
        bg_tw = max(bg_w, (int(round(iw * bg_scale)) // 2) * 2)
        bg_th = max(bg_h, (int(round(ih * bg_scale)) // 2) * 2)
        if not is_video and graded is not None:
            bg_img = cv2.resize(graded, (bg_tw, bg_th), interpolation=cv2.INTER_AREA)
            if is_cover_art:
                # Apply deep gblur=sigma=30 via FFmpeg so Blurred Reactive BG matches spec
                gblur_sig = max(8.0, float(bg_cfg.get("blurRadius", 30)))
                cmd_gb = [
                    imageio_ffmpeg.get_ffmpeg_exe(),
                    "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
                    "-s", f"{bg_tw}x{bg_th}", "-r", "1", "-i", "-",
                    "-vf", f"format=rgb24,gblur=sigma={gblur_sig:.1f},format=bgr24",
                    "-f", "rawvideo", "-pix_fmt", "bgr24", "-",
                ]
                res_gb = subprocess.run(cmd_gb, input=bg_img.tobytes(), capture_output=True)
                if res_gb.returncode == 0 and len(res_gb.stdout) == bg_tw * bg_th * 3:
                    bg_img = np.frombuffer(res_gb.stdout, dtype=np.uint8).reshape((bg_th, bg_tw, 3)).copy()
                else:
                    bg_img = cv2.GaussianBlur(bg_img, (0, 0), sigmaX=max(6.0, gblur_sig * 0.6))
            elif sigma > 0:
                bg_img = cv2.GaussianBlur(bg_img, (0, 0), sigmaX=sigma, sigmaY=sigma)
            bg_img = np.clip(bg_img.astype(np.float32) * brightness, 0, 255).astype(np.uint8)
            bg_data.update({"img": bg_img, "w": bg_w, "h": bg_h, "apply_vignette": (brightness < 0.7) and (not is_cover_art)})
        else:
            bg_data.update({
                "tw": bg_tw, "th": bg_th, "w": bg_w, "h": bg_h,
                "sigma": (max(8.0, 24.0 * scale_s) if is_cover_art else sigma),
                "brightness": brightness, "apply_vignette": (brightness < 0.7) and (not is_cover_art),
            })
    else:
        bg_bgr = _parse_hex_bgr(bg_cfg.get("color", "#000000"))
        bg_data.update({"bgr": bg_bgr, "apply_vignette": False})

    overlay_info: Optional[Dict] = None
    if ov_cfg.get("type") == "letterbox_bars":
        bar_h = max(4, int(round(out_h * float(ov_cfg.get("barHeightPercent", 12)) / 100.0)))
        overlay_info = {"type": "letterbox_bars", "bar_h": bar_h, "bgr": _parse_hex_bgr(ov_cfg.get("color", "#000000"))}
    elif ov_cfg.get("type") == "film_sprockets":
        hole_bgr = _parse_hex_bgr(ov_cfg.get("holeColor", "#EAEAEA"), (234, 234, 234))
        overlay_info = {"type": "film_sprockets", "mask": _build_sprocket_overlay(out_w, out_h, hole_bgr), "bgr": hole_bgr}

    fg_fit = fg_cfg.get("fit", "contain")
    fg_scale = float(fg_cfg.get("scale", 0.88))

    if fg_fit == "cover":
        scale_up = max((out_w * 1.32) / iw, (out_h * 1.32) / ih)
        fg_w = max(out_w, (int(round(iw * scale_up)) // 2) * 2)
        fg_h = max(out_h, (int(round(ih * scale_up)) // 2) * 2)
        if is_video:
            vpipe = _VideoFramePipe(
                s_spec.image_path, fg_w, fg_h, fps,
                trim_start=s_spec.trim_start, trim_end=s_spec.trim_end,
                color_filter=config.color_filter, filter_intensity=config.filter_intensity,
            )
            return {
                "mode": "single_cover",
                "is_video": True,
                "video_pipe": vpipe,
                "bg": bg_data,
                "overlay": overlay_info,
                "effect": segment.photo_effect,
                "clip_frames": segment.clip_frames,
            }
        fg_base = cv2.resize(
            graded,
            (fg_w, fg_h),
            interpolation=cv2.INTER_CUBIC if scale_up > 1.0 else cv2.INTER_AREA,
        )
        return {
            "mode": "single_cover",
            "is_video": False,
            "bg": bg_data,
            "fg_base": fg_base,
            "overlay": overlay_info,
            "effect": segment.photo_effect,
            "clip_frames": segment.clip_frames,
        }

    # Contain layout (optionally with Polaroid/Gallery padding, frameColor, border, rotationDeg)
    pad_cfg = fg_cfg.get("padding") or {}
    pt = int(round(float(pad_cfg.get("top", 0)) * scale_s))
    pl = int(round(float(pad_cfg.get("left", 0)) * scale_s))
    pr = int(round(float(pad_cfg.get("right", 0)) * scale_s))
    pb = int(round(float(pad_cfg.get("bottom", 0)) * scale_s))

    max_cw = out_w * fg_scale
    if ov_cfg.get("type") == "film_sprockets":
        strip_w = max(8, int(round(min(out_w, out_h) * 0.068)))
        max_cw = min(max_cw, max(32.0, out_w - 2 * strip_w - 8))
    max_ch = out_h * fg_scale

    avail_w = max(16.0, max_cw - pl - pr)
    avail_h = max(16.0, max_ch - pt - pb)
    if fg_fit == "square":
        side_px = max(16, int(round(min(out_w, out_h) * fg_scale - max(pl + pr, pt + pb))))
        img_w = side_px
        img_h = side_px
    else:
        fit_s = min(avail_w / iw, avail_h / ih)
        img_w = max(16, int(round(iw * fit_s)))
        img_h = max(16, int(round(ih * fit_s)))

    card_w = img_w + pl + pr
    card_h = img_h + pt + pb

    if fg_fit == "square":
        scale_cov = max((img_w * 1.32) / iw, (img_h * 1.32) / ih)
        fg_w = max(img_w, (int(round(iw * scale_cov)) // 2) * 2)
        fg_h = max(img_h, (int(round(ih * scale_cov)) // 2) * 2)
    else:
        fg_w = max(img_w, (int(round(img_w * 1.32)) // 2) * 2)
        fg_h = max(img_h, (int(round(img_h * 1.32)) // 2) * 2)
    vpipe = None
    fg_base = None
    if is_video:
        vpipe = _VideoFramePipe(
            s_spec.image_path, fg_w, fg_h, fps,
            trim_start=s_spec.trim_start, trim_end=s_spec.trim_end,
            color_filter=config.color_filter, filter_intensity=config.filter_intensity,
        )
    else:
        fg_base = cv2.resize(
            graded,
            (fg_w, fg_h),
            interpolation=cv2.INTER_CUBIC if (fg_w > iw or fg_h > ih) else cv2.INTER_AREA,
        )

    radius = int(round(float(fg_cfg.get("borderRadius", 0)) * scale_s))
    if radius > 0:
        inner_mask = make_rounded_mask(card_w, card_h, radius=radius)
    else:
        inner_mask = np.ones((card_h, card_w, 1), dtype=np.float32)

    frame_color = fg_cfg.get("frameColor")
    frame_bgr = _parse_hex_bgr(frame_color, (255, 255, 255)) if frame_color else None
    border_info = _parse_border(fg_cfg.get("border"))
    if border_info:
        bw_px, b_bgr, b_alpha = border_info
        border_info = (max(1, int(round(bw_px * scale_s))), b_bgr, b_alpha)

    rot_deg = float(fg_cfg.get("rotationDeg", 0.0))
    has_shadow = fg_cfg.get("shadow", "none") not in (None, "none", "")

    # Precompute shadow alpha based on unrotated (or rotated) card silhouette
    if abs(rot_deg) > 0.05:
        rad = abs(math.radians(rot_deg))
        rot_w = int(math.ceil(card_w * math.cos(rad) + card_h * math.sin(rad))) + 4
        rot_h = int(math.ceil(card_w * math.sin(rad) + card_h * math.cos(rad))) + 4
        sil = np.zeros((rot_h, rot_w), dtype=np.float32)
        ox, oy = (rot_w - card_w) // 2, (rot_h - card_h) // 2
        sil[oy:oy + card_h, ox:ox + card_w] = inner_mask[:, :, 0]
        M_sil = cv2.getRotationMatrix2D((rot_w / 2.0, rot_h / 2.0), rot_deg, 1.0)
        sil_rot = cv2.warpAffine(sil, M_sil, (rot_w, rot_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    else:
        rot_w, rot_h = card_w, card_h
        sil_rot = inner_mask[:, :, 0]

    shadow_pad = max(8, int(round(28 * scale_s))) if has_shadow else 0
    if has_shadow:
        sh_a = np.zeros((rot_h + 2 * shadow_pad, rot_w + 2 * shadow_pad), dtype=np.float32)
        sh_a[shadow_pad:shadow_pad + rot_h, shadow_pad:shadow_pad + rot_w] = sil_rot
        sigma_sh = max(3.0, 14.0 * scale_s)
        sh_a = cv2.GaussianBlur(sh_a, (0, 0), sigmaX=sigma_sh, sigmaY=sigma_sh) * 0.48
    else:
        sh_a = None

    return {
        "mode": "single_contain",
        "is_video": is_video,
        "video_pipe": vpipe,
        "bg": bg_data,
        "fg_base": fg_base,
        "img_w": img_w,
        "img_h": img_h,
        "card_w": card_w,
        "card_h": card_h,
        "pad": (pt, pl, pr, pb),
        "frame_bgr": frame_bgr,
        "inner_mask": inner_mask,
        "border_info": border_info,
        "radius": radius,
        "rot_deg": rot_deg,
        "rot_w": rot_w,
        "rot_h": rot_h,
        "shadow_alpha": sh_a,
        "shadow_pad": shadow_pad,
        "overlay": overlay_info,
        "effect": segment.photo_effect,
        "clip_frames": segment.clip_frames,
    }


def _apply_overlay(frame_u8: np.ndarray, overlay: Optional[Dict]) -> np.ndarray:
    if not overlay:
        return frame_u8
    if overlay["type"] == "letterbox_bars":
        bh = overlay["bar_h"]
        bgr = overlay["bgr"]
        frame_u8[:bh, :] = bgr
        frame_u8[-bh:, :] = bgr
    elif overlay["type"] == "film_sprockets":
        frame_u8[overlay["mask"] > 127] = overlay["bgr"]
    return frame_u8


def _eval_ken_burns(motion_id: str, t: float, t_sec: float) -> Tuple[float, float, float, float, bool, float]:
    """Return (zoom, angle_deg, px, py, pan_is_view_frac, sway) for a motion ID."""
    if motion_id in KEN_BURNS_BY_ID:
        cfg = KEN_BURNS_BY_ID[motion_id].get("config", {})
        if cfg.get("type") == "none":
            return (1.0, 0.0, 0.0, 0.0, True, 0.0)
        e = _eval_easing(t, cfg.get("easing", "linear"))
        z0 = float(cfg.get("startScale", 1.0))
        z1 = float(cfg.get("endScale", 1.0))
        x0 = float(cfg.get("startX", 0.0))
        x1 = float(cfg.get("endX", 0.0))
        y0 = float(cfg.get("startY", 0.0))
        y1 = float(cfg.get("endY", 0.0))
        r0 = float(cfg.get("startRotateDeg", 0.0))
        r1 = float(cfg.get("endRotateDeg", 0.0))
        pulse_amp = float(cfg.get("pulseAmp", 0.0))
        pulse_hz = float(cfg.get("pulseHz", 2.0))
        sway_amp = float(cfg.get("swayAmp", 0.0))
        z_val = z0 + (z1 - z0) * e
        if pulse_amp > 0.0:
            z_val += pulse_amp * math.exp(-((t_sec * pulse_hz) % 1.0) * 5.0)
        r_val = r0 + (r1 - r0) * e
        if sway_amp > 0.0:
            r_val += 0.65 * sway_amp * math.sin(t_sec * 2.4)
        return (z_val, r_val, x0 + (x1 - x0) * e, y0 + (y1 - y0) * e, True, sway_amp)

    eff = PHOTO_EFFECTS.get(motion_id, PHOTO_EFFECTS["zoom_in"])
    e = 0.65 * t + 0.35 * smoothstep(t)
    impact_zoom = eff["impact"] * math.exp(-t_sec * 8.5)
    beat_pulse = eff["pulse"] * math.exp(-((t_sec * 2.0) % 1.0) * 5.0)
    zoom = eff["z0"] + (eff["z1"] - eff["z0"]) * e + impact_zoom + beat_pulse
    angle = eff["ang0"] + (eff["ang1"] - eff["ang0"]) * e
    if eff["sway"] > 0:
        angle += 0.55 * eff["sway"] * math.sin(t_sec * 2.4)
    px = eff["px0"] + (eff["px1"] - eff["px0"]) * e
    py = eff["py0"] + (eff["py1"] - eff["py0"]) * e
    return (zoom, angle, px, py, False, eff["sway"])


def _render_slide_frame(
    asset: Dict,
    local_frame: int,
    out_w: int,
    out_h: int,
    fps: int,
    vignette: np.ndarray,
    extra_zoom: float = 0.0,
    extra_angle: float = 0.0,
) -> np.ndarray:
    clip_frames = asset["clip_frames"]
    t = local_frame / max(1, clip_frames - 1)
    t_sec = local_frame / float(fps)
    zoom, angle, px, py, view_frac, sway = _eval_ken_burns(asset["effect"], t, t_sec)
    zoom += extra_zoom
    angle += extra_angle

    if asset["mode"] == "multi_image":
        frame = np.full((out_h, out_w, 3), asset["bg_bgr"], dtype=np.uint8)
        for idx, slot in enumerate(asset["slots"]):
            s_px = px if idx % 2 == 0 else -px
            s_py = py if idx % 2 == 0 else -py
            src_img = slot["video_pipe"].get_frame(local_frame) if slot.get("is_video") else slot["fg_base"]
            patch = crop_rotate_zoom_pan(src_img, slot["w"], slot["h"], zoom, angle, s_px, s_py, pan_is_view_frac=view_frac)
            frame[slot["y"]:slot["y"] + slot["h"], slot["x"]:slot["x"] + slot["w"]] = patch
        return frame

    raw_fg = asset["video_pipe"].get_frame(local_frame) if asset.get("is_video") else asset["fg_base"]

    if asset["mode"] == "single_cover":
        frame = crop_rotate_zoom_pan(raw_fg, out_w, out_h, zoom, angle, px, py, pan_is_view_frac=view_frac).astype(np.float32)
        frame *= vignette
        out_u8 = np.clip(frame, 0, 255).astype(np.uint8)
        return _apply_overlay(out_u8, asset.get("overlay"))

    # Background rendering
    bg = asset["bg"]
    if bg["type"] in ("blur_image", "cover_image"):
        if asset.get("is_video") and "img" not in bg:
            bg_raw = cv2.resize(raw_fg, (bg["tw"], bg["th"]), interpolation=cv2.INTER_AREA)
            if bg["sigma"] > 0:
                bg_raw = cv2.GaussianBlur(bg_raw, (0, 0), sigmaX=bg["sigma"], sigmaY=bg["sigma"])
            bg_src = np.clip(bg_raw.astype(np.float32) * bg["brightness"], 0, 255).astype(np.uint8)
        else:
            bg_src = bg["img"]
        bg_zoom = 1.03 + 0.08 * t
        bg_small = crop_rotate_zoom_pan(bg_src, bg["w"], bg["h"], bg_zoom, -angle * 0.4, -px * 0.4, -py * 0.4, pan_is_view_frac=view_frac)
        frame = cv2.resize(bg_small, (out_w, out_h), interpolation=cv2.INTER_LINEAR).astype(np.float32)
        if bg.get("apply_vignette"):
            frame *= vignette
    else:
        frame = np.full((out_h, out_w, 3), bg["bgr"], dtype=np.float32)

    cw, ch = asset["card_w"], asset["card_h"]
    iw, ih = asset["img_w"], asset["img_h"]
    pt, pl, pr, pb = asset["pad"]
    photo = crop_rotate_zoom_pan(raw_fg, iw, ih, zoom, angle, px, py, pan_is_view_frac=view_frac)

    if asset["frame_bgr"] is not None:
        card = np.full((ch, cw, 3), asset["frame_bgr"], dtype=np.uint8)
        card[pt:pt + ih, pl:pl + iw] = photo
    else:
        card = photo

    if asset["border_info"] is not None:
        bw_px, b_bgr, b_alpha = asset["border_info"]
        border_overlay = card.copy()
        if asset["radius"] > 0:
            # Draw clean rounded rectangle border
            r = max(1, min(asset["radius"], min(cw, ch) // 4))
            half_t = max(1, bw_px // 2)
            pts_lines = [
                ((r, half_t), (cw - r, half_t)),
                ((r, ch - 1 - half_t), (cw - r, ch - 1 - half_t)),
                ((half_t, r), (half_t, ch - r)),
                ((cw - 1 - half_t, r), (cw - 1 - half_t, ch - r)),
            ]
            for p1, p2 in pts_lines:
                cv2.line(border_overlay, p1, p2, b_bgr, bw_px, lineType=cv2.LINE_AA)
            cv2.ellipse(border_overlay, (r, r), (r - half_t, r - half_t), 180, 0, 90, b_bgr, bw_px, lineType=cv2.LINE_AA)
            cv2.ellipse(border_overlay, (cw - 1 - r, r), (r - half_t, r - half_t), 270, 0, 90, b_bgr, bw_px, lineType=cv2.LINE_AA)
            cv2.ellipse(border_overlay, (cw - 1 - r, ch - 1 - r), (r - half_t, r - half_t), 0, 0, 90, b_bgr, bw_px, lineType=cv2.LINE_AA)
            cv2.ellipse(border_overlay, (r, ch - 1 - r), (r - half_t, r - half_t), 90, 0, 90, b_bgr, bw_px, lineType=cv2.LINE_AA)
        else:
            cv2.rectangle(border_overlay, (0, 0), (cw - 1, ch - 1), b_bgr, bw_px)
        card = cv2.addWeighted(card, 1.0 - b_alpha, border_overlay, b_alpha, 0.0)

    card_f = card.astype(np.float32)
    mask = asset["inner_mask"]
    rot_deg = asset["rot_deg"]
    if abs(rot_deg) > 0.05:
        rw, rh = asset["rot_w"], asset["rot_h"]
        buf_c = np.zeros((rh, rw, 3), dtype=np.float32)
        buf_m = np.zeros((rh, rw), dtype=np.float32)
        ox, oy = (rw - cw) // 2, (rh - ch) // 2
        buf_c[oy:oy + ch, ox:ox + cw] = card_f
        buf_m[oy:oy + ch, ox:ox + cw] = mask[:, :, 0]
        M_rot = cv2.getRotationMatrix2D((rw / 2.0, rh / 2.0), rot_deg, 1.0)
        card_f = cv2.warpAffine(buf_c, M_rot, (rw, rh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        mask = cv2.warpAffine(buf_m, M_rot, (rw, rh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)[:, :, None]
        cw_use, ch_use = rw, rh
    else:
        cw_use, ch_use = cw, ch

    sway_x = int(round(10.0 * sway * math.sin(t_sec * 2.1))) if sway > 0 else 0
    sway_y = int(round(12.0 * sway * math.cos(t_sec * 1.7))) if sway > 0 else 0
    x1 = max(0, min(out_w - cw_use, (out_w - cw_use) // 2 + sway_x))
    y1 = max(0, min(out_h - ch_use, (out_h - ch_use) // 2 + sway_y))

    if asset["shadow_alpha"] is not None:
        pad = asset["shadow_pad"]
        sx1, sy1 = x1 - pad, y1 - pad
        sx2, sy2 = sx1 + cw_use + 2 * pad, sy1 + ch_use + 2 * pad
        fx1, fy1 = max(0, sx1), max(0, sy1)
        fx2, fy2 = min(out_w, sx2), min(out_h, sy2)
        sa = asset["shadow_alpha"][(fy1 - sy1):(fy2 - sy1), (fx1 - sx1):(fx2 - sx1), None]
        frame[fy1:fy2, fx1:fx2] *= (1.0 - sa)

    roi = frame[y1:y1 + ch_use, x1:x1 + cw_use]
    frame[y1:y1 + ch_use, x1:x1 + cw_use] = card_f * mask + roi * (1.0 - mask)
    out_u8 = np.clip(frame, 0, 255).astype(np.uint8)
    return _apply_overlay(out_u8, asset.get("overlay"))


def _scale_frame_centered(frame: np.ndarray, scale: float) -> np.ndarray:
    if abs(scale - 1.0) < 0.002:
        return frame
    h, w = frame.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), 0.0, scale)
    return cv2.warpAffine(frame, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def _render_transition_frame(
    asset_a: Dict,
    local_a: int,
    asset_b: Dict,
    local_b: int,
    transition_name: str,
    alpha_raw: float,
    out_w: int,
    out_h: int,
    fps: int,
    vignette: np.ndarray,
) -> np.ndarray:
    tr_item = TRANSITIONS_BY_ID.get(transition_name, TRANSITIONS_BY_ID["cross_dissolve"])
    tcfg = tr_item.get("config", {})
    ttype = tcfg.get("type", "fade")
    p = _eval_easing(alpha_raw, tcfg.get("easing", "easeInOutSine"))

    a = _render_slide_frame(asset_a, local_a, out_w, out_h, fps, vignette)
    b = _render_slide_frame(asset_b, local_b, out_w, out_h, fps, vignette)

    if ttype == "fade":
        return cv2.addWeighted(a, 1.0 - p, b, p, 0.0)

    if ttype == "slide":
        direction = tcfg.get("direction", "left")
        shift = int(round(p * out_w))
        canvas = np.zeros_like(a)
        a_dim = (a.astype(np.float32) * (1.0 - 0.35 * p)).astype(np.uint8)
        if direction == "right":
            a_shift = int(round(p * out_w * 0.25))
            if a_shift < out_w:
                canvas[:, a_shift:] = a_dim[:, :out_w - a_shift]
            if shift > 0:
                canvas[:, :shift] = b[:, out_w - shift:]
        else:  # left
            a_shift = int(round(p * out_w * 0.25))
            if a_shift < out_w:
                canvas[:, :out_w - a_shift] = a_dim[:, a_shift:]
            if shift > 0:
                canvas[:, out_w - shift:] = b[:, :shift]
        return canvas

    if ttype == "push":
        direction = tcfg.get("direction", "up")
        canvas = np.zeros_like(a)
        if direction == "up":
            shift = int(round(p * out_h))
            if shift < out_h:
                canvas[:out_h - shift, :] = a[shift:, :]
            if shift > 0:
                canvas[out_h - shift:, :] = b[:shift, :]
        else:
            shift = int(round(p * out_w))
            if shift < out_w:
                canvas[:, :out_w - shift] = a[:, shift:]
            if shift > 0:
                canvas[:, out_w - shift:] = b[:, :shift]
        return canvas

    if ttype == "zoom_transition":
        out_s = float(tcfg.get("outgoingScale", 1.6))
        in_s = float(tcfg.get("incomingStartScale", 0.6))
        s_a = 1.0 + (out_s - 1.0) * p
        s_b = in_s + (1.0 - in_s) * p
        fa = _scale_frame_centered(a, s_a)
        fb = _scale_frame_centered(b, s_b)
        return cv2.addWeighted(fa, 1.0 - p, fb, p, 0.0)

    if ttype == "flash_color":
        col_bgr = np.array(_parse_hex_bgr(tcfg.get("color", "#FFFFFF")), dtype=np.float32)
        if alpha_raw < 0.5:
            k = smoothstep(alpha_raw * 2.0)
            out = a.astype(np.float32) * (1.0 - k) + col_bgr * k
        else:
            k = smoothstep((alpha_raw - 0.5) * 2.0)
            out = col_bgr * (1.0 - k) + b.astype(np.float32) * k
        return np.clip(out, 0, 255).astype(np.uint8)

    if ttype == "blur_fade":
        max_blur = float(tcfg.get("maxBlurPx", 25)) * (min(out_w, out_h) / 1080.0)
        sigma = max(0.5, max_blur * math.sin(math.pi * alpha_raw))
        ba = cv2.GaussianBlur(a, (0, 0), sigmaX=sigma, sigmaY=sigma)
        bb = cv2.GaussianBlur(b, (0, 0), sigmaX=sigma, sigmaY=sigma)
        return cv2.addWeighted(ba, 1.0 - p, bb, p, 0.0)

    if ttype == "wipe":
        cut_x = p * out_w
        feather = max(4.0, out_w * 0.015)
        xs = np.arange(out_w, dtype=np.float32)
        alpha_1d = np.clip((cut_x - xs) / feather + 0.5, 0.0, 1.0)[None, :, None]
        out = b.astype(np.float32) * alpha_1d + a.astype(np.float32) * (1.0 - alpha_1d)
        return np.clip(out, 0, 255).astype(np.uint8)

    if ttype == "smooth_slide":
        direction = tcfg.get("direction", "left")
        canvas = np.zeros_like(a)
        a_dim = (a.astype(np.float32) * (1.0 - 0.30 * p)).astype(np.uint8)
        if direction == "right":
            shift = int(round(p * out_w))
            a_shift = int(round(p * out_w * 0.25))
            if a_shift < out_w:
                canvas[:, a_shift:] = a_dim[:, :out_w - a_shift]
            if shift > 0:
                canvas[:, :shift] = b[:, out_w - shift:]
        elif direction == "up":
            shift = int(round(p * out_h))
            a_shift = int(round(p * out_h * 0.25))
            if a_shift < out_h:
                canvas[:out_h - a_shift, :] = a_dim[a_shift:, :]
            if shift > 0:
                canvas[out_h - shift:, :] = b[:shift, :]
        else:  # left
            shift = int(round(p * out_w))
            a_shift = int(round(p * out_w * 0.25))
            if a_shift < out_w:
                canvas[:, :out_w - a_shift] = a_dim[:, a_shift:]
            if shift > 0:
                canvas[:, out_w - shift:] = b[:, :shift]
        return cv2.addWeighted(canvas, 0.85 + 0.15 * p, b, 0.15 * p * (1.0 - p), 0.0)

    if ttype == "curtain_open":
        axis = tcfg.get("axis", "horizontal")
        if axis == "vertical":
            half = (p * out_h) / 2.0
            cy = out_h / 2.0
            feather = max(4.0, out_h * 0.015)
            ys = np.arange(out_h, dtype=np.float32)
            mask = np.clip((half - np.abs(ys - cy)) / feather + 0.5, 0.0, 1.0)[:, None, None]
        else:
            half = (p * out_w) / 2.0
            cx = out_w / 2.0
            feather = max(4.0, out_w * 0.015)
            xs = np.arange(out_w, dtype=np.float32)
            mask = np.clip((half - np.abs(xs - cx)) / feather + 0.5, 0.0, 1.0)[None, :, None]
        out = b.astype(np.float32) * mask + a.astype(np.float32) * (1.0 - mask)
        return np.clip(out, 0, 255).astype(np.uint8)

    if ttype == "pixelize":
        factor = max(1, int(round(1.0 + max(8.0, min(out_w, out_h) / 18.0) * math.sin(math.pi * alpha_raw))))
        if factor > 1:
            sw = max(4, out_w // factor)
            sh = max(4, out_h // factor)
            pa = cv2.resize(cv2.resize(a, (sw, sh), interpolation=cv2.INTER_AREA), (out_w, out_h), interpolation=cv2.INTER_NEAREST)
            pb = cv2.resize(cv2.resize(b, (sw, sh), interpolation=cv2.INTER_AREA), (out_w, out_h), interpolation=cv2.INTER_NEAREST)
            return cv2.addWeighted(pa, 1.0 - p, pb, p, 0.0)
        return cv2.addWeighted(a, 1.0 - p, b, p, 0.0)

    if ttype == "radial":
        cy, cx = out_h / 2.0, out_w / 2.0
        ys, xs = np.ogrid[:out_h, :out_w]
        ang = np.arctan2(xs - cx, -(ys - cy))
        ang_norm = np.where(ang < 0, ang + 2.0 * math.pi, ang) / (2.0 * math.pi)
        feather = 0.025
        mask = np.clip((p - ang_norm) / feather + 0.5, 0.0, 1.0)[:, :, None].astype(np.float32)
        out = b.astype(np.float32) * mask + a.astype(np.float32) * (1.0 - mask)
        return np.clip(out, 0, 255).astype(np.uint8)

    if ttype == "circle_open":
        cy, cx = out_h / 2.0, out_w / 2.0
        max_r = math.hypot(cx, cy)
        r_cur = p * max_r
        feather = max(6.0, max_r * 0.02)
        ys, xs = np.ogrid[:out_h, :out_w]
        dist = np.hypot(xs - cx, ys - cy)
        mask = np.clip((r_cur - dist) / feather + 0.5, 0.0, 1.0)[:, :, None].astype(np.float32)
        out = b.astype(np.float32) * mask + a.astype(np.float32) * (1.0 - mask)
        return np.clip(out, 0, 255).astype(np.uint8)

    if ttype == "diag_tl":
        xs = (np.arange(out_w, dtype=np.float32) / max(1, out_w))[None, :]
        ys = (np.arange(out_h, dtype=np.float32) / max(1, out_h))[:, None]
        diag = (xs + ys) * 0.5
        feather = 0.025
        mask = np.clip((p - diag) / feather + 0.5, 0.0, 1.0)[:, :, None].astype(np.float32)
        out = b.astype(np.float32) * mask + a.astype(np.float32) * (1.0 - mask)
        return np.clip(out, 0, 255).astype(np.uint8)

    if ttype == "dissolve":
        bayer4 = np.array([
            [0, 8, 2, 10],
            [12, 4, 14, 6],
            [3, 11, 1, 9],
            [15, 7, 13, 5],
        ], dtype=np.float32) / 16.0
        block = max(2, min(out_w, out_h) // 180)
        tile_small = np.kron(bayer4, np.ones((block, block), dtype=np.float32))
        rep_y = (out_h + tile_small.shape[0] - 1) // tile_small.shape[0]
        rep_x = (out_w + tile_small.shape[1] - 1) // tile_small.shape[1]
        noise = np.tile(tile_small, (rep_y, rep_x))[:out_h, :out_w]
        mask = (noise < p).astype(np.float32)[:, :, None]
        soft_blend = cv2.addWeighted(a, 1.0 - p, b, p, 0.0).astype(np.float32)
        hard_dissolve = b.astype(np.float32) * mask + a.astype(np.float32) * (1.0 - mask)
        out = hard_dissolve * 0.72 + soft_blend * 0.28
        return np.clip(out, 0, 255).astype(np.uint8)

    return cv2.addWeighted(a, 1.0 - p, b, p, 0.0)


def _build_music_track_spec(
    idx: int,
    label: str,
    track_path: Optional[str],
    start_sec: float,
    end_sec: Optional[float],
    volume: float,
    muted: bool,
    dur: float,
    audio_fade: bool,
) -> Optional[Tuple[List[str], str]]:
    """Build FFmpeg input args + filter chain using atrim, asetpts, volume for a music track."""
    if not track_path or not os.path.isfile(track_path) or muted:
        return None
    track_abs = _normalize_abs_path(track_path)
    vol = _safe_finite_float(volume, 1.0, min_val=0.0, max_val=1.5)
    if vol <= 0.001:
        return None

    dur_safe = _safe_finite_float(dur, 1.0, min_val=0.1)
    start_s = _safe_finite_float(start_sec, 0.0, min_val=0.0)
    end_s = _safe_finite_float(end_sec, start_s, min_val=0.0) if end_sec is not None else None
    explicit_clip = end_s is not None and end_s > start_s + 0.1

    if explicit_clip:
        clip_dur = max(0.05, min(dur_safe, end_s - start_s))
        trim_end = start_s + clip_dur
        in_args = ["-i", track_abs]
        active_dur = clip_dur
    else:
        trim_end = start_s + dur_safe
        in_args = ["-stream_loop", "-1", "-t", f"{trim_end + 0.5:.3f}", "-i", track_abs]
        active_dur = dur_safe

    ops = [
        f"atrim=start={start_s:.3f}:end={trim_end:.3f}",
        "asetpts=PTS-STARTPTS",
        "aformat=sample_rates=44100:channel_layouts=stereo",
        f"volume={vol:.3f}",
    ]
    if audio_fade and active_dur > 0.2:
        fade_d = min(1.5, active_dur * 0.25)
        fade_st = max(0.0, active_dur - fade_d)
        ops.append(f"afade=t=in:st=0:d={fade_d:.3f},afade=t=out:st={fade_st:.3f}:d={fade_d:.3f}")
    elif explicit_clip and active_dur > 0.6:
        fade_tail = min(0.5, active_dur * 0.2)
        fade_st = max(0.0, active_dur - fade_tail)
        ops.append(f"afade=t=out:st={fade_st:.3f}:d={fade_tail:.3f}")

    chain = f"[{idx}:a]{','.join(ops)}[{label}]"
    return in_args, chain


def _premix_audio_to_wav(
    ffmpeg_exe: str,
    audible_clips: List[Tuple[int, SlideSpec, TimelineSegment, float]],
    fps: int,
    dur: float,
    v_vol: float,
    config: RenderConfig,
) -> Optional[str]:
    """Pre-mix Audio 1, Audio 2, and video clip audio tracks using atrim/asetpts/volume/amix."""
    mix_cmd: List[str] = [ffmpeg_exe, "-y", "-hide_banner", "-loglevel", "error"]
    filter_chains: List[str] = []
    mix_labels: List[str] = []
    next_inp = 0

    for k, sp, seg, read_dur in audible_clips:
        st_c = _safe_finite_float(sp.trim_start, 0.0, min_val=0.0)
        safe_read = _safe_finite_float(read_dur, 0.1, min_val=0.05)
        delay_ms = max(0, int(round((seg.start_frame / float(fps)) * 1000.0)))
        mix_cmd.extend(["-i", _normalize_abs_path(sp.image_path)])
        fi_d = min(0.06, safe_read * 0.25)
        fo_d = min(0.08, safe_read * 0.25)
        fo_st = max(0.0, safe_read - fo_d)
        lbl = f"va{k}"
        filter_chains.append(
            f"[{next_inp}:a]atrim=start={st_c:.3f}:end={st_c + safe_read:.3f},"
            f"asetpts=PTS-STARTPTS,"
            f"aformat=sample_rates=44100:channel_layouts=stereo,"
            f"volume={v_vol:.3f},afade=t=in:st=0:d={fi_d:.3f},"
            f"afade=t=out:st={fo_st:.3f}:d={fo_d:.3f},"
            f"adelay={delay_ms}|{delay_ms}[{lbl}]"
        )
        mix_labels.append(f"[{lbl}]")
        next_inp += 1

    t1 = _build_music_track_spec(
        idx=next_inp,
        label="bgm1",
        track_path=config.audio_path,
        start_sec=config.audio_start_sec,
        end_sec=config.audio_end_sec,
        volume=config.audio_volume,
        muted=config.audio1_muted,
        dur=dur,
        audio_fade=config.audio_fade,
    )
    if t1 is not None:
        in_args, chain = t1
        mix_cmd.extend(in_args)
        filter_chains.append(chain)
        mix_labels.append("[bgm1]")
        next_inp += 1

    t2 = _build_music_track_spec(
        idx=next_inp,
        label="bgm2",
        track_path=config.audio2_path,
        start_sec=config.audio2_start_sec,
        end_sec=config.audio2_end_sec,
        volume=config.audio2_volume,
        muted=config.audio2_muted,
        dur=dur,
        audio_fade=config.audio_fade,
    )
    if t2 is not None:
        in_args, chain = t2
        mix_cmd.extend(in_args)
        filter_chains.append(chain)
        mix_labels.append("[bgm2]")
        next_inp += 1

    if not mix_labels:
        return None

    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp_wav = _normalize_abs_path(tmp.name)
    tmp.close()

    dur_safe = _safe_finite_float(dur, 1.0, min_val=0.1)
    if len(mix_labels) == 1:
        filter_chains.append(
            f"{mix_labels[0]}apad=whole_dur={dur_safe:.3f},atrim=start=0:end={dur_safe:.3f},asetpts=PTS-STARTPTS[aout]"
        )
    else:
        filter_chains.append(
            f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=longest:"
            f"dropout_transition=2:normalize=0,apad=whole_dur={dur_safe:.3f},"
            f"atrim=start=0:end={dur_safe:.3f},asetpts=PTS-STARTPTS[aout]"
        )

    audio_fc = ";".join(filter_chains)
    audio_fc_script: Optional[str] = None
    if len(audio_fc) > 250:
        fc_script_flag, _ = _get_filter_script_flags(ffmpeg_exe)
        audio_fc_script = _write_filter_script(audio_fc)
        mix_cmd.extend([fc_script_flag, audio_fc_script])
    else:
        mix_cmd.extend(["-filter_complex", audio_fc])

    mix_cmd.extend([
        "-map", "[aout]",
        "-t", f"{dur_safe:.3f}",
        "-c:a", "pcm_s16le",
        "-ar", "44100",
        "-ac", "2",
        tmp_wav,
    ])
    try:
        res = subprocess.run(mix_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    finally:
        if audio_fc_script and os.path.exists(audio_fc_script):
            try:
                os.remove(audio_fc_script)
            except OSError:
                pass
    if res.returncode != 0:
        err_msg = res.stderr.decode("utf-8", errors="replace")[-600:]
        try:
            os.remove(tmp_wav)
        except OSError:
            pass
        raise RuntimeError(f"FFmpeg audio premix lỗi ({res.returncode}): {err_msg}")
    return tmp_wav


def render_video(
    config: RenderConfig,
    progress_cb: Optional[Callable[[int, int], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> TimelinePlan:
    """Render slideshow video to config.output_path and return the realized TimelinePlan."""
    if config.aspect_ratio not in ASPECT_RATIOS:
        raise ValueError(f"Tỉ lệ khung hình không hỗ trợ: {config.aspect_ratio}")

    safe_out_path = _sanitize_output_path(config.output_path)
    if safe_out_path != config.output_path:
        config = replace(config, output_path=safe_out_path)

    base_w, base_h = ASPECT_RATIOS[config.aspect_ratio]
    res_scale = _safe_finite_float(config.resolution_scale, 1.0, min_val=0.25, max_val=1.0)
    out_w = max(64, (int(round(base_w * res_scale)) // 2) * 2)
    out_h = max(64, (int(round(base_h * res_scale)) // 2) * 2)

    plan = compute_timeline(config)
    os.makedirs(os.path.dirname(safe_out_path), exist_ok=True)

    graded_cache: Dict[str, np.ndarray] = {}
    assets = [
        _prepare_slide_asset(config.slides, seg, out_w, out_h, config, graded_cache, fps=plan.fps)
        for seg in plan.segments
    ]
    vignette = make_vignette(out_w, out_h, strength=0.30 if config.particles != "sparks" else 0.34)

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg_exe,
        "-y",
        "-hide_banner",
        "-loglevel", "error",
        "-progress", "pipe:1",
        "-nostats",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24",
        "-s", f"{out_w}x{out_h}",
        "-r", str(plan.fps),
        "-i", "-",
    ]

    dur = _safe_finite_float(plan.total_duration, 1.0, min_val=0.1)
    a1_vol = _safe_finite_float(config.audio_volume, 1.0, min_val=0.0, max_val=1.5)
    a2_vol = _safe_finite_float(config.audio2_volume, 0.5, min_val=0.0, max_val=1.5)
    has_a1 = bool(config.audio_path and os.path.isfile(config.audio_path) and not config.audio1_muted and a1_vol > 0.001)
    has_a2 = bool(config.audio2_path and os.path.isfile(config.audio2_path) and not config.audio2_muted and a2_vol > 0.001)
    v_vol = _safe_finite_float(config.video_volume, 1.0, min_val=0.0, max_val=1.5)
    audible_clips: List[Tuple[int, SlideSpec, TimelineSegment, float]] = []
    if v_vol > 0.005:
        for seg in plan.segments:
            sp = config.slides[seg.slide_index]
            if sp.media_type == "video" and sp.keep_audio:
                vinfo = probe_video_info(_normalize_abs_path(sp.image_path))
                if vinfo["has_audio"]:
                    st_c = _safe_finite_float(sp.trim_start, 0.0, min_val=0.0)
                    en_c = _safe_finite_float(sp.trim_end, vinfo["duration"], min_val=0.0) if sp.trim_end is not None else _safe_finite_float(vinfo["duration"], 0.0, min_val=0.0)
                    avail = max(0.05, en_c - st_c)
                    seg_dur = max(0.05, seg.clip_frames / float(plan.fps))
                    read_dur = min(seg_dur, avail)
                    if read_dur >= 0.08:
                        audible_clips.append((len(audible_clips), sp, seg, read_dur))

    mixed_audio_wav: Optional[str] = None
    audio_input_args: List[str] = []
    af_parts: List[str] = []

    if audible_clips or has_a1 or has_a2:
        mixed_audio_wav = _premix_audio_to_wav(
            ffmpeg_exe=ffmpeg_exe,
            audible_clips=audible_clips,
            fps=plan.fps,
            dur=dur,
            v_vol=v_vol,
            config=config,
        )
        if mixed_audio_wav:
            audio_input_args = ["-i", mixed_audio_wav]

    lyric_cues: List[LyricCue] = []
    if config.lyrics_enabled:
        if config.lyrics_cues:
            lyric_cues = sorted([c for c in config.lyrics_cues if c.text.strip() and c.end > c.start], key=lambda x: x.start)
        elif config.lyrics_text.strip():
            lyric_cues = parse_lyrics(config.lyrics_text, plan.total_duration)

    ass_temp_path: Optional[str] = None
    ass_filter: Optional[str] = None
    has_song_badge = bool(
        config.song_badge_enabled
        and ((config.song_badge_title or "").strip() or (config.song_badge_artist or "").strip())
    )
    if lyric_cues or has_song_badge:
        ov_dict = config.lyrics_style_overrides if isinstance(config.lyrics_style_overrides, dict) else {}
        st_obj = LYRIC_STYLES_BY_ID.get(config.lyrics_style, {})
        target_font = str(ov_dict.get("fontFamily") or "") or str(st_obj.get("config", {}).get("fontFamily", ""))
        if target_font:
            ensure_font_downloaded(target_font)
        # Always ensure bold Vietnamese fallback font is cached in fonts/ for .ass subtitles
        ensure_font_downloaded("Be Vietnam Pro")
        if has_song_badge:
            ensure_font_downloaded("Be Vietnam Pro")

        ass_text = build_ass_subtitle(
            lyric_cues,
            out_w=out_w,
            out_h=out_h,
            style=config.lyrics_style,
            position=config.lyrics_position,
            size=config.lyrics_size,
            animation=config.lyrics_animation,
            aspect_ratio=config.aspect_ratio,
            offset_sec=config.lyrics_offset,
            style_overrides=config.lyrics_style_overrides,
            lyric_box=config.lyric_box,
            text_style_preset=config.text_style_preset,
            multi_line_lyric=config.multi_line_lyric,
            song_badge_enabled=config.song_badge_enabled,
            song_badge_title=config.song_badge_title,
            song_badge_artist=config.song_badge_artist,
            song_badge_box=config.song_badge_box,
            total_duration=dur,
        )
        tmp_ass = tempfile.NamedTemporaryFile(mode="w", suffix=".ass", encoding="utf-8-sig", delete=False)
        tmp_ass.write(ass_text)
        ass_temp_path = _normalize_abs_path(tmp_ass.name)
        tmp_ass.close()
        esc_ass = ass_temp_path.replace("\\", "/").replace(":", "\\:")
        fonts_abs_dir = _normalize_abs_path(FONTS_DIR)
        os.makedirs(fonts_abs_dir, exist_ok=True)
        esc_fonts = fonts_abs_dir.replace("\\", "/").replace(":", "\\:")
        ass_filter = f"ass='{esc_ass}':fontsdir='{esc_fonts}'"

    vfx_filter = apply_pro_vfx(
        config.pro_vfx,
        config.beat_timestamps,
        out_w=out_w,
        out_h=out_h,
        total_duration=dur,
        intensity=config.pro_vfx_intensity,
    )
    vfx_script_path: Optional[str] = None
    blend_tmp_path: Optional[str] = None

    blend_mode = str(config.blend_overlay or "none").strip()
    blend_op = max(0.0, min(1.0, float(config.blend_overlay_opacity) / 100.0))
    use_screen_blend = blend_mode in ("light_leak", "vintage_dust") and blend_op > 0.005
    use_grain_blend = blend_mode == "film_grain" and blend_op > 0.005

    next_in_idx = 1
    audio_idx: Optional[int] = None
    if audio_input_args:
        cmd.extend(audio_input_args)
        audio_idx = next_in_idx
        next_in_idx += 1

    blend_idx: Optional[int] = None
    blend_gw = blend_gh = blend_frames = 0
    if use_screen_blend:
        tmp_b = tempfile.NamedTemporaryFile(suffix=".rgba", delete=False)
        blend_tmp_path = tmp_b.name
        tmp_b.close()
        blend_gw, blend_gh, blend_frames = generate_blend_overlay_clip(
            blend_mode, out_w, out_h, plan.fps, blend_tmp_path
        )
        cmd.extend([
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgba",
            "-s", f"{blend_gw}x{blend_gh}", "-r", str(plan.fps), "-i", blend_tmp_path,
        ])
        blend_idx = next_in_idx
        next_in_idx += 1

    use_fc = bool((config.waveform_enabled and audio_idx is not None) or use_screen_blend or use_grain_blend)

    if use_fc:
        fc_parts: List[str] = []
        v_lbl = "[0:v]"
        v_step = 0

        if vfx_filter:
            v_next = f"[vf{v_step}]"
            v_step += 1
            fc_parts.append(f"{v_lbl}{vfx_filter}{v_next}")
            v_lbl = v_next

        if use_grain_blend:
            v_next = f"[vf{v_step}]"
            v_step += 1
            fc_parts.append(
                f"{v_lbl}format=yuv420p,split[fga][fgb];[fgb]noise=alls=15:allf=t+u[fgn];"
                f"[fga][fgn]blend=all_expr='A*(1-{blend_op:.3f})+B*{blend_op:.3f}'{v_next}"
            )
            v_lbl = v_next

        if use_screen_blend and blend_idx is not None:
            v_rgba = f"[vrgba{v_step}]"
            v_next = f"[vf{v_step}]"
            v_step += 1
            fc_parts.append(f"{v_lbl}format=rgba{v_rgba}")
            fc_parts.append(
                f"[{blend_idx}:v]scale={out_w}:{out_h}:flags=bilinear,"
                f"loop=loop=-1:size={blend_frames}:start=0,"
                f"setpts=N/({plan.fps}*TB),trim=duration={dur:.3f},"
                f"format=rgba,colorchannelmixer=aa={blend_op:.3f}[bov]"
            )
            fc_parts.append(f"{v_rgba}[bov]overlay=0:0:shortest=1:format=rgb,format=yuv420p{v_next}")
            v_lbl = v_next

        audio_map_lbl = f"{audio_idx}:a:0" if audio_idx is not None else None
        if config.waveform_enabled and audio_idx is not None:
            aud_chain = ",".join(["aformat=sample_rates=44100:channel_layouts=stereo", *af_parts])
            norm_viz = normalize_box_dict(config.visualizer_box, min_w=0.08, min_h=0.03)
            if norm_viz is not None:
                wave_x = max(0, min(out_w - 16, int(round(norm_viz["x"] * out_w))))
                wave_y = max(0, min(out_h - 16, int(round(norm_viz["y"] * out_h))))
                wave_w = max(48, (min(out_w - wave_x, int(round(norm_viz["w"] * out_w))) // 2) * 2)
                wave_h = max(24, (min(out_h - wave_y, int(round(norm_viz["h"] * out_h))) // 2) * 2)
                wave_ov_expr = f"{wave_x}:{wave_y}:shortest=1"
            else:
                wave_w = max(120, (int(round(out_w * 0.92)) // 2) * 2)
                wave_h = max(36, (int(round(out_h * 0.085)) // 2) * 2)
                pad_b = max(10, int(round(out_h * 0.025)))
                wave_ov_expr = f"(W-w)/2:H-h-{pad_b}:shortest=1"
            fc_parts.append(f"[{audio_idx}:a]{aud_chain},asplit=2[aout][awave]")
            fc_parts.append(
                f"[awave]showwaves=s={wave_w}x{wave_h}:mode=cline:rate={plan.fps}:colors=0x38BDF8@0.72|0xA855F7@0.65,format=rgba[wave]"
            )
            ov_out = f"[vw{v_step}]"
            v_step += 1
            fc_parts.append(f"{v_lbl}[wave]overlay={wave_ov_expr}{ov_out}")
            v_lbl = ov_out
            audio_map_lbl = "[aout]"

        if ass_filter:
            fc_parts.append(f"{v_lbl}{ass_filter}[vout]")
            v_lbl = "[vout]"
        else:
            fc_parts.append(f"{v_lbl}null[vout]")

        fc_str = ";".join(fc_parts)
        if len(fc_str) > 250:
            fc_script_flag, _ = _get_filter_script_flags(ffmpeg_exe)
            vfx_script_path = _write_filter_script(fc_str)
            cmd.extend([fc_script_flag, vfx_script_path])
        else:
            cmd.extend(["-filter_complex", fc_str])

        cmd.extend(["-map", "[vout]"])
        if audio_map_lbl:
            cmd.extend(["-map", audio_map_lbl, "-c:a", "aac", "-b:a", "192k", "-shortest"])
        else:
            cmd.append("-an")
    else:
        if audio_idx is not None:
            cmd.extend(["-map", "0:v:0", "-map", f"{audio_idx}:a:0"])
            if af_parts:
                cmd.extend(["-af", ",".join(af_parts)])
            cmd.extend(["-c:a", "aac", "-b:a", "192k", "-shortest"])
        else:
            cmd.append("-an")

        vf_parts = [p for p in (vfx_filter, ass_filter) if p]
        combined_vf = ",".join(vf_parts) if vf_parts else None
        if combined_vf:
            if len(combined_vf) > 250:
                _, vf_script_flag = _get_filter_script_flags(ffmpeg_exe)
                vfx_script_path = _write_filter_script(combined_vf)
                cmd.extend([vf_script_flag, vfx_script_path])
            else:
                cmd.extend(["-vf", combined_vf])

    enc_info = detect_best_video_encoder()
    if out_w < 160 or out_h < 160:
        enc_args = list(VIDEO_ENCODER_PRIORITY[-1]["args"])
    else:
        enc_args = list(enc_info["args"])

    final_dur = round(_safe_finite_float(plan.total_duration, 1.0, min_val=0.1), 3)
    cmd.extend([
        "-t", f"{final_dur:.3f}",
        *enc_args,
        "-movflags", "+faststart",
        safe_out_path,
    ])

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    cb_lock = threading.Lock()
    max_done_frames = [0]

    def report_progress(done_frames: int) -> None:
        if progress_cb is None:
            return
        with cb_lock:
            clamped = max(max_done_frames[0], min(plan.total_frames, int(done_frames)))
            if clamped > max_done_frames[0] or clamped == plan.total_frames:
                max_done_frames[0] = clamped
                progress_cb(clamped, plan.total_frames)

    def _read_ffmpeg_progress() -> None:
        if proc.stdout is None:
            return
        try:
            for raw_line in iter(proc.stdout.readline, b""):
                line_str = raw_line.decode("utf-8", errors="replace").strip()
                if line_str == "progress=end":
                    report_progress(plan.total_frames)
                    break
                sec_done = _parse_ffmpeg_progress_line(line_str)
                if sec_done is not None and final_dur > 0.05:
                    frac = max(0.0, min(1.0, sec_done / final_dur))
                    eq_frames = int(round(frac * plan.total_frames))
                    report_progress(eq_frames)
        except Exception:
            pass

    prog_thread = threading.Thread(target=_read_ffmpeg_progress, daemon=True)
    prog_thread.start()

    particle_renderer = ParticleOverlayRenderer(out_w, out_h, config.particles)
    vinyl_renderer = (
        VinylOverlayRenderer(
            out_w,
            out_h,
            song_title=config.song_title,
            artist_name=config.artist_name,
            waveform_enabled=config.waveform_enabled and bool(audio_input_args),
            vinyl_box=config.vinyl_box,
        )
        if config.vinyl_enabled
        else None
    )
    cover_thumb_bgr: Optional[np.ndarray] = None
    if config.themed_frame == "spotify" and config.slides:
        first_slide = config.slides[0]
        if first_slide.media_type == "video":
            try:
                cap_c = cv2.VideoCapture(first_slide.image_path)
                ok_c, fr_c = cap_c.read()
                cap_c.release()
                if ok_c and fr_c is not None:
                    cover_thumb_bgr = fr_c
            except Exception:
                cover_thumb_bgr = None
        else:
            cover_thumb_bgr = graded_cache.get(first_slide.image_path)
            if cover_thumb_bgr is None:
                try:
                    cover_thumb_bgr = load_image_bgr(first_slide.image_path)
                except Exception:
                    cover_thumb_bgr = None

    themed_renderer = ThemedFrameRenderer(
        out_w,
        out_h,
        frame_id=config.themed_frame,
        total_duration=dur,
        song_title=config.song_title or config.song_badge_title,
        artist_name=config.artist_name or config.song_badge_artist,
        cover_bgr=cover_thumb_bgr,
    )
    intro_outro_id = config.intro_outro if config.intro_outro is not None else ("fade_black" if config.fade_in_out else "none")
    lyric_renderer = None  # Lyrics burned natively by FFmpeg libass (.ass) above

    seg_idx = 0
    num_segs = len(plan.segments)

    try:
        for f_idx in range(plan.total_frames):
            if cancel_event is not None and cancel_event.is_set():
                proc.kill()
                proc.wait()
                if os.path.exists(config.output_path):
                    os.remove(config.output_path)
                raise InterruptedError("Đã hủy quá trình xuất video.")

            # Advance segment pointer cleanly as f_idx progresses monotonically
            while seg_idx + 1 < num_segs and f_idx >= plan.segments[seg_idx].start_frame + plan.segments[seg_idx].clip_frames:
                seg_idx += 1

            seg_a = plan.segments[seg_idx]
            local_a = f_idx - seg_a.start_frame

            if seg_idx + 1 < num_segs and f_idx >= plan.segments[seg_idx + 1].start_frame and seg_a.overlap_after > 0:
                seg_b = plan.segments[seg_idx + 1]
                local_b = f_idx - seg_b.start_frame
                alpha_raw = local_b / float(seg_a.overlap_after)
                out = _render_transition_frame(
                    assets[seg_idx], local_a,
                    assets[seg_idx + 1], local_b,
                    seg_a.transition_after, alpha_raw,
                    out_w, out_h, plan.fps, vignette,
                )
            else:
                out = _render_slide_frame(assets[seg_idx], local_a, out_w, out_h, plan.fps, vignette)

            t_sec = f_idx / float(plan.fps)
            out = particle_renderer.render(out, t_sec)
            if vinyl_renderer is not None:
                out = vinyl_renderer.render(out, t_sec)
            out = themed_renderer.render(out, t_sec)

            if lyric_renderer is not None:
                out = lyric_renderer.render_at_time(out, lyric_cues, t_sec, offset_sec=config.lyrics_offset)

            out = apply_intro_outro(out, t_sec, plan.total_duration, intro_outro_id)

            try:
                proc.stdin.write(out.tobytes())
            except BrokenPipeError:
                err_tail = proc.stderr.read().decode("utf-8", errors="replace")[-600:] if proc.stderr else ""
                raise RuntimeError(f"FFmpeg đã đóng luồng sớm: {err_tail}")
            # Keep feed-side progress slightly under total_frames so FFmpeg flush/progress=end finishes smoothly
            if progress_cb is not None and (f_idx % 5 == 0 or f_idx == plan.total_frames - 1):
                feed_done = max(1, min(plan.total_frames - 1 if plan.total_frames > 1 else 1, int(round((f_idx + 1) * 0.92))))
                report_progress(feed_done)

        proc.stdin.close()
        prog_thread.join(timeout=6.0)
        stderr_bytes = proc.stderr.read()
        proc.stderr.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg lỗi ({ret}): {stderr_bytes.decode('utf-8', errors='replace')[-600:]}")
        report_progress(plan.total_frames)
    except Exception:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        raise
    finally:
        for ast in assets:
            if ast.get("video_pipe") is not None:
                ast["video_pipe"].close()
            for sl in ast.get("slots", []) or []:
                if sl.get("video_pipe") is not None:
                    sl["video_pipe"].close()
        for stream in (proc.stdin, proc.stdout, proc.stderr):
            if stream and not stream.closed:
                try:
                    stream.close()
                except OSError:
                    pass
        if mixed_audio_wav and os.path.exists(mixed_audio_wav):
            try:
                os.remove(mixed_audio_wav)
            except OSError:
                pass
        if blend_tmp_path and os.path.exists(blend_tmp_path):
            try:
                os.remove(blend_tmp_path)
            except OSError:
                pass
        if vfx_script_path and os.path.exists(vfx_script_path):
            try:
                os.remove(vfx_script_path)
            except OSError:
                pass
        if ass_temp_path and os.path.exists(ass_temp_path):
            try:
                os.remove(ass_temp_path)
            except OSError:
                pass

    return plan


def adapt_lyric_overrides_for_ratio(
    base_overrides: Optional[Dict[str, Any]],
    source_ratio: str,
    target_ratio: str,
    lyrics_position: str = "bottom_safe",
) -> Dict[str, Any]:
    """Scale lyric fontSize and adapt Y coordinate responsively when batch-exporting across ratios."""
    ov = dict(base_overrides) if isinstance(base_overrides, dict) else {}
    if target_ratio == source_ratio:
        return ov

    base_scale = float(ov.get("fontScalePercent") or 100.0)
    src_wide = source_ratio in ("16:9", "21:9")
    dst_wide = target_ratio in ("16:9", "21:9")
    if dst_wide and not src_wide:
        ov["fontScalePercent"] = max(60.0, min(180.0, round(base_scale * 0.88, 1)))
    elif target_ratio == "1:1" and source_ratio in ("9:16", "4:5"):
        ov["fontScalePercent"] = max(60.0, min(180.0, round(base_scale * 0.94, 1)))
    elif target_ratio in ("9:16", "4:5") and src_wide:
        ov["fontScalePercent"] = max(60.0, min(180.0, round(base_scale * 1.08, 1)))

    raw_y = ov.get("yPercent")
    y_val = float(raw_y) if raw_y is not None else (18.0 if lyrics_position == "top_safe" else (50.0 if lyrics_position == "center" else 76.0))
    if y_val >= 70.0 or (raw_y is None and lyrics_position == "bottom_safe"):
        if target_ratio in ("16:9", "21:9"):
            ov["yPercent"] = 85.0
        elif target_ratio == "1:1":
            ov["yPercent"] = 82.0
        elif target_ratio in ("9:16", "4:5"):
            ov["yPercent"] = min(76.0, y_val) if target_ratio == "9:16" else 78.0
    elif y_val <= 25.0:
        ov["yPercent"] = 16.0 if dst_wide else 18.0
    else:
        ov["yPercent"] = 50.0

    return ov


def adapt_vinyl_box_for_ratio(
    vinyl_box: Optional[Dict[str, float]],
    source_ratio: str,
    target_ratio: str,
) -> Optional[Dict[str, float]]:
    """Keep a normalized vinyl_box visually 1:1 square across target aspect ratios."""
    vb = normalize_box_dict(vinyl_box, min_w=0.04, min_h=0.04)
    if vb is None or source_ratio == target_ratio:
        return vb
    sw, sh = ASPECT_RATIOS.get(source_ratio, (1080, 1920))
    dw, dh = ASPECT_RATIOS.get(target_ratio, (1080, 1920))
    src_min = float(min(sw, sh))
    dst_min = float(min(dw, dh))
    disc_frac = min(vb["w"] * sw, vb["h"] * sh) / src_min
    new_px = max(32.0, disc_frac * dst_min)
    nw = max(0.04, min(0.9, new_px / float(dw)))
    nh = max(0.04, min(0.9, new_px / float(dh)))
    nx = max(0.0, min(1.0 - nw, vb["x"]))
    ny = max(0.0, min(1.0 - nh, vb["y"]))
    return {"x": round(nx, 4), "y": round(ny, 4), "w": round(nw, 4), "h": round(nh, 4)}


def render_batch_videos(
    base_config: RenderConfig,
    ratios: List[str],
    progress_cb: Optional[Callable[[int, int], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> List[Dict[str, Any]]:
    """Render one project across multiple aspect ratios with responsive layout & lyric adaptation."""
    clean_ratios: List[str] = []
    for r in ratios:
        if r in ASPECT_RATIOS and r not in clean_ratios:
            clean_ratios.append(r)
    if not clean_ratios:
        clean_ratios = [base_config.aspect_ratio]

    if len(clean_ratios) == 1:
        cfg = replace(
            base_config,
            aspect_ratio=clean_ratios[0],
            lyrics_style_overrides=adapt_lyric_overrides_for_ratio(
                base_config.lyrics_style_overrides,
                base_config.aspect_ratio,
                clean_ratios[0],
                base_config.lyrics_position,
            ),
        )
        plan = render_video(cfg, progress_cb=progress_cb, cancel_event=cancel_event)
        return [{
            "aspectRatio": clean_ratios[0],
            "outputPath": cfg.output_path,
            "duration": plan.total_duration,
            "totalFrames": plan.total_frames,
        }]

    plan_preview = compute_timeline(base_config)
    total_all_frames = max(1, plan_preview.total_frames * len(clean_ratios))
    safe_base_out = _sanitize_output_path(base_config.output_path)
    stem, ext = os.path.splitext(safe_base_out)
    results: List[Dict[str, Any]] = []

    for r_idx, ratio in enumerate(clean_ratios):
        if cancel_event is not None and cancel_event.is_set():
            raise InterruptedError("Đã hủy quá trình xuất video.")
        tag = ratio.replace(":", "x")
        out_p = _sanitize_output_path(f"{stem}_{tag}{ext or '.mp4'}")
        adapted_ov = adapt_lyric_overrides_for_ratio(
            base_config.lyrics_style_overrides,
            base_config.aspect_ratio,
            ratio,
            base_config.lyrics_position,
        )
        adapted_vinyl = adapt_vinyl_box_for_ratio(
            base_config.vinyl_box,
            base_config.aspect_ratio,
            ratio,
        )
        sub_cfg = replace(
            base_config,
            aspect_ratio=ratio,
            output_path=out_p,
            lyrics_style_overrides=adapted_ov,
            vinyl_box=adapted_vinyl,
        )
        offset_frames = r_idx * plan_preview.total_frames

        def sub_cb(done: int, _sub_total: int, off: int = offset_frames) -> None:
            if progress_cb is not None:
                progress_cb(min(total_all_frames, off + done), total_all_frames)

        plan = render_video(sub_cfg, progress_cb=sub_cb, cancel_event=cancel_event)
        results.append({
            "aspectRatio": ratio,
            "outputPath": out_p,
            "duration": plan.total_duration,
            "totalFrames": plan.total_frames,
        })

    return results
