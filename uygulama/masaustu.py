"""İlim for Windows. Start a loopback-only app or reopen this copy's existing tab."""
import http.client
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import threading
import time

HOST = "127.0.0.1"
PORT = 8765


def request(port, path, timeout=3):
    client = http.client.HTTPConnection(HOST, port, timeout=timeout)
    try:
        client.request("GET", path)
        response = client.getresponse()
        if response.status != 200:
            raise ValueError(f"{path} · HTTP {response.status}")
        return response.read()
    finally:
        client.close()


def available_panel(port):
    try:
        page = request(port, "/").decode("utf-8")
        if "İlim · Araştırma arşivi" not in page or "/static/app.js" not in page:
            return False
        result = json.loads(request(port, "/api/usul"))
        return bool(isinstance(result, dict) and result.get("dersler") and result.get("kavramlar"))
    except (OSError, http.client.HTTPException, ValueError):
        return False


class Panel:
    def __init__(self, port):
        import uvicorn
        from uygulama.main import app
        self.socket = socket.socket()
        self.socket.bind((HOST, port))
        self.port = self.socket.getsockname()[1]
        self.server = uvicorn.Server(uvicorn.Config(app, host=HOST, port=self.port,
            loop="asyncio", http="h11", ws="none", access_log=False, log_config=None))
        self.thread = threading.Thread(target=self.server.run, kwargs={"sockets": [self.socket]}, daemon=True)
        self.thread.start()

    def close(self):
        self.server.should_exit = True
        self.thread.join(timeout=15)
        self.socket.close()


def check():
    # Exercise the frozen app with a fresh test database. No browser or real archive.
    with tempfile.TemporaryDirectory(prefix="ilim-test-") as temp:
        os.environ["ILIM_ARCHIVE_DB"] = str(Path(temp) / "test.sqlite3")
        os.environ["ILIM_ISOLATED_TEST"] = "1"
        panel = Panel(0)
        try:
            deadline = time.monotonic() + 150
            while panel.thread.is_alive() and not panel.server.started and time.monotonic() < deadline:
                time.sleep(.1)
            if not panel.server.started or not available_panel(panel.port):
                raise RuntimeError("Panel denetimi başarısız.")
            lesson = json.loads(request(panel.port, "/api/usul"))
            if len(lesson["dersler"]) != 16 or not lesson.get("dil_tetkiki"):
                raise ValueError("Dersler veya dil tetkiki eksik.")
            for path in ("/api/quran/surahs/1/ayat/7/reading", "/static/usul-tetkik.js",
                         "/api/overview", "/api/library", "/api/quran"):
                request(panel.port, path)
        finally:
            panel.close()


def start():
    import tkinter as tk
    from tkinter import messagebox
    url = f"http://{HOST}:{PORT}/"
    root = tk.Tk()
    root.title("İlim · Yerel arşiv")
    root.configure(bg="#f3f7fc")
    root.resizable(False, False)
    icon = Path(__file__).resolve().with_name("ilim.ico")
    if icon.exists():
        root.iconbitmap(str(icon))
    tk.Label(root, text="İlim", font=("Segoe UI Semibold", 22), bg="#f3f7fc",
             fg="#173e74").pack(anchor="w", padx=24, pady=(18, 0))
    status = tk.StringVar(value="Yerel arşiv hazırlanıyor…")
    tk.Label(root, textvariable=status, font=("Segoe UI", 10), bg="#f3f7fc", fg="#213552",
             width=47, anchor="w", justify="left").pack(padx=24, pady=8)
    box = tk.Frame(root, bg="#f3f7fc")
    box.pack(fill="x", padx=24, pady=(12, 22))
    panel = None

    def open_page(suffix=""):
        try:
            os.startfile(url + suffix)
        except OSError:
            messagebox.showinfo("İlim", "Tarayıcıda bu adresi açın.\n" + url + suffix)

    def close():
        root.withdraw()
        if panel:
            panel.close()
        root.destroy()

    def button(text, fn, enabled=False):
        b = tk.Button(box, text=text, command=fn, padx=12, pady=6, font=("Segoe UI", 10),
                      bg="#ffffff", fg="#164679", relief="flat", state="normal" if enabled else "disabled")
        b.pack(side="left", padx=(0, 8))
        return b

    home = button("Paneli aç", open_page)
    course = button("Dersler", lambda: open_page("#usul/ders"))
    button("Kapat", close, True)
    root.protocol("WM_DELETE_WINDOW", close)

    def ready():
        if not panel.thread.is_alive():
            messagebox.showerror("İlim", "Yerel arşiv başlatılamadı. Dosyaları ve yazma iznini kontrol edin.")
            close()
        elif not panel.server.started:
            root.after(180, ready)
        else:
            status.set("Panel açık. Bu pencereyi kapatınca sunucu durur.")
            home.configure(state="normal")
            course.configure(state="normal")
            open_page()
            root.iconify()

    def begin():
        nonlocal panel
        if available_panel(PORT):
            open_page()
            close()
            return
        try:
            panel = Panel(PORT)
        except OSError:
            messagebox.showerror("İlim", "8765 bağlantı noktası kullanımda. Başka bir uygulama açılmadı.")
            close()
            return
        except Exception as exc:
            messagebox.showerror("İlim", f"Uygulama başlatılamadı.\n{exc}")
            close()
            return
        ready()

    root.after(75, begin)
    root.mainloop()


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        try:
            check()
        except Exception:
            import traceback
            Path(tempfile.gettempdir(), "ilim-self-test.log").write_text(traceback.format_exc(), encoding="utf8")
            sys.exit(1)
    else:
        start()
