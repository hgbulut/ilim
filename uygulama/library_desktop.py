"""Fixed, isolated İslam Arşivi 1.0.6 reader. No web-supplied paths or arguments."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import time

from .archive import ArchiveError
from .islamarsivi_package import ASAR_SHA256
from .paths import LOCAL

BOX = "IlimKitap106"
ROOT = Path(tempfile.gettempdir()) / "IlimKitap106-Isolation" / "box"
DRIVE = ROOT / "drive" / "C"
APP = DRIVE / BOX
READER = "IlimLibraryTrial.exe"
SANDBOX = Path("C:/Program Files/Sandboxie-Plus/Start.exe")
INSTALLER = Path.home() / "Desktop" / "IslamArsiviKutuphanesi-1.0.6-x64.exe"
INSTALLER_SHA = "a4efeb38d842ee0e9e2e438d22d9880d90fa6b19a046022fdbd39ec7df504640"
READER_SHA = "a7802856005b16af42bfc99d8accf845ba7a8079a2321c7404a89ab2f1f76c01"
LOCK = threading.Lock()
_last_start = 0
DESK = LOCAL / "okuma-masasi/IlimOkumaMasasi.exe"
_desk = None


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def configured():
    if os.name != "nt" or not SANDBOX.is_file():
        return False
    try:
        text = Path("C:/Windows/Sandboxie.ini").read_text(encoding="utf-16")
        block = text.split(f"[{BOX}]\n", 1)[1].split("\n[", 1)[0].splitlines()
        return all(key in block for key in [
            "Enabled=y", "UseSecurityMode=y", "UsePrivacyMode=y", "DropAdminRights=y",
            "BlockNetworkFiles=y", "FileRootPath=" + str(ROOT),
        ])
    except (OSError, UnicodeError, IndexError):
        return False


def available():
    return configured() and (APP / READER).is_file() and (APP / "resources/app.asar").is_file()


def open_desk(port):
    global _desk
    with LOCK:
        if not DESK.is_file() or os.name != "nt" or not port:
            raise ArchiveError("Windows okuma masası kurulu değil.", 503)
        if _desk is not None and _desk.poll() is None:
            return {"running": True}
        try:
            _desk = subprocess.Popen([str(DESK), str(int(port))], cwd=DESK.parent, shell=False)
        except OSError as exc:
            raise ArchiveError("Okuma masası başlatılamadı.", 503) from exc
        return {"running": False}


def inbox():
    """Only read explicitly exported .md documents in the reader's virtual desktop."""
    folder = ROOT / "user/current/Desktop"
    if not configured() or not folder.is_dir() or folder.resolve() != folder.absolute():
        return
    for path in folder.glob("*.md"):
        try:
            if (not path.is_file() or path.is_symlink() or path.resolve().parent != folder
                    or path.stat().st_nlink != 1 or path.stat().st_size > 400_000):
                continue
            with path.open("rb") as stream:
                raw = stream.read(400_001)
            if len(raw) > 400_000:
                continue
            text = raw.decode("utf-8")
            if len(text) <= 100_000:
                yield {"name": path.name, "key": hashlib.sha256(raw).hexdigest(), "markdown": text}
        except (OSError, UnicodeError):
            continue


def launch():
    global _last_start
    with LOCK:
        if not available():
            raise ArchiveError("Yalıtılmış okuyucu hazır değil. Web kataloğunu kullanabilirsiniz.", 503)
        if time.monotonic() - _last_start < 6:
            raise ArchiveError("Okuyucu için açılış isteği zaten gönderildi.", 429)
        try:
            if digest(APP / READER) != READER_SHA or digest(APP / "resources/app.asar") != ASAR_SHA256:
                raise ArchiveError("Okuyucu dosyaları kayıtlı 1.0.6 sürümüyle eşleşmiyor.", 409)
            process = subprocess.Popen(
                [str(SANDBOX), f"/box:{BOX}", "/silent", f"C:\\{BOX}\\{READER}"],
                cwd=SANDBOX.parent, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, shell=False,
            )
            _last_start = time.monotonic()
            try:
                if process.wait(timeout=2):
                    raise ArchiveError("Sandboxie okuyucuyu başlatamadı.", 503)
            except subprocess.TimeoutExpired:
                pass
        except OSError as exc:
            raise ArchiveError("Yalıtılmış okuyucu açılamadı.", 503) from exc
        return {"requested": True}


def prepare():
    """Local CLI only. Recreate the reader after temporary sandbox storage is cleared."""
    if not configured() or APP.exists() or digest(INSTALLER) != INSTALLER_SHA:
        raise SystemExit("Yalıtım ayarları, boş hedef veya 1.0.6 kurulum paketi doğrulanamadı.")
    tool = "C:/Program Files/7-Zip/7z.exe"
    with tempfile.TemporaryDirectory() as tmp:
        payload, stage = Path(tmp) / "app-64.7z", Path(tmp) / "reader"
        with payload.open("wb") as stream:
            subprocess.run([tool, "e", "-so", INSTALLER, "$PLUGINSDIR/app-64.7z"], stdout=stream, check=True)
        subprocess.run([tool, "x", "-o" + str(stage), payload], check=True)
        reader = stage / "İslam Arşivi Kütüphanesi.exe"
        if digest(reader) != READER_SHA or digest(stage / "resources/app.asar") != ASAR_SHA256:
            raise SystemExit("Okuyucu doğrulanamadı.")
        reader.rename(stage / READER)
        DRIVE.mkdir(parents=True, exist_ok=True)
        stage.rename(APP)


if __name__ == "__main__":
    prepare()
