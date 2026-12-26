"""Behavior checks for the curtain drawing tool."""

from __future__ import annotations

import importlib.util
import json
import random
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

PLUGIN_DIR = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "curtain_tools", PLUGIN_DIR / "__init__.py"
)
assert SPEC is not None and SPEC.loader is not None
curtain = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(curtain)

RED = "color r ff0000\n"
ROW = "r" * 20
FRAME = "\n".join([ROW] * 26)
DRAWING = f"{RED}frame 300\n{FRAME}\nframe 600\n" + "\n".join(["." * 20] * 26)


class CurtainRenderTest(unittest.TestCase):
    def setUp(self) -> None:
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        constants = types.SimpleNamespace(get_hermes_home=lambda: self.home)
        patcher = patch.dict(sys.modules, {"hermes_constants": constants})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_registers_one_tool(self) -> None:
        tools = []
        curtain.register(
            types.SimpleNamespace(register_tool=lambda **tool: tools.append(tool))
        )
        self.assertEqual(
            [(t["name"], t["toolset"]) for t in tools],
            [("curtain_render", "curtain-tools")],
        )

    def test_renders_both_gifs_into_its_own_folder(self) -> None:
        result = json.loads(
            curtain._handle_render({"drawing": DRAWING, "name": "heart"})
        )
        folder = self.home / "cache" / "images" / "curtain"
        self.assertEqual(Path(result["file"]), folder / "heart.gif")
        self.assertEqual(Path(result["preview"]), folder / "heart-preview.gif")
        with Image.open(result["file"]) as picture:
            self.assertEqual((picture.size, picture.n_frames), ((20, 26), 2))
        with Image.open(result["preview"]) as preview:
            self.assertEqual(preview.size, (200, 260))
        self.assertEqual((result["frames"], result["seconds"]), (2, 0.9))

    def test_upload_limit_leaves_the_preview_out(self) -> None:
        pick = random.Random(1).choice
        frames = [
            "frame 30\n"
            + "\n".join("".join(pick("r.") for _ in ROW) for _ in range(26))
            for _ in range(200)
        ]
        result = json.loads(
            curtain._handle_render({"drawing": RED + "\n".join(frames)})
        )
        self.assertGreater(Path(result["preview"]).stat().st_size, curtain.MAX_BYTES)

    def test_refuses_what_breaks_a_limit(self) -> None:
        cases = {
            "rows": {"drawing": f"{RED}frame 300\n{ROW}"},
            "width": {"drawing": f"{RED}frame 300\n" + "\n".join([ROW + "r"] * 26)},
            "colour": {"drawing": f"frame 300\n{FRAME}"},
            "hex": {"drawing": f"color r ff00\nframe 300\n{FRAME}"},
            "step": {"drawing": f"{RED}frame 100\n{FRAME}"},
            "length": {"drawing": f"{RED}frame 14430\n{FRAME}"},
            "input size": {"drawing": "#" * 300_001},
            "path in name": {"drawing": DRAWING, "name": "../heart"},
        }
        for label, params in cases.items():
            with self.subTest(label):
                self.assertIn("error", json.loads(curtain._handle_render(params)))
        self.assertEqual(list(self.home.rglob("*.gif")), [])


if __name__ == "__main__":
    unittest.main()
