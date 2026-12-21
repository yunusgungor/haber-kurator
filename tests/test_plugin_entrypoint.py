"""Plugin entrypoint package-loading regression test."""
import importlib.util
import sys
import types
from pathlib import Path


def test_plugin_entrypoint_loads_as_package():
    root = Path(__file__).resolve().parent.parent
    parent = types.ModuleType("hermes_plugins")
    parent.__path__ = [str(root)]
    sys.modules.setdefault("hermes_plugins", parent)
    name = "hermes_plugins.haber_kurator"
    spec = importlib.util.spec_from_file_location(
        name, root / "__init__.py", submodule_search_locations=[str(root)]
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
        assert callable(module.register)
        assert module.VERSION
    finally:
        sys.modules.pop(name, None)
