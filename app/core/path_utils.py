import sys
from pathlib import Path

def get_app_base_dir() -> Path:
    """
    Returns the base directory of the application.
    When running as a compiled PyInstaller executable, this is the directory containing the executable.
    When running in development (as a script), this is the project root directory (the parent of the app/ directory).
    """
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent.resolve()
    else:
        # __file__ is app/core/path_utils.py.
        # Its parent is app/core/
        # parent.parent is app/
        # parent.parent.parent is the project root folder.
        return Path(__file__).resolve().parent.parent.parent

def resolve_app_path(path_str: str) -> Path:
    """
    Resolves a relative path against the app base directory.
    Absolute paths are returned unchanged.
    """
    path = Path(path_str)
    if path.is_absolute():
        return path
    return get_app_base_dir() / path

def get_resource_path(relative_path: str) -> Path:
    """
    Resolves a path to a bundled resource (like the logo).
    When running as a PyInstaller executable, PyInstaller extracts resources to sys._MEIPASS.
    Otherwise, we resolve it relative to the app base directory.
    """
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return Path(sys._MEIPASS) / relative_path
    return get_app_base_dir() / relative_path
