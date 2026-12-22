# -*- coding: utf-8 -*-
"""Small deterministic SVG drawing helpers for clean offline engineering diagrams."""
import html


class SVG:
    def __init__(self, sid, w=940, h=460, title="", bg="#ffffff"):
        self.sid = sid
        self.w = w
        self.h = h
        self.title = title
        self.bg = bg
        self.parts = []
        self.markers = []

    def add(self, s):
        self.parts.append(s)

    def mname(self, kind):
        return f"mk_{self.sid}_{kind}"

    def r(self, x, y, w, h, fill="#eef4ff", stroke="#1d4ed8", sw=1.6, rx=10, dash="", opacity=1.0):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{opacity}"{d}/>')

    def t(self, x, y, text, size=14, fill="#0f172a", bold=False, anchor="start", mono=False):
        fam = "'JetBrains Mono', Consolas, monospace" if mono else "'Inter', 'Segoe UI', Arial, sans-serif"
        fw = " font-weight=\"700\"" if bold else ""
        self.add(f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{fw}>{html.escape(str(text))}</text>')

    def box(self, x, y, w, h, lines, fill="#eef4ff", stroke="#1d4ed8", tc="#0f172a", size=14, subsize=12, rx=12, sw=1.8):
        if isinstance(lines, str):
            lines = [lines]
        self.r(x, y, w, h, fill=fill, stroke=stroke, sw=sw, rx=rx)
        n = len(lines)
        lh = size + 4
        start_y = y + h / 2 - ((n - 1) * lh) / 2 + size * 0.36
        for i, ln in enumerate(lines):
            self.t(x + w / 2, start_y + i * lh, ln, size=size if i == 0 else subsize,
                   fill=tc, bold=(i == 0), anchor="middle")

    def c(self, cx, cy, r, fill="#eef4ff", stroke="#1d4ed8", sw=1.8, dash=""):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def line(self, x1, y1, x2, y2, stroke="#1d4ed8", sw=2.2, arrow=True, dash="", color_kind="b"):
        # marker arrow for custom color
        mk = self.mname(f"c_{color_kind}_{stroke.replace('#','')}")
        self.markers.append((mk, stroke))
        end = f' marker-end="url(#{mk})"' if arrow else ""
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round" fill="none"{d}{end}/>')

    def path(self, d, stroke="#1d4ed8", sw=2.2, fill="none", arrow=True, dash=""):
        mk = self.mname(f"p_{stroke.replace('#','')}")
        self.markers.append((mk, stroke))
        end = f' marker-end="url(#{mk})"' if arrow else ""
        dd = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="{d}" stroke="{stroke}" stroke-width="{sw}" fill="{fill}" stroke-linecap="round" stroke-linejoin="round"{dd}{end}/>')

    def poly(self, pts, fill="none", stroke="#1d4ed8", sw=2.5):
        s = " ".join(f"{x},{y}" for x, y in pts)
        self.add(f'<polyline points="{s}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>')

    def title_band(self, text, sub=""):
        self.r(0, 0, self.w, 48 if not sub else 66, fill="#0f2d6b", stroke="#0f2d6b", rx=0, sw=0)
        self.t(20, 31, text, size=17, fill="#ffffff", bold=True)
        if sub:
            self.t(20, 55, sub, size=12, fill="#dbeafe")

    def render(self):
        # deduplicate markers by id
        seen = {}
        for mid, col in self.markers:
            seen[mid] = col
        defs = []
        for mid, col in sorted(seen.items()):
            defs.append(f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="{col}"/></marker>')
        title_tag = f"<title>{html.escape(self.title)}</title>" if self.title else ""
        parts = self.parts
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="100%" '
            f'role="img" aria-label="{html.escape(self.title)}" style="display:block;max-width:100%;height:auto;background:{self.bg}">'
            + title_tag + "<defs>" + "".join(defs) + "</defs>"
            + f'<rect x="0" y="0" width="{self.w}" height="{self.h}" fill="{self.bg}"/>'
            + "".join(parts) + "</svg>"
        )
