"""Deterministic time-based particle/overlay & intro/outro renderers."""

from __future__ import annotations

import json
import math
import os
import re
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

_EFFECTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "effects_config.json")
with open(_EFFECTS_PATH, "r", encoding="utf-8") as _f:
    _EFFECTS_DATA = json.load(_f)

PARTICLE_EFFECTS_LIST: List[Dict] = _EFFECTS_DATA["particleEffects"]
PARTICLE_EFFECTS_BY_ID: Dict[str, Dict] = {e["id"]: e for e in PARTICLE_EFFECTS_LIST}

INTRO_OUTRO_LIST: List[Dict] = _EFFECTS_DATA["introOutroEffects"]
INTRO_OUTRO_BY_ID: Dict[str, Dict] = {e["id"]: e for e in INTRO_OUTRO_LIST}

PARTICLE_ALIASES: Dict[str, str] = {
    "bokeh": "bokeh_dream",
    "sparks": "sparkle_rise",
}

THEMED_FRAMES_LIST: List[Dict[str, str]] = [
    {"id": "none", "name": "Không khung (Tắt)"},
    {"id": "spotify", "name": "🎵 Trình phát Spotify (Player UI)"},
    {"id": "vhs", "name": "📹 Máy quay VHS (● REC Viewfinder)"},
    {"id": "retro_win", "name": "💻 Cửa sổ Retro Windows 95"},
]
THEMED_FRAMES_BY_ID: Dict[str, Dict[str, str]] = {x["id"]: x for x in THEMED_FRAMES_LIST}

BLEND_OVERLAYS_LIST: List[Dict[str, str]] = [
    {"id": "none", "name": "Không có (Tắt)"},
    {"id": "light_leak", "name": "🌅 Vệt sáng rò rỉ (Light Leak)"},
    {"id": "film_grain", "name": "🎞️ Nhiễu hạt phim nhựa 35mm (Film Grain)"},
    {"id": "vintage_dust", "name": "📼 Xước băng từ & Bụi phim (Vintage Dust)"},
]
BLEND_OVERLAYS_BY_ID: Dict[str, Dict[str, str]] = {x["id"]: x for x in BLEND_OVERLAYS_LIST}


def parse_css_color_bgra(color_str: str) -> Tuple[int, int, int, float]:
    """Parse #RRGGBB or rgba(r,g,b,a) into (B, G, R, alpha_0_1)."""
    s = (color_str or "").strip()
    if s == "transparent":
        return (0, 0, 0, 0.0)
    if s.startswith("#") and len(s) == 7:
        r = int(s[1:3], 16)
        g = int(s[3:5], 16)
        b = int(s[5:7], 16)
        return (b, g, r, 1.0)
    m = re.match(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*([\d.]+))?\s*\)", s)
    if m:
        r, g, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
        a = float(m.group(4)) if m.group(4) is not None else 1.0
        return (b, g, r, max(0.0, min(1.0, a)))
    return (255, 255, 255, 0.8)


def _screen_blend(dst_u8: np.ndarray, src_u8: np.ndarray) -> np.ndarray:
    """Screen blend dst and src uint8 BGR frames (src black=0 has no effect)."""
    d = dst_u8.astype(np.float32) * (1.0 / 255.0)
    s = src_u8.astype(np.float32) * (1.0 / 255.0)
    out = 1.0 - (1.0 - d) * (1.0 - s)
    return np.clip(out * 255.0, 0, 255).astype(np.uint8)


def _alpha_blend(dst_u8: np.ndarray, src_u8: np.ndarray, alpha_map: np.ndarray) -> np.ndarray:
    a = alpha_map[:, :, None]
    out = src_u8.astype(np.float32) * a + dst_u8.astype(np.float32) * (1.0 - a)
    return np.clip(out, 0, 255).astype(np.uint8)


class ParticleOverlayRenderer:
    """Renders FPS-independent particle, film-dust, and light-leak overlays from t_sec = frameIndex / fps."""

    def __init__(self, out_w: int, out_h: int, effect_id: str) -> None:
        resolved = PARTICLE_ALIASES.get(effect_id, effect_id)
        self.effect = PARTICLE_EFFECTS_BY_ID.get(resolved, PARTICLE_EFFECTS_BY_ID["none"])
        self.out_w = out_w
        self.out_h = out_h
        self.scale_s = min(out_w, out_h) / 1080.0
        self.type = self.effect.get("type", "none")
        self.cfg = self.effect.get("config", {})

        # Pre-generate deterministic particle trajectories (speed expressed per-second at 30fps base)
        rng = np.random.default_rng(1337)
        if self.type == "particles":
            count = int(self.cfg.get("count", 30))
            self.x0 = rng.uniform(0.0, float(out_w), count)
            self.y0 = rng.uniform(0.0, float(out_h), count)
            spd_min, spd_max = self.cfg.get("speedRange", [1.0, 3.0])
            base_px_per_sec = 30.0 * self.scale_s
            speeds = rng.uniform(spd_min, spd_max, count) * base_px_per_sec

            direction = self.cfg.get("direction", "down")
            if direction == "up":
                self.vx = rng.uniform(-12.0, 12.0, count) * self.scale_s
                self.vy = -speeds
            elif direction == "down":
                self.vx = rng.uniform(-10.0, 10.0, count) * self.scale_s
                self.vy = speeds
            elif direction == "down_slant":
                ang = math.radians(float(self.cfg.get("angleDeg", 15)))
                self.vx = speeds * math.sin(ang)
                self.vy = speeds * math.cos(ang)
            else:  # float_random
                theta = rng.uniform(0, 2.0 * math.pi, count)
                self.vx = speeds * np.cos(theta)
                self.vy = speeds * np.sin(theta)

            if self.cfg.get("shape") == "rain_streak":
                lmin, lmax = self.cfg.get("lengthRange", [15, 30])
                self.sizes = rng.uniform(lmin, lmax, count) * self.scale_s
            else:
                smin, smax = self.cfg.get("sizeRange", [4, 10])
                self.sizes = rng.uniform(smin, smax, count) * self.scale_s

            raw_colors = self.cfg.get("colors", ["#FFFFFF"])
            parsed = [parse_css_color_bgra(c) for c in raw_colors]
            self.colors = [parsed[i % len(parsed)] for i in range(count)]
            self.phases = rng.uniform(0, 2.0 * math.pi, count)
            self.rot_speeds = rng.uniform(-2.6, 2.6, count)
            self.rot0 = rng.uniform(0, 2.0 * math.pi, count)
            self.sway_amps = rng.uniform(12.0, 28.0, count) * self.scale_s
            self.sway_freqs = rng.uniform(1.1, 2.2, count)
            self.twinkle_freqs = rng.uniform(2.5, 5.5, count)

        elif self.type == "animated_gradient":
            # Prebuild warm light-leak radial glow map at 1/4 resolution for fast smooth compositing
            gw, gh = max(64, out_w // 4), max(64, out_h // 4)
            yy, xx = np.mgrid[:gh, :gw].astype(np.float32)
            nx = xx / max(1.0, gw - 1)
            ny = yy / max(1.0, gh - 1)
            c1 = parse_css_color_bgra(self.cfg.get("colors", ["rgba(255,140,0,0.35)"])[0])
            c2 = parse_css_color_bgra(self.cfg.get("colors", ["rgba(255,140,0,0.35)", "rgba(255,69,0,0.25)"])[1])

            # Glow 1 top-left corner, Glow 2 top-right/mid sweep
            d1 = np.exp(-((nx - 0.12) ** 2 + (ny - 0.15) ** 2) / 0.16) * c1[3]
            d2 = np.exp(-((nx - 0.85) ** 2 + (ny - 0.30) ** 2) / 0.22) * c2[3]
            leak = np.zeros((gh, gw, 3), dtype=np.float32)
            for ch in range(3):
                leak[:, :, ch] = d1 * c1[ch] + d2 * c2[ch]
            self.leak_a_small = leak
            self.leak_u8 = cv2.resize(np.clip(leak, 0, 255).astype(np.uint8), (out_w, out_h), interpolation=cv2.INTER_LINEAR)

    def render(self, frame_bgr: np.ndarray, t_sec: float) -> np.ndarray:
        if self.type == "none":
            return frame_bgr

        if self.type == "animated_gradient":
            speed = float(self.cfg.get("pulseSpeed", 0.5))
            pulse = 0.55 + 0.45 * math.sin(t_sec * speed * 2.0 * math.pi)
            scaled = np.clip(self.leak_u8.astype(np.float32) * pulse, 0, 255).astype(np.uint8)
            return _screen_blend(frame_bgr, scaled)

        if self.type == "procedural_overlay":
            return self._render_film_dust(frame_bgr, t_sec)

        return self._render_particles(frame_bgr, t_sec)

    def _render_film_dust(self, frame_bgr: np.ndarray, t_sec: float) -> np.ndarray:
        # Step seed at 12 fps film flicker cadence regardless of render FPS
        step_idx = int(math.floor(t_sec * 12.0))
        rng = np.random.default_rng(5000 + step_idx)

        grain_op = float(self.cfg.get("grainOpacity", 0.12))
        gw, gh = max(64, self.out_w // 2), max(64, self.out_h // 2)
        noise = rng.normal(0.0, 28.0 * (grain_op / 0.12), (gh, gw)).astype(np.float32)
        noise_full = cv2.resize(noise, (self.out_w, self.out_h), interpolation=cv2.INTER_NEAREST)

        overlay = np.zeros((self.out_h, self.out_w, 3), dtype=np.uint8)
        bgr_col = parse_css_color_bgra(self.cfg.get("color", "rgba(255,250,240,0.55)"))
        col_scaled = (int(bgr_col[0] * bgr_col[3]), int(bgr_col[1] * bgr_col[3]), int(bgr_col[2] * bgr_col[3]))

        dust_count = int(self.cfg.get("dustCount", 15))
        for _ in range(dust_count):
            dx = int(rng.integers(0, self.out_w))
            dy = int(rng.integers(0, self.out_h))
            dr = max(1, int(round(rng.uniform(1.0, 2.6) * self.scale_s)))
            cv2.circle(overlay, (dx, dy), dr, col_scaled, -1, lineType=cv2.LINE_AA)

        if rng.random() < float(self.cfg.get("scratchFrequency", 0.25)):
            sx = int(rng.integers(int(self.out_w * 0.08), int(self.out_w * 0.92)))
            y1 = int(rng.integers(0, max(1, self.out_h // 2)))
            y2 = min(self.out_h - 1, y1 + int(rng.integers(self.out_h // 4, self.out_h)))
            cv2.line(overlay, (sx, y1), (sx + int(rng.integers(-2, 3)), y2), col_scaled, max(1, int(round(self.scale_s))), lineType=cv2.LINE_AA)

        grain_bgr = np.clip(frame_bgr.astype(np.float32) + noise_full[:, :, None], 0, 255).astype(np.uint8)
        return _screen_blend(grain_bgr, overlay)

    def _render_particles(self, frame_bgr: np.ndarray, t_sec: float) -> np.ndarray:
        shape = self.cfg.get("shape", "soft_circle")
        is_screen = self.cfg.get("blendMode") == "screen"
        sway_on = bool(self.cfg.get("sway", False))
        rotate_on = bool(self.cfg.get("rotate", False))
        twinkle_on = bool(self.cfg.get("twinkle", False))
        blur_px = float(self.cfg.get("blur", 0))

        # Use half-res canvas for blurred bokeh/glow, full-res for crisp shapes (confetti, petals, rain)
        use_half = is_screen and (blur_px > 0 or shape in ("glow_circle", "soft_bokeh"))
        s_div = 2.0 if use_half else 1.0
        cw = max(64, int(round(self.out_w / s_div)))
        ch = max(64, int(round(self.out_h / s_div)))

        canvas = np.zeros((ch, cw, 3), dtype=np.uint8)
        alpha_map = None if is_screen else np.zeros((ch, cw), dtype=np.float32)

        count = len(self.x0)
        for i in range(count):
            sway_dx = (self.sway_amps[i] * math.sin(t_sec * self.sway_freqs[i] + self.phases[i])) if sway_on else 0.0
            px = ((self.x0[i] + self.vx[i] * t_sec + sway_dx) % self.out_w) / s_div
            py = ((self.y0[i] + self.vy[i] * t_sec) % self.out_h) / s_div
            ix, iy = int(round(px)), int(round(py))

            b, g, r, a = self.colors[i]
            if twinkle_on:
                a *= 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t_sec * self.twinkle_freqs[i] + self.phases[i]))

            sz = max(1.0, self.sizes[i] / s_div)

            if is_screen:
                col = (int(b * a), int(g * a), int(r * a))
                if shape == "glow_circle":
                    cv2.circle(canvas, (ix, iy), max(1, int(round(sz * 1.6))), (col[0] // 3, col[1] // 3, col[2] // 3), -1, lineType=cv2.LINE_AA)
                    cv2.circle(canvas, (ix, iy), max(1, int(round(sz * 0.8))), col, -1, lineType=cv2.LINE_AA)
                else:
                    cv2.circle(canvas, (ix, iy), max(1, int(round(sz))), col, -1, lineType=cv2.LINE_AA)
                continue

            col = (b, g, r)
            a_val = float(a)

            if shape == "rain_streak":
                ang = math.radians(float(self.cfg.get("angleDeg", 12)))
                x2 = int(round(px - sz * math.sin(ang)))
                y2 = int(round(py - sz * math.cos(ang)))
                thick = max(1, int(round(1.5 * self.scale_s)))
                cv2.line(canvas, (ix, iy), (x2, y2), col, thick, lineType=cv2.LINE_AA)
                cv2.line(alpha_map, (ix, iy), (x2, y2), a_val, thick, lineType=cv2.LINE_AA)
            elif shape == "confetti_rect":
                rot = self.rot0[i] + (self.rot_speeds[i] * t_sec if rotate_on else 0.0)
                w_r = max(2, sz * 0.55)
                h_r = max(2, sz * (0.4 + 0.6 * abs(math.cos(t_sec * 3.0 + self.phases[i]))))
                pts = self._rotated_rect_pts(px, py, w_r, h_r, rot)
                cv2.fillPoly(canvas, [pts], col, lineType=cv2.LINE_AA)
                cv2.fillPoly(alpha_map, [pts], a_val, lineType=cv2.LINE_AA)
            elif shape in ("petal", "leaf"):
                rot_deg = math.degrees(self.rot0[i] + (self.rot_speeds[i] * t_sec if rotate_on else 0.0))
                ax1 = max(2, int(round(sz * 0.65)))
                ax2 = max(1, int(round(sz * (0.35 if shape == "petal" else 0.42))))
                cv2.ellipse(canvas, (ix, iy), (ax1, ax2), rot_deg, 0, 360, col, -1, lineType=cv2.LINE_AA)
                cv2.ellipse(alpha_map, (ix, iy), (ax1, ax2), rot_deg, 0, 360, a_val, -1, lineType=cv2.LINE_AA)
            else:
                rad = max(1, int(round(sz * 0.55)))
                cv2.circle(canvas, (ix, iy), rad, col, -1, lineType=cv2.LINE_AA)
                cv2.circle(alpha_map, (ix, iy), rad, a_val, -1, lineType=cv2.LINE_AA)

        if is_screen:
            if blur_px > 0:
                sig = max(1.0, (blur_px * self.scale_s) / s_div)
                canvas = cv2.GaussianBlur(canvas, (0, 0), sigmaX=sig, sigmaY=sig)
            elif shape == "glow_circle":
                canvas = cv2.GaussianBlur(canvas, (5, 5), 1.4)
            if use_half:
                canvas = cv2.resize(canvas, (self.out_w, self.out_h), interpolation=cv2.INTER_LINEAR)
            return _screen_blend(frame_bgr, canvas)

        alpha_map = np.clip(alpha_map, 0.0, 1.0)
        return _alpha_blend(frame_bgr, canvas, alpha_map)

    @staticmethod
    def _rotated_rect_pts(cx: float, cy: float, half_w: float, half_h: float, rad: float) -> np.ndarray:
        c, s = math.cos(rad), math.sin(rad)
        corners = [(-half_w, -half_h), (half_w, -half_h), (half_w, half_h), (-half_w, half_h)]
        pts = [[int(round(cx + x * c - y * s)), int(round(cy + x * s + y * c))] for x, y in corners]
        return np.array(pts, dtype=np.int32)


def _smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def apply_intro_outro(
    frame_bgr: np.ndarray,
    t_sec: float,
    total_duration: float,
    effect_id: str,
) -> np.ndarray:
    """Apply intro & outro transition effects across first/last seconds of the video."""
    eff = INTRO_OUTRO_BY_ID.get(effect_id, INTRO_OUTRO_BY_ID["none"])
    cfg = eff.get("config", {})
    etype = cfg.get("type", "none")
    if etype == "none" or total_duration <= 0.05:
        return frame_bgr

    intro_sec = min(float(cfg.get("introSec", 0.0)), total_duration * 0.45)
    outro_sec = min(float(cfg.get("outroSec", 0.0)), total_duration * 0.45)

    p_in = _smoothstep(t_sec / intro_sec) if (intro_sec > 0 and t_sec < intro_sec) else 1.0
    p_out = _smoothstep((total_duration - t_sec) / outro_sec) if (outro_sec > 0 and t_sec > total_duration - outro_sec) else 1.0
    vis = min(p_in, p_out)
    if vis >= 0.999:
        return frame_bgr

    h, w = frame_bgr.shape[:2]

    if etype == "fade_color":
        b, g, r, _ = parse_css_color_bgra(cfg.get("color", "#000000"))
        target = np.array([b, g, r], dtype=np.float32)
        out = frame_bgr.astype(np.float32) * vis + target * (1.0 - vis)
        return np.clip(out, 0, 255).astype(np.uint8)

    if etype == "curtain_vertical":
        b, g, r, _ = parse_css_color_bgra(cfg.get("color", "#000000"))
        curtain_h = int(round((h / 2.0) * (1.0 - vis)))
        if curtain_h > 0:
            out = frame_bgr.copy()
            out[:curtain_h, :] = (b, g, r)
            out[h - curtain_h:, :] = (b, g, r)
            return out
        return frame_bgr

    if etype == "scale_fade":
        start_s = float(cfg.get("startScale", 1.15))
        end_s = float(cfg.get("endScale", 0.9))
        if p_in < 1.0:
            scale = start_s + (1.0 - start_s) * p_in
        else:
            scale = end_s + (1.0 - end_s) * p_out
        M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), 0.0, scale)
        scaled = cv2.warpAffine(frame_bgr, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
        return np.clip(scaled.astype(np.float32) * vis, 0, 255).astype(np.uint8)

    if etype == "blur_fade":
        max_blur = float(cfg.get("maxBlurPx", 20)) * (min(w, h) / 1080.0)
        sigma = max(0.5, max_blur * (1.0 - vis))
        blurred = cv2.GaussianBlur(frame_bgr, (0, 0), sigmaX=sigma, sigmaY=sigma)
        brightness = 0.25 + 0.75 * vis
        return np.clip(blurred.astype(np.float32) * brightness, 0, 255).astype(np.uint8)

    return frame_bgr


class VinylOverlayRenderer:
    """Spinning Vinyl Disc + Song/Artist glassmorphic corner badge."""

    def __init__(
        self,
        out_w: int,
        out_h: int,
        song_title: str = "",
        artist_name: str = "",
        waveform_enabled: bool = False,
        vinyl_box: Optional[Dict[str, Any]] = None,
    ) -> None:
        from PIL import Image, ImageDraw
        from lyrics import _load_font, normalize_box_dict

        self.out_w = out_w
        self.out_h = out_h
        self.song_title = (song_title or "").strip()
        self.artist_name = (artist_name or "").strip()
        min_dim = min(out_w, out_h)
        self.pad = max(12, int(round(min_dim * 0.032)))
        norm_vb = normalize_box_dict(vinyl_box, min_w=0.04, min_h=0.04)
        if norm_vb is not None:
            self.disc_sz = max(32, int(round(min(norm_vb["w"] * out_w, norm_vb["h"] * out_h))))
            self.disc_x = max(0, min(out_w - self.disc_sz, int(round(norm_vb["x"] * out_w))))
            self.disc_y = max(0, min(out_h - self.disc_sz, int(round(norm_vb["y"] * out_h))))
        else:
            self.disc_sz = max(48, int(round(min_dim * 0.13)))
            wave_lift = (max(36, int(round(out_h * 0.085))) + max(10, int(round(out_h * 0.025)))) if waveform_enabled else 0
            self.disc_x = self.pad
            self.disc_y = max(self.pad, out_h - self.pad - self.disc_sz - wave_lift)

        # Pre-render crisp spinning vinyl disc at 2x then downsample
        hi = self.disc_sz * 2
        disc = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
        d = ImageDraw.Draw(disc)
        cx = cy = hi // 2
        r_outer = hi // 2 - 2
        d.ellipse([cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer], fill=(16, 18, 26, 240), outline=(140, 155, 190, 140), width=3)
        for frac in (0.86, 0.74, 0.62, 0.50):
            rg = int(round(r_outer * frac))
            d.ellipse([cx - rg, cy - rg, cx + rg, cy + rg], outline=(75, 82, 105, 120), width=2)
        # Colored inner label + subtle off-center gloss mark so rotation is clearly visible
        r_lbl = max(8, int(round(r_outer * 0.36)))
        d.ellipse([cx - r_lbl, cy - r_lbl, cx + r_lbl, cy + r_lbl], fill=(236, 72, 153, 245), outline=(255, 255, 255, 170), width=2)
        d.pieslice([cx - r_lbl + 2, cy - r_lbl + 2, cx + r_lbl - 2, cy + r_lbl - 2], start=20, end=120, fill=(99, 102, 241, 220))
        d.arc([cx - r_outer + 6, cy - r_outer + 6, cx + r_outer - 6, cy + r_outer - 6], start=210, end=270, fill=(255, 255, 255, 95), width=4)
        r_hole = max(3, int(round(r_outer * 0.09)))
        d.ellipse([cx - r_hole, cy - r_hole, cx + r_hole, cy + r_hole], fill=(15, 23, 42, 255), outline=(226, 232, 240, 200), width=2)
        self._disc_img = disc.resize((self.disc_sz, self.disc_sz), Image.Resampling.LANCZOS)

        # Pre-render optional Song / Artist pill
        self._badge_bgr: Optional[np.ndarray] = None
        self._badge_alpha: Optional[np.ndarray] = None
        self._badge_x = self.disc_x + self.disc_sz + max(8, self.pad // 2)
        self._badge_y = self.disc_y
        if self.song_title or self.artist_name:
            title_txt = self.song_title or self.artist_name
            sub_txt = self.artist_name if (self.song_title and self.artist_name) else ""
            f_title = _load_font(max(11, int(round(self.disc_sz * 0.25))), "Inter, sans-serif", 700)
            f_sub = _load_font(max(10, int(round(self.disc_sz * 0.20))), "Inter, sans-serif", 400)
            dummy = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
            tw = dummy.textbbox((0, 0), title_txt, font=f_title)[2]
            sw = dummy.textbbox((0, 0), sub_txt, font=f_sub)[2] if sub_txt else 0
            max_bw = max(60, out_w - self._badge_x - self.pad)
            bw = min(max_bw, max(tw, sw) + 22)
            bh = min(self.disc_sz, (max(36, int(round(self.disc_sz * (0.72 if sub_txt else 0.48))))))
            self._badge_y = self.disc_y + (self.disc_sz - bh) // 2
            pill = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
            pd = ImageDraw.Draw(pill)
            pd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=min(14, bh // 2), fill=(15, 23, 42, 165), outline=(255, 255, 255, 45), width=1)
            tx = 11
            if sub_txt:
                pd.text((tx, max(3, bh // 2 - int(self.disc_sz * 0.26))), title_txt, font=f_title, fill=(255, 255, 255, 245))
                pd.text((tx, max(4, bh // 2 + 2)), sub_txt, font=f_sub, fill=(203, 213, 225, 220))
            else:
                pd.text((tx, bh // 2), title_txt, font=f_title, fill=(255, 255, 255, 245), anchor="lm")
            arr = np.asarray(pill, dtype=np.uint8)
            self._badge_bgr = arr[:, :, [2, 1, 0]].astype(np.float32)
            self._badge_alpha = arr[:, :, 3:4].astype(np.float32) / 255.0

    def render(self, frame_bgr: np.ndarray, t_sec: float) -> np.ndarray:
        from PIL import Image

        angle = -(t_sec * 75.0) % 360.0
        rot = self._disc_img.rotate(angle, resample=Image.Resampling.BICUBIC)
        arr = np.asarray(rot, dtype=np.uint8)
        d_bgr = arr[:, :, [2, 1, 0]].astype(np.float32)
        d_a = arr[:, :, 3:4].astype(np.float32) / 255.0
        x0, y0 = self.disc_x, self.disc_y
        x1, y1 = min(self.out_w, x0 + self.disc_sz), min(self.out_h, y0 + self.disc_sz)
        if x1 > x0 and y1 > y0:
            roi = frame_bgr[y0:y1, x0:x1].astype(np.float32)
            frame_bgr[y0:y1, x0:x1] = np.clip(
                d_bgr[:y1 - y0, :x1 - x0] * d_a[:y1 - y0, :x1 - x0] + roi * (1.0 - d_a[:y1 - y0, :x1 - x0]),
                0, 255,
            ).astype(np.uint8)

        if self._badge_bgr is not None and self._badge_alpha is not None:
            bx0, by0 = self._badge_x, self._badge_y
            bh, bw = self._badge_bgr.shape[:2]
            bx1, by1 = min(self.out_w, bx0 + bw), min(self.out_h, by0 + bh)
            if bx1 > bx0 and by1 > by0:
                roi_b = frame_bgr[by0:by1, bx0:bx1].astype(np.float32)
                ba = self._badge_alpha[:by1 - by0, :bx1 - bx0]
                frame_bgr[by0:by1, bx0:bx1] = np.clip(
                    self._badge_bgr[:by1 - by0, :bx1 - bx0] * ba + roi_b * (1.0 - ba),
                    0, 255,
                ).astype(np.uint8)
        return frame_bgr


def _alpha_composite_rgba_roi(frame_bgr: np.ndarray, rgba_img: Any, x0: int, y0: int) -> None:
    arr = np.asarray(rgba_img, dtype=np.uint8)
    bh, bw = arr.shape[:2]
    out_h, out_w = frame_bgr.shape[:2]
    x1, y1 = min(out_w, x0 + bw), min(out_h, y0 + bh)
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    if x1 <= dx0 or y1 <= dy0:
        return
    cw, ch = x1 - dx0, y1 - dy0
    sub = arr[sy0:sy0 + ch, sx0:sx0 + cw]
    alpha = sub[:, :, 3:4].astype(np.float32) * (1.0 / 255.0)
    bgr = sub[:, :, [2, 1, 0]].astype(np.float32)
    roi = frame_bgr[dy0:dy0 + ch, dx0:dx0 + cw].astype(np.float32)
    frame_bgr[dy0:dy0 + ch, dx0:dx0 + cw] = np.clip(bgr * alpha + roi * (1.0 - alpha), 0, 255).astype(np.uint8)


class ThemedFrameRenderer:
    """Renders Spotify Player, VHS Camcorder, and Retro Windows 95 transparent chrome overlays."""

    def __init__(
        self,
        out_w: int,
        out_h: int,
        frame_id: str = "none",
        total_duration: float = 30.0,
        song_title: str = "",
        artist_name: str = "",
        cover_bgr: Optional[np.ndarray] = None,
    ) -> None:
        from PIL import Image, ImageDraw
        from lyrics import _load_font

        self.out_w = out_w
        self.out_h = out_h
        self.frame_id = frame_id if frame_id in THEMED_FRAMES_BY_ID else "none"
        self.total_duration = max(0.5, float(total_duration))
        self.song_title = (song_title or "").strip() or "Studio Music Track"
        self.artist_name = (artist_name or "").strip() or "Video Maker Studio"
        self.scale_s = min(out_w, out_h) / 1080.0
        self._static_bgr: Optional[np.ndarray] = None
        self._static_alpha: Optional[np.ndarray] = None
        self._load_font = _load_font
        self._last_sec_str = ""
        self._cached_txt_img = None

        if self.frame_id == "none":
            return

        chrome = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
        d = ImageDraw.Draw(chrome)
        s = self.scale_s

        if self.frame_id == "spotify":
            card_w = min(out_w - max(24, int(round(48 * s))), max(220, int(round(out_w * 0.88))))
            card_h = max(92, int(round(min(out_w, out_h) * 0.165)))
            cx0 = (out_w - card_w) // 2
            cy0 = max(12, out_h - card_h - max(18, int(round(out_h * 0.045))))
            rad = max(12, int(round(22 * s)))
            d.rounded_rectangle(
                [cx0, cy0, cx0 + card_w, cy0 + card_h],
                radius=rad,
                fill=(14, 18, 28, 210),
                outline=(255, 255, 255, 58),
                width=max(1, int(round(2 * s))),
            )

            pad = max(10, int(round(card_h * 0.14)))
            thumb_sz = max(36, card_h - pad * 2)
            tx0, ty0 = cx0 + pad, cy0 + pad
            if cover_bgr is not None and cover_bgr.size > 0:
                cov_rgb = cv2.cvtColor(cover_bgr, cv2.COLOR_BGR2RGB)
                ch0, cw0 = cov_rgb.shape[:2]
                side = min(ch0, cw0)
                cy_c, cx_c = (ch0 - side) // 2, (cw0 - side) // 2
                crop = Image.fromarray(cov_rgb[cy_c:cy_c + side, cx_c:cx_c + side]).resize(
                    (thumb_sz, thumb_sz), Image.Resampling.LANCZOS
                )
                t_mask = Image.new("L", (thumb_sz, thumb_sz), 0)
                ImageDraw.Draw(t_mask).rounded_rectangle(
                    [0, 0, thumb_sz - 1, thumb_sz - 1],
                    radius=max(6, int(round(12 * s))),
                    fill=255,
                )
                chrome.paste(crop.convert("RGBA"), (tx0, ty0), t_mask)
            else:
                d.rounded_rectangle(
                    [tx0, ty0, tx0 + thumb_sz, ty0 + thumb_sz],
                    radius=max(6, int(round(12 * s))),
                    fill=(30, 215, 96, 220),
                )

            info_x = tx0 + thumb_sz + max(10, int(round(16 * s)))
            btn_r = max(14, int(round(card_h * 0.17)))
            btn_cx = cx0 + card_w - pad - btn_r
            btn_cy = cy0 + pad + btn_r + max(2, int(round(4 * s)))
            d.ellipse([btn_cx - btn_r, btn_cy - btn_r, btn_cx + btn_r, btn_cy + btn_r], fill=(29, 185, 84, 245))
            pw_bar = max(3, int(round(btn_r * 0.24)))
            ph_bar = max(6, int(round(btn_r * 0.62)))
            gap_b = max(2, int(round(btn_r * 0.18)))
            d.rectangle([btn_cx - gap_b - pw_bar, btn_cy - ph_bar, btn_cx - gap_b, btn_cy + ph_bar], fill=(10, 14, 20, 255))
            d.rectangle([btn_cx + gap_b, btn_cy - ph_bar, btn_cx + gap_b + pw_bar, btn_cy + ph_bar], fill=(10, 14, 20, 255))

            f_title = _load_font(max(12, int(round(card_h * 0.21))), "Montserrat, sans-serif", 700)
            f_sub = _load_font(max(10, int(round(card_h * 0.155))), "Inter, sans-serif", 400)
            max_txt_w = max(40, (btn_cx - btn_r - 12) - info_x)
            title_use = self.song_title
            while len(title_use) > 4 and d.textbbox((0, 0), title_use, font=f_title)[2] > max_txt_w:
                title_use = title_use[:-2] + "…"
            sub_use = self.artist_name
            while len(sub_use) > 4 and d.textbbox((0, 0), sub_use, font=f_sub)[2] > max_txt_w:
                sub_use = sub_use[:-2] + "…"

            d.text((info_x, ty0 + max(1, int(round(2 * s)))), title_use, font=f_title, fill=(255, 255, 255, 248))
            d.text((info_x, ty0 + max(16, int(round(card_h * 0.26)))), sub_use, font=f_sub, fill=(195, 208, 224, 220))

            bar_x0 = info_x
            bar_x1 = cx0 + card_w - pad
            bar_h = max(4, int(round(6 * s)))
            bar_y0 = cy0 + card_h - pad - bar_h - max(4, int(round(card_h * 0.10)))
            d.rounded_rectangle([bar_x0, bar_y0, bar_x1, bar_y0 + bar_h], radius=bar_h // 2, fill=(255, 255, 255, 65))
            self._sp_bar = (bar_x0, bar_y0, bar_x1, bar_y0 + bar_h, bar_h)

        elif self.frame_id == "vhs":
            pad = max(14, int(round(min(out_w, out_h) * 0.045)))
            arm = max(18, int(round(min(out_w, out_h) * 0.065)))
            lw = max(2, int(round(4 * s)))
            col = (240, 246, 255, 225)
            # 4 viewfinder corner brackets
            d.line([(pad, pad + arm), (pad, pad), (pad + arm, pad)], fill=col, width=lw)
            d.line([(out_w - pad - arm, pad), (out_w - pad, pad), (out_w - pad, pad + arm)], fill=col, width=lw)
            d.line([(pad, out_h - pad - arm), (pad, out_h - pad), (pad + arm, out_h - pad)], fill=col, width=lw)
            d.line([(out_w - pad - arm, out_h - pad), (out_w - pad, out_h - pad), (out_w - pad, out_h - pad - arm)], fill=col, width=lw)
            # Subtle center crosshair
            cx, cy = out_w // 2, out_h // 2
            cr = max(6, int(round(12 * s)))
            d.line([(cx - cr, cy), (cx + cr, cy)], fill=(255, 255, 255, 90), width=max(1, lw // 2))
            d.line([(cx, cy - cr), (cx, cy + cr)], fill=(255, 255, 255, 90), width=max(1, lw // 2))
            f_vhs = _load_font(max(13, int(round(min(out_w, out_h) * 0.032))), "Courier New, monospace", 700)
            self._vhs_font = f_vhs
            self._vhs_pad = pad
            d.text((out_w - pad - max(54, int(round(115 * s))), pad + max(6, int(round(12 * s)))), "SP ▶", font=f_vhs, fill=(240, 246, 255, 220))

        elif self.frame_id == "retro_win":
            m = max(10, int(round(min(out_w, out_h) * 0.028)))
            tb_h = max(24, int(round(min(out_w, out_h) * 0.048)))
            bw = max(2, int(round(3 * s)))
            # Classic beveled outer window frame
            d.rectangle([m, m, out_w - m, out_h - m], outline=(192, 196, 204, 240), width=bw * 2)
            d.line([(m, m), (out_w - m, m), (m, m), (m, out_h - m)], fill=(255, 255, 255, 235), width=max(1, bw))
            d.line([(out_w - m, m), (out_w - m, out_h - m), (m, out_h - m)], fill=(70, 74, 84, 235), width=max(1, bw))
            # Title bar (Classic Windows 95 blue gradient)
            tb_x0, tb_y0 = m + bw, m + bw
            tb_x1, tb_y1 = out_w - m - bw, m + bw + tb_h
            d.rectangle([tb_x0, tb_y0, tb_x1, tb_y1], fill=(10, 36, 106, 235))
            d.rectangle([tb_x0 + max(12, (tb_x1 - tb_x0) // 2), tb_y0, tb_x1, tb_y1], fill=(38, 106, 194, 235))
            f_win = _load_font(max(11, int(round(tb_h * 0.52))), "Segoe UI, sans-serif", 700)
            win_title = f"Studio95 - {self.song_title}"
            d.text((tb_x0 + max(8, int(round(12 * s))), tb_y0 + max(3, int(round(tb_h * 0.2)))), win_title[:42], font=f_win, fill=(255, 255, 255, 250))

            btn_sz = max(14, tb_h - max(6, int(round(8 * s))))
            gap_b = max(3, int(round(4 * s)))
            by0 = tb_y0 + (tb_h - btn_sz) // 2
            for bi, glyph in enumerate(("x", "[]", "_")):
                bx1 = tb_x1 - gap_b - bi * (btn_sz + gap_b)
                bx0 = bx1 - btn_sz
                d.rectangle([bx0, by0, bx1, by0 + btn_sz], fill=(196, 200, 208, 250), outline=(64, 68, 76, 255), width=1)
                d.line([(bx0, by0), (bx1, by0)], fill=(255, 255, 255, 255), width=1)
                d.line([(bx0, by0), (bx0, by0 + btn_sz)], fill=(255, 255, 255, 255), width=1)
                cx_b, cy_b = (bx0 + bx1) // 2, (by0 + by0 + btn_sz) // 2
                r_g = max(3, btn_sz // 4)
                if glyph == "_":
                    d.line([(cx_b - r_g, cy_b + r_g - 1), (cx_b + r_g, cy_b + r_g - 1)], fill=(20, 20, 20, 255), width=max(1, int(round(2 * s))))
                elif glyph == "[]":
                    d.rectangle([cx_b - r_g, cy_b - r_g, cx_b + r_g, cy_b + r_g], outline=(20, 20, 20, 255), width=max(1, int(round(2 * s))))
                else:
                    d.line([(cx_b - r_g, cy_b - r_g), (cx_b + r_g, cy_b + r_g)], fill=(20, 20, 20, 255), width=max(1, int(round(2 * s))))
                    d.line([(cx_b + r_g, cy_b - r_g), (cx_b - r_g, cy_b + r_g)], fill=(20, 20, 20, 255), width=max(1, int(round(2 * s))))

        arr = np.asarray(chrome, dtype=np.uint8)
        self._static_bgr = arr[:, :, [2, 1, 0]].astype(np.float32)
        self._static_alpha = arr[:, :, 3:4].astype(np.float32) * (1.0 / 255.0)

    def render(self, frame_bgr: np.ndarray, t_sec: float) -> np.ndarray:
        if self.frame_id == "none" or self._static_bgr is None or self._static_alpha is None:
            return frame_bgr

        out = np.clip(
            self._static_bgr * self._static_alpha + frame_bgr.astype(np.float32) * (1.0 - self._static_alpha),
            0, 255,
        ).astype(np.uint8)

        if self.frame_id == "spotify" and hasattr(self, "_sp_bar"):
            bx0, by0, bx1, by1, bh = self._sp_bar
            frac = max(0.0, min(1.0, t_sec / self.total_duration))
            fill_x = bx0 + max(bh, int(round((bx1 - bx0) * frac)))
            fill_x = min(bx1, fill_x)
            cv2.rectangle(out, (bx0, by0), (fill_x, by1), (96, 215, 30), -1)
            knob_r = max(4, bh)
            cv2.circle(out, (fill_x, (by0 + by1) // 2), knob_r, (255, 255, 255), -1, lineType=cv2.LINE_AA)

        elif self.frame_id == "vhs" and hasattr(self, "_vhs_pad"):
            from PIL import Image, ImageDraw
            pad = self._vhs_pad
            s = self.scale_s
            blink_on = (int(t_sec * 2.0) % 2) == 0
            rec_r = max(5, int(round(10 * s)))
            rx = pad + max(18, int(round(28 * s)))
            ry = pad + max(16, int(round(26 * s)))
            if blink_on:
                cv2.circle(out, (rx, ry), rec_r, (48, 48, 255), -1, lineType=cv2.LINE_AA)
            tot_ms = int(round(max(0.0, t_sec) * 1000.0))
            hh = tot_ms // 3600000
            mm = (tot_ms // 60000) % 60
            ss = (tot_ms // 1000) % 60
            cs = (tot_ms % 1000) // 10
            sec_key = f"{int(blink_on)}:{hh:02d}:{mm:02d}:{ss:02d}.{cs:02d}"
            if sec_key != self._last_sec_str:
                self._last_sec_str = sec_key
                bw = max(140, int(round(self.out_w * 0.45)))
                bh = max(28, int(round(46 * s)))
                txt_ov = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
                td = ImageDraw.Draw(txt_ov)
                td.text((0, 0), f"REC  {hh:02d}:{mm:02d}:{ss:02d}:{cs:02d}", font=self._vhs_font, fill=(245, 248, 255, 230))
                self._cached_txt_img = txt_ov
            if self._cached_txt_img is not None:
                _alpha_composite_rgba_roi(out, self._cached_txt_img, rx + rec_r + max(8, int(round(12 * s))), max(4, ry - rec_r))

        return out


def generate_blend_overlay_clip(
    mode: str,
    out_w: int,
    out_h: int,
    fps: int,
    out_path: str,
    loop_sec: float = 2.5,
) -> Tuple[int, int, int]:
    """Write a short looping rawvideo rgba overlay file for FFmpeg alpha `overlay` compositing."""
    gw = max(64, (out_w // 2 // 2) * 2)
    gh = max(64, (out_h // 2 // 2) * 2)
    n_frames = max(12, int(round(fps * loop_sec)))
    yy, xx = np.mgrid[:gh, :gw].astype(np.float32)
    nx = xx / max(1.0, gw - 1)
    ny = yy / max(1.0, gh - 1)

    with open(out_path, "wb") as fp:
        for fi in range(n_frames):
            phase = (fi / float(n_frames)) * 2.0 * math.pi
            frame = np.zeros((gh, gw, 4), dtype=np.float32)
            if mode == "light_leak":
                cx1 = 0.10 + 0.08 * math.sin(phase)
                cy1 = 0.12 + 0.08 * math.cos(phase)
                cx2 = 0.90 - 0.08 * math.cos(phase)
                cy2 = 0.84 + 0.08 * math.sin(phase)
                d1 = np.exp(-((nx - cx1) ** 2 + (ny - cy1) ** 2) / 0.075) * 0.70
                d2 = np.exp(-((nx - cx2) ** 2 + (ny - cy2) ** 2) / 0.095) * 0.62
                a1 = np.clip(d1, 0.0, 1.0)
                a2 = np.clip(d2, 0.0, 1.0)
                alpha = np.clip(1.0 - (1.0 - a1) * (1.0 - a2), 0.0, 1.0)
                denom = np.maximum(alpha, 1e-4)
                # Straight RGB + alpha so unlit regions stay 100% transparent (no full-frame purple tint)
                frame[:, :, 0] = np.clip((255.0 * a1 + 185.0 * a2 * (1.0 - a1)) / denom, 0, 255)
                frame[:, :, 1] = np.clip((140.0 * a1 + 65.0 * a2 * (1.0 - a1)) / denom, 0, 255)
                frame[:, :, 2] = np.clip((35.0 * a1 + 245.0 * a2 * (1.0 - a1)) / denom, 0, 255)
                frame[:, :, 3] = np.clip(alpha * 255.0, 0, 255)
            else:
                # vintage_dust: delicate 35mm dust specks & subtle soft scratches in RGBA
                step_seed = 8800 + (fi // max(1, fps // 10))
                rng = np.random.default_rng(step_seed)
                rgb_u8 = np.zeros((gh, gw, 3), dtype=np.uint8)
                a_u8 = np.zeros((gh, gw), dtype=np.uint8)
                for _ in range(14):
                    dx = int(rng.integers(0, gw))
                    dy = int(rng.integers(0, gh))
                    dr = 1
                    speck_a = int(rng.integers(65, 115))
                    cv2.circle(rgb_u8, (dx, dy), dr, (238, 230, 214), -1, lineType=cv2.LINE_AA)
                    cv2.circle(a_u8, (dx, dy), dr, speck_a, -1, lineType=cv2.LINE_AA)
                for _ in range(2):
                    if rng.random() < 0.55:
                        sx = int(rng.integers(int(gw * 0.06), int(gw * 0.94)))
                        y1 = int(rng.integers(0, max(1, gh // 2)))
                        y2 = min(gh - 1, y1 + int(rng.integers(gh // 6, max(gh // 5 + 2, int(gh * 0.65)))))
                        line_a = int(rng.integers(45, 85))
                        sx2 = sx + int(rng.integers(-2, 3))
                        cv2.line(rgb_u8, (sx, y1), (sx2, y2), (235, 226, 208), 1, lineType=cv2.LINE_AA)
                        cv2.line(a_u8, (sx, y1), (sx2, y2), line_a, 1, lineType=cv2.LINE_AA)
                if rng.random() < 0.30:
                    hy = int(rng.integers(0, gh))
                    hline_a = int(rng.integers(32, 60))
                    cv2.line(rgb_u8, (0, hy), (gw - 1, hy), (195, 202, 218), 1)
                    cv2.line(a_u8, (0, hy), (gw - 1, hy), hline_a, 1)
                frame[:, :, :3] = rgb_u8.astype(np.float32)
                frame[:, :, 3] = a_u8.astype(np.float32)
            fp.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
    return gw, gh, n_frames
