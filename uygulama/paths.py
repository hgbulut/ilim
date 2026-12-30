"""Keep user files outside PyInstaller's temporary extraction directory."""
import os
import sys
from pathlib import Path

RESOURCES = Path(__file__).resolve().parents[1]


def user_root():
    if not getattr(sys, "frozen", False):
        return RESOURCES
    if os.environ.get("ILIM_ISOLATED_TEST") == "1":
        return RESOURCES
    here = Path(sys.executable).resolve().parent
    if (here / "uygulama" / "main.py").is_file() and (here / "arsiv" / "usul").is_dir():
        return here
    return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Ilim"


PROJECT = user_root()
LOCAL = PROJECT / "yerel-veri"


def study_folder():
    subdir = Path("arsiv/kuran/calisma-kaynaklari")
    folder = PROJECT / subdir
    return folder if (folder / "manifest.json").is_file() else RESOURCES / subdir
