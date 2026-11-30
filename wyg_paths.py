"""Single path configuration for the v16 production entry points."""
import os
from pathlib import Path

ROOT = Path(os.environ.get("WYG_ROOT", Path(__file__).resolve().parent)).expanduser().resolve()
ASSETS = Path(os.environ.get("WYG_ASSETS", ROOT / "assets")).expanduser().resolve()
RENDERS = Path(os.environ.get("WYG_RENDERS", ROOT / "renders")).expanduser().resolve()
BLENDER = os.environ.get("WYG_BLENDER", "blender")
FFMPEG = os.environ.get("WYG_FFMPEG", "ffmpeg")
LOCAL = ROOT / "local"
