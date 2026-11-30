"""v16 master: save every rendered frame's scene-linear light next to its PNG, for the HDR10 master.

Active only when the environment variable WYG_LINEAR_DIR names a folder. Each time Blender writes a frame
(render_write) the composited float buffer of that same render is saved there as f####.exr (half float, ZIP). The PNG
stays the SDR source (the look the review cuts were approved in); the EXR only tells the HDR grade where the scene's
real lights are (versions/v16/master.py). After v14's hdr_tap (door sample only).
"""
from contextlib import contextmanager
from pathlib import Path
import os

import bpy


def save_linear_result(scene, destination):
    # In background mode Render Result.size may read (0, 0) while save_render still has the composited float buffer
    fmt = scene.render.image_settings
    original = fmt.file_format, fmt.color_mode, fmt.color_depth, fmt.exr_codec
    temporary = destination.with_suffix(f'.{os.getpid()}.tmp.exr')
    try:
        fmt.file_format = 'OPEN_EXR'
        fmt.color_mode = 'RGB'
        fmt.color_depth = '16'
        fmt.exr_codec = 'ZIP'
        bpy.data.images['Render Result'].save_render(str(temporary), scene=scene)
        temporary.replace(destination)
    finally:
        fmt.file_format, fmt.color_mode, fmt.color_depth, fmt.exr_codec = original
        temporary.unlink(missing_ok=True)


@contextmanager
def capture_linear():
    folder = os.environ.get('WYG_LINEAR_DIR')
    if not folder:
        yield
        return
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    errors = []

    def on_write(scene, *args):
        # Blender reports handler exceptions without raising them in the build: keep them and fail afterwards
        try:
            save_linear_result(scene, out / f'f{scene.frame_current:04d}.exr')
        except Exception as exc:
            errors.append((scene.frame_current, exc))

    bpy.app.handlers.render_write.append(on_write)
    try:
        yield
    finally:
        bpy.app.handlers.render_write.remove(on_write)
    if errors:
        frame, exc = errors[0]
        raise RuntimeError(f'scene-linear save failed at f{frame:04d}') from exc
