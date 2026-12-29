# SourceForge project page — Raptor YouTube to MP3

Everything below is ready to copy-paste into the SourceForge project
admin screens. Sections map 1:1 to SourceForge fields.

---

## 1. Project name

    Raptor YouTube to MP3

Suggested URL name: `raptor-youtube-to-mp3`

---

## 2. Summary (the one-line field, shown in search results)

    Turn YouTube videos and playlists into a clean iPod / iTunes music
    library — MP3, AAC, Apple Lossless, FLAC or WAV with tags and square
    album art. Self-contained, no ads, no bundleware. Free software (GPL-3.0).

---

## 3. Full description (paste into the Description / README — markdown)

```markdown
# Raptor YouTube to MP3

**Build a real music library from YouTube — made for iPod and iTunes users.**

Most converters hand you a bare MP3 with a messy filename. Raptor gives you
*library-ready* tracks: proper title / artist / date tags, album art
center-cropped to a **square** so it looks right on an iPod screen and in
iTunes grid view, and clean "Artist - Title" filenames. Paste one video or a
whole playlist — Raptor does the rest.

## Why Raptor?

* 🎵 **iPod-first formats** — ALAC (Apple Lossless) and AAC/M4A that iPods
  and iTunes play natively, plus MP3, FLAC and WAV
* 📚 **Whole playlists in one go** — paste a playlist link, get every track,
  tagged and numbered in the log as it goes
* 🖼 **Square album art** — YouTube's 16:9 thumbnail is converted and
  center-cropped, then embedded as a proper cover
* 🏷 **Clean tags** — title, artist and year written into every file, so
  iTunes sorts your library correctly
* 📦 **100% self-contained** — FFmpeg and everything else is bundled;
  nothing to install, no admin rights needed (portable edition)
* 🚫 **No ads, no toolbars, no bundleware, no telemetry** — free software
  under the GPL-3.0, source code right here

## Output formats

| Format | Best for |
|---|---|
| MP3 (128–320 kbps or VBR) | plays on everything |
| M4A / AAC | iPod, iPhone, iTunes — uses YouTube's native AAC stream when available, so there is no quality-losing re-encode |
| ALAC — Apple Lossless | lossless listening on iPod / iTunes |
| FLAC | lossless archiving (note: stock iPods don't play FLAC — pick ALAC for iPods; FLAC is great for Rockbox and archives) |
| WAV | uncompressed audio for editing |

## iTunes tip

Set Raptor's save folder to iTunes' **"Automatically Add to iTunes"** folder
and every download lands straight in your library — art, tags and all. Sync
your iPod and you're done.

## Which download do I want?

* **Raptor-Setup.exe** — regular Windows installer: Start Menu entry,
  uninstaller, per-user install (no admin prompt)
* **Raptor-YouTube-to-MP3-portable-win64.zip** — no installation: extract
  anywhere (USB stick included) and run `Raptor.exe`
* **…-source.zip** — the GPL-3.0 source code and build instructions

## System requirements

* Windows 10 / 11, 64-bit
* ~350 MB disk space (FFmpeg and the JavaScript runtime are bundled)
* Internet connection

**SmartScreen note:** the binaries are not code-signed yet, so Windows may
warn on first run — click *More info → Run anyway*. Code signing is one of
the things donations go toward.

## Fair use

Only download content you have the right to save: your own uploads,
Creative Commons and public-domain material, or where your local law and
YouTube's Terms of Service allow it. **Support the artists you love.**

## Support the project ❤

Raptor is free and always will be. YouTube changes constantly, and every
change means an update on our side. If Raptor gave your iPod a second life,
consider a small donation — it pays for code-signing certificates and keeps
the updates coming.

## Built on the shoulders of giants

[yt-dlp](https://github.com/yt-dlp/yt-dlp) ·
[FFmpeg](https://ffmpeg.org) (build by [gyan.dev](https://www.gyan.dev/ffmpeg/builds/)) ·
[Deno](https://deno.com) · [Python](https://www.python.org) ·
[mutagen](https://github.com/quodlibet/mutagen)
```

---

## 4. Project metadata (Admin → Metadata / Categorization)

| Field | Value |
|---|---|
| License | GNU General Public License version 3.0 (GPLv3) |
| Operating System | Windows |
| Intended Audience | End Users / Desktop |
| Programming Language | Python |
| User Interface | Tk / Win32 (MS Windows) |
| Topics | Multimedia → Sound/Audio → Conversion; Sound/Audio → Players; Internet |
| Keywords | youtube to mp3, ipod, itunes, alac, apple lossless, flac, playlist downloader, album art, music library, yt-dlp gui |

---

## 5. Files to upload (Files tab)

| File | Description to enter | Settings |
|---|---|---|
| `Raptor-Setup.exe` | Windows installer (64-bit) — recommended for most users | **Set as default download for Windows** |
| `Raptor-YouTube-to-MP3-2.0.0-portable-win64.zip` | Portable edition — extract anywhere and run Raptor.exe, no installation | |
| `Raptor-YouTube-to-MP3-2.0.0-source.zip` | Source code (GPL-3.0) + build instructions | |

Create a folder per release (`/2.0.0/`) so old versions stay downloadable.

---

## 6. Screenshots (Admin → Screenshots)

| File (in this folder) | Caption |
|---|---|
| `screenshot-1-main.png` | Paste a link, pick a format and bitrate — that's it |
| `screenshot-2-done.png` | Download, conversion, tagging and album art — with the full log |

---

## 7. Donations (Admin → Community → Donate)

1. Enable the Donate feature and enter your PayPal address.
2. Optional extras that convert better: a Ko-fi / Buy Me a Coffee link at
   the end of the project description and in release announcements.

---

## 8. First news post (optional, News tab)

    Raptor YouTube to MP3 2.0 released

    First public release! Raptor turns YouTube videos and playlists into a
    clean, tagged music library for iPod and iTunes: MP3, AAC, Apple
    Lossless (ALAC), FLAC and WAV, square embedded album art, playlist
    support, and a portable edition that runs from a USB stick. Free
    software under GPL-3.0 — enjoy, and tell us what your iPod thinks.
