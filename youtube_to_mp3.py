#!/usr/bin/env python3
"""Download the audio track of a YouTube video as an MP3 file.

Usage:
    python youtube_to_mp3.py <youtube-link>
    python youtube_to_mp3.py <youtube-link> -o "C:\\Music" -q 320
    python youtube_to_mp3.py                (prompts for the link)

The script only runs when the link is a valid YouTube video URL, e.g.:
    https://www.youtube.com/watch?v=VIDEOID
    https://youtu.be/VIDEOID
    https://www.youtube.com/shorts/VIDEOID
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from pathlib import Path

try:
    import yt_dlp
except ImportError:
    sys.exit("yt-dlp is not installed. Run:  pip install -U yt-dlp")

# Accepts watch/shorts/live/embed URLs on youtube.com (www/m/music) and
# youtu.be short links; captures the 11-character video id.
_YOUTUBE_RE = re.compile(
    r"""^(?i:https?://)?
        (?:
            (?i:(?:www\.|m\.|music\.)?youtube\.com)/
            (?:
                watch\?(?:[^\s]*?&)?v=(?P<id_watch>[A-Za-z0-9_-]{11})
              | (?:shorts|live|embed|v)/(?P<id_path>[A-Za-z0-9_-]{11})
            )
          | (?i:youtu\.be)/(?P<id_short>[A-Za-z0-9_-]{11})
        )
        (?:[?&#/][^\s]*)?$""",
    re.VERBOSE,
)

# Pure playlist URLs (no v= video). Playlist ids (PL/OLAK5uy_/UU/...) vary in length.
_YOUTUBE_PLAYLIST_RE = re.compile(
    r"""^(?i:https?://)?
        (?i:(?:www\.|m\.|music\.)?youtube\.com)/
        playlist\?(?:[^\s]*?&)?list=(?P<list_id>[A-Za-z0-9_-]{10,})
        (?:[&#][^\s]*)?$""",
    re.VERBOSE,
)


def _clean_url(url: str) -> str:
    """Keep only printable ASCII: pasted links often carry BOMs, zero-width
    spaces, or line breaks, while real YouTube URLs are plain ASCII."""
    return "".join(ch for ch in url if 0x21 <= ord(ch) <= 0x7E).strip("\"'<>")


def extract_video_id(url: str) -> str | None:
    """Return the 11-char video id if *url* is a valid YouTube video link, else None."""
    match = _YOUTUBE_RE.match(_clean_url(url))
    if not match:
        return None
    return match.group("id_watch") or match.group("id_path") or match.group("id_short")


def parse_youtube_url(url: str) -> tuple[str, str] | None:
    """Classify a YouTube link as ("video", id) or ("playlist", id); None if invalid.

    A watch URL that also carries a &list= parameter counts as a single video;
    only dedicated /playlist?list=... URLs select the whole playlist.
    """
    video_id = extract_video_id(url)
    if video_id:
        return ("video", video_id)
    match = _YOUTUBE_PLAYLIST_RE.match(_clean_url(url))
    if match:
        return ("playlist", match.group("list_id"))
    return None


# Apps opened from Finder don't inherit the shell's PATH, so Homebrew and
# MacPorts folders have to be searched explicitly.
_MAC_TOOL_DIRS = ("/opt/homebrew/bin", "/usr/local/bin", "/opt/local/bin")


def install_hint(winget_package: str, brew_formula: str) -> str:
    """Command that installs a missing tool on this platform."""
    if sys.platform == "darwin":
        return f"brew install {brew_formula}"
    if sys.platform == "win32":
        return f"winget install -e --id {winget_package}"
    return f"your package manager ({brew_formula})"


def find_exe(exe_name: str, winget_package: str) -> Path | None:
    """Find a tool on PATH, then in Homebrew (macOS) or winget (Windows) folders."""
    exe = shutil.which(exe_name)
    if not exe and sys.platform == "darwin":
        exe = shutil.which(exe_name, path=os.pathsep.join(_MAC_TOOL_DIRS))
    if exe:
        return Path(exe)
    local_appdata = os.environ.get("LOCALAPPDATA")
    if local_appdata:
        packages = Path(local_appdata) / "Microsoft" / "WinGet" / "Packages"
        if packages.is_dir():
            hits = sorted(packages.glob(f"{winget_package}*/**/{exe_name}.exe"))
            if hits:
                return hits[-1]
    return None


# Audio formats FFmpegExtractAudio can produce for us. Quality (bitrate) only
# applies to the lossy ones; alac/flac/wav are lossless. Values are the final
# file extensions (alac lives in an .m4a container).
AUDIO_FORMATS = {"mp3": ".mp3", "m4a": ".m4a", "alac": ".m4a", "flac": ".flac", "wav": ".wav"}
LOSSY_FORMATS = ("mp3", "m4a")


def download_mp3(video_id: str, output_dir: Path, quality: str, ffmpeg_dir: str,
                 cookies_browser: str | None = None, audio_format: str = "mp3") -> Path:
    """Download the audio of *video_id* as *audio_format*. Returns the file path."""
    url = f"https://www.youtube.com/watch?v={video_id}"
    extract = {"key": "FFmpegExtractAudio", "preferredcodec": audio_format}
    if audio_format in LOSSY_FORMATS:
        extract["preferredquality"] = quality
    options = {
        # For m4a, prefer YouTube's native AAC stream so the audio is remuxed
        # untouched instead of being re-encoded.
        "format": ("bestaudio[ext=m4a]/bestaudio/best" if audio_format == "m4a"
                   else "bestaudio/best"),
        "outtmpl": str(output_dir / "%(title)s.%(ext)s"),
        "ffmpeg_location": ffmpeg_dir,
        "noplaylist": True,
        "windowsfilenames": True,
        "postprocessors": [extract],
    }
    if audio_format == "alac":
        # Work around a yt-dlp bug: ExtractAudio drops the codec table's
        # '-acodec alac' opts, so ffmpeg would encode plain AAC instead.
        options["postprocessor_args"] = {"extractaudio+ffmpeg_o": ["-acodec", "alac"]}
    # yt-dlp needs a JavaScript runtime plus its challenge-solver script (fetched
    # from yt-dlp's GitHub and cached) to solve YouTube's anti-bot challenges.
    deno = find_exe("deno", "DenoLand.Deno")
    if deno:
        options["js_runtimes"] = {"deno": {"path": str(deno)}}
        options["remote_components"] = ["ejs:github"]
    if cookies_browser:
        options["cookiesfrombrowser"] = (cookies_browser,)
    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=True)
        requested = (info or {}).get("requested_downloads") or [{}]
        filepath = requested[0].get("filepath")
        if filepath:
            return Path(filepath)
        return Path(ydl.prepare_filename(info)).with_suffix(AUDIO_FORMATS[audio_format])


def main() -> int:
    # Never crash on video titles the console encoding can't display.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass

    parser = argparse.ArgumentParser(
        description="Extract the audio of a YouTube video as MP3.",
        epilog='Example: python youtube_to_mp3.py "https://youtu.be/jNQXAC9IVRw" -q 320',
    )
    parser.add_argument("url", nargs="?", help="YouTube video link (prompted for if omitted)")
    parser.add_argument("-o", "--output-dir", default="downloads",
                        help="folder where the MP3 is saved (default: ./downloads)")
    parser.add_argument("-q", "--quality", default="192",
                        choices=["128", "160", "192", "256", "320", "0"],
                        help="bitrate in kbps for mp3/m4a, 0 = best VBR (default: 192)")
    parser.add_argument("-f", "--format", default="mp3", choices=sorted(AUDIO_FORMATS),
                        help="audio format (default: mp3); alac/flac/wav are lossless "
                             "and ignore --quality")
    parser.add_argument("-c", "--cookies-from-browser", metavar="BROWSER",
                        help="use YouTube cookies from this browser (chrome, edge, "
                             "firefox, safari, ...) if YouTube asks to confirm you're not a bot")
    args = parser.parse_args()

    url = args.url or input("Paste a YouTube link: ").strip()
    video_id = extract_video_id(url)
    if not video_id:
        print(f"Not a valid YouTube link: {url}", file=sys.stderr)
        print("Expected something like https://www.youtube.com/watch?v=VIDEOID "
              "or https://youtu.be/VIDEOID", file=sys.stderr)
        return 1

    ffmpeg = find_exe("ffmpeg", "Gyan.FFmpeg")
    if not ffmpeg:
        print(f"ffmpeg not found - install it with:  {install_hint('Gyan.FFmpeg', 'ffmpeg')}",
              file=sys.stderr)
        return 1

    output_dir = Path(args.output_dir).expanduser()
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        mp3_path = download_mp3(video_id, output_dir, args.quality, str(ffmpeg.parent),
                                args.cookies_from_browser, args.format)
    except yt_dlp.utils.DownloadError as err:
        print(f"Download failed: {err}", file=sys.stderr)
        if "not a bot" in str(err):
            print("\nTip: retry with cookies from your browser, e.g.:\n"
                  "  python youtube_to_mp3.py <link> --cookies-from-browser chrome",
                  file=sys.stderr)
        return 2

    print(f"\nSaved: {mp3_path.resolve()}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nCancelled.", file=sys.stderr)
        sys.exit(130)
