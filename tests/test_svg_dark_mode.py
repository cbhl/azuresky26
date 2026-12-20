"""Every committed SVG must carry a dark-mode (prefers-color-scheme) block.

The generated maps once lost their dark styles when the styles lived only
in the generated file and not in the render script, so this guards all
repo SVGs against that regression. Stdlib only; scans the working tree
(excluding .git and the public/ build output).
"""

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
EXCLUDED_DIRS = {".git", "public", "node_modules"}


def svg_files() -> list[Path]:
    return sorted(
        p
        for p in REPO.rglob("*.svg")
        if not any(part in EXCLUDED_DIRS for part in p.parts)
    )


class SvgDarkModeTest(unittest.TestCase):
    def test_all_svgs_have_prefers_color_scheme(self):
        files = svg_files()
        self.assertTrue(files, "no SVG files found — scan is broken")
        missing = [
            str(p.relative_to(REPO))
            for p in files
            if "prefers-color-scheme" not in p.read_text(encoding="utf-8")
        ]
        self.assertEqual(missing, [], "SVGs missing prefers-color-scheme")


if __name__ == "__main__":
    unittest.main()
