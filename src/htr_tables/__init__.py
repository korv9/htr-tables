"""Tables, cells and records from images of historical registers.

The modules here are the library. `htr_tables.experiments` holds the studies: it builds on the
library, never the other way round, and it is not part of the wheel.

Studies lay beside the library until Sprint 1.5.9. Frozen protocols name their old commands
(`python -m htr_tables.row_study`), and saved results name their old classes, so `_Moved` finds a
study under its old name too.
"""

import importlib
import importlib.abc
import importlib.machinery
import importlib.util
import sys
from pathlib import Path
from types import CodeType, ModuleType

from htr_tables.api import *  # noqa: F403
from htr_tables.api import __all__ as _api_names
from htr_tables.batch import BatchReport, PageResult, process_batch

__all__ = [*_api_names, "BatchReport", "PageResult", "process_batch"]

_STUDIES = Path(__file__).parent / "experiments"


def _study(old: str) -> Path:
    return _STUDIES / f"{old.removeprefix('htr_tables.')}.py"


class _Moved(importlib.abc.MetaPathFinder, importlib.abc.InspectLoader):
    def find_spec(
        self, fullname: str, path: object, target: object = None
    ) -> importlib.machinery.ModuleSpec | None:
        if (
            not fullname.startswith("htr_tables.")
            or fullname.count(".") != 1
            or not _study(fullname).is_file()
        ):
            return None
        return importlib.machinery.ModuleSpec(fullname, self, origin=str(_study(fullname)))

    def create_module(self, spec: importlib.machinery.ModuleSpec) -> ModuleType:
        return importlib.import_module(spec.name.replace(".", ".experiments."))

    def exec_module(self, module: ModuleType) -> None:
        """It has run under its own name; give it back the description that the import replaced."""
        module.__spec__ = importlib.util.spec_from_file_location(module.__name__, module.__file__)

    def get_source(self, fullname: str) -> str:
        return _study(fullname).read_text(encoding="utf-8")

    def get_code(self, fullname: str) -> CodeType:  # for `python -m`
        return compile(self.get_source(fullname), str(_study(fullname)), "exec")


if _STUDIES.is_dir():
    sys.meta_path.append(_Moved())
