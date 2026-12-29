#!/usr/bin/env python3
"""Raptor YouTube to MP3 — build an iPod/iTunes music library from YouTube.

Downloads the audio of a YouTube video or a whole playlist as MP3, M4A/AAC,
ALAC (Apple Lossless), FLAC, or WAV, with embedded tags and square album art.

Run directly:
    python youtube_to_mp3_gui.py

Build the standalone app (see BUILDING.txt):
    Windows:  pyinstaller --noconfirm --clean Raptor.spec   (then raptor.iss)
    macOS:    ./build_mac.sh

Hidden test mode (used to verify builds):
    Raptor.exe --selftest <url> <result-json-file> [codec] [playlist-items]
"""

from __future__ import annotations

import json
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

import yt_dlp
from yt_dlp.utils import DownloadCancelled

from youtube_to_mp3 import find_exe, install_hint, parse_youtube_url

APP_NAME = "Raptor YouTube to MP3"
IS_MAC = sys.platform == "darwin"
IS_WINDOWS = sys.platform == "win32"

# label -> FFmpegExtractAudio codec + whether the bitrate setting applies.
FORMATS = {
    "MP3 — plays everywhere": {"codec": "mp3", "lossy": True, "ext": ".mp3"},
    "M4A / AAC — iPod & iTunes": {"codec": "m4a", "lossy": True, "ext": ".m4a"},
    "ALAC — Apple Lossless (iPod & iTunes)": {"codec": "alac", "lossy": False, "ext": ".m4a"},
    "FLAC — lossless": {"codec": "flac", "lossy": False, "ext": ".flac"},
    "WAV — uncompressed": {"codec": "wav", "lossy": False, "ext": ".wav"},
}
DEFAULT_FORMAT = "MP3 — plays everywhere"

QUALITIES = {
    "320 kbps": "320",
    "256 kbps": "256",
    "192 kbps": "192",
    "160 kbps": "160",
    "128 kbps": "128",
    "Best (variable bitrate)": "0",
}
DEFAULT_QUALITY = "192 kbps"
BROWSERS = ["None", "chrome", "edge", "firefox", "brave", "opera", "vivaldi"]
if IS_MAC:
    BROWSERS.insert(1, "safari")

OK_COLOR = "#0a7a2a"
ERROR_COLOR = "#b00020"
INFO_COLOR = "#333333"
SUBTITLE_COLOR = "#555555"
UI_FONT, MONO_FONT, MONO_SIZE = "Segoe UI", "Consolas", 9
if IS_MAC:  # readable in both light and dark mode
    OK_COLOR, ERROR_COLOR = "#28a745", "#e5484d"
    INFO_COLOR, SUBTITLE_COLOR = "systemTextColor", "#888888"
    UI_FONT, MONO_FONT, MONO_SIZE = "Helvetica Neue", "Menlo", 11


def app_dir() -> Path:
    """Folder of the exe when frozen, else of this script."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).parent


def resource_path(name: str) -> Path:
    """Bundled data file (PyInstaller unpacks datas into _MEIPASS/_internal)."""
    return Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / name


def find_tool(exe_name: str, winget_package: str) -> Path | None:
    """Look next to the app first (bundled install), then PATH / winget."""
    filename = f"{exe_name}.exe" if IS_WINDOWS else exe_name
    # resource_path covers the macOS .app, where PyInstaller puts bundled
    # binaries in Contents/Frameworks rather than next to the executable.
    for candidate in (app_dir() / "bin" / filename,
                      app_dir() / filename,
                      resource_path("bin") / filename):
        if candidate.is_file():
            return candidate
    return find_exe(exe_name, winget_package)


def default_output_dir() -> Path:
    music = Path.home() / "Music"
    if music.is_dir():
        return music / "Raptor"
    return Path.home() / "Downloads"


def fmt_bytes(n: float) -> str:
    for unit in ("B", "KiB", "MiB", "GiB"):
        if n < 1024 or unit == "GiB":
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} GiB"


class QueueLogger:
    """Routes yt-dlp's console output into the UI thread via a queue."""

    def __init__(self, q: queue.Queue):
        self._q = q

    def debug(self, msg):
        # yt-dlp sends its normal screen output here; true debug spam is prefixed.
        if not str(msg).startswith("[debug] "):
            self._q.put(("log", str(msg)))

    def info(self, msg):
        self._q.put(("log", str(msg)))

    def warning(self, msg):
        self._q.put(("log", f"WARNING: {msg}"))

    def error(self, msg):
        self._q.put(("log", str(msg)))


class App:
    def __init__(self, root: tk.Tk, selftest: dict | None = None):
        self.root = root
        self.selftest = selftest
        self.exit_code = 0
        self.queue: queue.Queue = queue.Queue()
        self.worker: threading.Thread | None = None
        self.cancel_requested = False
        self.last_file: str | None = None
        self.tool_paths: dict[str, str | None] = {}

        root.title(APP_NAME)
        try:
            root.iconbitmap(default=str(resource_path("raptor.ico")))
        except Exception:
            pass
        root.minsize(660, 560)
        self._build_ui()
        root.after(100, self._poll_queue)

        if selftest:
            self.url_var.set(selftest["url"])
            if selftest.get("codec"):
                for label, fmt in FORMATS.items():
                    if fmt["codec"] == selftest["codec"]:
                        self.format_var.set(label)
                        break
            root.after(400, self.start_download)

    # ------------------------------------------------------------------ UI

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=12)
        main.grid(row=0, column=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main.columnconfigure(0, weight=1)

        ttk.Label(main, text=APP_NAME,
                  font=(UI_FONT, 15, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(main, text="Build your iPod / iTunes music library from YouTube — "
                             "single videos or whole playlists.",
                  foreground=SUBTITLE_COLOR).grid(row=1, column=0, sticky="w", pady=(0, 10))

        ttk.Label(main, text="YouTube link (video or playlist)").grid(
            row=2, column=0, sticky="w")
        self.url_var = tk.StringVar()
        url_entry = ttk.Entry(main, textvariable=self.url_var)
        url_entry.grid(row=3, column=0, sticky="ew", pady=(2, 8))
        url_entry.bind("<Return>", lambda _e: self.start_download())
        url_entry.focus_set()

        opts = ttk.Frame(main)
        opts.grid(row=4, column=0, sticky="ew", pady=(0, 6))
        ttk.Label(opts, text="Format").grid(row=0, column=0, sticky="w")
        self.format_var = tk.StringVar(value=DEFAULT_FORMAT)
        format_box = ttk.Combobox(opts, textvariable=self.format_var, state="readonly",
                                  values=list(FORMATS), width=36)
        format_box.grid(row=0, column=1, padx=(6, 18))
        format_box.bind("<<ComboboxSelected>>", self._on_format_change)
        ttk.Label(opts, text="Bitrate").grid(row=0, column=2, sticky="w")
        self.quality_var = tk.StringVar(value=DEFAULT_QUALITY)
        self.quality_box = ttk.Combobox(opts, textvariable=self.quality_var,
                                        state="readonly", values=list(QUALITIES),
                                        width=20)
        self.quality_box.grid(row=0, column=3, padx=(6, 0))

        opts2 = ttk.Frame(main)
        opts2.grid(row=5, column=0, sticky="ew", pady=(0, 8))
        self.art_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(opts2, text="Embed album art and tags",
                        variable=self.art_var).grid(row=0, column=0, sticky="w")
        self.artist_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(opts2, text="Name files “Artist - Title”",
                        variable=self.artist_var).grid(row=0, column=1, padx=(18, 0))
        ttk.Label(opts2, text="Browser cookies").grid(row=0, column=2, padx=(18, 0))
        self.browser_var = tk.StringVar(value="None")
        ttk.Combobox(opts2, textvariable=self.browser_var, state="readonly",
                     values=BROWSERS, width=10).grid(row=0, column=3, padx=(6, 0))

        ttk.Label(main, text="Save music to").grid(row=6, column=0, sticky="w")
        save = ttk.Frame(main)
        save.grid(row=7, column=0, sticky="ew", pady=(2, 10))
        save.columnconfigure(0, weight=1)
        self.outdir_var = tk.StringVar(value=str(default_output_dir()))
        ttk.Entry(save, textvariable=self.outdir_var).grid(row=0, column=0, sticky="ew")
        ttk.Button(save, text="Browse…", command=self._browse).grid(
            row=0, column=1, padx=(6, 0))

        buttons = ttk.Frame(main)
        buttons.grid(row=8, column=0, sticky="ew", pady=(0, 10))
        self.download_btn = ttk.Button(buttons, text="⬇  Download",
                                       command=self.start_download)
        self.download_btn.grid(row=0, column=0)
        self.cancel_btn = ttk.Button(buttons, text="Cancel", state="disabled",
                                     command=self._cancel)
        self.cancel_btn.grid(row=0, column=1, padx=(8, 0))
        self.open_btn = ttk.Button(buttons, text="Open folder", state="disabled",
                                   command=self._open_folder)
        self.open_btn.grid(row=0, column=2, padx=(8, 0))

        self.progress = ttk.Progressbar(main, mode="determinate", maximum=100)
        self.progress.grid(row=9, column=0, sticky="ew")

        self.status = ttk.Label(main, text="Ready.", foreground=INFO_COLOR,
                                wraplength=620, justify="left")
        self.status.grid(row=10, column=0, sticky="w", pady=(4, 8))

        log_frame = ttk.Frame(main)
        log_frame.grid(row=11, column=0, sticky="nsew")
        main.rowconfigure(11, weight=1)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self.log = tk.Text(log_frame, height=14, state="disabled", wrap="word",
                           bg="#14161b", fg="#d6d8dd", insertbackground="#d6d8dd",
                           font=(MONO_FONT, MONO_SIZE), relief="flat", padx=8, pady=6)
        self.log.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(log_frame, command=self.log.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.log.configure(yscrollcommand=scroll.set)

    def _on_format_change(self, _event=None):
        lossy = FORMATS[self.format_var.get()]["lossy"]
        self.quality_box.configure(state="readonly" if lossy else "disabled")

    def _browse(self):
        chosen = filedialog.askdirectory(initialdir=self.outdir_var.get() or str(Path.home()))
        if chosen:
            self.outdir_var.set(chosen)

    def _append_log(self, text: str):
        self.log.configure(state="normal")
        self.log.insert("end", text.replace("\r", "") + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _set_status(self, text: str, color: str = INFO_COLOR):
        self.status.configure(text=text, foreground=color)

    def _set_progress(self, pct: float | None):
        if pct is None:
            if str(self.progress.cget("mode")) != "indeterminate":
                self.progress.configure(mode="indeterminate")
                self.progress.start(60)
        else:
            self.progress.stop()
            self.progress.configure(mode="determinate", value=pct)

    def _set_running(self, running: bool):
        self.download_btn.configure(state="disabled" if running else "normal")
        self.cancel_btn.configure(state="normal" if running else "disabled")
        self.open_btn.configure(
            state="normal" if (not running and self.last_file) else "disabled")

    # ------------------------------------------------------------- actions

    def start_download(self):
        if self.worker and self.worker.is_alive():
            return
        parsed = parse_youtube_url(self.url_var.get())
        if not parsed:
            self._set_status("Not a valid YouTube link — expected a video "
                             "(youtube.com/watch?v=… or youtu.be/…) or a playlist "
                             "(youtube.com/playlist?list=…)", ERROR_COLOR)
            if self.selftest:
                self._finish_selftest({"status": "error", "message": "invalid link"})
            return
        kind, item_id = parsed
        ffmpeg = find_tool("ffmpeg", "Gyan.FFmpeg")
        if not ffmpeg:
            message = ("ffmpeg not found — install it with:  "
                       + install_hint("Gyan.FFmpeg", "ffmpeg"))
            self._set_status(message, ERROR_COLOR)
            if self.selftest:
                self._finish_selftest({"status": "error", "message": message})
            return
        out_dir = Path(self.outdir_var.get().strip() or default_output_dir())
        try:
            out_dir.mkdir(parents=True, exist_ok=True)
        except OSError as err:
            self._set_status(f"Cannot create output folder: {err}", ERROR_COLOR)
            return

        deno = find_tool("deno", "DenoLand.Deno")
        self.tool_paths = {"ffmpeg": str(ffmpeg), "deno": str(deno) if deno else None}
        browser = self.browser_var.get()
        fmt = FORMATS[self.format_var.get()]
        job = {
            "kind": kind,
            "id": item_id,
            "codec": fmt["codec"],
            "ext": fmt["ext"],
            "lossy": fmt["lossy"],
            "quality": QUALITIES[self.quality_var.get()],
            "embed": self.art_var.get(),
            "artist_names": self.artist_var.get(),
            "cookies": None if browser == "None" else browser,
            "out_dir": out_dir,
            "ffmpeg": ffmpeg,
            "deno": deno,
            "items": (self.selftest or {}).get("items"),
        }

        self.cancel_requested = False
        self.last_file = None
        self._set_running(True)
        self._set_progress(None)
        self._set_status("Fetching playlist…" if kind == "playlist" else "Starting…")
        if self.log.get("1.0", "end").strip():
            self._append_log("─" * 72)

        self.worker = threading.Thread(target=self._worker, args=(job,), daemon=True)
        self.worker.start()

    def _cancel(self):
        self.cancel_requested = True
        self.cancel_btn.configure(state="disabled")
        self._set_status("Cancelling…")

    def _open_folder(self):
        if not self.last_file:
            return
        path = Path(self.last_file)
        if not path.exists():
            return
        if IS_WINDOWS:
            command = ["explorer"] if path.is_dir() else ["explorer", "/select,"]
        elif IS_MAC:
            command = ["open"] if path.is_dir() else ["open", "-R"]
        else:
            command = ["xdg-open"]
            path = path if path.is_dir() else path.parent
        subprocess.Popen([*command, str(path)])

    # -------------------------------------------------- worker (background)

    def _worker(self, job: dict):
        if job["kind"] == "playlist":
            url = f"https://www.youtube.com/playlist?list={job['id']}"
        else:
            url = f"https://www.youtube.com/watch?v={job['id']}"

        name_tpl = ("%(artist,creator,uploader)s - %(track,title)s.%(ext)s"
                    if job["artist_names"] else "%(title)s.%(ext)s")
        extract = {"key": "FFmpegExtractAudio", "preferredcodec": job["codec"]}
        if job["lossy"]:
            extract["preferredquality"] = job["quality"]
        postprocessors = [extract]

        options = {
            # For m4a, prefer YouTube's native AAC stream: the audio is then
            # remuxed untouched instead of being re-encoded.
            "format": ("bestaudio[ext=m4a]/bestaudio/best" if job["codec"] == "m4a"
                       else "bestaudio/best"),
            "outtmpl": str(job["out_dir"] / name_tpl),
            "ffmpeg_location": str(job["ffmpeg"].parent),
            "noplaylist": job["kind"] == "video",
            "windowsfilenames": True,
            # Re-downloading a track (e.g. in another format that shares the same
            # extension, like ALAC vs AAC) must replace the file, not keep it.
            "overwrites": True,
            "noprogress": True,
            "logger": QueueLogger(self.queue),
            "progress_hooks": [self._progress_hook],
            "postprocessor_hooks": [self._postprocessor_hook],
            "postprocessors": postprocessors,
        }
        pp_args = {}
        if job["codec"] == "alac":
            # Work around a yt-dlp bug: ExtractAudio drops the codec table's
            # '-acodec alac' opts, so ffmpeg would encode plain AAC instead.
            pp_args["extractaudio+ffmpeg_o"] = ["-acodec", "alac"]
        if job["embed"]:
            postprocessors.append({"key": "FFmpegMetadata"})
            if job["codec"] != "wav":  # WAV has no standard cover-art support
                options["writethumbnail"] = True
                postprocessors.append({"key": "FFmpegThumbnailsConvertor",
                                       "format": "jpg", "when": "before_dl"})
                postprocessors.append({"key": "EmbedThumbnail"})
                # Center-crop YouTube's 16:9 thumbnail to a square album cover.
                pp_args["thumbnailsconvertor+ffmpeg_o"] = [
                    "-q:v", "2", "-vf", "crop='min(iw,ih)':'min(iw,ih)'"]
        if pp_args:
            options["postprocessor_args"] = pp_args
        if job["kind"] == "playlist":
            options["ignoreerrors"] = True  # skip deleted/blocked entries
        if job["items"]:
            options["playlist_items"] = job["items"]
        if job["deno"]:
            options["js_runtimes"] = {"deno": {"path": str(job["deno"])}}
            options["remote_components"] = ["ejs:github"]
        if job["cookies"]:
            options["cookiesfrombrowser"] = (job["cookies"],)

        try:
            with yt_dlp.YoutubeDL(options) as ydl:
                info = ydl.extract_info(url, download=True)
                files: list[str] = []
                if info and info.get("entries") is not None:
                    entries = [e for e in info["entries"] if e]
                else:
                    entries = [info] if info else []
                for entry in entries:
                    requested = entry.get("requested_downloads") or []
                    filepath = requested[0].get("filepath") if requested else None
                    if filepath:
                        files.append(str(Path(filepath).resolve()))
                if job["kind"] == "video" and not files and info:
                    files = [str(Path(ydl.prepare_filename(info))
                                 .with_suffix(job["ext"]).resolve())]
            if job["kind"] == "playlist":
                self.queue.put(("done_list", files, str(job["out_dir"].resolve())))
            elif files:
                self.queue.put(("done", files[0]))
            else:
                self.queue.put(("error", "Nothing was downloaded."))
        except DownloadCancelled:
            self.queue.put(("cancelled", None))
        except yt_dlp.utils.DownloadError as err:
            self.queue.put(("error", str(err)))
        except Exception as err:  # keep unexpected failures visible in the UI
            self.queue.put(("error", f"{type(err).__name__}: {err}"))

    def _progress_hook(self, d: dict):
        if self.cancel_requested:
            raise DownloadCancelled("Cancelled by user")
        info = d.get("info_dict") or {}
        idx, total_n = info.get("playlist_index"), info.get("n_entries")
        prefix = f"[{idx}/{total_n}] " if idx and total_n else ""
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            done = d.get("downloaded_bytes") or 0
            speed = d.get("speed")
            if total:
                pct = done * 100.0 / total
                text = f"{prefix}Downloading… {pct:.0f}% of {fmt_bytes(total)}"
            else:
                pct = None
                text = f"{prefix}Downloading… {fmt_bytes(done)}"
            if speed:
                text += f" at {fmt_bytes(speed)}/s"
            eta = d.get("eta")
            if eta:
                text += f", ETA {int(eta) // 60}:{int(eta) % 60:02d}"
            self.queue.put(("progress", pct, text))
        elif d.get("status") == "finished":
            self.queue.put(("progress", 100.0, f"{prefix}Download finished — converting…"))

    def _postprocessor_hook(self, d: dict):
        if d.get("status") == "started":
            name = d.get("postprocessor") or "post-processing"
            self.queue.put(("progress", None, f"Running {name}…"))

    # ----------------------------------------------------- queue -> widgets

    def _poll_queue(self):
        try:
            while True:
                item = self.queue.get_nowait()
                kind = item[0]
                if kind == "log":
                    self._append_log(item[1])
                elif kind == "progress":
                    _, pct, text = item
                    self._set_progress(pct)
                    self._set_status(text)
                elif kind == "done":
                    self.last_file = item[1]
                    self._set_progress(100.0)
                    self._append_log(f"Saved: {item[1]}")
                    self._set_status(f"Saved: {item[1]}", OK_COLOR)
                    self._set_running(False)
                    if self.selftest:
                        self._finish_selftest({"status": "ok", "file": item[1]})
                elif kind == "done_list":
                    _, files, folder = item
                    self.last_file = folder
                    self._set_progress(100.0)
                    self._append_log(f"Saved {len(files)} track(s) to {folder}")
                    if files:
                        self._set_status(f"Saved {len(files)} track(s) to {folder}",
                                         OK_COLOR)
                    else:
                        self._set_status("No tracks could be downloaded from that "
                                         "playlist.", ERROR_COLOR)
                    self._set_running(False)
                    if self.selftest:
                        self._finish_selftest(
                            {"status": "ok" if files else "error", "files": files})
                elif kind == "cancelled":
                    self._set_progress(0.0)
                    self._append_log("Cancelled by user.")
                    self._set_status("Cancelled.", ERROR_COLOR)
                    self._set_running(False)
                    if self.selftest:
                        self._finish_selftest({"status": "cancelled"})
                elif kind == "error":
                    msg = item[1]
                    self._set_progress(0.0)
                    self._set_status(msg.splitlines()[0][:200], ERROR_COLOR)
                    if "not a bot" in msg:
                        self._append_log(
                            "Tip: pick your browser under 'Browser cookies' and retry.")
                    self._set_running(False)
                    if self.selftest:
                        self._finish_selftest({"status": "error", "message": msg})
        except queue.Empty:
            pass
        self.root.after(100, self._poll_queue)

    def _finish_selftest(self, payload: dict):
        payload = {**payload, "tools": self.tool_paths}
        try:
            Path(self.selftest["out"]).write_text(
                json.dumps(payload, indent=2), encoding="utf-8")
        except OSError:
            pass
        self.exit_code = 0 if payload.get("status") == "ok" else 3
        self.root.after(300, self.root.destroy)


def main() -> int:
    try:  # crisp text on high-DPI displays
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    selftest = None
    argv = sys.argv[1:]
    if len(argv) >= 3 and argv[0] == "--selftest":
        selftest = {"url": argv[1], "out": argv[2],
                    "codec": argv[3] if len(argv) > 3 else None,
                    "items": argv[4] if len(argv) > 4 else None}

    root = tk.Tk()
    app = App(root, selftest)
    root.mainloop()
    return app.exit_code


if __name__ == "__main__":
    sys.exit(main())
