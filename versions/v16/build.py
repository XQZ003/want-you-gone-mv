"""Run the film's registered Blender build with the v16 revisions on top of v15's and v14's.

Blender -b --factory-startup --python-exit-code 1 -P versions/v16/build.py -- [normal build options]

Module lookup, first match wins:
  1. every root in the environment variable WYG_OVERRIDES (';'-separated) - a helper agent's sandbox
  2. versions/v16
  3. versions/v15
  4. versions/v14
  5. blender/wyg (the normal source)
In each root, scene modules live in sets/<name>.py (wyg.sets.<name>) and framework modules in wyg/<name>.py (wyg.<name>).
A module found in an override root keeps __file__ pointing into blender/wyg, so assets resolve as before.
"""

import sys as _sys
_sys.dont_write_bytecode = True
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
from wyg_paths import ROOT
import importlib.abc
import importlib.util
import os
from pathlib import Path
import runpy
import sys

VERSION = ROOT / 'versions' / 'v16'

BLENDER = ROOT / "blender"
ROOTS = [Path(p) for p in os.environ.get("WYG_OVERRIDES", "").split(";") if p.strip()] + [VERSION, ROOT / "versions" / "v15", ROOT / "versions" / "v14"]


def _where(fullname):
    if fullname.startswith("wyg.sets."):
        sub, name = "sets", fullname[len("wyg.sets."):]
    elif fullname.startswith("wyg.") and fullname.count(".") == 1:
        sub, name = "wyg", fullname[len("wyg."):]
    else:
        return None, None
    for root in ROOTS:
        path = root / sub / (name + ".py")
        if path.is_file():
            return sub, path
    return None, None


class Revision(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(self, fullname, path=None, target=None):
        sub, found = _where(fullname)
        return importlib.util.spec_from_loader(fullname, self, origin=str(found)) if found else None

    def exec_module(self, module):
        sub, found = _where(module.__name__)
        home = BLENDER / "wyg" / ("sets" if sub == "sets" else "")
        module.__file__ = str(home / found.name)
        exec(compile(found.read_bytes(), str(found), "exec"), module.__dict__)


sys.meta_path.insert(0, Revision())
print("[v16] module roots:", " > ".join(str(r) for r in ROOTS), flush=True)
sys.path.insert(0, str(VERSION))
from hdr_tap import capture_linear      # v16 master: WYG_LINEAR_DIR set -> a scene-linear EXR beside every PNG
with capture_linear():
    runpy.run_path(str(BLENDER / "build.py"), run_name="__main__")
