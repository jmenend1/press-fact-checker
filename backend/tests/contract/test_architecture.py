import ast
import sys
from pathlib import Path

import pytest

import fact_checker.domain

DOMAIN_FILES = sorted(Path(fact_checker.domain.__file__).parent.glob("**/*.py"))


def imported_modules(source: str) -> set[str]:
    nodes = list(ast.walk(ast.parse(source)))
    plain = {alias.name for n in nodes if isinstance(n, ast.Import) for alias in n.names}
    # Un import relativo se queda en el paquete, salvo que suba de nivel
    return plain | {
        "." * n.level + (n.module or "") for n in nodes if isinstance(n, ast.ImportFrom)
    }


def is_allowed(module: str) -> bool:
    return module.split(".")[0] in sys.stdlib_module_names or module.startswith(
        "fact_checker.domain"
    )


@pytest.mark.parametrize("path", DOMAIN_FILES, ids=lambda p: p.name)
def test_domain_only_imports_the_standard_library_and_itself(path):
    assert [m for m in imported_modules(path.read_text()) if not is_allowed(m)] == []


@pytest.mark.parametrize(
    "source",
    ["import pydantic", "from fact_checker.application import ports", "from ..api import app"],
)
def test_the_check_detects_forbidden_imports(source):
    assert not all(is_allowed(m) for m in imported_modules(source))
