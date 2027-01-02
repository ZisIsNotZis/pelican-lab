#!/usr/bin/env python3
"""Render an untrusted SVG to a centered, 640x640 white PNG."""

from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SIZE = 640
MAX_INPUT_BYTES = 10 * 1024 * 1024
WALL_TIMEOUT_SECONDS = 15


def _deny_external_resource(url: str, resource_type: str) -> bytes:
    """CairoSVG fetch hook. No file, network, or data URLs are permitted."""
    raise ValueError(f"external SVG resource blocked ({resource_type})")


def _render_worker(input_path: str) -> int:
    # Apply limits before importing the SVG and rasterization libraries.
    try:
        import resource

        resource.setrlimit(resource.RLIMIT_CPU, (8, 8))
        resource.setrlimit(resource.RLIMIT_AS, (768 * 1024 * 1024,) * 2)
        resource.setrlimit(resource.RLIMIT_FSIZE, (4 * 1024 * 1024,) * 2)
        resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
    except (ImportError, OSError, ValueError) as exc:
        print(f"cannot apply renderer limits: {exc}", file=sys.stderr)
        return 2

    try:
        import cairocffi as cairo  # CairoSVG uses this backend in this environment.
        from cairosvg.parser import Tree
        from cairosvg.surface import PNGSurface

        source = Path(input_path).read_bytes()
        if len(source) > MAX_INPUT_BYTES:
            raise ValueError(f"SVG exceeds {MAX_INPUT_BYTES} bytes")

        tree = Tree(
            bytestring=source,
            unsafe=False,
            url_fetcher=_deny_external_resource,
        )
        output = io.BytesIO()
        surface = PNGSurface(
            tree,
            output,
            dpi=96,
            output_width=SIZE,
            output_height=SIZE,
            background_color="white",
        )
        surface.finish()
        sys.stdout.buffer.write(output.getvalue())
        return 0
    except Exception as exc:
        print(f"SVG render failed: {exc}", file=sys.stderr)
        return 1


def _render(input_path: Path, output_path: Path) -> None:
    if not input_path.is_file():
        raise ValueError(f"input file does not exist: {input_path}")
    if input_path.stat().st_size > MAX_INPUT_BYTES:
        raise ValueError(f"SVG exceeds {MAX_INPUT_BYTES} bytes")

    env = os.environ.copy()
    env.pop("DISPLAY", None)
    env.pop("WAYLAND_DISPLAY", None)
    env.pop("XAUTHORITY", None)
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    with tempfile.TemporaryDirectory(prefix="pelican-svg-") as workdir:
        command = [sys.executable, str(Path(__file__).resolve()), "--worker", str(input_path.resolve())]
        result = subprocess.run(
            command,
            cwd=workdir,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=WALL_TIMEOUT_SECONDS,
            check=False,
        )
    if result.returncode:
        message = result.stderr.decode("utf-8", "replace").strip()
        raise ValueError(message or f"renderer exited with {result.returncode}")
    if not result.stdout.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("renderer did not produce a PNG")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{output_path.name}.", suffix=".tmp", dir=output_path.parent)
    os.close(fd)
    temp_output = Path(temp_name)
    try:
        temp_output.write_bytes(result.stdout)
        os.replace(temp_output, output_path)
    finally:
        try:
            temp_output.unlink()
        except FileNotFoundError:
            pass


def main(argv: list[str]) -> int:
    if len(argv) == 3 and argv[1] == "--worker":
        return _render_worker(argv[2])
    if len(argv) != 3:
        print("usage: python3 render.py input.svg output.png", file=sys.stderr)
        return 2
    try:
        _render(Path(argv[1]), Path(argv[2]))
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(f"render.py: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
