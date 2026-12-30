#!/usr/bin/env python3
"""
Ultra-Realistic Vectorized NumPy 3D PBR 4-Layer Signal Via + Parallel-Plate Cavity EM Simulator
===============================================================================================
Photorealistic 4-layer 62-mil FR-4 PCB cross-section (1080x680) textured from real photographed
woven E-glass FR-4, glossy deep midnight-blue solder mask, and brushed ENIG copper:
  - L1 (50 Ohm microstrip) -> Prepreg (4.5 mil) -> L2 (GND) -> FR-4 Core (47 mil parallel-plate cavity!)
    -> L3 (GND or +3.3V PWR) -> Prepreg (4.5 mil) -> L4 (50 Ohm microstrip)
  - 3D cylindrical ray-shaded Plated-Through-Hole Signal Via with real anti-pads in L2 & L3
  - Live interactive 0, 1, or 2 symmetric 3D-shaded GND Return Vias welding cleanly into L2 & L3
    with continuously draggable spacing r (180 mil -> 30 mil!)
  - Photorealistic 3D-shaded 0402 10nF MLCC Stitching Capacitor (tan BaTiO3 + shiny tin fillets +
    short vias to L2 GND & L3 +3.3V PWR) for split-net reference transitions
  - Real-time propagating 5 Gbps forward current (I_sig, cyan), return current (I_ret, amber-gold),
    L2-L3 parallel-plate cavity standing/traveling E_z waves, and board-edge EMI radiation arcs!
"""

import math
import numpy as np
from PIL import Image

SIM_W, SIM_H = 1080, 680  # Placed at y=555..1235 on 1080x1920 vertical canvas


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 <= e0:
        return 1.0 if x >= e0 else 0.0
    u = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


class PBRViaEMChamber:
    def __init__(self, fr4_ref_img: Image.Image, mask_ref_img: Image.Image):
        # Extract 100% pure woven E-glass FR-4 texture (y=602..668 in hip_s2 BT laminate: zero copper lines!)
        fr_arr = np.asarray(fr4_ref_img.resize((1080, 1920), Image.Resampling.LANCZOS), dtype=np.float32)
        weave_strip = fr_arr[602:668, :, :].copy()
        # Smooth mirror-tile for 208px core & 42px prepregs (zero seam, zero copper specks!)
        weave_2 = np.concatenate([weave_strip, weave_strip[::-1]], axis=0)
        weave_4 = np.concatenate([weave_2, weave_2], axis=0)
        self.core_tex = np.asarray(
            Image.fromarray(weave_4[:210].astype(np.uint8)).resize((SIM_W, 208), Image.Resampling.LANCZOS),
            dtype=np.float32,
        ) * 0.92
        self.prepreg_tex = np.asarray(
            Image.fromarray(weave_strip[:46].astype(np.uint8)).resize((SIM_W, 42), Image.Resampling.LANCZOS),
            dtype=np.float32,
        ) * 0.86

        # Authentic glossy deep midnight-blue solder mask & brushed ENIG gold tones from rv_s2!
        m_arr = np.asarray(mask_ref_img.resize((1080, 1920), Image.Resampling.LANCZOS), dtype=np.float32)
        self.mask_rgb = m_arr[600:760, 760:940, :].mean(axis=(0, 1))
        self.gold_rgb = np.array([228.0, 190.0, 108.0], dtype=np.float32)
        self.cu_rgb   = np.array([218.0, 146.0, 102.0], dtype=np.float32)
        self.pwr_rgb  = np.array([232.0, 168.0, 96.0], dtype=np.float32)

        self.yy, self.xx = np.mgrid[0:SIM_H, 0:SIM_W].astype(np.float32)
        self.cx = SIM_W * 0.5  # 540.0

        # Stackup vertical geometry (total board y=152..548, centered vertically inside 680px!)
        # bx0=108..972 leaves clean 108px left margin for L1-L4 tags & generous right/left EMI radiation arcs!
        self.bx0, self.bx1 = 108.0, 972.0
        self.y_sm_top0, self.y_sm_top1 = 152.0, 170.0
        self.y_l1_0,    self.y_l1_1    = 170.0, 186.0
        self.y_pp1_0,   self.y_pp1_1   = 186.0, 228.0
        self.y_l2_0,    self.y_l2_1    = 228.0, 246.0
        self.y_core_0,  self.y_core_1  = 246.0, 454.0
        self.y_l3_0,    self.y_l3_1    = 454.0, 472.0
        self.y_pp2_0,   self.y_pp2_1   = 472.0, 514.0
        self.y_l4_0,    self.y_l4_1    = 514.0, 530.0
        self.y_sm_bot0, self.y_sm_bot1 = 530.0, 548.0

        # Precompute cleanroom chamber background + static 4-layer dielectric/copper base (GND & PWR variants!)
        self.bg_base = self._build_bg()
        self.board_gnd = self._build_board_base(l3_is_pwr=False)
        self.board_pwr = self._build_board_base(l3_is_pwr=True)

        # Precompute spatial masks for fast vectorized EM cavity & edge radiation rendering
        self.in_core = ((self.yy >= self.y_core_0 + 1) & (self.yy <= self.y_core_1 - 1) &
                        (self.xx >= self.bx0 + 2) & (self.xx <= self.bx1 - 2)).astype(np.float32)
        self.core_v_env = np.maximum(0.0, np.sin(np.pi * np.clip((self.yy - self.y_core_0) / (self.y_core_1 - self.y_core_0), 0.0, 1.0))) ** 0.45
        self.dx_from_sig = np.abs(self.xx - self.cx)

        # Precompute edge radiation coordinates outside left & right board edges
        self.r_left  = np.sqrt((self.xx - self.bx0) ** 2 + ((self.yy - 350.0) * 0.85) ** 2)
        self.r_right = np.sqrt((self.xx - self.bx1) ** 2 + ((self.yy - 350.0) * 0.85) ** 2)
        self.out_left  = np.clip((self.bx0 + 2.0 - self.xx) / 4.0, 0.0, 1.0) * np.exp(-((self.yy - 350.0) / 140.0) ** 2)
        self.out_right = np.clip((self.xx - (self.bx1 - 2.0)) / 4.0, 0.0, 1.0) * np.exp(-((self.yy - 350.0) / 140.0) ** 2)

        # Precompute center Signal Via cylindrical shading lookup (rx_out=26, rx_in=15)
        self.sig_via_mask, self.sig_via_rgb = self._make_via_barrel(self.cx, self.y_l1_0 - 2.0, self.y_l4_1 + 2.0, rx_out=26.0, rx_in=15.0, is_gold=True)

    def _build_bg(self) -> np.ndarray:
        ny = self.yy / SIM_H
        nx = (self.xx - self.cx) / (SIM_W * 0.5)
        rad = np.exp(-0.90 * (nx * nx + ((ny - 0.52) / 0.48) ** 2))
        bg = np.zeros((SIM_H, SIM_W, 3), dtype=np.float32)
        bg[:, :, 0] = 6.0 + 12.0 * rad
        bg[:, :, 1] = 9.0 + 17.0 * rad
        bg[:, :, 2] = 15.0 + 25.0 * rad
        fade = np.clip(self.yy / 36.0, 0.0, 1.0) * np.clip((SIM_H - self.yy) / 36.0, 0.0, 1.0)
        return bg * (0.35 + 0.65 * fade[:, :, None])

    def _brush_metal(self, base_rgb: np.ndarray, y0: float, y1: float) -> np.ndarray:
        v = np.clip((self.yy - y0) / max(1.0, y1 - y0), 0.0, 1.0)
        sh = 1.06 + 0.24 * np.exp(-((v - 0.22) / 0.18) ** 2) - 0.26 * (v ** 1.6) + 0.035 * np.sin(self.xx * 0.19)
        return np.clip(base_rgb[None, None, :] * sh[:, :, None], 0.0, 255.0)

    def _build_board_base(self, l3_is_pwr: bool) -> np.ndarray:
        yy, xx = self.yy, self.xx
        out = self.bg_base.copy()
        in_bx = np.clip((xx - self.bx0) / 2.0, 0.0, 1.0) * np.clip((self.bx1 - xx) / 2.0, 0.0, 1.0)

        # 1) Woven FR-4 Prepreg #1, Thick 47-mil Core, Prepreg #2
        for y0, y1, tex in [
            (self.y_pp1_0,  self.y_pp1_1,  self.prepreg_tex),
            (self.y_core_0, self.y_core_1, self.core_tex),
            (self.y_pp2_0,  self.y_pp2_1,  self.prepreg_tex),
        ]:
            iy0, iy1 = int(y0), int(y1)
            m = in_bx[iy0:iy1, :, None]
            # Slight cylindrical depth darkening near left/right cut edges of the PCB
            edge_sh = 0.84 + 0.16 * np.clip(np.minimum(xx[iy0:iy1] - self.bx0, self.bx1 - xx[iy0:iy1]) / 38.0, 0.0, 1.0)
            out[iy0:iy1] = out[iy0:iy1] * (1.0 - m) + tex[:iy1 - iy0] * edge_sh[:, :, None] * m

        # 2) Top & Bottom Glossy Deep Midnight-Blue Solder Mask (with opening over center signal via!)
        sig_open = np.clip((42.0 - np.abs(xx - self.cx)) / 2.0, 0.0, 1.0)
        for y0, y1, is_top in [(self.y_sm_top0, self.y_sm_top1, True), (self.y_sm_bot0, self.y_sm_bot1, False)]:
            in_y = np.clip((yy - y0) / 1.5, 0.0, 1.0) * np.clip((y1 - yy) / 1.5, 0.0, 1.0)
            vm = np.clip((yy - y0) / (y1 - y0), 0.0, 1.0)
            if not is_top:
                vm = 1.0 - vm
            gloss = 1.0 + 0.78 * np.exp(-((vm - 0.18) / 0.16) ** 2) - 0.22 * (vm ** 2)
            mc = np.clip(self.mask_rgb[None, None, :] * gloss[:, :, None] +
                         np.array([8.0, 18.0, 32.0]) * np.exp(-((vm - 0.14) / 0.10) ** 2)[:, :, None], 0, 255)
            sm_m = in_bx * in_y * (1.0 - sig_open)
            out = out * (1.0 - sm_m[:, :, None]) + mc * sm_m[:, :, None]

        # 3) L1 Top 50-Ohm ENIG Microstrip (left edge -> center Signal Via pad)
        l1_x = np.clip((xx - self.bx0) / 2.0, 0.0, 1.0) * np.clip(((self.cx + 38.0) - xx) / 2.0, 0.0, 1.0)
        l1_y = np.clip((yy - self.y_l1_0) / 1.5, 0.0, 1.0) * np.clip((self.y_l1_1 - yy) / 1.5, 0.0, 1.0)
        l1_m = l1_x * l1_y
        out = out * (1.0 - l1_m[:, :, None]) + self._brush_metal(self.gold_rgb, self.y_l1_0, self.y_l1_1) * l1_m[:, :, None]

        # 4) L4 Bottom 50-Ohm ENIG Microstrip (center Signal Via pad -> right edge)
        l4_x = np.clip((xx - (self.cx - 38.0)) / 2.0, 0.0, 1.0) * np.clip((self.bx1 - xx) / 2.0, 0.0, 1.0)
        l4_y = np.clip((yy - self.y_l4_0) / 1.5, 0.0, 1.0) * np.clip((self.y_l4_1 - yy) / 1.5, 0.0, 1.0)
        l4_m = l4_x * l4_y
        out = out * (1.0 - l4_m[:, :, None]) + self._brush_metal(self.gold_rgb, self.y_l4_0, self.y_l4_1) * l4_m[:, :, None]

        # 5) L2 (GND) & L3 (GND or +3.3V PWR) Solid Inner Copper Planes with crisp 36-mil Anti-Pad cutouts around Signal Via!
        anti_pad = np.clip((46.0 - np.abs(xx - self.cx)) / 2.0, 0.0, 1.0)
        l2_y = np.clip((yy - self.y_l2_0) / 1.5, 0.0, 1.0) * np.clip((self.y_l2_1 - yy) / 1.5, 0.0, 1.0)
        l2_m = in_bx * l2_y * (1.0 - anti_pad)
        out = out * (1.0 - l2_m[:, :, None]) + self._brush_metal(self.cu_rgb, self.y_l2_0, self.y_l2_1) * l2_m[:, :, None]

        l3_y = np.clip((yy - self.y_l3_0) / 1.5, 0.0, 1.0) * np.clip((self.y_l3_1 - yy) / 1.5, 0.0, 1.0)
        l3_m = in_bx * l3_y * (1.0 - anti_pad)
        l3_col = self.pwr_rgb if l3_is_pwr else self.cu_rgb
        out = out * (1.0 - l3_m[:, :, None]) + self._brush_metal(l3_col, self.y_l3_0, self.y_l3_1) * l3_m[:, :, None]

        # Subtle crisp 1px edge highlight on PCB left/right cross-section cut faces
        edge_hi = (np.exp(-((xx - self.bx0) / 1.8) ** 2) + np.exp(-((xx - self.bx1) / 1.8) ** 2)) * \
                  ((yy >= self.y_sm_top0) & (yy <= self.y_sm_bot1)).astype(np.float32)
        out += edge_hi[:, :, None] * np.array([28.0, 38.0, 52.0], dtype=np.float32)
        return np.clip(out, 0.0, 255.0)

    def _make_via_barrel(self, vx: float, y0: float, y1: float, rx_out: float, rx_in: float, is_gold: bool = False):
        """3D cylindrical ray-shaded Plated-Through-Hole copper barrel (outer plating walls + concave inner copper bore!)."""
        lx = self.xx - vx
        in_y = np.clip((self.yy - y0) / 1.6, 0.0, 1.0) * np.clip((y1 - self.yy) / 1.6, 0.0, 1.0)
        out_m = np.clip((rx_out - np.abs(lx)) / 1.6, 0.0, 1.0) * in_y
        in_m  = np.clip((rx_in  - np.abs(lx)) / 1.6, 0.0, 1.0) * in_y
        wall_m = np.clip(out_m - in_m, 0.0, 1.0)

        # Cylindrical outer copper plating normal lighting
        u_w = np.clip(lx / max(1.0, rx_out), -1.0, 1.0)
        nz_w = np.sqrt(np.maximum(0.05, 1.0 - u_w * u_w))
        spec_w = np.maximum(0.0, u_w * (-0.35) + nz_w * 0.93) ** 28.0
        base_c = self.gold_rgb if is_gold else self.cu_rgb
        wall_rgb = np.clip(base_c[None, None, :] * (0.45 + 0.72 * nz_w)[:, :, None] + spec_w[:, :, None] * 145.0, 0, 255)

        # Realistic dark drilled plated inner cylindrical bore (concave metallic sheen!)
        u_b = np.clip(lx / max(1.0, rx_in), -1.0, 1.0)
        nz_b = np.sqrt(np.maximum(0.05, 1.0 - u_b * u_b))
        bore_sh = 0.24 + 0.36 * np.exp(-((u_b - 0.38) / 0.26) ** 2) + 0.14 * (1.0 - nz_b)
        bore_rgb = np.clip(np.array([150.0, 96.0, 66.0], dtype=np.float32)[None, None, :] * bore_sh[:, :, None], 0, 255)

        rgb = wall_rgb * (wall_m / np.maximum(1e-4, out_m))[:, :, None] + bore_rgb * (in_m / np.maximum(1e-4, out_m))[:, :, None]
        return out_m, rgb

    def _stamp_via_fast(self, out: np.ndarray, vx: float, y0: float, y1: float, rx_out: float, rx_in: float,
                        alpha: float = 1.0, pad_top: bool = True, pad_bot: bool = True, weld_l2: bool = True, weld_l3: bool = True):
        """Fast ROI-cropped 3D PBR plated via stamp (only computes inside [vx-48 .. vx+48]!)."""
        if alpha <= 0.01:
            return
        x0 = max(0, int(vx - 46))
        x1 = min(SIM_W, int(vx + 46))
        iy0 = max(0, int(y0 - 12))
        iy1 = min(SIM_H, int(y1 + 12))
        lx = self.xx[iy0:iy1, x0:x1] - vx
        ly = self.yy[iy0:iy1, x0:x1]

        in_y = np.clip((ly - y0) / 1.5, 0.0, 1.0) * np.clip((y1 - ly) / 1.5, 0.0, 1.0)
        out_m = np.clip((rx_out - np.abs(lx)) / 1.5, 0.0, 1.0) * in_y
        in_m  = np.clip((rx_in  - np.abs(lx)) / 1.5, 0.0, 1.0) * in_y

        # Optional ENIG top/bottom annular capture pads + seamless copper welds into L2 & L3!
        pad_m = np.zeros_like(out_m)
        if pad_top:
            pad_m = np.maximum(pad_m, np.clip((rx_out + 12.0 - np.abs(lx)) / 1.5, 0.0, 1.0) *
                               np.clip((ly - self.y_l1_0) / 1.5, 0.0, 1.0) * np.clip((self.y_l1_1 - ly) / 1.5, 0.0, 1.0))
        if pad_bot:
            pad_m = np.maximum(pad_m, np.clip((rx_out + 12.0 - np.abs(lx)) / 1.5, 0.0, 1.0) *
                               np.clip((ly - self.y_l4_0) / 1.5, 0.0, 1.0) * np.clip((self.y_l4_1 - ly) / 1.5, 0.0, 1.0))
        if weld_l2:
            pad_m = np.maximum(pad_m, np.clip((rx_out + 14.0 - np.abs(lx)) / 1.5, 0.0, 1.0) *
                               np.clip((ly - (self.y_l2_0 - 1)) / 1.5, 0.0, 1.0) * np.clip(((self.y_l2_1 + 1) - ly) / 1.5, 0.0, 1.0))
        if weld_l3:
            pad_m = np.maximum(pad_m, np.clip((rx_out + 14.0 - np.abs(lx)) / 1.5, 0.0, 1.0) *
                               np.clip((ly - (self.y_l3_0 - 1)) / 1.5, 0.0, 1.0) * np.clip(((self.y_l3_1 + 1) - ly) / 1.5, 0.0, 1.0))

        u_w = np.clip(lx / max(1.0, rx_out + 6.0), -1.0, 1.0)
        nz_w = np.sqrt(np.maximum(0.05, 1.0 - u_w * u_w))
        spec_w = np.maximum(0.0, u_w * (-0.35) + nz_w * 0.93) ** 26.0
        cu_rgb = np.clip(self.cu_rgb[None, None, :] * (0.48 + 0.72 * nz_w)[:, :, None] + spec_w[:, :, None] * 140.0, 0, 255)

        u_b = np.clip(lx / max(1.0, rx_in), -1.0, 1.0)
        nz_b = np.sqrt(np.maximum(0.05, 1.0 - u_b * u_b))
        bore_sh = 0.22 + 0.36 * np.exp(-((u_b - 0.38) / 0.26) ** 2) + 0.14 * (1.0 - nz_b)
        bore_rgb = np.clip(np.array([150.0, 96.0, 66.0], dtype=np.float32)[None, None, :] * bore_sh[:, :, None], 0, 255)

        tot_m = np.maximum(out_m, pad_m) * alpha
        col = cu_rgb * (1.0 - in_m[:, :, None]) + bore_rgb * in_m[:, :, None]
        out[iy0:iy1, x0:x1] = out[iy0:iy1, x0:x1] * (1.0 - tot_m[:, :, None]) + col * tot_m[:, :, None]

    def _stamp_0402_cap(self, out: np.ndarray, cx_cap: float, cap_u: float):
        """Photorealistic 3D-shaded 0402 10 nF MLCC Stitching Capacitor + short vias to L2 (GND) & L3 (+3.3V)!"""
        if cap_u <= 0.01:
            return
        # Drop animation from above the board straight onto L1 pads!
        drop_dy = (1.0 - smoothstep(0.0, 0.85, cap_u)) * 58.0
        a_cap = smoothstep(0.0, 0.35, cap_u)
        vx_l = cx_cap - 46.0  # Left micro-via -> L2 (GND) ONLY!
        vx_r = cx_cap + 46.0  # Right micro-via -> L3 (+3.3V PWR) ONLY!

        # 1) Short micro-vias connecting cap pads down to L2 (left) and L3 (right)
        v_a = smoothstep(0.25, 0.90, cap_u)
        if v_a > 0.02:
            # Left micro-via stops cleanly at L2 (GND)!
            self._stamp_via_fast(out, vx_l, self.y_l1_0, self.y_l2_1 + 2.0, rx_out=13.0, rx_in=7.0,
                                 alpha=v_a, pad_top=True, pad_bot=False, weld_l2=True, weld_l3=False)
            # Right micro-via passes through small anti-pad in L2 and welds cleanly into L3 (+3.3V PWR)!
            # Carve clean anti-pad clearance in L2 around vx_r
            x0a, x1a = int(vx_r - 24), int(vx_r + 24)
            y0a, y1a = int(self.y_l2_0), int(self.y_l2_1)
            ap_m = np.clip((21.0 - np.abs(self.xx[y0a:y1a, x0a:x1a] - vx_r)) / 1.5, 0.0, 1.0) * v_a
            out[y0a:y1a, x0a:x1a] = out[y0a:y1a, x0a:x1a] * (1.0 - ap_m[:, :, None]) + self.prepreg_tex[:y1a - y0a, x0a:x1a] * ap_m[:, :, None]
            self._stamp_via_fast(out, vx_r, self.y_l1_0, self.y_l3_1 + 2.0, rx_out=13.0, rx_in=7.0,
                                 alpha=v_a, pad_top=True, pad_bot=False, weld_l2=False, weld_l3=True)

        # 2) 3D-shaded 0402 MLCC body + brushed tin end caps + glossy SAC305 fillets + solder-mask pad opening!
        # Carve clean solder-mask openings under left/right 0402 pads on L1!
        sm_x0, sm_x1 = int(cx_cap - 78), int(cx_cap + 78)
        sm_y0, sm_y1 = int(self.y_sm_top0), int(self.y_sm_top1)
        out[sm_y0:sm_y1, sm_x0:sm_x1] = out[sm_y0:sm_y1, sm_x0:sm_x1] * (1.0 - a_cap) + self.bg_base[sm_y0:sm_y1, sm_x0:sm_x1] * a_cap
        # Two exposed ENIG pads on L1 under the 0402 capacitor terminals
        pad_y0, pad_y1 = int(self.y_l1_0), int(self.y_l1_1)
        plx = self.xx[pad_y0:pad_y1, sm_x0:sm_x1] - cx_cap
        cap_pads = (np.clip((74.0 - np.abs(plx)) / 1.5, 0.0, 1.0) * np.clip((np.abs(plx) - 26.0) / 1.5, 0.0, 1.0)) * a_cap
        out[pad_y0:pad_y1, sm_x0:sm_x1] = out[pad_y0:pad_y1, sm_x0:sm_x1] * (1.0 - cap_pads[:, :, None]) + self.gold_rgb[None, None, :] * cap_pads[:, :, None]

        y_bot = self.y_l1_0 - drop_dy
        y_top = y_bot - 52.0
        x0 = max(0, int(cx_cap - 78))
        x1 = min(SIM_W, int(cx_cap + 78))
        iy0 = max(0, int(y_top - 6))
        iy1 = min(SIM_H, int(y_bot + 8))
        lx = self.xx[iy0:iy1, x0:x1] - cx_cap
        ly = self.yy[iy0:iy1, x0:x1]
        v = np.clip((ly - y_top) / 52.0, 0.0, 1.0)

        # Ceramic BaTiO3 tan core (|lx| < 36)
        cer_m = np.clip((36.0 - np.abs(lx)) / 1.6, 0.0, 1.0) * np.clip((ly - y_top) / 1.6, 0.0, 1.0) * np.clip((y_bot - ly) / 1.6, 0.0, 1.0)
        cer_sh = 0.88 + 0.36 * np.exp(-((v - 0.16) / 0.15) ** 2) - 0.25 * (v ** 1.6)
        cer_col = np.clip(np.array([156.0, 114.0, 74.0], dtype=np.float32)[None, None, :] * cer_sh[:, :, None], 0, 255)

        # Matte-tin metallic end terminations (34 <= |lx| <= 56)
        end_m = (np.clip((56.0 - np.abs(lx)) / 1.5, 0.0, 1.0) * np.clip((np.abs(lx) - 34.0) / 1.5, 0.0, 1.0) *
                 np.clip((ly - (y_top - 1.5)) / 1.5, 0.0, 1.0) * np.clip(((y_bot + 1.5) - ly) / 1.5, 0.0, 1.0))
        tin_sh = 0.78 + 0.56 * np.exp(-((v - 0.20) / 0.14) ** 2) + 0.18 * np.exp(-((v - 0.72) / 0.18) ** 2)
        tin_col = np.clip(np.array([194.0, 204.0, 214.0], dtype=np.float32)[None, None, :] * tin_sh[:, :, None], 0, 255)

        # Concave SAC305 solder fillets wetting outer cap edges onto L1 pads (54 <= |lx| <= 74)
        u_fil = np.clip((np.abs(lx) - 55.0) / 20.0, 0.0, 1.0)
        fil_top = y_bot - 36.0 * ((1.0 - u_fil) ** 1.7)
        fil_m = (np.clip((np.abs(lx) - 54.0) / 1.4, 0.0, 1.0) * np.clip((75.0 - np.abs(lx)) / 1.4, 0.0, 1.0) *
                 np.clip((ly - fil_top) / 1.6, 0.0, 1.0) * np.clip(((y_bot + 2.0) - ly) / 1.6, 0.0, 1.0)) * smoothstep(0.6, 0.95, cap_u)
        fil_col = np.clip(np.array([218.0, 224.0, 232.0], dtype=np.float32)[None, None, :] * (0.76 + 0.38 * (1.0 - u_fil))[:, :, None], 0, 255)

        patch = out[iy0:iy1, x0:x1]
        patch = patch * (1.0 - (cer_m * a_cap)[:, :, None]) + cer_col * (cer_m * a_cap)[:, :, None]
        patch = patch * (1.0 - (end_m * a_cap)[:, :, None]) + tin_col * (end_m * a_cap)[:, :, None]
        patch = patch * (1.0 - (fil_m * a_cap)[:, :, None]) + fil_col * (fil_m * a_cap)[:, :, None]
        out[iy0:iy1, x0:x1] = patch

    def _add_current_packet(self, out: np.ndarray, px: float, py: float, rgb: np.ndarray, r_px: float = 16.0, strength: float = 0.85):
        if strength <= 0.01:
            return
        x0 = max(0, int(px - r_px * 2.4))
        x1 = min(SIM_W, int(px + r_px * 2.4))
        y0 = max(0, int(py - r_px * 2.4))
        y1 = min(SIM_H, int(py + r_px * 2.4))
        if x1 <= x0 or y1 <= y0:
            return
        d2 = (self.xx[y0:y1, x0:x1] - px) ** 2 + (self.yy[y0:y1, x0:x1] - py) ** 2
        g = np.exp(-d2 / (2.0 * (r_px * 0.55) ** 2)) * strength
        out[y0:y1, x0:x1] += g[:, :, None] * rgb[None, None, :]

    def _trace_path_packets(self, out: np.ndarray, waypoints, t: float, speed: float, spacing: float,
                            rgb: np.ndarray, strength: float = 0.85, r_px: float = 14.0):
        """Animate crisp glowing current wave packets smoothly along any polyline path."""
        if strength <= 0.01 or len(waypoints) < 2:
            return
        segs = []
        tot_len = 0.0
        for i in range(len(waypoints) - 1):
            x0, y0 = waypoints[i]
            x1, y1 = waypoints[i + 1]
            L = math.hypot(x1 - x0, y1 - y0)
            segs.append((x0, y0, x1, y1, tot_len, tot_len + L))
            tot_len += L
        if tot_len < 1.0:
            return
        offset = (t * speed) % spacing
        s = offset
        while s < tot_len:
            for x0, y0, x1, y1, s0, s1 in segs:
                if s0 <= s <= s1:
                    u = (s - s0) / max(1e-4, s1 - s0)
                    self._add_current_packet(out, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, rgb, r_px, strength)
                    break
            s += spacing

    def render(
        self,
        t: float,
        n_ret_vias: int = 0,
        ret_via1_u: float = 0.0,
        ret_via2_u: float = 0.0,
        ret_dist_px: float = 115.0,
        l3_is_pwr: bool = False,
        cap_u: float = 0.0,
        cavity_amp: float = 1.0,
        pulse_active: float = 1.0,
        short_flash: float = 0.0,
    ) -> Image.Image:
        out = (self.board_pwr if l3_is_pwr else self.board_gnd).copy()

        # 1) REAL-TIME 2D PARALLEL-PLATE CAVITY WAVE E_z(x, y, t) INSIDE THE 47-MIL L2-L3 FR-4 CORE!
        if cavity_amp > 0.015 and pulse_active > 0.05:
            amp = cavity_amp * pulse_active
            # Outwardly traveling + standing wave parallel-plate cavity mode radiating from signal via (x=540)!
            k_wave = 0.052
            omega = 8.2
            phase = k_wave * self.dx_from_sig - omega * t
            travel = 0.5 + 0.5 * np.cos(phase)
            standing = 0.5 + 0.5 * np.cos(0.030 * self.dx_from_sig) * math.cos(omega * 0.6 * t)
            wave = (0.72 * travel + 0.28 * standing) * np.exp(-self.dx_from_sig / 420.0)
            # Soft glowing crimson-amber EM cavity field inside the L2-L3 dielectric core!
            em_field = self.in_core * self.core_v_env * (wave ** 1.35) * amp
            em_col = np.array([255.0, 68.0, 54.0], dtype=np.float32) * (0.58 * em_field[:, :, None]) + \
                     np.array([255.0, 178.0, 62.0], dtype=np.float32) * (0.34 * (em_field ** 2.0)[:, :, None])
            out += em_col

            # Concentric EMI radiation arcs leaking straight off BOTH open left & right PCB board edges!
            arc_l = (0.5 + 0.5 * np.cos(0.11 * self.r_left  - omega * t)) ** 2.1 * np.exp(-self.r_left  / 88.0) * self.out_left
            arc_r = (0.5 + 0.5 * np.cos(0.11 * self.r_right - omega * t)) ** 2.1 * np.exp(-self.r_right / 88.0) * self.out_right
            arcs = (arc_l + arc_r) * amp
            out += arcs[:, :, None] * np.array([255.0, 76.0, 88.0], dtype=np.float32) * 0.98

        # 2) CENTER 3D-SHADED SIGNAL VIA BARREL (always present!)
        out = out * (1.0 - self.sig_via_mask[:, :, None]) + self.sig_via_rgb * self.sig_via_mask[:, :, None]

        # 3) DYNAMIC 1 OR 2 SYMMETRIC 3D-SHADED GND RETURN VIAS (welded cleanly into L2 & L3!)
        vx1 = self.cx - ret_dist_px
        vx2 = self.cx + ret_dist_px
        if ret_via1_u > 0.01:
            self._stamp_via_fast(out, vx1, self.y_l1_0, self.y_l4_1, rx_out=18.0, rx_in=10.0, alpha=ret_via1_u)
        if ret_via2_u > 0.01:
            self._stamp_via_fast(out, vx2, self.y_l1_0, self.y_l4_1, rx_out=18.0, rx_in=10.0, alpha=ret_via2_u)

        # 4) OPTIONAL PHOTOREALISTIC 3D 0402 10 nF STITCHING CAPACITOR (Act 3 split-net bridge!)
        cx_cap = self.cx + 128.0
        if cap_u > 0.01:
            self._stamp_0402_cap(out, cx_cap, cap_u)

        # 5) SHORT-CIRCUIT WARNING FLASH (Act 3 if engineer tests copper via between GND & +3.3V!)
        if short_flash > 0.02:
            vx_s = self.cx - 108.0
            d2_s = (self.xx - vx_s) ** 2 + (self.yy - 350.0) ** 2
            arc = np.exp(-d2_s / (2.0 * 32.0 ** 2)) * short_flash
            bar = np.clip((10.0 - np.abs(self.xx - vx_s)) / 2.0, 0.0, 1.0) * \
                  ((self.yy >= self.y_l2_0) & (self.yy <= self.y_l3_1)).astype(np.float32) * short_flash
            out += (arc * 0.95 + bar * 0.70)[:, :, None] * np.array([255.0, 62.0, 72.0], dtype=np.float32)

        # 6) LIVE PROPAGATING FORWARD SIGNAL CURRENT (I_sig, CYAN) & RETURN CURRENT (I_ret, AMBER-GOLD)!
        if pulse_active > 0.05:
            cyan_c = np.array([58.0, 232.0, 255.0], dtype=np.float32)
            gold_c = np.array([255.0, 184.0, 58.0], dtype=np.float32)
            y_l1_m = 0.5 * (self.y_l1_0 + self.y_l1_1)
            y_l2_m = 0.5 * (self.y_l2_0 + self.y_l2_1)
            y_l3_m = 0.5 * (self.y_l3_0 + self.y_l3_1)
            y_l4_m = 0.5 * (self.y_l4_0 + self.y_l4_1)

            # Forward current I_sig: L1 (left->center) -> down Signal Via barrel -> L4 (center->right)
            self._trace_path_packets(
                out,
                [(self.bx0 + 10, y_l1_m), (self.cx, y_l1_m), (self.cx, y_l4_m), (self.bx1 - 10, y_l4_m)],
                t, speed=235.0, spacing=128.0, rgb=cyan_c, strength=0.88 * pulse_active, r_px=13.5,
            )

            # Return current I_ret: hugs L3 right-to-left under L4, then bridges to L2!
            if ret_via1_u > 0.5 and ret_via2_u > 0.5:
                # 2 Symmetric GND Return Vias: clean 50/50 split around Signal Via (coaxial cancellation!)
                self._trace_path_packets(
                    out, [(self.bx1 - 10, y_l3_m), (vx2, y_l3_m), (vx2, y_l2_m), (self.bx0 + 10, y_l2_m)],
                    t, speed=235.0, spacing=128.0, rgb=gold_c, strength=0.68 * pulse_active, r_px=12.0,
                )
                self._trace_path_packets(
                    out, [(self.bx1 - 10, y_l3_m), (vx1, y_l3_m), (vx1, y_l2_m), (self.bx0 + 10, y_l2_m)],
                    t + 0.16, speed=235.0, spacing=128.0, rgb=gold_c, strength=0.68 * pulse_active, r_px=12.0,
                )
            elif ret_via1_u > 0.5:
                # 1 GND Return Via: bridges cleanly up vx1!
                self._trace_path_packets(
                    out, [(self.bx1 - 10, y_l3_m), (vx1, y_l3_m), (vx1, y_l2_m), (self.bx0 + 10, y_l2_m)],
                    t, speed=235.0, spacing=128.0, rgb=gold_c, strength=0.85 * pulse_active, r_px=13.0,
                )
            elif cap_u > 0.75:
                # 0402 10 nF Stitching Capacitor bridge (L3 -> right micro-via -> cap -> left micro-via -> L2!)
                self._trace_path_packets(
                    out,
                    [(self.bx1 - 10, y_l3_m), (cx_cap + 46, y_l3_m), (cx_cap + 46, self.y_l1_0 - 24),
                     (cx_cap - 46, self.y_l1_0 - 24), (cx_cap - 46, y_l2_m), (self.bx0 + 10, y_l2_m)],
                    t, speed=235.0, spacing=128.0, rgb=gold_c, strength=0.82 * pulse_active, r_px=12.5,
                )
            else:
                # NO RETURN BRIDGE! Return packets race along L3 & L2 and slam into the anti-pad wall!
                self._trace_path_packets(
                    out, [(self.bx1 - 10, y_l3_m), (self.cx + 52, y_l3_m)],
                    t, speed=235.0, spacing=128.0, rgb=gold_c, strength=0.82 * pulse_active, r_px=13.0,
                )
                self._trace_path_packets(
                    out, [(self.cx - 52, y_l2_m), (self.bx0 + 10, y_l2_m)],
                    t, speed=235.0, spacing=128.0, rgb=gold_c, strength=0.82 * pulse_active, r_px=13.0,
                )

        return Image.fromarray(np.clip(out, 0.0, 255.0).astype(np.uint8))


if __name__ == "__main__":
    import time
    fr4_im = Image.open("/home/user/pdf/demos/reel_bga_hip/scenes/hip_s2_xsec_hip_defect.png").convert("RGB")
    msk_im = Image.open("/home/user/pdf/demos/reel_return_vias/scenes/rv_s2_bare_via_top.png").convert("RGB")
    sim = PBRViaEMChamber(fr4_im, msk_im)

    t0 = time.time()
    states = [
        ("01_bare_cavity",   dict(t=1.2, n_ret_vias=0, ret_via1_u=0.0, ret_via2_u=0.0, ret_dist_px=110.0, l3_is_pwr=False, cap_u=0.0, cavity_amp=1.0, pulse_active=1.0)),
        ("02_pwr_0402_cap",  dict(t=1.2, n_ret_vias=0, ret_via1_u=0.0, ret_via2_u=0.0, ret_dist_px=110.0, l3_is_pwr=True,  cap_u=1.0, cavity_amp=0.18, pulse_active=1.0)),
        ("03_two_far_vias",  dict(t=1.2, n_ret_vias=2, ret_via1_u=1.0, ret_via2_u=1.0, ret_dist_px=275.0, l3_is_pwr=False, cap_u=0.0, cavity_amp=0.62, pulse_active=1.0)),
        ("04_two_tight_30m", dict(t=1.2, n_ret_vias=2, ret_via1_u=1.0, ret_via2_u=1.0, ret_dist_px=96.0,  l3_is_pwr=False, cap_u=0.0, cavity_amp=0.0,  pulse_active=1.0)),
    ]
    quad = Image.new("RGB", (SIM_W * 2, SIM_H * 2))
    for i, (_, kw) in enumerate(states):
        im = sim.render(**kw)
        quad.paste(im, ((i % 2) * SIM_W, (i // 2) * SIM_H))
    dt = time.time() - t0
    quad.save("/tmp/pbr_via_quad.jpg", quality=92)
    print(f"Saved /tmp/pbr_via_quad.jpg ({len(states)} frames in {dt:.2f}s -> {len(states)/dt:.2f} fps single-core!)")
