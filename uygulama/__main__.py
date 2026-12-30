import argparse
from pathlib import Path

import uvicorn

from .archive import Archive, ArchiveError
from .main import app, database_path


def main():
    parser = argparse.ArgumentParser(description="İlim arşivinin yerel kontrol paneli")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--backup", type=Path, metavar="DOSYA", help="Çalışma veritabanının bir SQLite yedeğini oluşturur.")
    args = parser.parse_args()

    if args.backup:
        archive = Archive(database_path())
        if not archive.path.is_file():
            parser.error("Henüz çalışma veritabanı yok. Paneli bir defa başlatın.")
        try:
            archive.backup(args.backup)
        except ArchiveError as exc:
            parser.error(str(exc))
        print(f"SQLite yedeği doğrulandı: {args.backup.resolve()}")
        return

    # OAuth callbacks contain single-use codes. Do not put query strings in the terminal.
    uvicorn.run(app, host="127.0.0.1", port=args.port, access_log=False)


if __name__ == "__main__":
    main()
