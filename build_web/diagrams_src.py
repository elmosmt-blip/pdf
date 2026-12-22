# -*- coding: utf-8 -*-
"""All original SVG study diagrams used in chapters and exposed as window.DIAGRAMS."""
import os
import json
from diagrams_1 import build_diag_a
from diagrams_2 import build_diag_b
from diagrams_3 import build_diag_c


def get_diagrams():
    d = {}
    d.update(build_diag_a())
    d.update(build_diag_b())
    d.update(build_diag_c())
    return d


def write_diagrams_js(course_dir):
    d = get_diagrams()
    out = os.path.join(course_dir, "diagrams.js")
    payload = json.dumps(d, ensure_ascii=False, indent=1)
    with open(out, "w", encoding="utf-8") as f:
        f.write("// Original study SVG diagrams for the FPGA power & clocking course\n")
        f.write("window.DIAGRAMS = " + payload + ";\n")
    return out, len(d)
