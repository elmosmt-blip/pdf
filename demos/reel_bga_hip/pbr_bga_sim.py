#!/usr/bin/env python3
"""
Ultra-Realistic Vectorized NumPy 3D-Shaded PBR Multi-Ball FCBGA Thermomechanical Reflow Simulator (v2)
======================================================================================================
Photorealistic 7-ball cross-section of a 0.80 mm pitch Flip-Chip BGA (Si Die + C4 micro-bumps +
underfill + real woven BT/ABF substrate + 7 3D ray-shaded SAC305 joints + real glossy midnight-blue
solder mask + real woven fiberglass FR-4 PCB):
  - Continuous parabolic elastic substrate warpage z(x) = warp_px * (x_norm ** 2)
  - Physically accurate center -> sub-corner -> outer-corner joint mechanics:
      * Center 3 balls (bi=2,3,4): firmly seated -> plump collapsed barrels past 217 C.
      * Sub-corner balls (bi=1,5): moderate lift (~72 um < 105 um paste) -> smooth stretched hourglass / barrel.
      * Outer corner balls (bi=0,6): severe lift (+165 um > 105 um paste) -> physically detach from molten
        paste dome, oxidize into dull matte SnO2 crust in air, then descend on cooling to indent a textbook
        concave Head-in-Pillow crater with zero fusion!
  - Under RTS + N2 + 15% corner overprint: taller mirror-bright corner paste domes bridge the lift gap and
    liquid surface tension smoothly pulls all 7 joints into homogeneous IPC Class 3 collapsed barrels!
"""

import math
import numpy as np
from PIL import Image, ImageDraw

SIM_W, SIM_H = 1080, 680  # Placed at y=555..1235 on the 1080x1920 vertical canvas


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 <= e0:
        return 1.0 if x >= e0 else 0.0
    u = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


class PBRBgaChamber:
    def __init__(self, s2_img: Image.Image):
        arr = np.asarray(s2_img.resize((1080, 1920), Image.Resampling.LANCZOS), dtype=np.float32)

        bt_raw = arr[590:686, :, :].copy()
        self.bt_tex = np.asarray(
            Image.fromarray(bt_raw.astype(np.uint8)).resize((SIM_W, 74), Image.Resampling.LANCZOS),
            dtype=np.float32,
        )

        fr4_raw = arr[1224:1344, :, :].copy()
        self.fr4_tex = np.asarray(
            Image.fromarray(fr4_raw.astype(np.uint8)).resize((SIM_W, 118), Image.Resampling.LANCZOS),
            dtype=np.float32,
        )

        self.mask_rgb = arr[1164:1202, 20:155, :].mean(axis=(0, 1))
        self.cu_rgb = arr[702:736, 220:860, :].mean(axis=(0, 1))

        core = arr[800:1010, 420:630, :].mean(axis=2)
        core_norm = (core - core.mean()) / max(1.0, core.std())
        self.grain_tile = np.tile(core_norm, (4, 6))[:SIM_H, :SIM_W].astype(np.float32)

        self.yy, self.xx = np.mgrid[0:SIM_H, 0:SIM_W].astype(np.float32)
        self.cx = SIM_W * 0.5
        self.x_norm = (self.xx - self.cx) / 384.0
        self.x_norm2 = self.x_norm * self.x_norm
        self.x_idx_row = np.arange(SIM_W, dtype=np.int32)[None, :]
        self.ball_xs = [self.cx + (i - 3) * 128.0 for i in range(7)]  # 156..924
        self.pkg_x0, self.pkg_x1 = 84.0, 996.0
        self.die_x0, self.die_x1 = 236.0, 844.0
        self.in_pkg_x = np.clip((self.xx - self.pkg_x0) / 2.5, 0.0, 1.0) * np.clip((self.pkg_x1 - self.xx) / 2.5, 0.0, 1.0)
        self.in_die_x = np.clip((self.xx - self.die_x0) / 2.5, 0.0, 1.0) * np.clip((self.die_x1 - self.xx) / 2.5, 0.0, 1.0)
        self.in_uf_x = np.clip((self.xx - (self.die_x0 - 26.0)) / 18.0, 0.0, 1.0) * np.clip(((self.die_x1 + 26.0) - self.xx) / 18.0, 0.0, 1.0)
        tpad_x = np.zeros((SIM_H, SIM_W), dtype=np.float32)
        for bx in self.ball_xs:
            tpad_x = np.maximum(tpad_x, np.clip((38.0 - np.abs(self.xx - bx)) / 1.8, 0.0, 1.0))
        self.tpad_x = tpad_x
        self.c4_xs = np.linspace(self.die_x0 + 24.0, self.die_x1 - 24.0, 17).astype(np.float32)
        self.c4_dx2 = np.min((self.xx[:, :, None] - self.c4_xs[None, None, :]) ** 2, axis=2)
        self.u_die_sheen = 0.25 * np.exp(-((((self.xx - self.cx) / 304.0) + 0.28) / 0.35) ** 2)
        self.ir_env = np.exp(-((self.yy - 340.0) / 240.0) ** 2)[:, :, None]
        self.n2_env = np.exp(-((self.yy - 410.0) / 170.0) ** 2)[:, :, None]

        # Cleanroom dark reflow chamber gradient backdrop
        bg = np.zeros((SIM_H, SIM_W, 3), dtype=np.float32)
        ny = self.yy / SIM_H
        nx = (self.xx - self.cx) / (SIM_W * 0.5)
        rad = np.exp(-0.85 * (nx * nx + ((ny - 0.52) / 0.48) ** 2))
        bg[:, :, 0] = 7.0 + 13.0 * rad
        bg[:, :, 1] = 10.0 + 18.0 * rad
        bg[:, :, 2] = 16.0 + 26.0 * rad
        fade_tb = np.clip(self.yy / 36.0, 0.0, 1.0) * np.clip((SIM_H - self.yy) / 36.0, 0.0, 1.0)
        self.bg_base = bg * (0.35 + 0.65 * fade_tb[:, :, None])

        self.y_pcb_top = 528.0
        self.pcb_canvas, self.pcb_mask = self._build_static_pcb()

    def _build_static_pcb(self):
        yy, xx = self.yy, self.xx
        canvas = np.zeros((SIM_H, SIM_W, 3), dtype=np.float32)
        msk = np.zeros((SIM_H, SIM_W), dtype=np.float32)

        y_fr0 = int(self.y_pcb_top + 18)
        y_fr1 = min(SIM_H, y_fr0 + self.fr4_tex.shape[0])
        canvas[y_fr0:y_fr1] = self.fr4_tex[:y_fr1 - y_fr0]
        msk[y_fr0:y_fr1] = 1.0

        # Glossy deep midnight-blue solder mask strip with 7 NSMD pad openings
        y_m0, y_m1 = self.y_pcb_top - 2.0, self.y_pcb_top + 20.0
        in_mask_y = np.clip((yy - y_m0) / 2.0, 0.0, 1.0) * np.clip((y_m1 - yy) / 2.0, 0.0, 1.0)
        v_m = np.clip((yy - y_m0) / (y_m1 - y_m0), 0.0, 1.0)
        gloss = 1.0 + 0.72 * np.exp(-((v_m - 0.18) / 0.16) ** 2) - 0.25 * (v_m ** 2)
        mask_col = np.clip(
            self.mask_rgb[None, None, :] * gloss[:, :, None]
            + np.array([6.0, 14.0, 26.0]) * np.exp(-((v_m - 0.14) / 0.10) ** 2)[:, :, None],
            0, 255,
        )

        open_m = np.zeros((SIM_H, SIM_W), dtype=np.float32)
        for bx in self.ball_xs:
            open_m = np.maximum(open_m, np.clip((45.0 - np.abs(xx - bx)) / 2.5, 0.0, 1.0))

        sm_alpha = in_mask_y * (1.0 - open_m)
        canvas = canvas * (1.0 - sm_alpha[:, :, None]) + mask_col * sm_alpha[:, :, None]
        msk = np.maximum(msk, sm_alpha)

        # 7 Bright brushed ENIG/copper NSMD land pads
        y_p0, y_p1 = self.y_pcb_top + 5.0, self.y_pcb_top + 20.0
        in_py = np.clip((yy - y_p0) / 1.5, 0.0, 1.0) * np.clip((y_p1 - yy) / 1.5, 0.0, 1.0)
        pad_x = np.zeros((SIM_H, SIM_W), dtype=np.float32)
        for bx in self.ball_xs:
            pad_x = np.maximum(pad_x, np.clip((38.0 - np.abs(xx - bx)) / 1.8, 0.0, 1.0))
        pad_m = in_py * pad_x
        vp = np.clip((yy - y_p0) / (y_p1 - y_p0), 0.0, 1.0)
        cu_sh = 1.08 - 0.24 * ((vp - 0.25) ** 2) + 0.04 * np.sin(xx * 0.25)
        enig = np.clip((y_p0 + 3.5 - yy) / 2.5, 0.0, 1.0)[:, :, None]
        cu_col = np.clip(
            self.cu_rgb[None, None, :] * cu_sh[:, :, None] * (1.0 - 0.35 * enig)
            + np.array([248.0, 212.0, 128.0]) * (0.35 * enig),
            0, 255,
        )
        canvas = canvas * (1.0 - pad_m[:, :, None]) + cu_col * pad_m[:, :, None]
        msk = np.maximum(msk, pad_m)
        return canvas, msk

    def _pbr_metal_shade(self, nx: np.ndarray, ny: np.ndarray, nz: np.ndarray, molten: float, oxide: float, grain_patch: np.ndarray):
        ndotl1 = np.maximum(0.0, nx * (-0.42) + ny * (-0.62) + nz * 0.66)
        ndotl2 = np.maximum(0.0, nx * 0.55 + ny * (-0.30) + nz * 0.78)

        ndoth1 = np.maximum(0.0, nx * (-0.228) + ny * (-0.336) + nz * 0.914)
        ndoth2 = np.maximum(0.0, nx * 0.289 + ny * (-0.158) + nz * 0.944)

        spec_pow = (18.0 * (1.0 - molten) + 76.0 * molten) * (1.0 - 0.85 * oxide) + 5.0 * oxide
        spec_amp = (0.34 * (1.0 - molten) + 0.82 * molten) * (1.0 - 0.88 * oxide) + 0.06 * oxide
        spec = spec_amp * (ndoth1 ** spec_pow + 0.55 * (ndoth2 ** (spec_pow * 0.75)))

        env_band = (
            0.22 * np.exp(-((ny + 0.45) / 0.16) ** 2)
            + 0.12 * np.exp(-((ny - 0.35) / 0.24) ** 2)
        ) * (0.35 + 0.65 * molten) * (1.0 - 0.85 * oxide)
        fresnel = ((1.0 - np.clip(nz, 0.0, 1.0)) ** 2.6) * (0.28 + 0.32 * molten) * (1.0 - 0.75 * oxide)

        alb_clean = np.array([196.0, 203.0, 212.0], dtype=np.float32) * (1.0 + 0.09 * molten)
        alb_ox    = np.array([116.0, 112.0, 106.0], dtype=np.float32)
        alb = alb_clean * (1.0 - oxide) + alb_ox * oxide

        diff = 0.30 + 0.54 * ndotl1 + 0.26 * ndotl2
        gr_amp = 10.0 * (1.0 - 0.85 * molten) + 11.5 * oxide
        grain_rgb = (grain_patch * gr_amp)[:, :, None]

        ox_rim = ((1.0 - np.clip(nz, 0.0, 1.0)) ** 1.4) * oxide
        ox_tint = ox_rim[:, :, None] * np.array([40.0, 14.0, 9.0], dtype=np.float32)

        col = alb[None, None, :] * (diff + env_band + fresnel)[:, :, None] + spec[:, :, None] * 255.0 + grain_rgb - ox_tint
        return np.clip(col, 0.0, 255.0)

    def render(
        self,
        temp_c: float,
        warp_um: float,
        flux_pct: float,
        sno2_nm: float,
        paste_boost: float = 0.0,
        coalesced_override: float = 0.0,
        n2_flow: float = 0.0,
        t: float = 0.0,
        show_cte_strain: float = 0.0,
        cooling_phase: float = 0.0,
    ) -> Image.Image:
        yy, xx = self.yy, self.xx
        out = self.bg_base.copy()

        # Subtle warm infrared reflow oven glow or cool nitrogen purge ambiance in chamber air
        heat_u = clamp((temp_c - 60.0) / 190.0, 0.0, 1.0)
        if heat_u > 0.02:
            ir_tint = np.array([32.0, 12.0, 5.0], dtype=np.float32) * (heat_u ** 1.4) * (1.0 - 0.55 * n2_flow)
            out += ir_tint[None, None, :] * self.ir_env
        if n2_flow > 0.02:
            n2_tint = np.array([4.0, 22.0, 28.0], dtype=np.float32) * n2_flow
            out += n2_tint[None, None, :] * self.n2_env
            # Soft feathered laminar N2 streamlines STRICTLY IN THE CHAMBER AIR (behind package & balls!)
            for li in range(6):
                ly_c = 250.0 + li * 48.0 + 5.0 * math.sin(t * 2.2 + li)
                sx_c = ((t * 290.0 + li * 210.0) % (SIM_W + 300.0)) - 150.0
                ry0 = max(0, int(ly_c - 10))
                ry1 = min(SIM_H, int(ly_c + 10))
                s_env = np.exp(-((yy[ry0:ry1] - ly_c) / 2.2) ** 2) * np.exp(-((xx[ry0:ry1] - sx_c) / 95.0) ** 2)
                out[ry0:ry1] += s_env[:, :, None] * np.array([42.0, 225.0, 215.0], dtype=np.float32) * (0.34 * n2_flow)

        # 1) Stationary bottom PCB
        out = out * (1.0 - self.pcb_mask[:, :, None]) + self.pcb_canvas * self.pcb_mask[:, :, None]

        # 2) Continuous parabolic elastic warpage profile dy_up_x (corners curl UPWARD out of paste!)
        max_corner_lift_px = (max(0.0, warp_um - 15.0) / 150.0) * 52.0
        dy_up_x = max_corner_lift_px * self.x_norm2
        y_bt_bot_base = 426.0
        y_bt_bot = y_bt_bot_base - dy_up_x

        # 3) ALL 7 3D-SHADED PBR SAC305 SOLDER JOINTS
        molten_now = smoothstep(210.0, 221.0, temp_c)
        oxide_sev = clamp((sno2_nm - 1.5) / 11.5, 0.0, 1.0)
        y_pad_bot = self.y_pcb_top + 6.0  # 534.0 px

        for bi, bx in enumerate(self.ball_xs):
            xn = abs(bx - self.cx) / 384.0  # 0.00, 0.333, 0.667, 1.00
            is_corner = (bi == 0 or bi == 6)
            is_subcorner = (bi == 1 or bi == 5)
            ball_lift_px = max_corner_lift_px * (xn * xn)
            # Local curved top-pad floor y_pad_top(x) so joint wets cleanly into the tilted copper pad!
            y_top_center = y_bt_bot_base - ball_lift_px

            paste_h_px = 27.0 + (22.0 * paste_boost if is_corner else (10.0 * paste_boost if is_subcorner else 0.0))
            was_ever_molten = max(molten_now, cooling_phase)

            if is_corner:
                if coalesced_override > 0.01:
                    fuse_u = coalesced_override
                elif oxide_sev < 0.25 and paste_boost > 0.45 and was_ever_molten > 0.5:
                    fuse_u = smoothstep(0.4, 0.95, was_ever_molten)
                else:
                    fuse_u = 0.0
            else:
                # Center 3 balls AND sub-corner balls (bi=1,5: lift <= 23px < 27px paste!) stay bridged & fuse past 217C!
                fuse_u = max(smoothstep(213.0, 223.0, temp_c), cooling_phase)

            x0 = max(0, int(bx - 64))
            x1 = min(SIM_W, int(bx + 64))
            y0 = max(0, int(y_top_center - 22))
            y1 = min(SIM_H, int(y_pad_bot + 10))
            lx = xx[y0:y1, x0:x1] - bx
            ly = yy[y0:y1, x0:x1]
            lgrain = self.grain_tile[y0:y1, x0:x1]
            # Exact curved top pad surface across this ball's width!
            y_top_curve = y_bt_bot[y0:y1, x0:x1]

            if fuse_u >= 0.85:
                # --- CONTINUOUS COALESCED BARREL / STRETCHED HYPERBOLOID COLUMN ---
                h_j = np.maximum(45.0, y_pad_bot - y_top_curve)
                cy_j = 0.5 * (y_top_curve + y_pad_bot)
                v = (ly - cy_j) / (0.5 * h_j)
                # Physics-accurate surface-tension profile (constant volume!):
                # Short standoff (~108 px) -> plump barrel (+15 px bulge); tall stretched standoff (~145 px) -> gentle hourglass waist (-5 px)!
                bulge = 15.5 - np.maximum(0.0, h_j - 108.0) * 0.44
                rx = 37.0 + bulge * (np.maximum(0.0, 1.0 - v * v) ** 0.80)
                u_x = lx / np.maximum(1.0, rx)
                in_x = np.clip((rx - np.abs(lx)) / 1.8 + 0.5, 0.0, 1.0)
                in_y = np.clip((ly - (y_top_curve - 3.0)) / 1.8, 0.0, 1.0) * np.clip(((y_pad_bot + 1.0) - ly) / 1.8, 0.0, 1.0)
                bm = in_x * in_y

                nx_s = np.clip(u_x, -0.98, 0.98)
                ny_s = np.clip(v * 0.36 * np.where(bulge >= 0, 1.0, -0.5), -0.90, 0.90)
                nz_s = np.sqrt(np.maximum(0.02, 1.0 - nx_s * nx_s - ny_s * ny_s))

                b_col = self._pbr_metal_shade(nx_s, ny_s, nz_s, molten_now, oxide_sev * 0.10, lgrain)
                # Subtle authentic Cu6Sn5 IMC line at top & bottom pads
                imc_m = (np.exp(-((ly - y_top_curve - 2.0) / 2.0) ** 2) + np.exp(-((ly - y_pad_bot + 2.0) / 2.0) ** 2)) * in_x
                imc_glow = 0.25 + 0.55 * coalesced_override
                b_col = b_col * (1.0 - 0.32 * imc_m[:, :, None]) + np.array([156.0, 228.0, 204.0]) * (0.32 * imc_m[:, :, None] * imc_glow)
                out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1.0 - bm[:, :, None]) + b_col * bm[:, :, None]
            else:
                # --- SEPARATED / LIFTED / TEXTBOOK HEAD-IN-PILLOW JOINT ---
                r_ball = 42.0
                # On cooling (cooling_phase->1), package un-bows and presses oxidized ball deeper into pillow crater!
                dent_push = 11.0 * cooling_phase * (1.0 - clamp(ball_lift_px / 25.0, 0.0, 1.0))
                cy_ball = y_top_center + r_ball - 4.0 + dent_push

                # Smooth continuous liquid surface-tension snap when 0 < fuse_u < 0.85!
                if fuse_u > 0.02:
                    # Smoothly morphs from ball+dome into a single curved hourglass liquid bridge (ZERO flat cylinder!)
                    h_j = np.maximum(45.0, y_pad_bot - y_top_curve)
                    cy_j = 0.5 * (y_top_curve + y_pad_bot)
                    v = (ly - cy_j) / (0.5 * h_j)
                    waist = -16.0 * (1.0 - fuse_u) + 8.0 * fuse_u
                    rx = 37.0 + waist * (np.maximum(0.0, 1.0 - v * v) ** 0.75)
                    u_x = lx / np.maximum(1.0, rx)
                    in_x = np.clip((rx - np.abs(lx)) / 1.8 + 0.5, 0.0, 1.0)
                    in_y = np.clip((ly - (y_top_curve - 3.0)) / 1.8, 0.0, 1.0) * np.clip(((y_pad_bot + 1.0) - ly) / 1.8, 0.0, 1.0)
                    bm = in_x * in_y
                    nx_s = np.clip(u_x, -0.98, 0.98)
                    ny_s = np.clip(v * 0.25, -0.90, 0.90)
                    nz_s = np.sqrt(np.maximum(0.02, 1.0 - nx_s * nx_s - ny_s * ny_s))
                    b_col = self._pbr_metal_shade(nx_s, ny_s, nz_s, 1.0, oxide_sev * (1.0 - fuse_u) * 0.3, lgrain)
                    out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1.0 - bm[:, :, None]) + b_col * bm[:, :, None]
                else:
                    # A) Lower Solder Paste Mound ("Pillow") with raised concave lip around dented ball on cooling!
                    p_rx = 46.0 if cooling_phase > 0.3 else 43.0
                    ux_p = lx / p_rx
                    # Raised pillow shoulder curve when ball dents into it during cooling (authentic HiP cradle!)
                    lip_add = 12.0 * cooling_phase * np.exp(-((np.abs(lx) - 34.0) / 12.0) ** 2)
                    dome_top = y_pad_bot - (paste_h_px + lip_add) * np.sqrt(np.maximum(0.0, 1.0 - np.minimum(1.0, ux_p * ux_p)))

                    dist_b = np.sqrt(lx * lx + (ly - cy_ball) ** 2)
                    ball_m = np.clip((r_ball - dist_b) / 1.8 + 0.5, 0.0, 1.0) * np.clip((ly - (y_top_curve - 3.0)) / 1.8, 0.0, 1.0)

                    in_pillow = (
                        np.clip((ly - dome_top) / 1.8 + 0.5, 0.0, 1.0)
                        * np.clip(((y_pad_bot + 1.0) - ly) / 1.8, 0.0, 1.0)
                        * np.clip((p_rx - np.abs(lx)) / 1.8, 0.0, 1.0)
                    )
                    # Crisp dark non-wetting SnO2 cold seam separating ball from concave pillow crater!
                    seam_ring = np.clip((r_ball + 4.2 - dist_b) / 1.6, 0.0, 1.0) * (1.0 - ball_m) if (oxide_sev > 0.3 or cooling_phase > 0.2) else np.zeros_like(ball_m)

                    nx_p = np.clip(ux_p * 0.88, -0.95, 0.95)
                    ny_p = np.clip(-0.65 * (1.0 - (ly - dome_top) / max(1.0, paste_h_px)), -0.92, 0.2)
                    nz_p = np.sqrt(np.maximum(0.04, 1.0 - nx_p * nx_p - ny_p * ny_p))
                    ox_this = oxide_sev if is_corner else (oxide_sev * 0.3)

                    if was_ever_molten < 0.35:
                        p_col = self._pbr_metal_shade(nx_p, ny_p, nz_p, 0.0, 0.35, lgrain * 1.45) * 0.86
                    else:
                        p_col = self._pbr_metal_shade(nx_p, ny_p, nz_p, molten_now, ox_this, lgrain)

                    p_col *= (1.0 - 0.88 * seam_ring[:, :, None])
                    out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1.0 - in_pillow[:, :, None]) + p_col * in_pillow[:, :, None]

                    # B) Upper SAC305 BGA Ball ("Head")
                    nx_b = np.clip(lx / r_ball, -0.98, 0.98)
                    ny_b = np.clip((ly - cy_ball) / r_ball, -0.98, 0.98)
                    nz_b = np.sqrt(np.maximum(0.02, 1.0 - nx_b * nx_b - ny_b * ny_b))
                    b_col = self._pbr_metal_shade(nx_b, ny_b, nz_b, molten_now, ox_this * (0.20 + 0.80 * was_ever_molten), lgrain)
                    out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1.0 - ball_m[:, :, None]) + b_col * ball_m[:, :, None]

        # 4) CONTINUOUSLY CURVED WOVEN BT/ABF ORGANIC SUBSTRATE + 7 CURVED TOP COPPER PADS
        bt_h = float(self.bt_tex.shape[0])
        y_bt_top = y_bt_bot - bt_h
        in_bt_y = np.clip((yy - y_bt_top) / 2.0, 0.0, 1.0) * np.clip((y_bt_bot - yy) / 2.0, 0.0, 1.0)
        bt_m = self.in_pkg_x * in_bt_y

        y_idx = np.clip((yy - y_bt_top).astype(np.int32), 0, int(bt_h) - 1)
        bt_warped = self.bt_tex[y_idx, self.x_idx_row]

        if show_cte_strain > 0.02:
            stress = np.clip(self.x_norm2 * clamp((warp_um - 20.0) / 140.0, 0.0, 1.0), 0.0, 1.0)
            st_col = np.array([255.0, 88.0, 44.0], dtype=np.float32)
            bt_warped = bt_warped * (1.0 - 0.42 * show_cte_strain * stress[:, :, None]) + st_col * (0.42 * show_cte_strain * stress[:, :, None])

        out = out * (1.0 - bt_m[:, :, None]) + bt_warped * bt_m[:, :, None]

        # 7 Curved Top Copper Pads glued flush to the curving BT substrate bottom
        tpad_y = np.clip((yy - (y_bt_bot - 10.0)) / 1.5, 0.0, 1.0) * np.clip(((y_bt_bot + 1.5) - yy) / 1.5, 0.0, 1.0)
        tpad_m = self.tpad_x * tpad_y
        out = out * (1.0 - tpad_m[:, :, None]) + self.cu_rgb[None, None, :] * tpad_m[:, :, None]

        # 5) C4 FLIP-CHIP MICRO-BUMPS + DARK UNDERFILL + BRUSHED SILICON DIE
        y_uf_bot = y_bt_top + 1.0
        y_uf_top = y_uf_bot - 18.0
        in_uf_y = np.clip((yy - y_uf_top) / 2.0, 0.0, 1.0) * np.clip((y_uf_bot - yy) / 2.0, 0.0, 1.0)
        uf_m = self.in_uf_x * in_uf_y
        out = out * (1.0 - uf_m[:, :, None]) + np.array([24.0, 30.0, 38.0], dtype=np.float32) * uf_m[:, :, None]

        y_c4_c = 0.5 * (y_uf_top + y_uf_bot)
        c4_m = np.clip((6.0 - np.sqrt(self.c4_dx2 + (yy - y_c4_c) ** 2)) / 1.4, 0.0, 1.0)
        out = out * (1.0 - c4_m[:, :, None]) + np.array([188.0, 198.0, 210.0], dtype=np.float32) * c4_m[:, :, None]

        y_die_top = y_uf_top - 56.0
        in_die_y = np.clip((yy - y_die_top) / 2.0, 0.0, 1.0) * np.clip((y_uf_top - yy) / 2.0, 0.0, 1.0)
        die_m = self.in_die_x * in_die_y
        v_d = np.clip((yy - y_die_top) / 56.0, 0.0, 1.0)
        si_sheen = 1.0 + 0.58 * np.exp(-((v_d - 0.12) / 0.10) ** 2) + self.u_die_sheen
        die_col = np.clip(np.array([56.0, 66.0, 82.0], dtype=np.float32)[None, None, :] * si_sheen[:, :, None], 0, 255)
        out = out * (1.0 - die_m[:, :, None]) + die_col * die_m[:, :, None]

        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


if __name__ == "__main__":
    s2 = Image.open("/home/user/pdf/demos/reel_bga_hip/scenes/hip_s2_xsec_hip_defect.png").convert("RGB")
    sim = PBRBgaChamber(s2)
    quad = Image.new("RGB", (SIM_W * 2, SIM_H * 2))
    states = [
        ("01_25C_flat",      dict(temp_c=25.0,  warp_um=18.0,  flux_pct=100.0, sno2_nm=1.2,  paste_boost=0.0, coalesced_override=0.0, n2_flow=0.0, show_cte_strain=0.0, cooling_phase=0.0)),
        ("02_242C_air_lift", dict(temp_c=242.0, warp_um=164.0, flux_pct=14.0,  sno2_nm=13.8, paste_boost=0.0, coalesced_override=0.0, n2_flow=0.0, show_cte_strain=0.8, cooling_phase=0.0)),
        ("03_130C_hip_dent", dict(temp_c=130.0, warp_um=22.0,  flux_pct=14.0,  sno2_nm=14.2, paste_boost=0.0, coalesced_override=0.0, n2_flow=0.0, show_cte_strain=0.0, cooling_phase=1.0)),
        ("04_245C_rts_n2",   dict(temp_c=245.0, warp_um=105.0, flux_pct=74.0,  sno2_nm=0.8,  paste_boost=1.0, coalesced_override=1.0, n2_flow=0.9, show_cte_strain=0.0, cooling_phase=0.0)),
    ]
    for i, (name, kw) in enumerate(states):
        im = sim.render(**kw, t=1.5)
        quad.paste(im, ((i % 2) * SIM_W, (i // 2) * SIM_H))
    quad.save("/tmp/pbr_bga_quad_v2.jpg", quality=92)
    print("Saved /tmp/pbr_bga_quad_v2.jpg")
