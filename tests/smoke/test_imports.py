import importlib

import pytest

pytestmark = pytest.mark.smoke


@pytest.mark.parametrize(
    "module",
    [
        "app.core.config",
        "app.schemas.api",
        "app.schemas.contracts",
        "app.schemas.ports",
    ],
)
def test_import(module: str) -> None:
    assert importlib.import_module(module).__name__ == module
