"""Render text drawings for a 20 by 26 curtain light."""

from __future__ import annotations

import io
import json
import re

from PIL import Image

WIDTH, HEIGHT, STEP_MS, MAX_MS, MAX_BYTES = 20, 26, 30, 14_400, 200_000
_NAME = re.compile(r"[a-z0-9-]{1,40}")
_SCHEMA = {
    "name": "curtain_render",
    "description": (
        "Turn a text drawing into a GIF for the 20 by 26 curtain light. Returns "
        "`file` (to upload) and `preview` (to show). Format: `color <one character> "
        "<rrggbb>` lines, then `frame <milliseconds>` followed by 26 rows of 20 "
        "characters. `.` is off. Lines starting with # are comments. Milliseconds "
        "are a multiple of 30, at most 14400 in all."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "drawing": {
                "type": "string",
                "description": "Drawing in the described format.",
            },
            "name": {
                "type": "string",
                "default": "curtain",
                "pattern": "^[a-z0-9-]{1,40}$",
                "description": "Output file stem.",
            },
        },
        "required": ["drawing"],
        "additionalProperties": False,
    },
}


def _parse(drawing: str) -> tuple[dict[str, bytes], list[tuple[int, list[str]]]]:
    if len(drawing) > 300_000:
        raise ValueError("drawing exceeds 300000 characters")
    colors, frames = {".": bytes(3)}, []
    for line in (raw.strip() for raw in drawing.splitlines()):
        if not line or line.startswith("#"):
            continue
        words = line.split()
        if words[0] == "color":
            if (
                len(words) != 3
                or len(words[1]) != 1
                or words[1] == "."
                or not re.fullmatch(r"[0-9a-fA-F]{6}", words[2])
            ):
                raise ValueError(
                    "colour needs one character and six hex digits; . is off"
                )
            colors[words[1]] = bytes.fromhex(words[2])
        elif words[0] == "frame":
            try:
                ms = int(words[1]) if len(words) == 2 else 0
            except ValueError:
                ms = 0
            frames.append((ms, []))
        elif not frames:
            raise ValueError("a frame line must come before drawing rows")
        else:
            frames[-1][1].append(line)
    if not frames:
        raise ValueError("drawing has no frames")
    total = 0
    for number, (ms, rows) in enumerate(frames, 1):
        if ms <= 0 or ms % STEP_MS:
            raise ValueError(
                f"frame {number}: time must be positive and a multiple of {STEP_MS} ms"
            )
        if len(rows) != HEIGHT:
            raise ValueError(f"frame {number}: canvas needs {HEIGHT} rows")
        for y, row in enumerate(rows, 1):
            if len(row) != WIDTH:
                raise ValueError(
                    f"frame {number} row {y}: canvas needs {WIDTH} characters"
                )
            if set(row) - colors.keys():
                raise ValueError(
                    f"frame {number} row {y}: every row character needs a colour"
                )
        total += ms
    if total > MAX_MS:
        raise ValueError(f"total frame time exceeds {MAX_MS} ms")
    return colors, frames


def _gif(
    colors: dict[str, bytes], frames: list[tuple[int, list[str]]], scale: int
) -> bytes:
    if len(colors) > 256:
        raise ValueError("a GIF holds at most 256 colours")
    indices = {key: index for index, key in enumerate(colors)}
    palette = b"".join(colors.values())  # "." comes first, so off is index 0
    pictures = []
    for _, rows in frames:
        picture = Image.new("P", (WIDTH, HEIGHT))
        picture.putpalette(palette)
        picture.putdata([indices[c] for row in rows for c in row])
        pictures.append(
            picture.resize((WIDTH * scale, HEIGHT * scale), Image.Resampling.NEAREST)
        )
    output = io.BytesIO()
    pictures[0].save(
        output,
        format="GIF",
        save_all=True,
        append_images=pictures[1:],
        duration=[ms for ms, _ in frames],
        loop=0,
        optimize=False,
    )
    return output.getvalue()


def _handle_render(params: dict, **kwargs) -> str:
    del kwargs
    try:
        from hermes_constants import get_hermes_home

        drawing = params.get("drawing")
        if not isinstance(drawing, str):
            raise ValueError("drawing must be a string")
        name = params.get("name", "curtain")
        if not isinstance(name, str) or not _NAME.fullmatch(name):
            raise ValueError("name must match [a-z0-9-]{1,40}")
        colors, frames = _parse(drawing)
        image, preview = _gif(colors, frames, 1), _gif(colors, frames, 10)
        # The limit is the curtain's, so it covers only the file to upload.
        if len(image) > MAX_BYTES:
            raise ValueError(f"the GIF to upload must be at most {MAX_BYTES} bytes")
        folder = get_hermes_home() / "cache" / "images" / "curtain"
        folder.mkdir(parents=True, exist_ok=True)
        path, preview_path = folder / f"{name}.gif", folder / f"{name}-preview.gif"
        path.write_bytes(image)
        preview_path.write_bytes(preview)
        return json.dumps(
            {
                "file": str(path),
                "preview": str(preview_path),
                "frames": len(frames),
                "seconds": sum(ms for ms, _ in frames) / 1000,
                "bytes": len(image),
            }
        )
    except ValueError as error:
        return json.dumps({"error": str(error)})


def register(ctx) -> None:
    ctx.register_tool(
        name="curtain_render",
        toolset="curtain-tools",
        schema=_SCHEMA,
        handler=_handle_render,
    )
