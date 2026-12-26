"""Lyric parsing (.lrc, .srt, plain text), smart wrapping, and animated Pillow rendering."""

from __future__ import annotations

import json
import math
import os
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

_PRESETS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lyric_presets.json")
with open(_PRESETS_PATH, "r", encoding="utf-8") as _f:
    _PRESETS_DATA = json.load(_f)

LYRIC_ANIMATIONS_LIST: List[Dict] = _PRESETS_DATA["lyricAnimations"]
LYRIC_ANIMATIONS_BY_ID: Dict[str, Dict] = {item["id"]: item for item in LYRIC_ANIMATIONS_LIST}

LYRIC_STYLES_LIST: List[Dict] = _PRESETS_DATA["lyricStyles"]
LYRIC_STYLES_BY_ID: Dict[str, Dict] = {item["id"]: item for item in LYRIC_STYLES_LIST}

LYRIC_POSITIONS_LIST: List[Dict] = _PRESETS_DATA["lyricPositions"]
LYRIC_POSITIONS_BY_ID: Dict[str, Dict] = {item["id"]: item for item in LYRIC_POSITIONS_LIST}

# Legacy compatibility dictionaries
LYRIC_STYLES: Dict[str, str] = {item["id"]: item["name"] for item in LYRIC_STYLES_LIST}
LYRIC_POSITIONS: Dict[str, str] = {item["id"]: item["name"] for item in LYRIC_POSITIONS_LIST}
LYRIC_SIZES: Dict[str, str] = {
    "small": "Nhỏ",
    "medium": "Vừa",
    "large": "Lớn",
}

TEXT_STYLE_PRESETS_LIST: List[Dict[str, str]] = [
    {"id": "clean_shadow", "name": "Đổ bóng mềm tiêu chuẩn (Clean Shadow)"},
    {"id": "neon_glow", "name": "Viền phát sáng Neon (Neon Glow)"},
    {"id": "hard_3d", "name": "Đổ bóng khối 3D cứng (Hard 3D)"},
    {"id": "cinema_pill", "name": "Nền khung tối điện ảnh (Cinema Pill)"},
    {"id": "outline_hollow", "name": "Chữ rỗng ruột viền đậm (Outline Hollow)"},
]
TEXT_STYLE_PRESETS_BY_ID: Dict[str, Dict[str, str]] = {item["id"]: item for item in TEXT_STYLE_PRESETS_LIST}

STYLE_ALIASES: Dict[str, str] = {
    "karaoke_2line": "modern_clean",
    "subtitle": "tiktok_bold_box",
    "center_chill": "aesthetic_handwriting",
}

POSITION_ALIASES: Dict[str, str] = {
    "bottom": "bottom_safe",
    "top": "top_safe",
}

LRC_TIME_RE = re.compile(r"\[(\d{1,3}):(\d{2})(?:[.:](\d{1,3}))?\]")
LRC_OFFSET_RE = re.compile(r"^\[offset:([+-]?\d+)\]$", re.IGNORECASE)
SRT_RANGE_RE = re.compile(
    r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})"
)


@dataclass
class LyricCue:
    start: float
    end: float
    text: str
    words: Optional[List[Dict[str, Any]]] = None


def _parse_srt_ts(h: str, m: str, s: str, ms: str) -> float:
    return int(h) * 3600.0 + int(m) * 60.0 + int(s) + int(ms) / 1000.0


def _lrc_match_to_sec(m: re.Match) -> float:
    mins = int(m.group(1))
    secs = int(m.group(2))
    frac_str = m.group(3)
    frac = int(frac_str) / (10.0 ** len(frac_str)) if frac_str else 0.0
    return mins * 60.0 + secs + frac


def parse_lyrics(raw_text: str, total_duration: float) -> List[LyricCue]:
    """Parse LRC, SRT, or plain multiline text into sorted LyricCue items."""
    text = (raw_text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return []

    if SRT_RANGE_RE.search(text):
        cues: List[LyricCue] = []
        for block in re.split(r"\n\s*\n", text):
            lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
            range_idx = next((i for i, ln in enumerate(lines) if SRT_RANGE_RE.search(ln)), None)
            if range_idx is None:
                continue
            m = SRT_RANGE_RE.search(lines[range_idx])
            if not m:
                continue
            st = _parse_srt_ts(m.group(1), m.group(2), m.group(3), m.group(4))
            en = _parse_srt_ts(m.group(5), m.group(6), m.group(7), m.group(8))
            body = " ".join(lines[range_idx + 1:]).strip()
            body = re.sub(r"<[^>]+>", "", body)
            if body and en > st:
                cues.append(LyricCue(start=st, end=en, text=body))
        cues.sort(key=lambda c: c.start)
        return cues

    if LRC_TIME_RE.search(text):
        offset_sec = 0.0
        entries: List[Tuple[float, str]] = []
        for raw_line in text.split("\n"):
            line = raw_line.strip()
            if not line:
                continue
            off_m = LRC_OFFSET_RE.match(line)
            if off_m:
                offset_sec = int(off_m.group(1)) / 1000.0
                continue
            matches = list(LRC_TIME_RE.finditer(line))
            if not matches:
                continue
            lyric_body = LRC_TIME_RE.sub("", line).strip()
            for m in matches:
                ts = max(0.0, _lrc_match_to_sec(m) + offset_sec)
                entries.append((ts, lyric_body))

        entries.sort(key=lambda x: x[0])
        cues = []
        for idx, (st, body) in enumerate(entries):
            if not body:
                continue
            next_st = entries[idx + 1][0] if idx + 1 < len(entries) else max(st + 4.0, total_duration)
            en = max(st + 0.4, min(next_st, st + 8.0))
            cues.append(LyricCue(start=st, end=en, text=body))
        return cues

    plain_lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
    if not plain_lines:
        return []
    dur = max(1.0, float(total_duration))
    lead = min(0.4, dur * 0.05)
    usable = max(0.5, dur - lead * 2.0)
    step = usable / len(plain_lines)
    return [
        LyricCue(start=lead + i * step, end=lead + (i + 1) * step, text=line)
        for i, line in enumerate(plain_lines)
    ]


def find_active_lyric(
    cues: List[LyricCue],
    t_sec: float,
    offset_sec: float = 0.0,
) -> Optional[Tuple[int, LyricCue, Optional[LyricCue], float]]:
    """Return (cue_idx, active_cue, next_cue, opacity) at t_sec."""
    if not cues:
        return None
    t = t_sec - offset_sec
    for idx, cue in enumerate(cues):
        if cue.start <= t < cue.end:
            fade_in = min(0.22, (cue.end - cue.start) * 0.25)
            fade_out = min(0.22, (cue.end - cue.start) * 0.25)
            alpha = 1.0
            if t - cue.start < fade_in and fade_in > 0:
                alpha = (t - cue.start) / fade_in
            elif cue.end - t < fade_out and fade_out > 0:
                alpha = (cue.end - t) / fade_out
            next_cue = cues[idx + 1] if idx + 1 < len(cues) else None
            return idx, cue, next_cue, max(0.0, min(1.0, alpha))
    return None


def _parse_rgba(color_str: str) -> Tuple[int, int, int, int]:
    s = (color_str or "").strip()
    if s.startswith("#") and len(s) == 7:
        return (int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16), 255)
    m = re.match(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*([\d.]+))?\s*\)", s)
    if m:
        r, g, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
        a = int(round((float(m.group(4)) if m.group(4) is not None else 1.0) * 255))
        return (r, g, b, max(0, min(255, a)))
    return (255, 255, 255, 255)


FONTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")

GOOGLE_FONT_URLS: Dict[str, str] = {
    "Dancing Script": "https://raw.githubusercontent.com/google/fonts/main/ofl/dancingscript/DancingScript%5Bwght%5D.ttf",
    "Pacifico": "https://raw.githubusercontent.com/google/fonts/main/ofl/pacifico/Pacifico-Regular.ttf",
    "Caveat": "https://raw.githubusercontent.com/google/fonts/main/ofl/caveat/Caveat%5Bwght%5D.ttf",
    "Mali": "https://raw.githubusercontent.com/google/fonts/main/ofl/mali/Mali-Bold.ttf",
    "Playfair Display": "https://raw.githubusercontent.com/google/fonts/main/ofl/playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf",
    "Cormorant Garamond": "https://raw.githubusercontent.com/google/fonts/main/ofl/cormorantgaramond/CormorantGaramond%5Bwght%5D.ttf",
    "Philosopher": "https://raw.githubusercontent.com/google/fonts/main/ofl/philosopher/Philosopher-Bold.ttf",
    "Be Vietnam Pro": "https://raw.githubusercontent.com/google/fonts/main/ofl/bevietnampro/BeVietnamPro-Bold.ttf",
    "Montserrat": "https://raw.githubusercontent.com/google/fonts/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf",
    "Anton": "https://raw.githubusercontent.com/google/fonts/main/ofl/anton/Anton-Regular.ttf",
    "Bungee": "https://raw.githubusercontent.com/google/fonts/main/ofl/bungee/Bungee-Regular.ttf",
    "Chakra Petch": "https://raw.githubusercontent.com/google/fonts/main/ofl/chakrapetch/ChakraPetch-Bold.ttf",
}


def extract_font_family_name(font_input: str) -> str:
    """Resolve CSS font-family string or font label into a canonical font name."""
    raw = (font_input or "").strip()
    if not raw:
        return ""
    low = raw.lower()
    for name in GOOGLE_FONT_URLS:
        if name.lower() in low:
            return name
    first = raw.split(",")[0].strip().strip("'\"").strip()
    return first


def ensure_font_downloaded(font_name: str) -> str:
    """Ensure the .ttf file for a supported Google Font exists in fonts/; download with 10s timeout if missing."""
    os.makedirs(FONTS_DIR, exist_ok=True)
    canonical = extract_font_family_name(font_name)
    url = GOOGLE_FONT_URLS.get(canonical)
    if not url:
        return ""
    raw_fname = os.path.basename(urllib.parse.unquote(urllib.parse.urlparse(url).path))
    safe_fname = re.sub(r"[^a-zA-Z0-9._-]+", "_", raw_fname)
    dest_path = os.path.join(FONTS_DIR, safe_fname)
    if os.path.isfile(dest_path) and os.path.getsize(dest_path) > 1024:
        return dest_path
    tmp_path = f"{dest_path}.part"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "VideoMakerApp/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = resp.read()
        if data and len(data) > 1024:
            with open(tmp_path, "wb") as f:
                f.write(data)
            os.replace(tmp_path, dest_path)
            return dest_path
    except Exception:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
    return ""


_ASS_FALLBACK_BOLD_MAP: Dict[str, str] = {
    "Montserrat": "Be Vietnam Pro",
    "Cormorant Garamond": "Playfair Display",
    "Caveat": "Mali",
}


def _load_font(size_px: int, font_family: str = "", font_weight: int = 700) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    canonical = extract_font_family_name(font_family)
    if canonical in _ASS_FALLBACK_BOLD_MAP and int(font_weight or 700) >= 600:
        canonical = _ASS_FALLBACK_BOLD_MAP[canonical]
    if canonical in GOOGLE_FONT_URLS:
        # Check already-cached .ttf in fonts/ without blocking offline unit tests unless present
        url = GOOGLE_FONT_URLS[canonical]
        raw_fname = os.path.basename(urllib.parse.unquote(urllib.parse.urlparse(url).path))
        safe_fname = re.sub(r"[^a-zA-Z0-9._-]+", "_", raw_fname)
        local_ttf = os.path.join(FONTS_DIR, safe_fname)
        if os.path.isfile(local_ttf) and os.path.getsize(local_ttf) > 1024:
            try:
                return ImageFont.truetype(local_ttf, size_px)
            except OSError:
                pass
    # Prefer cached BeVietnamPro-Bold.ttf for clean bold Vietnamese metrics when generic sans is used
    default_vn = os.path.join(FONTS_DIR, "BeVietnamPro-Bold.ttf")
    if int(font_weight or 700) >= 600 and os.path.isfile(default_vn) and os.path.getsize(default_vn) > 1024:
        fam_check = (font_family or "").lower()
        if not any(k in fam_check for k in ("script", "cursive", "serif", "georgia", "times", "courier", "mono", "impact")):
            try:
                return ImageFont.truetype(default_vn, size_px)
            except OSError:
                pass

    win_fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    fam_low = (font_family or "").lower()
    if "script" in fam_low or "cursive" in fam_low or "playwrite" in fam_low or "pacifico" in fam_low or "caveat" in fam_low or "mali" in fam_low:
        candidates = ["segoeprb.ttf", "segoescb.ttf", "segoepr.ttf", "segoeuib.ttf", "arialbd.ttf"]
    elif "georgia" in fam_low or "serif" in fam_low or "times" in fam_low or "playfair" in fam_low or "cormorant" in fam_low:
        candidates = ["georgiab.ttf", "timesbd.ttf", "georgia.ttf", "times.ttf", "segoeuib.ttf"]
    elif "impact" in fam_low or "anton" in fam_low or "bungee" in fam_low:
        candidates = ["impact.ttf", "ariblk.ttf", "arialbd.ttf", "segoeuib.ttf"]
    elif "courier" in fam_low or "mono" in fam_low or "consolas" in fam_low or "chakra" in fam_low:
        candidates = ["consolab.ttf", "courbd.ttf", "consola.ttf", "cour.ttf", "segoeuib.ttf"]
    elif font_weight >= 700:
        candidates = ["segoeuib.ttf", "arialbd.ttf", "tahomabd.ttf", "segoeui.ttf", "arial.ttf"]
    else:
        candidates = ["segoeui.ttf", "segoeuisl.ttf", "arial.ttf", "tahoma.ttf"]

    for fname in candidates:
        path = os.path.join(win_fonts, fname)
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size_px)
            except OSError:
                continue
    return ImageFont.load_default()


def smart_wrap_lyric(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont,
    max_width: int,
    max_words_per_line: int = 6,
) -> List[str]:
    """Wrap lyric into at most 2 balanced lines (~5-7 words/line) within max_width."""
    words = text.split()
    if not words:
        return []

    full_w = draw.textbbox((0, 0), " ".join(words), font=font)[2]
    if len(words) <= max_words_per_line and full_w <= max_width:
        return [" ".join(words)]

    # Balance across 2 lines cleanly
    mid = (len(words) + 1) // 2
    best_split = mid
    best_diff = 10 ** 9
    for s in range(max(1, mid - 2), min(len(words), mid + 3)):
        l1 = " ".join(words[:s])
        l2 = " ".join(words[s:])
        w1 = draw.textbbox((0, 0), l1, font=font)[2]
        w2 = draw.textbbox((0, 0), l2, font=font)[2]
        if w1 <= max_width and w2 <= max_width:
            diff = abs(w1 - w2)
            if diff < best_diff:
                best_diff = diff
                best_split = s
    return [" ".join(words[:best_split]), " ".join(words[best_split:])]


def _ease_out_back(t: float) -> float:
    c1 = 1.70158
    c3 = c1 + 1.0
    t = max(0.0, min(1.0, t))
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def normalize_box_dict(
    box: Optional[Dict[str, Any]],
    min_w: float = 0.06,
    min_h: float = 0.04,
) -> Optional[Dict[str, float]]:
    """Clamp a normalized {x, y, w, h} bounding box into [0.0, 1.0]."""
    if not isinstance(box, dict):
        return None
    try:
        x = float(box.get("x", 0.0))
        y = float(box.get("y", 0.0))
        w = float(box.get("w", 0.0))
        h = float(box.get("h", 0.0))
    except (TypeError, ValueError):
        return None
    if w <= 0.0 or h <= 0.0:
        return None
    w = max(min_w, min(1.0, w))
    h = max(min_h, min(1.0, h))
    x = max(0.0, min(1.0 - w, x))
    y = max(0.0, min(1.0 - h, y))
    return {"x": x, "y": y, "w": w, "h": h}


def wrap_text_greedy(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont,
    max_width: int,
    max_lines: int = 4,
) -> List[str]:
    """Wrap text into balanced lines fitting within max_width."""
    words = [w for w in text.strip().split() if w]
    if not words:
        return []
    two = smart_wrap_lyric(draw, text, font, max_width)
    if all(draw.textbbox((0, 0), ln, font=font)[2] <= max_width for ln in two):
        return two
    lines: List[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if draw.textbbox((0, 0), cand, font=font)[2] <= max_width:
            cur = cand
        else:
            lines.append(cur)
            cur = w
            if len(lines) >= max_lines - 1:
                continue
    if cur:
        if len(lines) >= max_lines:
            lines[-1] = f"{lines[-1]} {cur}"
        else:
            lines.append(cur)
    return lines[:max_lines]


class LyricOverlayRenderer:
    """Renders animated Vietnamese-safe RGBA lyric overlays onto video frames."""

    def __init__(
        self,
        out_w: int,
        out_h: int,
        style: str = "modern_clean",
        position: str = "bottom_safe",
        size: str = "medium",
        animation: str = "karaoke_word_highlight",
        aspect_ratio: str = "9:16",
        style_overrides: Optional[Dict[str, Any]] = None,
        lyric_box: Optional[Dict[str, Any]] = None,
        text_style_preset: str = "clean_shadow",
        multi_line_lyric: bool = False,
    ) -> None:
        self.out_w = out_w
        self.out_h = out_h
        self.aspect_ratio = aspect_ratio
        self.lyric_box = normalize_box_dict(lyric_box, min_w=0.12, min_h=0.06)
        self.text_style_preset = (
            text_style_preset if text_style_preset in TEXT_STYLE_PRESETS_BY_ID else "clean_shadow"
        )
        self.multi_line_lyric = bool(multi_line_lyric)
        ov = style_overrides if isinstance(style_overrides, dict) else {}

        st_id = STYLE_ALIASES.get(style, style)
        self.style_obj = LYRIC_STYLES_BY_ID.get(st_id, LYRIC_STYLES_BY_ID["modern_clean"])
        self.style_cfg = self.style_obj["config"]

        pos_id = POSITION_ALIASES.get(position, position)
        self.position_id = pos_id if pos_id in LYRIC_POSITIONS_BY_ID else "bottom_safe"
        self.position_obj = LYRIC_POSITIONS_BY_ID[self.position_id]
        self.override_y_percent: Optional[float] = (
            max(8.0, min(92.0, float(ov["yPercent"])))
            if ov.get("yPercent") is not None
            else None
        )

        self.anim_obj = LYRIC_ANIMATIONS_BY_ID.get(animation, LYRIC_ANIMATIONS_BY_ID["karaoke_word_highlight"])
        self.anim_cfg = self.anim_obj.get("config", {})
        self.anim_type = self.anim_cfg.get("type", "word_highlight")

        size_mult = {"small": 0.84, "medium": 1.0, "large": 1.22}.get(size, 1.0)
        custom_scale = max(0.5, min(2.2, float(ov.get("fontScalePercent", 100.0)) / 100.0))
        box_h_scale = (
            max(0.55, min(2.4, self.lyric_box["h"] / 0.16))
            if self.lyric_box is not None
            else 1.0
        )
        font_pct = float(self.style_cfg.get("fontSizePercent", 4.2)) / 100.0
        self.main_px = max(12, int(round(min(out_w, out_h) * font_pct * 1.45 * size_mult * custom_scale * box_h_scale)))
        self.sub_px = max(10, int(round(self.main_px * 0.78)))
        self.scale_s = min(out_w, out_h) / 1080.0

        fam = str(ov.get("fontFamily") or "").strip() or self.style_cfg.get("fontFamily", "")
        wt = int(self.style_cfg.get("fontWeight", 700))
        self.font_fam = fam
        self.font_wt = wt
        self.font_italic = bool(ov.get("fontItalic", False))
        self.font_main = _load_font(self.main_px, fam, wt)
        self.font_sub = _load_font(self.sub_px, fam, 400)
        self.font_pop = _load_font(max(12, int(round(self.main_px * 1.18))), fam, wt)

        custom_text_color = str(ov.get("textColor") or "").strip()
        base_text_color = self.style_cfg.get("textColor", "#FFFFFF")
        text_color = custom_text_color or base_text_color
        self.has_custom_text_color = bool(custom_text_color)
        self.base_text_rgba = _parse_rgba(base_text_color)
        self.text_rgba = _parse_rgba(text_color)

        stroke_override = ov.get("strokeColor")
        if stroke_override is not None:
            sc_str = str(stroke_override).strip()
            if sc_str.lower() in ("", "none", "transparent"):
                self.stroke_color = None
                self.stroke_rgba = None
                self.stroke_w = 0
            else:
                self.stroke_color = sc_str
                self.stroke_rgba = _parse_rgba(sc_str)
                sw_px = float(ov.get("strokeWidthPx", self.style_cfg.get("strokeWidthPx", 2.5) or 2.5))
                self.stroke_w = max(1, int(round(sw_px * self.scale_s))) if sw_px > 0 else 0
        else:
            self.stroke_color = self.style_cfg.get("strokeColor")
            self.stroke_rgba = _parse_rgba(self.stroke_color) if self.stroke_color else None
            self.stroke_w = max(1, int(round(float(self.style_cfg.get("strokeWidthPx", 0)) * self.scale_s))) if self.stroke_color else 0

        self.is_neon = (
            self.text_style_preset == "neon_glow"
            or (self.style_obj["id"] == "neon_night_glow" and not ov.get("textColor"))
        )
        if self.text_style_preset == "cinema_pill":
            self.bg_box = {
                "enabled": True,
                "color": "rgba(10, 14, 24, 0.78)",
                "paddingX": 20,
                "paddingY": 10,
                "borderRadius": 16,
            }
        else:
            self.bg_box = self.style_cfg.get("backgroundBox")
        if self.text_style_preset == "outline_hollow" and not self.stroke_rgba:
            self.stroke_rgba = self.text_rgba
            self.stroke_w = max(2, int(round(3.0 * self.scale_s)))
        self._static_cache: Dict[Tuple[str, str], Image.Image] = {}

    def _compute_box_geom(self) -> Tuple[int, int, int, int]:
        if self.lyric_box is not None:
            bx = int(round(self.lyric_box["x"] * self.out_w))
            by = int(round(self.lyric_box["y"] * self.out_h))
            bw = max(48, int(round(self.lyric_box["w"] * self.out_w)))
            bh = max(24, int(round(self.lyric_box["h"] * self.out_h)))
            return bx, by, bw, bh
        bw = int(round(self.out_w * 0.86))
        bh = int(round(self.out_h * 0.16))
        bx = (self.out_w - bw) // 2
        by = self._compute_y_anchor(bh)
        return bx, by, bw, bh

    def _compute_y_anchor(self, block_h: int) -> int:
        if self.lyric_box is not None:
            by = int(round(self.lyric_box["y"] * self.out_h))
            bh = max(24, int(round(self.lyric_box["h"] * self.out_h)))
            y_center = by + bh // 2
            y_top = y_center - block_h // 2
            return max(4, min(self.out_h - block_h - 4, y_top))
        if self.override_y_percent is not None:
            if self.aspect_ratio == "9:16" and self.override_y_percent >= 76.0 and self.position_id == "bottom_safe":
                max_bottom = int(round(self.out_h * 0.84))
                return max(8, max_bottom - block_h)
            y_center = int(round(self.out_h * (self.override_y_percent / 100.0)))
            y_top = y_center - block_h // 2
            return max(8, min(self.out_h - block_h - 8, y_top))
        if self.aspect_ratio == "9:16" and self.position_id == "bottom_safe":
            # Enforce 16% safe clearance from bottom edge of 9:16 video
            max_bottom = int(round(self.out_h * 0.84))
            return max(8, max_bottom - block_h)
        y_center = int(round(self.out_h * (float(self.position_obj["yPercent"]) / 100.0)))
        y_top = y_center - block_h // 2
        return max(8, min(self.out_h - block_h - 8, y_top))

    def _draw_styled_text(
        self,
        img: Image.Image,
        pos: Tuple[int, int],
        text: str,
        font: ImageFont.ImageFont,
        fill_rgba: Tuple[int, int, int, int],
    ) -> None:
        draw = ImageDraw.Draw(img)
        tx, ty = pos
        preset = self.text_style_preset

        if preset == "outline_hollow":
            sw = max(2, self.stroke_w or int(round(3.0 * self.scale_s)))
            s_col = (
                (self.stroke_rgba[0], self.stroke_rgba[1], self.stroke_rgba[2], fill_rgba[3])
                if self.stroke_rgba
                else fill_rgba
            )
            draw.text(
                (tx, ty), text, font=font,
                fill=(fill_rgba[0], fill_rgba[1], fill_rgba[2], 0),
                stroke_width=sw,
                stroke_fill=s_col,
            )
            return

        if preset == "hard_3d":
            d3 = max(2, int(round(4.0 * self.scale_s)))
            for step in range(d3, 0, -1):
                draw.text((tx + step, ty + step), text, font=font, fill=(0, 0, 0, min(230, fill_rgba[3])))
        elif self.is_neon:
            glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
            gdraw = ImageDraw.Draw(glow)
            g_col = (
                (fill_rgba[0], fill_rgba[1], fill_rgba[2], min(235, fill_rgba[3]))
                if preset == "neon_glow"
                else (0, 180, 255, min(220, fill_rgba[3]))
            )
            gdraw.text((tx, ty), text, font=font, fill=g_col)
            glow = glow.filter(ImageFilter.GaussianBlur(radius=max(2.5, 6.0 * self.scale_s)))
            img.alpha_composite(glow)
        elif self.style_cfg.get("textShadow") or preset == "clean_shadow":
            sh_off = max(1, int(round(2.5 * self.scale_s)))
            draw.text((tx + sh_off, ty + sh_off), text, font=font, fill=(0, 0, 0, int(fill_rgba[3] * 0.75)))

        if self.stroke_rgba and self.stroke_w > 0:
            draw.text(
                (tx, ty), text, font=font,
                fill=fill_rgba,
                stroke_width=self.stroke_w,
                stroke_fill=(self.stroke_rgba[0], self.stroke_rgba[1], self.stroke_rgba[2], fill_rgba[3]),
            )
        else:
            draw.text((tx, ty), text, font=font, fill=fill_rgba)

    def _draw_bg_box(self, img: Image.Image, box_rect: Tuple[int, int, int, int]) -> None:
        if not isinstance(self.bg_box, dict) or not self.bg_box.get("enabled"):
            return
        draw = ImageDraw.Draw(img)
        col = _parse_rgba(self.bg_box.get("color", "rgba(0,0,0,0.65)"))
        rad = max(4, int(round(float(self.bg_box.get("borderRadius", 12)) * self.scale_s)))
        draw.rounded_rectangle(list(box_rect), radius=rad, fill=col)

    def render_at_time(
        self,
        frame_bgr: np.ndarray,
        cues: List[LyricCue],
        t_sec: float,
        offset_sec: float = 0.0,
    ) -> np.ndarray:
        if not cues:
            return frame_bgr

        t = t_sec - offset_sec
        active_idx = None
        for idx, cue in enumerate(cues):
            if cue.start <= t < cue.end:
                active_idx = idx
                break
        if active_idx is None:
            return frame_bgr

        cue = cues[active_idx]
        dur = max(0.05, cue.end - cue.start)
        elapsed = t - cue.start
        remaining = cue.end - t
        progress = max(0.0, min(1.0, elapsed / dur))

        dummy = Image.new("RGBA", (10, 10))
        ddraw = ImageDraw.Draw(dummy)
        max_text_w = int(self.out_w * 0.86)

        # 1. Multi-line Spotify 3-line scroll
        if self.anim_type == "multi_line_scroll":
            prev_text = cues[active_idx - 1].text if active_idx > 0 else ""
            next_text = cues[active_idx + 1].text if active_idx + 1 < len(cues) else ""
            act_lines = smart_wrap_lyric(ddraw, cue.text, self.font_main, max_text_w)
            lh_main = int(self.main_px * 1.32)
            lh_sub = int(self.sub_px * 1.32)
            gap = max(6, int(round(10 * self.scale_s)))
            total_h = lh_sub + gap + len(act_lines) * lh_main + gap + lh_sub + 24

            band = Image.new("RGBA", (self.out_w, total_h), (0, 0, 0, 0))
            inact_op = float(self.anim_cfg.get("inactiveOpacity", 0.35))
            inact_a = int(round(255 * inact_op))

            y_cur = 12
            if prev_text:
                p_line = smart_wrap_lyric(ddraw, prev_text, self.font_sub, max_text_w)[0]
                pw = ddraw.textbbox((0, 0), p_line, font=self.font_sub)[2]
                inact_layer = Image.new("RGBA", band.size, (0, 0, 0, 0))
                ImageDraw.Draw(inact_layer).text(((self.out_w - pw) // 2, y_cur), p_line, font=self.font_sub, fill=(self.base_text_rgba[0], self.base_text_rgba[1], self.base_text_rgba[2], inact_a))
                blur_r = float(self.anim_cfg.get("inactiveBlurPx", 1.5)) * self.scale_s
                if blur_r > 0.3:
                    inact_layer = inact_layer.filter(ImageFilter.GaussianBlur(radius=blur_r))
                band.alpha_composite(inact_layer)
            y_cur += lh_sub + gap

            for ln in act_lines:
                lw = ddraw.textbbox((0, 0), ln, font=self.font_main)[2]
                self._draw_styled_text(band, ((self.out_w - lw) // 2, y_cur), ln, self.font_main, self.text_rgba)
                y_cur += lh_main
            y_cur += gap

            if next_text:
                n_line = smart_wrap_lyric(ddraw, next_text, self.font_sub, max_text_w)[0]
                nw = ddraw.textbbox((0, 0), n_line, font=self.font_sub)[2]
                inact_layer = Image.new("RGBA", band.size, (0, 0, 0, 0))
                ImageDraw.Draw(inact_layer).text(((self.out_w - nw) // 2, y_cur), n_line, font=self.font_sub, fill=(self.base_text_rgba[0], self.base_text_rgba[1], self.base_text_rgba[2], inact_a))
                blur_r = float(self.anim_cfg.get("inactiveBlurPx", 1.5)) * self.scale_s
                if blur_r > 0.3:
                    inact_layer = inact_layer.filter(ImageFilter.GaussianBlur(radius=blur_r))
                band.alpha_composite(inact_layer)

            y_top = self._compute_y_anchor(total_h)
            return self._composite_band(frame_bgr, band, y_top, 1.0)

        # 2. Single-cue wrapped lines (max 2 lines)
        lines = smart_wrap_lyric(ddraw, cue.text, self.font_main, max_text_w)
        if not lines:
            return frame_bgr

        # Compute box sizing
        pad_x = int(round(float(self.bg_box.get("paddingX", 18)) * self.scale_s)) if isinstance(self.bg_box, dict) else int(self.main_px * 0.5)
        pad_y = int(round(float(self.bg_box.get("paddingY", 8)) * self.scale_s)) if isinstance(self.bg_box, dict) else int(self.main_px * 0.3)
        lh = int(self.main_px * 1.32)
        widths = [ddraw.textbbox((0, 0), ln, font=self.font_main)[2] for ln in lines]
        content_w = max(widths) if widths else 40
        content_h = len(lines) * lh
        box_w = min(self.out_w - 16, content_w + pad_x * 2)
        box_h = content_h + pad_y * 2
        extra_pad = max(12, int(round(16 * self.scale_s)))
        band_h = box_h + extra_pad * 2
        band = Image.new("RGBA", (self.out_w, band_h), (0, 0, 0, 0))

        box_x0 = (self.out_w - box_w) // 2
        box_y0 = extra_pad
        self._draw_bg_box(band, (box_x0, box_y0, box_x0 + box_w, box_y0 + box_h))

        opacity = 1.0
        y_offset = 0

        if self.anim_type == "line_fade_slide":
            fin = max(0.05, float(self.anim_cfg.get("fadeInMs", 300)) / 1000.0)
            fout = max(0.05, float(self.anim_cfg.get("fadeOutMs", 250)) / 1000.0)
            op_in = min(1.0, elapsed / fin)
            op_out = min(1.0, remaining / fout)
            opacity = min(op_in, op_out)
            off_max = float(self.anim_cfg.get("offsetY", 16)) * self.scale_s
            y_offset = int(round(off_max * (1.0 - op_in)))
            for li, ln in enumerate(lines):
                lw = widths[li]
                self._draw_styled_text(band, ((self.out_w - lw) // 2, box_y0 + pad_y + li * lh), ln, self.font_main, self.text_rgba)

        elif self.anim_type == "char_reveal":
            full_text = "\n".join(lines)
            n_chars = max(1, int(round(progress * len(full_text))))
            revealed = full_text[:n_chars]
            if self.anim_cfg.get("showCursor", True) and int(elapsed * 2.5) % 2 == 0 and n_chars < len(full_text):
                revealed += self.anim_cfg.get("cursorChar", "|")
            rev_lines = revealed.split("\n")
            for li, ln in enumerate(rev_lines[:2]):
                lw = ddraw.textbbox((0, 0), ln, font=self.font_main)[2]
                self._draw_styled_text(band, ((self.out_w - lw) // 2, box_y0 + pad_y + li * lh), ln, self.font_main, self.text_rgba)

        elif self.anim_type in ("word_highlight", "word_scale"):
            all_words = [w for ln in lines for w in ln.split()]
            n_words = max(1, len(all_words))
            # Build per-word timing intervals using word-level timestamps when available
            word_spans: List[Tuple[float, float]] = []
            cue_words = cue.words if isinstance(cue.words, list) and len(cue.words) == n_words else None
            if cue_words:
                for wi, cw in enumerate(cue_words):
                    ws = float(cw.get("start", cue.start + dur * (wi / n_words)))
                    we = float(cw.get("end", ws + dur / n_words))
                    word_spans.append((ws, max(ws + 0.04, we)))
            else:
                step = dur / n_words
                for wi in range(n_words):
                    ws = cue.start + wi * step
                    word_spans.append((ws, ws + step))

            active_word_idx = -1
            active_word_frac = 0.0
            for wi, (ws, we) in enumerate(word_spans):
                if t >= ws:
                    active_word_idx = wi
                    if t < we:
                        active_word_frac = max(0.0, min(1.0, (t - ws) / max(0.04, we - ws)))
                    else:
                        active_word_frac = 1.0

            inact_a = int(round(255 * float(self.anim_cfg.get("inactiveOpacity", 0.45))))
            if self.anim_type == "word_highlight":
                active_col = (
                    self.text_rgba
                    if self.has_custom_text_color
                    else _parse_rgba(self.anim_cfg.get("activeColor", "#FFD700"))
                )
            else:
                active_col = self.text_rgba
            inactive_col = (self.base_text_rgba[0], self.base_text_rgba[1], self.base_text_rgba[2], inact_a)
            space_w = ddraw.textbbox((0, 0), " ", font=self.font_main)[2]

            w_global = 0
            for li, ln in enumerate(lines):
                lwords = ln.split()
                lw = widths[li]
                wx = (self.out_w - lw) // 2
                wy = box_y0 + pad_y + li * lh
                for word in lwords:
                    ww = ddraw.textbbox((0, 0), word, font=self.font_main)[2]
                    if self.anim_type == "word_highlight":
                        col = active_col if w_global <= active_word_idx else inactive_col
                        self._draw_styled_text(band, (wx, wy), word, self.font_main, col)
                    else:
                        ws, we = word_spans[w_global]
                        is_current = ws <= t < we
                        if is_current:
                            pop = _ease_out_back(min(1.0, active_word_frac * 2.5))
                            # Draw popped font centered over word slot
                            pw_pop = ddraw.textbbox((0, 0), word, font=self.font_pop)[2]
                            dx_pop = int(round((ww - pw_pop) / 2.0 * min(1.0, pop)))
                            dy_pop = int(round(-self.main_px * 0.10 * min(1.0, pop)))
                            self._draw_styled_text(band, (wx + dx_pop, wy + dy_pop), word, self.font_pop, self.text_rgba)
                        else:
                            self._draw_styled_text(band, (wx, wy), word, self.font_main, self.text_rgba)
                    wx += ww + space_w
                    w_global += 1

        elif self.anim_type == "kinetic_sweep":
            all_words = [w for ln in lines for w in ln.split()]
            n_words = max(1, len(all_words))
            word_spans: List[Tuple[float, float]] = []
            cue_words = cue.words if isinstance(cue.words, list) and len(cue.words) == n_words else None
            if cue_words:
                for wi, cw in enumerate(cue_words):
                    ws = float(cw.get("start", cue.start + dur * (wi / n_words)))
                    we = float(cw.get("end", ws + dur / n_words))
                    word_spans.append((ws, max(ws + 0.04, we)))
            else:
                step = dur / n_words
                for wi in range(n_words):
                    ws = cue.start + wi * step
                    word_spans.append((ws, ws + step))

            active_col = (
                self.text_rgba
                if self.has_custom_text_color
                else _parse_rgba(self.anim_cfg.get("activeColor", "#FFD700"))
            )
            base_col = (self.base_text_rgba[0], self.base_text_rgba[1], self.base_text_rgba[2], 190)
            space_w = ddraw.textbbox((0, 0), " ", font=self.font_main)[2]
            w_global = 0
            for li, ln in enumerate(lines):
                lwords = ln.split()
                lw = widths[li]
                wx = (self.out_w - lw) // 2
                wy = box_y0 + pad_y + li * lh
                for word in lwords:
                    ww = ddraw.textbbox((0, 0), word, font=self.font_main)[2]
                    ws, we = word_spans[w_global]
                    if t >= we:
                        self._draw_styled_text(band, (wx, wy), word, self.font_main, active_col)
                    elif t <= ws:
                        self._draw_styled_text(band, (wx, wy), word, self.font_main, base_col)
                    else:
                        frac = max(0.0, min(1.0, (t - ws) / max(0.04, we - ws)))
                        w_layer = Image.new("RGBA", band.size, (0, 0, 0, 0))
                        self._draw_styled_text(w_layer, (wx, wy), word, self.font_main, base_col)
                        a_layer = Image.new("RGBA", band.size, (0, 0, 0, 0))
                        self._draw_styled_text(a_layer, (wx, wy), word, self.font_main, active_col)
                        cut_x = int(round(wx + ww * frac))
                        if cut_x > 0:
                            crop_box = (0, 0, min(band.width, cut_x), band.height)
                            band.alpha_composite(a_layer.crop(crop_box), (0, 0))
                        if cut_x < band.width:
                            crop_r = (max(0, cut_x), 0, band.width, band.height)
                            band.alpha_composite(w_layer.crop(crop_r), (max(0, cut_x), 0))
                    wx += ww + space_w
                    w_global += 1

        elif self.anim_type == "kinetic_wave":
            amp = float(self.anim_cfg.get("amplitudePx", 10)) * self.scale_s
            space_w = ddraw.textbbox((0, 0), " ", font=self.font_main)[2]
            c_idx = 0
            for li, ln in enumerate(lines):
                lw = widths[li]
                wx = (self.out_w - lw) // 2
                wy = box_y0 + pad_y + li * lh
                for ch in ln:
                    cw = ddraw.textbbox((0, 0), ch, font=self.font_main)[2]
                    if ch != " ":
                        dy = int(round(math.sin(elapsed * 7.5 - c_idx * 0.45) * amp))
                        self._draw_styled_text(band, (wx, wy + dy), ch, self.font_main, self.text_rgba)
                        c_idx += 1
                    wx += max(space_w if ch == " " else cw, 2)

        elif self.anim_type == "kinetic_gradient":
            pal = [
                _parse_rgba(c) for c in (
                    self.anim_cfg.get("colors")
                    or ["#FF6B6B", "#FFD93D", "#6BCB77", "#4D96FF", "#C77DFF"]
                )
            ]
            space_w = ddraw.textbbox((0, 0), " ", font=self.font_main)[2]
            w_idx = 0
            for li, ln in enumerate(lines):
                lwords = ln.split()
                lw = widths[li]
                wx = (self.out_w - lw) // 2
                wy = box_y0 + pad_y + li * lh
                for word in lwords:
                    ww = ddraw.textbbox((0, 0), word, font=self.font_main)[2]
                    phase = (progress * 2.5 + w_idx * 0.22) % 1.0
                    f_idx = phase * len(pal)
                    i0 = int(f_idx) % len(pal)
                    i1 = (i0 + 1) % len(pal)
                    frac = f_idx - int(f_idx)
                    c0, c1 = pal[i0], pal[i1]
                    col = tuple(int(round(c0[k] * (1.0 - frac) + c1[k] * frac)) for k in range(4))
                    self._draw_styled_text(band, (wx, wy), word, self.font_main, col)
                    wx += ww + space_w
                    w_idx += 1

        elif self.anim_type == "kinetic_glitch":
            off_px = max(2, int(round(4.0 * self.scale_s)))
            jitter = int(round(math.sin(elapsed * 42.0) * off_px)) if int(elapsed * 12) % 3 == 0 else 0
            cyan_col = _parse_rgba(self.anim_cfg.get("cyan", "#00FFFF"))
            mag_col = _parse_rgba(self.anim_cfg.get("magenta", "#FF0055"))
            for li, ln in enumerate(lines):
                lw = widths[li]
                tx = (self.out_w - lw) // 2
                ty = box_y0 + pad_y + li * lh
                self._draw_styled_text(band, (tx - off_px - jitter, ty), ln, self.font_main, (cyan_col[0], cyan_col[1], cyan_col[2], 175))
                self._draw_styled_text(band, (tx + off_px + jitter, ty + 1), ln, self.font_main, (mag_col[0], mag_col[1], mag_col[2], 175))
                self._draw_styled_text(band, (tx + jitter, ty), ln, self.font_main, self.text_rgba)

        elif self.anim_type == "kinetic_expand":
            max_tr = float(self.anim_cfg.get("maxTrackingPx", 14)) * self.scale_s
            cur_tr = max_tr * min(1.0, progress * 1.15)
            opacity = min(1.0, elapsed / 0.25) * min(1.0, remaining / 0.22)
            for li, ln in enumerate(lines):
                chars = list(ln)
                cws = [ddraw.textbbox((0, 0), ch, font=self.font_main)[2] for ch in chars]
                tot_w = sum(cws) + max(0, len(chars) - 1) * cur_tr
                cx = (self.out_w - tot_w) / 2.0
                cy = box_y0 + pad_y + li * lh
                for ci, ch in enumerate(chars):
                    if ch != " ":
                        self._draw_styled_text(band, (int(round(cx)), cy), ch, self.font_main, self.text_rgba)
                    cx += max(cws[ci], 3) + cur_tr

        else:
            # simple_static
            for li, ln in enumerate(lines):
                lw = widths[li]
                self._draw_styled_text(band, ((self.out_w - lw) // 2, box_y0 + pad_y + li * lh), ln, self.font_main, self.text_rgba)

        y_top = self._compute_y_anchor(band_h) + y_offset
        return self._composite_band(frame_bgr, band, y_top, opacity)

    def _composite_band(self, frame_bgr: np.ndarray, band: Image.Image, y_top: int, opacity: float) -> np.ndarray:
        if opacity <= 0.01:
            return frame_bgr
        rgba = np.asarray(band, dtype=np.uint8)
        ov_bgr = rgba[:, :, [2, 1, 0]].astype(np.float32)
        ov_alpha = (rgba[:, :, 3:4].astype(np.float32) / 255.0) * max(0.0, min(1.0, opacity))

        y0 = max(0, y_top)
        y1 = min(self.out_h, y_top + ov_bgr.shape[0])
        if y1 <= y0:
            return frame_bgr
        src_y0 = y0 - y_top
        src_y1 = src_y0 + (y1 - y0)

        a = ov_alpha[src_y0:src_y1]
        roi = frame_bgr[y0:y1].astype(np.float32)
        blended = ov_bgr[src_y0:src_y1] * a + roi * (1.0 - a)
        frame_bgr[y0:y1] = np.clip(blended, 0, 255).astype(np.uint8)
        return frame_bgr

    # Legacy single-call compatibility
    def composite(self, frame_bgr: np.ndarray, main_text: str, next_text: str, opacity: float) -> np.ndarray:
        if opacity <= 0.01 or not main_text:
            return frame_bgr
        return self.render_at_time(frame_bgr, [LyricCue(start=0.0, end=10.0, text=main_text)], 5.0)


def _rgba_to_ass(rgba: Tuple[int, int, int, int], alpha_override: Optional[int] = None) -> str:
    r, g, b, a = rgba
    use_a = a if alpha_override is None else alpha_override
    trans = max(0, min(255, 255 - int(use_a)))
    return f"&H{trans:02X}{b:02X}{g:02X}{r:02X}"


def _format_ass_time(sec: float) -> str:
    cs_total = max(0, int(round(float(sec) * 100.0)))
    cs = cs_total % 100
    s_tot = cs_total // 100
    s = s_tot % 60
    m = (s_tot // 60) % 60
    h = s_tot // 3600
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _escape_ass_text(txt: str) -> str:
    return (txt or "").replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def _resolve_ass_fontname(family_str: str) -> str:
    canonical = extract_font_family_name(family_str)
    if canonical in _ASS_FALLBACK_BOLD_MAP:
        return _ASS_FALLBACK_BOLD_MAP[canonical]
    if canonical in GOOGLE_FONT_URLS:
        return canonical
    low = (family_str or "").lower()
    if "dancing" in low or "playwrite" in low or "cursive" in low or "script" in low or "quicksand" in low:
        return "Mali" if "quicksand" in low else "Dancing Script"
    if "impact" in low or "oswald" in low:
        return "Anton"
    if "lora" in low or "georgia" in low or "serif" in low:
        return "Playfair Display"
    if "courier" in low or "mono" in low or "space grotesk" in low:
        return "Chakra Petch" if "mono" in low or "courier" in low else "Be Vietnam Pro"
    return "Be Vietnam Pro"


def build_ass_subtitle(
    cues: List[LyricCue],
    out_w: int,
    out_h: int,
    style: str = "modern_clean",
    position: str = "bottom_safe",
    size: str = "medium",
    animation: str = "karaoke_word_highlight",
    aspect_ratio: str = "9:16",
    offset_sec: float = 0.0,
    style_overrides: Optional[Dict[str, Any]] = None,
    lyric_box: Optional[Dict[str, Any]] = None,
    text_style_preset: str = "clean_shadow",
    multi_line_lyric: bool = False,
    song_badge_enabled: bool = False,
    song_badge_title: str = "",
    song_badge_artist: str = "",
    song_badge_box: Optional[Dict[str, Any]] = None,
    total_duration: float = 0.0,
) -> str:
    """Generate an ASS subtitle script supporting classic, Kinetic Typography, multi-line Apple Music, text presets, and song badge."""
    renderer = LyricOverlayRenderer(
        out_w,
        out_h,
        style=style,
        position=position,
        size=size,
        animation=animation,
        aspect_ratio=aspect_ratio,
        style_overrides=style_overrides,
        lyric_box=lyric_box,
        text_style_preset=text_style_preset,
        multi_line_lyric=multi_line_lyric,
    )
    ov = style_overrides or {}
    font_name = _resolve_ass_fontname(str(ov.get("fontFamily") or "") or renderer.style_cfg.get("fontFamily", ""))
    # Scale ASS Fontsize proportionally to video height/UPM (~1.48x main_px) so libass glyphs match Web Preview
    font_sz = max(18, int(round(renderer.main_px * 1.48)))
    bold_flag = -1 if int(renderer.style_cfg.get("fontWeight", 700)) >= 600 else 0
    italic_flag = -1 if renderer.font_italic else 0
    preset = renderer.text_style_preset

    anim_type = renderer.anim_type
    if anim_type in ("kinetic_sweep", "word_highlight"):
        active_rgba = (
            renderer.text_rgba
            if renderer.has_custom_text_color
            else _parse_rgba(renderer.anim_cfg.get("activeColor", "#FFD700"))
        )
        primary_ass = _rgba_to_ass(active_rgba, alpha_override=0 if preset == "outline_hollow" else None)
        inact_a = 195 if anim_type == "kinetic_sweep" else int(round(255 * float(renderer.anim_cfg.get("inactiveOpacity", 0.45))))
        secondary_ass = _rgba_to_ass(renderer.base_text_rgba, alpha_override=(0 if preset == "outline_hollow" else inact_a))
    else:
        primary_ass = _rgba_to_ass(renderer.text_rgba, alpha_override=0 if preset == "outline_hollow" else None)
        secondary_ass = _rgba_to_ass(renderer.base_text_rgba, alpha_override=(0 if preset == "outline_hollow" else 160))

    preset_tags = ""
    if preset == "cinema_pill":
        border_style = 3
        outline_ass = _rgba_to_ass((10, 14, 24, 200))
        back_ass = outline_ass
        outline_w = max(5, int(round(10 * renderer.scale_s)))
        shadow_d = 0
    elif preset == "outline_hollow":
        border_style = 1
        outline_ass = _rgba_to_ass(renderer.stroke_rgba or renderer.text_rgba)
        back_ass = "&HFF000000"
        outline_w = max(2, renderer.stroke_w or int(round(3.0 * renderer.scale_s)))
        shadow_d = 0
        preset_tags = r"\1a&HFF&"
    elif preset == "hard_3d":
        border_style = 1
        outline_ass = _rgba_to_ass(renderer.stroke_rgba) if (renderer.stroke_rgba and renderer.stroke_w > 0) else "&HFF000000"
        back_ass = "&H10000000"
        outline_w = max(1, renderer.stroke_w or int(round(1.5 * renderer.scale_s)))
        shadow_d = max(3, int(round(5.0 * renderer.scale_s)))
    elif preset == "neon_glow":
        border_style = 1
        glow_col = renderer.text_rgba if renderer.has_custom_text_color or style != "neon_night_glow" else (0, 220, 255, 255)
        outline_ass = _rgba_to_ass(glow_col, alpha_override=190)
        back_ass = "&H80000000"
        outline_w = max(2, int(round(3.0 * renderer.scale_s)))
        shadow_d = max(1, int(round(2.0 * renderer.scale_s)))
        preset_tags = r"\blur5"
    else:
        border_style = 3 if isinstance(renderer.bg_box, dict) and renderer.bg_box.get("enabled") else 1
        if border_style == 3:
            outline_ass = _rgba_to_ass(_parse_rgba(str(renderer.bg_box.get("color", "rgba(0,0,0,0.65)"))))
            back_ass = outline_ass
            outline_w = max(4, int(round(8 * renderer.scale_s)))
            shadow_d = 0
        elif renderer.stroke_rgba and renderer.stroke_w > 0:
            outline_ass = _rgba_to_ass(renderer.stroke_rgba)
            back_ass = "&H80000000"
            outline_w = max(1, renderer.stroke_w)
            shadow_d = max(1, int(round(2 * renderer.scale_s)))
        elif renderer.is_neon:
            outline_ass = "&H40FF8800"
            back_ass = "&H80000000"
            outline_w = max(2, int(round(2.5 * renderer.scale_s)))
            shadow_d = max(1, int(round(2 * renderer.scale_s)))
        else:
            outline_ass = "&H90000000"
            back_ass = "&H80000000"
            outline_w = max(1, int(round(1.6 * renderer.scale_s)))
            shadow_d = max(1, int(round(2 * renderer.scale_s)))

    bx_px, by_px, bw_px, bh_px = renderer._compute_box_geom()
    margin_l = max(8, bx_px) if renderer.lyric_box is not None else 20
    margin_r = max(8, out_w - (bx_px + bw_px)) if renderer.lyric_box is not None else 20
    margin_v = max(8, by_px) if renderer.lyric_box is not None else 20

    sub_font_sz = max(12, int(round(font_sz * 0.78)))
    sub_primary_ass = _rgba_to_ass(renderer.base_text_rgba, alpha_override=102)
    badge_font_sz = max(12, int(round(min(out_w, out_h) * 0.025)))

    lines_out = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {out_w}",
        f"PlayResY: {out_h}",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{font_name},{font_sz},{primary_ass},{secondary_ass},{outline_ass},{back_ass},"
        f"{bold_flag},{italic_flag},0,0,100,100,0,0,{border_style},{outline_w},{shadow_d},5,{margin_l},{margin_r},{margin_v},1",
        f"Style: MultiSub,{font_name},{sub_font_sz},{sub_primary_ass},{sub_primary_ass},&H99000000,&HFF000000,"
        f"0,{italic_flag},0,0,100,100,0,0,1,{max(1, int(round(renderer.scale_s)))},0,5,{margin_l},{margin_r},{margin_v},1",
        f"Style: SongBadge,Be Vietnam Pro,{badge_font_sz},&H00FFFFFF,&H00FFFFFF,&H80000000,&H00000000,"
        f"-1,0,0,0,100,100,0,0,1,1,1,7,10,10,10,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    dummy_draw = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    max_text_w = max(48, int(round(bw_px * 0.92))) if renderer.lyric_box is not None else int(out_w * 0.86)
    lh = int(renderer.main_px * 1.32)
    sorted_cues = sorted([c for c in cues if c.text.strip() and c.end > c.start], key=lambda c: c.start)
    cx = (bx_px + bw_px // 2) if renderer.lyric_box is not None else (out_w // 2)

    for idx, cue in enumerate(sorted_cues):
        st = max(0.0, float(cue.start) + float(offset_sec))
        en = max(st + 0.08, float(cue.end) + float(offset_sec))
        dur = max(0.08, en - st)
        dur_ms = int(round(dur * 1000.0))

        # Auto-fit font size and line wrapping inside lyric_box if provided
        active_px = renderer.main_px
        active_font = renderer.font_main
        wrapped = (
            wrap_text_greedy(dummy_draw, cue.text, active_font, max_text_w, max_lines=4)
            if renderer.lyric_box is not None
            else smart_wrap_lyric(dummy_draw, cue.text, active_font, max_text_w)
        )
        if not wrapped:
            continue
        fsc_tag = ""
        if renderer.lyric_box is not None:
            fit_scale = 1.0
            for _ in range(8):
                need_h = len(wrapped) * active_px * 1.32
                max_ln_w = max(dummy_draw.textbbox((0, 0), ln, font=active_font)[2] for ln in wrapped)
                if need_h <= bh_px * 0.94 and max_ln_w <= max_text_w:
                    break
                fit_scale *= 0.88
                if fit_scale < 0.45:
                    break
                active_px = max(12, int(round(renderer.main_px * fit_scale)))
                active_font = _load_font(active_px, renderer.font_fam, renderer.font_wt)
                wrapped = wrap_text_greedy(dummy_draw, cue.text, active_font, max_text_w, max_lines=4)
            if fit_scale < 0.98:
                fsc_pct = max(45, int(round(fit_scale * 100)))
                fsc_tag = f"\\fscx{fsc_pct}\\fscy{fsc_pct}"

        block_h = len(wrapped) * int(active_px * 1.32) + int(active_px * 0.6)
        y_top = renderer._compute_y_anchor(block_h)
        cy = max(12, min(out_h - 12, y_top + block_h // 2))

        st_str = _format_ass_time(st)
        en_str = _format_ass_time(en)

        if anim_type in ("kinetic_sweep", "word_highlight"):
            tag_k = "kf" if anim_type == "kinetic_sweep" else "k"
            all_words = [w for ln in wrapped for w in ln.split()]
            n_words = max(1, len(all_words))
            cue_words = cue.words if isinstance(cue.words, list) and len(cue.words) == n_words else None
            total_cs = max(1, int(round(dur * 100.0)))
            word_cs: List[int] = []
            if cue_words:
                for wi, cw in enumerate(cue_words):
                    ws = float(cw.get("start", cue.start + dur * (wi / n_words)))
                    we = float(cw.get("end", ws + dur / n_words))
                    word_cs.append(max(4, int(round((we - ws) * 100.0))))
            else:
                base_cs = max(4, total_cs // n_words)
                word_cs = [base_cs] * n_words
                if word_cs:
                    word_cs[-1] += max(0, total_cs - sum(word_cs))

            wi_g = 0
            line_parts: List[str] = []
            for ln in wrapped:
                toks = []
                for w in ln.split():
                    cs_val = word_cs[wi_g] if wi_g < len(word_cs) else 20
                    toks.append(f"{{\\{tag_k}{cs_val}}}{_escape_ass_text(w)}")
                    wi_g += 1
                line_parts.append(" ".join(toks))
            body = r"\N".join(line_parts)
            lines_out.append(f"Dialogue: 1,{st_str},{en_str},Default,,{margin_l},{margin_r},{margin_v},,{{\\an5\\pos({cx},{cy}){fsc_tag}{preset_tags}}}{body}")

        elif anim_type == "kinetic_wave":
            # Staggered elastic wave per word via \t(\fscx...\fscy...)
            all_words = [w for ln in wrapped for w in ln.split()]
            n_words = max(1, len(all_words))
            step_ms = max(70, min(180, dur_ms // max(2, n_words)))
            wi_g = 0
            line_parts = []
            for ln in wrapped:
                toks = []
                for w in ln.split():
                    t0 = min(max(0, dur_ms - 180), wi_g * step_ms)
                    t1 = t0 + 90
                    t2 = t1 + 110
                    t3 = t2 + 120
                    toks.append(
                        f"{{\\rDefault\\an5{preset_tags}\\t({t0},{t1},\\fscx124\\fscy86)"
                        f"\\t({t1},{t2},\\fscx94\\fscy118)"
                        f"\\t({t2},{t3},\\fscx100\\fscy100)}}{_escape_ass_text(w)}"
                    )
                    wi_g += 1
                line_parts.append(" ".join(toks))
            body = r"\N".join(line_parts)
            lines_out.append(f"Dialogue: 1,{st_str},{en_str},Default,,{margin_l},{margin_r},{margin_v},,{{\\an5\\pos({cx},{cy}){fsc_tag}{preset_tags}}}{body}")

        elif anim_type == "kinetic_gradient":
            pal = [
                _rgba_to_ass(_parse_rgba(c)) for c in (
                    renderer.anim_cfg.get("colors")
                    or ["#FF6B6B", "#FFD93D", "#6BCB77", "#4D96FF", "#C77DFF"]
                )
            ]
            half_ms = max(100, dur_ms // 2)
            wi_g = 0
            line_parts = []
            for ln in wrapped:
                toks = []
                for w in ln.split():
                    c_a = pal[wi_g % len(pal)]
                    c_b = pal[(wi_g + 1) % len(pal)]
                    c_c = pal[(wi_g + 2) % len(pal)]
                    col_tag = (
                        f"\\3c{c_a}\\t(0,{half_ms},\\3c{c_b})\\t({half_ms},{dur_ms},\\3c{c_c})"
                        if preset == "outline_hollow"
                        else f"\\c{c_a}\\t(0,{half_ms},\\c{c_b})\\t({half_ms},{dur_ms},\\c{c_c})"
                    )
                    toks.append(f"{{{col_tag}}}{_escape_ass_text(w)}")
                    wi_g += 1
                line_parts.append(" ".join(toks))
            body = r"\N".join(line_parts)
            lines_out.append(f"Dialogue: 1,{st_str},{en_str},Default,,{margin_l},{margin_r},{margin_v},,{{\\an5\\pos({cx},{cy}){fsc_tag}{preset_tags}}}{body}")

        elif anim_type == "kinetic_glitch":
            body = r"\N".join(_escape_ass_text(ln) for ln in wrapped)
            off = max(2, int(round(3.5 * renderer.scale_s)))
            cyan_ass = _rgba_to_ass(_parse_rgba(renderer.anim_cfg.get("cyan", "#00FFFF")), alpha_override=185)
            mag_ass = _rgba_to_ass(_parse_rgba(renderer.anim_cfg.get("magenta", "#FF0055")), alpha_override=185)
            lines_out.append(
                f"Dialogue: 1,{st_str},{en_str},Default,,{margin_l},{margin_r},{margin_v},,"
                f"{{\\an5\\pos({cx - off},{cy - 1}){fsc_tag}\\c{cyan_ass}\\3a&HFF&"
                f"\\t(0,90,\\fscx112\\fscy90)\\t(90,180,\\fscx100\\fscy100)}}{body}"
            )
            lines_out.append(
                f"Dialogue: 1,{st_str},{en_str},Default,,{margin_l},{margin_r},{margin_v},,"
                f"{{\\an5\\pos({cx + off},{cy + 1}){fsc_tag}\\c{mag_ass}\\3a&HFF&"
                f"\\t(0,90,\\fscx92\\fscy110)\\t(90,180,\\fscx100\\fscy100)}}{body}"
            )
            lines_out.append(
                f"Dialogue: 2,{st_str},{en_str},Default,,{margin_l},{margin_r},{margin_v},,"
                f"{{\\an5\\pos({cx},{cy}){fsc_tag}{preset_tags}\\t(0,80,\\fscx118\\fscy88\\frz2)"
                f"\\t(80,160,\\fscx95\\fscy108\\frz-2)"
                f"\\t(160,240,\\fscx100\\fscy100\\frz0)}}{body}"
            )

        elif anim_type == "kinetic_expand":
            body = r"\N".join(_escape_ass_text(ln) for ln in wrapped)
            max_fsp = max(6, int(round(float(renderer.anim_cfg.get("maxTrackingPx", 14)) * renderer.scale_s)))
            lines_out.append(
                f"Dialogue: 1,{st_str},{en_str},Default,,{margin_l},{margin_r},{margin_v},,"
                f"{{\\an5\\pos({cx},{cy}){fsc_tag}{preset_tags}\\fad(260,240)\\fsp0\\t(0,{dur_ms},\\fsp{max_fsp})}}{body}"
            )

        elif anim_type == "line_fade_slide":
            body = r"\N".join(_escape_ass_text(ln) for ln in wrapped)
            dy = max(6, int(round(float(renderer.anim_cfg.get("offsetY", 16)) * renderer.scale_s)))
            fin = int(renderer.anim_cfg.get("fadeInMs", 300))
            fout = int(renderer.anim_cfg.get("fadeOutMs", 250))
            lines_out.append(
                f"Dialogue: 1,{st_str},{en_str},Default,,{margin_l},{margin_r},{margin_v},,"
                f"{{\\an5\\move({cx},{cy + dy},{cx},{cy},0,{fin}){fsc_tag}{preset_tags}\\fad({fin},{fout})}}{body}"
            )

        elif anim_type == "word_scale":
            all_words = [w for ln in wrapped for w in ln.split()]
            n_words = max(1, len(all_words))
            step_ms = max(60, dur_ms // n_words)
            wi_g = 0
            line_parts = []
            for ln in wrapped:
                toks = []
                for w in ln.split():
                    t0 = wi_g * step_ms
                    t1 = t0 + min(140, step_ms)
                    t2 = t1 + min(140, step_ms)
                    toks.append(
                        f"{{\\rDefault\\an5{preset_tags}\\t({t0},{t1},\\fscx122\\fscy122)\\t({t1},{t2},\\fscx100\\fscy100)}}{_escape_ass_text(w)}"
                    )
                    wi_g += 1
                line_parts.append(" ".join(toks))
            body = r"\N".join(line_parts)
            lines_out.append(f"Dialogue: 1,{st_str},{en_str},Default,,{margin_l},{margin_r},{margin_v},,{{\\an5\\pos({cx},{cy}){fsc_tag}{preset_tags}}}{body}")

        elif anim_type == "multi_line_scroll":
            # Built-in 3-line Apple/Spotify mode
            body = r"\N".join(_escape_ass_text(ln) for ln in wrapped)
            lines_out.append(
                f"Dialogue: 1,{st_str},{en_str},Default,,{margin_l},{margin_r},{margin_v},,"
                f"{{\\an5\\pos({cx},{cy}){fsc_tag}{preset_tags}\\fscx108\\fscy108}}{body}"
            )

        elif anim_type == "char_reveal":
            all_chars = list(" ".join(wrapped))
            n_ch = max(1, len(all_chars))
            cs_per = max(1, int(round((dur * 100.0) / n_ch)))
            line_parts = []
            for ln in wrapped:
                toks = [f"{{\\k{cs_per}}}{_escape_ass_text(ch)}" for ch in ln]
                line_parts.append("".join(toks))
            body = r"\N".join(line_parts)
            lines_out.append(f"Dialogue: 1,{st_str},{en_str},Default,,{margin_l},{margin_r},{margin_v},,{{\\an5\\pos({cx},{cy}){fsc_tag}{preset_tags}}}{body}")

        else:
            body = r"\N".join(_escape_ass_text(ln) for ln in wrapped)
            lines_out.append(f"Dialogue: 1,{st_str},{en_str},Default,,{margin_l},{margin_r},{margin_v},,{{\\an5\\pos({cx},{cy}){fsc_tag}{preset_tags}}}{body}")

        # Multi-line Apple Music 3-line simultaneous context around the active line
        if renderer.multi_line_lyric or anim_type == "multi_line_scroll":
            gap_y = max(block_h // 2 + int(active_px * 0.85), lh + max(10, int(round(14 * renderer.scale_s))))
            if idx > 0:
                p_wrap = smart_wrap_lyric(dummy_draw, sorted_cues[idx - 1].text, renderer.font_sub, max_text_w)[0]
                lines_out.append(
                    f"Dialogue: 0,{st_str},{en_str},MultiSub,,{margin_l},{margin_r},{margin_v},,"
                    f"{{\\an5\\pos({cx},{max(14, cy - gap_y)})\\fscx82\\fscy82\\alpha&H99&\\blur1}}{_escape_ass_text(p_wrap)}"
                )
            if idx + 1 < len(sorted_cues):
                n_wrap = smart_wrap_lyric(dummy_draw, sorted_cues[idx + 1].text, renderer.font_sub, max_text_w)[0]
                lines_out.append(
                    f"Dialogue: 0,{st_str},{en_str},MultiSub,,{margin_l},{margin_r},{margin_v},,"
                    f"{{\\an5\\pos({cx},{min(out_h - 14, cy + gap_y)})\\fscx82\\fscy82\\alpha&H99&\\blur1}}{_escape_ass_text(n_wrap)}"
                )

    # Optional Song Badge ("Now Playing" + Song Title + Artist) rendered crisply via .ass
    if song_badge_enabled and (song_badge_title.strip() or song_badge_artist.strip()):
        sb_box = normalize_box_dict(song_badge_box, min_w=0.14, min_h=0.04) or {
            "x": 0.045, "y": 0.045, "w": 0.56, "h": 0.095
        }
        sbx = int(round(sb_box["x"] * out_w))
        sby = int(round(sb_box["y"] * out_h))
        sbw = max(80, int(round(sb_box["w"] * out_w)))
        sbh = max(44, int(round(sb_box["h"] * out_h)))
        end_badge = max(float(total_duration or 0.0), max((float(c.end) + float(offset_sec) for c in sorted_cues), default=10.0), 1.0)
        sb_st = "0:00:00.00"
        sb_en = _format_ass_time(end_badge)

        # Background pill using ASS vector drawing (\p1)
        rr = max(6, min(20, sbh // 4))
        draw_cmd = (
            f"m {rr} 0 l {sbw - rr} 0 "
            f"b {sbw} 0 {sbw} 0 {sbw} {rr} "
            f"l {sbw} {sbh - rr} "
            f"b {sbw} {sbh} {sbw} {sbh} {sbw - rr} {sbh} "
            f"l {rr} {sbh} "
            f"b 0 {sbh} 0 {sbh} 0 {sbh - rr} "
            f"l 0 {rr} "
            f"b 0 0 0 0 {rr} 0"
        )
        lines_out.append(
            f"Dialogue: 2,{sb_st},{sb_en},SongBadge,,0,0,0,,"
            f"{{\\an7\\pos({sbx},{sby})\\bord1\\3c&H50FFFFFF&\\1c&H140E1A&\\1a&H40&\\p1}}{draw_cmd}{{\\p0}}"
        )
        pad_l = max(12, int(round(sbh * 0.22)))
        pad_t = max(6, int(round(sbh * 0.14)))
        s_title = _escape_ass_text(song_badge_title.strip() or song_badge_artist.strip())
        s_artist = _escape_ass_text(song_badge_artist.strip() if (song_badge_title.strip() and song_badge_artist.strip()) else "")
        f_tag_sz = max(9, int(round(sbh * 0.165)))
        f_ttl_sz = max(11, int(round(sbh * 0.23)))
        f_art_sz = max(9, int(round(sbh * 0.175)))
        badge_body = (
            f"{{\\fs{f_tag_sz}\\c&HFFCA38&}}♪ NOW PLAYING\\N"
            f"{{\\fs{f_ttl_sz}\\b1\\c&HFFFFFF&}}{s_title}"
        )
        if s_artist:
            badge_body += f"\\N{{\\fs{f_art_sz}\\b0\\c&HE2CBE2&}}{s_artist}"
        lines_out.append(
            f"Dialogue: 3,{sb_st},{sb_en},SongBadge,,0,0,0,,"
            f"{{\\an7\\pos({sbx + pad_l},{sby + pad_t})}}{badge_body}"
        )

    return "\n".join(lines_out) + "\n"

