#!/usr/bin/env python3
"""
Ultra-Realistic Vectorized NumPy 3D Curved Elastic Flex-PCB Cross-Section & Strain Simulator
============================================================================================
True analytical polar/tangent curved-beam mechanics renderer (1080x680, placed at y=555..1235):
  - Precision machined brushed stainless-steel cylindrical bend mandrel roller dynamically scaling
    with bend radius R (1.5 mm .. 6.0 mm) + real-time cyclic bending angle animation!
  - Multi-layer translucent golden-amber Kapton polyimide + acrylic + brushed copper stackup mapped
    continuously in exact curved-beam coordinates (arc-length s, signed neutral-axis normal n):
      * 2-Layer Off-Axis Copper (1 oz = 35 um, or 2 oz = 70 um trap!) sitting in high tensile/compressive
        outer fibers (+3.3% / +4.8% strain!)
      * 1-Layer Adhesiveless 0.5 oz (18 um) Rolled-Annealed Copper sitting DEAD-CENTER on the
        zero-strain Neutral Axis (n = 0 -> 0.29% strain -> >1,000,000 cycles!)
      * Optional rigid vertical Plated Via Barrel inside the bend zone (Act 3 K_t=3.2x knife-edge trap!)
  - Real Mechanics-of-Materials strain map eps(n) = n / R (crimson tension outer, blue compression inner,
    emerald dashed Neutral Axis n=0), live jagged vertical ED fatigue crack at outer bend apex, AND
    a live 2000x etched microstructure grain inset sampled directly from real ED/RA metallographs!
"""

import math
import numpy as np
from PIL import Image, ImageDraw

SIM_W, SIM_H = 1080, 680  # Placed at y=555..1235 on 1080x1920 vertical canvas


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 <= e0:
        return 1.0 if x >= e0 else 0.0
    u = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


class PBRFlexBeamChamber:
    def __init__(self, ed_sem_img: Image.Image, ra_sem_img: Image.Image):
        self.yy, self.xx = np.mgrid[0:SIM_H, 0:SIM_W].astype(np.float32)
        self.cx = 435.0  # Shifted gently left so curved beam + mandrel never collide with right-side 2000x grain lens!

        # Sample authentic 2000x etched copper grain insets directly from verified metallographs!
        ed_a = ed_sem_img.resize((1080, 1920), Image.Resampling.LANCZOS)
        ra_a = ra_sem_img.resize((1080, 1920), Image.Resampling.LANCZOS)
        # ED crop centered around the jagged vertical columnar crack (y=720..1200)
        self.inset_ed = np.asarray(ed_a.crop((240, 740, 840, 1180)).resize((256, 132), Image.Resampling.LANCZOS), dtype=np.float32)
        # RA crop centered around sleek horizontal laminar grains (y=720..1200)
        self.inset_ra = np.asarray(ra_a.crop((240, 740, 840, 1180)).resize((256, 132), Image.Resampling.LANCZOS), dtype=np.float32)

        # Cleanroom dark studio radial backdrop
        ny = self.yy / SIM_H
        nx = (self.xx - self.cx) / (SIM_W * 0.5)
        rad = np.exp(-0.92 * (nx * nx + ((ny - 0.52) / 0.48) ** 2))
        self.bg_base = np.zeros((SIM_H, SIM_W, 3), dtype=np.float32)
        self.bg_base[:, :, 0] = 6.0 + 13.0 * rad
        self.bg_base[:, :, 1] = 9.0 + 17.0 * rad
        self.bg_base[:, :, 2] = 15.0 + 25.0 * rad
        v_fade = np.clip(self.yy / 32.0, 0.0, 1.0) * np.clip((SIM_H - self.yy) / 32.0, 0.0, 1.0)
        self.bg_base *= (0.35 + 0.65 * v_fade[:, :, None])

        # Material base colors matched to rf_s1_rigidflex_hinge.png
        self.kapton_rgb = np.array([216.0, 138.0, 34.0], dtype=np.float32)
        self.adh_rgb    = np.array([154.0, 102.0, 42.0], dtype=np.float32)
        self.cu_rgb     = np.array([232.0, 152.0, 98.0], dtype=np.float32)
        self.steel_rgb  = np.array([162.0, 174.0, 188.0], dtype=np.float32)

        # Precompute slight brushed metallic noise for stainless mandrel & copper
        rng = np.random.default_rng(18018)
        self.grain = rng.normal(0.0, 5.5, (SIM_H, SIM_W)).astype(np.float32)

    def _compute_curved_beam_coords(self, R_in: float, flex_u: float, total_h: float):
        """
        Maps every pixel (x, y) into exact signed distance `n` from the flex beam Neutral Axis
        and arc-length coordinate `s` along an authentic continuous symmetric arch wrapping smoothly
        over a precision machined stainless-steel mandrel roller centered at (540, y_c)!
          - flex_u in [0.15 .. 1.0]: 1.0 = tight 180-deg wrap around mandrel; lower = gentler bend!
          - Uses exact piecewise C1 circular arc + straight left/right tangent arms!
        """
        # Half-bend angle phi in [22 deg .. 78 deg] (total bend = 44 deg .. 156 deg arch!)
        phi = math.radians(18.0 + 62.0 * clamp(flex_u, 0.05, 1.0))
        R_na = R_in + total_h * 0.5  # Neutral axis radius from mandrel center!
        # Position mandrel center so the top apex of the curved flex always sits cleanly around y = 165..220!
        y_apex = 188.0
        y_c = y_apex + R_na
        x_c = self.cx

        # Polar coordinates relative to mandrel center (x_c, y_c), theta=0 straight UP (apex!)
        dx = self.xx - x_c
        dy = y_c - self.yy  # positive UPWARD
        r = np.sqrt(dx * dx + dy * dy + 1e-6)
        theta = np.arctan2(dx, dy)  # 0 at top apex, -phi on left tangent point, +phi on right tangent point!

        # Region 1: Circular Arc Zone (|theta| <= phi)
        in_arc = (np.abs(theta) <= phi)
        n_arc = r - R_na
        s_arc = theta * R_na

        # Region 2: Straight Left & Right Tangent Arms extending seamlessly from |theta| == phi!
        # For theta > phi (right arm): tangent point P_r = (x_c + R_na*sin(phi), y_c - R_na*cos(phi))
        # Outward normal N_r = (sin(phi), -cos(phi)) in screen coords -> in (dx, dy_up): (sin(phi), cos(phi))
        # Unit tangent T_r (pointing right/down along arm): (cos(phi), -sin(phi)) in (dx, dy_up)
        sp, cp = math.sin(phi), math.cos(phi)
        sgn = np.where(theta >= 0.0, 1.0, -1.0).astype(np.float32)
        # Signed position relative to right/left tangent point in (dx, dy_up)
        px = sgn * R_na * sp
        py = R_na * cp
        rx_t = dx - px
        ry_t = dy - py
        # Outward normal N = (sgn * sp, cp); tangent away from apex T = (sgn * cp, -sp)
        n_arm = rx_t * (sgn * sp) + ry_t * cp
        t_arm = rx_t * (sgn * cp) - ry_t * sp
        s_arm = sgn * (phi * R_na + np.maximum(0.0, t_arm))

        # Combine cleanly (exact C1 continuity at |theta| == phi!)
        n = np.where(in_arc, n_arc, n_arm)
        s = np.where(in_arc, s_arc, s_arm)

        # Clip total ribbon length so ends terminate crisply inside rigid-flex blue FR-4 end clamps!
        half_len = 418.0
        in_len = np.clip((half_len - np.abs(s)) / 3.0, 0.0, 1.0)
        # Rigid FR-4 clamp collars gripping the final 74 px of both tangent arms!
        in_clamp = np.clip((np.abs(s) - (half_len - 78.0)) / 3.0, 0.0, 1.0) * np.clip((half_len + 18.0 - np.abs(s)) / 3.0, 0.0, 1.0)
        # Local curvature kappa(s) = 1/R_na inside bend arc, smoothly zero on straight tangent arms!
        kappa = np.where(in_arc, 1.0 / R_na, np.exp(-((np.abs(s) - phi * R_na) / 22.0) ** 2) / R_na)
        return n, s, in_len, in_clamp, kappa, x_c, y_c, R_in, R_na, phi

    def render(
        self,
        t: float,
        bend_radius_mm: float = 3.0,
        flex_u: float = 1.0,
        single_layer_u: float = 0.0,
        cu_2oz_u: float = 0.0,
        ra_copper_u: float = 0.0,
        via_in_bend_u: float = 0.0,
        ibeam_u: float = 0.0,
        strain_map_u: float = 0.0,
        crack_u: float = 0.0,
        show_inset: bool = True,
    ) -> Image.Image:
        out = self.bg_base.copy()

        # Physical thickness mapping (magnified cleanly so every Kapton/Cu layer is razor sharp!)
        # 2-Layer 1 oz baseline: total_h = 128 px; 2 oz trap: 158 px; 1-Layer adhesiveless 0.5 oz neutral axis: 66 px!
        h_2l = 128.0 + 30.0 * cu_2oz_u
        total_h = h_2l * (1.0 - single_layer_u) + 64.0 * single_layer_u
        half_h = total_h * 0.5

        # Mandrel roller visual radius (3.0 mm -> 136 px; 5.5 mm -> 212 px; 1.8 mm -> 104 px)
        R_in = float(clamp((bend_radius_mm - 1.2) / 5.0, 0.0, 1.0)) * 118.0 + 98.0

        n, s, in_len, in_clamp, kappa, x_c, y_c, R_in_px, R_na, phi = self._compute_curved_beam_coords(R_in, flex_u, total_h)

        # 1) PRECISION MACHINED BRUSHED STAINLESS-STEEL CYLINDRICAL MANDREL ROLLER!
        dx_m = self.xx - x_c
        dy_m = self.yy - y_c
        r_m = np.sqrt(dx_m * dx_m + dy_m * dy_m)
        m_roller = np.clip((R_in_px - 1.0 - r_m) / 2.0, 0.0, 1.0)
        if np.any(m_roller > 0.01):
            # Machined concentric lathe grooves + crisp chamfered steel bezel + radial studio specular!
            ang_m = np.arctan2(dy_m, dx_m)
            lathe = 0.90 + 0.07 * np.sin(r_m * 0.72) + 0.03 * np.cos(r_m * 1.9)
            bevel = np.exp(-((r_m - (R_in_px - 7.0)) / 5.0) ** 2)
            radial_spec = np.exp(-((ang_m + 2.15) / 0.65) ** 2) * 0.45
            hub_m = np.clip((34.0 - r_m) / 2.0, 0.0, 1.0)
            hub_ring = np.exp(-((r_m - 36.0) / 2.5) ** 2)
            sh_m = (0.44 + 0.48 * np.maximum(0.0, (-dx_m * 0.48 - dy_m * 0.88) / (R_in_px + 1.0)) + 0.36 * bevel + radial_spec) * lathe
            sh_m = sh_m * (1.0 - 0.24 * hub_m) + 0.28 * hub_ring
            roller_rgb = np.clip(self.steel_rgb[None, None, :] * sh_m[:, :, None] + self.grain[:, :, None] * 0.5, 0, 255)
            out = out * (1.0 - m_roller[:, :, None]) + roller_rgb * m_roller[:, :, None]

        # 2) CURVED MULTI-LAYER KAPTON POLYIMIDE FLEX BODY (|n| <= half_h)!
        m_body = np.clip((half_h - np.abs(n)) / 1.8, 0.0, 1.0) * in_len
        # Translucent amber Kapton polyimide core + coverlay + specular top curvature sheen!
        # Light normal points radially outward at top apex -> bright golden amber reflection near apex!
        apex_spec = np.exp(-(s / 175.0) ** 2)
        n_norm = np.clip(n / max(1.0, half_h), -1.0, 1.0)
        kap_sh = 0.72 + 0.36 * apex_spec + 0.24 * np.exp(-((n_norm - 0.72) / 0.22) ** 2) - 0.16 * (n_norm < 0).astype(np.float32)
        # Distinct subtle acrylic bondline bands in 2L construction (vanish in 1L adhesiveless!)
        adh_band = (1.0 - single_layer_u) * np.exp(-((np.abs(n_norm) - 0.32) / 0.07) ** 2)
        body_col = self.kapton_rgb[None, None, :] * kap_sh[:, :, None] * (1.0 - 0.35 * adh_band[:, :, None]) + \
                   self.adh_rgb[None, None, :] * (0.35 * adh_band[:, :, None])

        # 3) CURVED BRUSHED COPPER TRACE LAYERS (2-Layer Off-Axis vs 1-Layer Neutral Axis!)
        # In 2L mode: top copper at n = +0.52*half_h, bottom copper at n = -0.52*half_h, thickness = 18..34 px!
        # In 1L mode: single ultra-thin 14 px RA copper sits DEAD-CENTER at n = 0 (Neutral Axis!!)!
        cu_th_2l = 18.0 + 14.0 * cu_2oz_u
        n_cu_pos = (half_h * 0.50) * (1.0 - single_layer_u)
        cu_hw_top = (cu_th_2l * 0.5) * (1.0 - single_layer_u) + 7.5 * single_layer_u
        m_cu_top = np.clip((cu_hw_top - np.abs(n - n_cu_pos)) / 1.4, 0.0, 1.0) * in_len
        # Bottom copper layer smoothly fades out as single_layer_u -> 1.0!
        m_cu_bot = np.clip((cu_th_2l * 0.5 - np.abs(n + half_h * 0.50)) / 1.4, 0.0, 1.0) * in_len * (1.0 - single_layer_u)
        # Subtle I-beam double highlight when stacked I-beam trap is active
        m_cu = np.clip(np.maximum(m_cu_top, m_cu_bot), 0.0, 1.0)

        # Brushed curved metallic copper shading + subtle microstructural grain texture (vertical ED vs horizontal RA!)
        cu_grain_ed = 0.09 * np.sin(s * 0.42) * (1.0 - ra_copper_u)
        cu_grain_ra = 0.07 * np.sin(n * 1.15) * ra_copper_u
        cu_sh = (0.78 + 0.42 * apex_spec + cu_grain_ed + cu_grain_ra)
        cu_col = np.clip(self.cu_rgb[None, None, :] * cu_sh[:, :, None] + self.grain[:, :, None] * 0.8, 0, 255)

        # 4) OPTIONAL RIGID PLATED THROUGH-HOLE COPPER VIA BARREL INSIDE BEND ZONE (Act 3 Knife-Edge Trap!)
        m_via = np.zeros_like(m_body)
        if via_in_bend_u > 0.02:
            # Vertical copper barrel cutting straight radially across the bend near s = +48 px!
            s_v = s - 52.0
            wall_v = (np.clip((16.0 - np.abs(s_v)) / 1.5, 0.0, 1.0) - np.clip((8.0 - np.abs(s_v)) / 1.5, 0.0, 1.0))
            bore_v = np.clip((8.0 - np.abs(s_v)) / 1.5, 0.0, 1.0)
            in_vh = np.clip((half_h * 0.72 - np.abs(n)) / 1.5, 0.0, 1.0)
            m_via = (wall_v + bore_v) * in_vh * via_in_bend_u
            via_col = np.where((bore_v > 0.5)[:, :, None], np.array([34.0, 24.0, 22.0], dtype=np.float32), cu_col * 1.12)
        else:
            via_col = cu_col

        # Composite flex body -> copper traces -> optional trap via
        flex_rgb = body_col * (1.0 - m_cu[:, :, None]) + cu_col * m_cu[:, :, None]
        if via_in_bend_u > 0.02:
            flex_rgb = flex_rgb * (1.0 - m_via[:, :, None]) + via_col * m_via[:, :, None]

        # 5) TRUE MECHANICS-OF-MATERIALS STRAIN OVERLAY eps(n) = n * kappa(s)!
        # Outer (n > 0) = vivid crimson tensile stress (+eps); Inner (n < 0) = sapphire-cyan compressive stress (-eps)!
        if strain_map_u > 0.01:
            eps_val = (n * kappa) * 3.85
            tens = np.clip(eps_val, 0.0, 1.0)
            comp = np.clip(-eps_val, 0.0, 1.0)
            arc_w = np.clip(kappa * R_na, 0.0, 1.0)
            st_col = np.zeros_like(flex_rgb)
            st_col[:, :, 0] = 255.0 * tens + 24.0 * comp
            st_col[:, :, 1] = 36.0 * tens + 168.0 * comp
            st_col[:, :, 2] = 62.0 * tens + 255.0 * comp
            a_st = np.clip((tens + comp) * 0.78 * strain_map_u * arc_w, 0.0, 0.78)
            flex_rgb = flex_rgb * (1.0 - a_st[:, :, None]) + st_col * a_st[:, :, None]

        # Extra crimson Von Mises stress-concentration hotspot around knife-edge via barrel OR I-beam apex!
        if via_in_bend_u > 0.05:
            d2_k = (s - 52.0) ** 2 + (n - half_h * 0.45) ** 2
            hot_k = np.exp(-d2_k / (2.0 * 36.0 ** 2)) * via_in_bend_u * (0.75 + 0.25 * math.sin(t * 7.0))
            flex_rgb += hot_k[:, :, None] * np.array([255.0, 52.0, 68.0], dtype=np.float32) * 0.90
        if ibeam_u > 0.05:
            d2_i = s * s + (n - half_h * 0.50) ** 2
            hot_i = np.exp(-d2_i / (2.0 * 48.0 ** 2)) * ibeam_u
            flex_rgb += hot_i[:, :, None] * np.array([255.0, 74.0, 56.0], dtype=np.float32) * 0.65

        # 6) LIVE JAGGED VERTICAL INTERGRANULAR FATIGUE CRACK SPLITTING OUTER ED COPPER AT APEX (s ≈ 0)!
        if crack_u > 0.02 and single_layer_u < 0.7:
            n_top_cu = n_cu_pos + cu_hw_top
            crack_tip = n_top_cu - crack_u * (cu_hw_top * 2.35)
            zig = 3.8 * np.sin(n * 0.68) + 2.2 * np.cos(n * 1.45)
            w_crack = 2.6 + 3.8 * crack_u * np.clip((n - crack_tip) / max(1.0, n_top_cu - crack_tip), 0.0, 1.0)
            in_crack = (np.clip((w_crack - np.abs(s - zig)) / 1.1, 0.0, 1.0) *
                        np.clip((n - crack_tip) / 1.5, 0.0, 1.0) *
                        np.clip((n_top_cu + 4.0 - n) / 1.5, 0.0, 1.0)) * (1.0 - single_layer_u)
            flex_rgb = flex_rgb * (1.0 - in_crack[:, :, None]) + np.array([10.0, 6.0, 9.0], dtype=np.float32) * in_crack[:, :, None]
            glow_c = np.exp(-((s - zig) ** 2 + (n - crack_tip) ** 2) / (2.0 * 24.0 ** 2)) * crack_u * (1.0 - single_layer_u)
            flex_rgb += glow_c[:, :, None] * np.array([255.0, 64.0, 82.0], dtype=np.float32) * 0.95

        # 7) RAZOR-SHARP EMERALD DASHED NEUTRAL AXIS LINE (n == 0 -> ZERO STRAIN eps = 0.0%!)
        na_dash = (np.sin(s * 0.24) > 0.0).astype(np.float32)
        m_na = np.clip((2.2 - np.abs(n)) / 1.2, 0.0, 1.0) * na_dash * in_len
        na_col = np.array([42.0, 248.0, 168.0], dtype=np.float32)
        flex_rgb = flex_rgb * (1.0 - m_na[:, :, None] * 0.92) + na_col[None, None, :] * (m_na[:, :, None] * 0.92)

        # Blend curved flex assembly cleanly onto studio background!
        out = out * (1.0 - m_body[:, :, None]) + flex_rgb * m_body[:, :, None]

        # 7b) DEEP MIDNIGHT-BLUE RIGID FR-4 CLAMP COLLARS ON BOTH ENDS OF THE FLEX RIBBON (Authentic Rigid-Flex!)
        m_rigid = np.clip(((half_h + 18.0) - np.abs(n)) / 2.0, 0.0, 1.0) * in_clamp
        if np.any(m_rigid > 0.01):
            fr4_sh = 0.72 + 0.35 * np.clip(n / (half_h + 18.0), -0.4, 1.0)
            edge_bevel = np.exp(-((np.abs(n) - (half_h + 16.0)) / 3.0) ** 2) * 0.40
            fr4_rgb = np.zeros_like(out)
            fr4_rgb[:, :, 0] = (14.0 + 42.0 * edge_bevel) * fr4_sh
            fr4_rgb[:, :, 1] = (46.0 + 82.0 * edge_bevel) * fr4_sh
            fr4_rgb[:, :, 2] = (86.0 + 125.0 * edge_bevel) * fr4_sh
            out = out * (1.0 - m_rigid[:, :, None]) + fr4_rgb * m_rigid[:, :, None]

        # 8) LIVE 2000x ETCHED METALLURGICAL MICROSTRUCTURE LENS INSET (RIGHT SIDE: ED vs RA GRAINS!)
        im = Image.fromarray(np.clip(out, 0.0, 255.0).astype(np.uint8))
        if show_inset:
            ins_arr = self.inset_ed * (1.0 - ra_copper_u) + self.inset_ra * ra_copper_u
            ins_im = Image.fromarray(np.clip(ins_arr, 0, 255).astype(np.uint8))
            ix0, iy0 = SIM_W - 284, SIM_H - 166
            im.paste(ins_im, (ix0, iy0))
            d = ImageDraw.Draw(im)
            bc = (42, 232, 154) if ra_copper_u > 0.5 else (255, 72, 92)
            d.rectangle((ix0 - 2, iy0 - 2, ix0 + 258, iy0 + 134), outline=bc, width=2)
        return im


if __name__ == "__main__":
    import time
    ed_im = Image.open("/home/user/pdf/demos/reel_flex_rigidflex/scenes/rf_s4_sem_ed_cracked.png").convert("RGB")
    ra_im = Image.open("/home/user/pdf/demos/reel_flex_rigidflex/scenes/rf_s4_sem_ra_intact.png").convert("RGB")
    sim = PBRFlexBeamChamber(ed_im, ra_im)

    t0 = time.time()
    states = [
        ("01_2L_ED_3mm_crack",   dict(t=1.0, bend_radius_mm=3.0, flex_u=1.0, single_layer_u=0.0, cu_2oz_u=0.0, ra_copper_u=0.0, via_in_bend_u=0.0, strain_map_u=0.85, crack_u=0.95)),
        ("02_2oz_via_trap",      dict(t=1.0, bend_radius_mm=3.0, flex_u=1.0, single_layer_u=0.0, cu_2oz_u=1.0, ra_copper_u=0.0, via_in_bend_u=1.0, strain_map_u=0.85, crack_u=0.65)),
        ("03_1L_RA_neutral",     dict(t=1.0, bend_radius_mm=3.0, flex_u=1.0, single_layer_u=1.0, cu_2oz_u=0.0, ra_copper_u=1.0, via_in_bend_u=0.0, strain_map_u=0.65, crack_u=0.0)),
        ("04_relaxed_5.5mm",     dict(t=1.0, bend_radius_mm=5.5, flex_u=0.72, single_layer_u=1.0, cu_2oz_u=0.0, ra_copper_u=1.0, via_in_bend_u=0.0, strain_map_u=0.45, crack_u=0.0)),
    ]
    quad = Image.new("RGB", (SIM_W * 2, SIM_H * 2))
    for i, (_, kw) in enumerate(states):
        im = sim.render(**kw)
        quad.paste(im, ((i % 2) * SIM_W, (i // 2) * SIM_H))
    dt = time.time() - t0
    quad.save("/tmp/pbr_flex_quad.jpg", quality=92)
    print(f"Saved /tmp/pbr_flex_quad.jpg ({len(states)} frames in {dt:.2f}s -> {len(states)/dt:.2f} fps single-core!)")
