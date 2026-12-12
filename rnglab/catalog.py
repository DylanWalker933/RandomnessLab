from dataclasses import dataclass
import os

from . import bsi, gm, nist
from .model import Test


if os.environ.get('RNGLAB_VERSION'):
    VERSION = os.environ['RNGLAB_VERSION']
else:
    import json
    from pathlib import Path
    VERSION = json.loads((Path(__file__).resolve().parents[1] / 'src-tauri/tauri.conf.json').read_text('utf-8'))['version']


@dataclass(frozen=True)
class Standard:
    title: str
    tests: tuple[Test, ...]


STANDARDS = {
    "nist": Standard("NIST SP 800-22 Rev. 1a", nist.TESTS),
    "gm": Standard("GM/T 0005—2012", gm.TESTS),
    "bsi": Standard("BSI AIS 20/31 v2.35 (Draft)", bsi.TESTS),
}
TESTS = {f"{family}.{test.id}": test
         for family, standard in STANDARDS.items() for test in standard.tests}
