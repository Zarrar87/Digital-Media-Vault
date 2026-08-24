# MediaVault — Step-by-Step Guide

A working starter app is included in this folder. This guide explains how it's
built, how to run it, and how to turn it into a real installable desktop app.

## What's here

```
mediavault/
├── main.py              # The whole UI (Flet) — dashboard, add item, timeline, hall of fame, search
├── db.py                # SQLite storage — rarity logic, all queries
├── metadata.py           # OPTIONAL online lookups (books/movies/games) — only runs if you click "Fetch"
├── config_example.py    # Copy to config.py to add free API keys for movie/game auto-fetch
├── requirements.txt
├── mediavault.db         # Created automatically the first time you run the app
└── covers/               # Downloaded cover images land here
```

## Step 1 — Install Python

You need Python 3.10+ installed. Check with:
```bash
python3 --version
```
If missing, get it from https://python.org/downloads (tick "Add to PATH" on Windows).

## Step 2 — Set up the project on your machine

1. Copy this whole `mediavault/` folder to your computer.
2. Open a terminal inside it.
3. (Recommended) create a virtual environment so this doesn't touch your system Python:
   ```bash
   python3 -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   ```
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Step 3 — Run it

```bash
flet run main.py
```
A native window opens — that's your app, running locally, no browser needed.
Add a few items, close the window, reopen — everything is still there because
it's all saved in `mediavault.db` next to the code.

## Step 4 — (Optional) enable online auto-fetch for movies/TV/games

Book lookup works immediately (Open Library needs no key). For movies, TV, and
games:

1. Get a free TMDB key: https://www.themoviedb.org/settings/api
2. Get a free RAWG key: https://rawg.io/apidocs
3. Copy `config_example.py` to `config.py` and paste your keys in.
4. Restart the app. The "Fetch details online" button will now fill in
   title, year, genre, platform, and cover art automatically — you can still
   edit anything before saving.

If you skip this step entirely, just leave the fields blank and type
everything in by hand — the app works 100% offline either way.

## Step 5 — Turn it into an installable desktop app

Flet has a built-in packager that wraps your app into a real `.exe` (Windows),
`.app` (Mac), or Linux binary — no separate installer software needed.

```bash
pip install pyinstaller
flet pack main.py --name MediaVault --icon path/to/your_icon.ico
```

This creates a `dist/` folder containing `MediaVault.exe` (or the Mac/Linux
equivalent) — a double-clickable app with its own icon. Copy the `covers/`
folder and `mediavault.db` (if you already have data) next to the executable
so your archive travels with it.

Notes:
- On Windows, build the `.exe` *on* Windows (same for Mac/.app) — cross-building
  from a different OS doesn't work with PyInstaller.
- If Windows Defender flags the new exe on first run, that's a very common
  false positive for freshly-built PyInstaller apps, not a sign of a problem.

## Step 6 — Back up your archive

Since everything lives in `mediavault.db` + `covers/`, backing up is just
copying those two things somewhere safe (a USB drive, cloud folder, etc.).
To restore on a new machine, just drop them back next to the app.

## How the rarity system works (db.py)

```
Rating 1-4  -> Common
Rating 5-6  -> Uncommon
Rating 7    -> Rare
Rating 8    -> Epic
Rating 9    -> Mythic
Rating 10   -> Legendary
```
This is computed automatically in `rarity_for_rating()` every time you save
or edit an item — you never set it manually.

## Where to extend next

The code is deliberately split so each piece is easy to grow:

- **New card-back note field** — already supported (`notes` column); just
  add a "flip card" toggle in `build_card()` in `main.py`.
- **Streaks / stats** — extend `get_stats()` in `db.py`, display in
  `go_dashboard()`.
- **Tags/moods** — add a `tags` column in `db.py`'s `CREATE TABLE`, add a
  chip-input field in the Add Item form.
- **Rewatch tracking** — the `is_rewatch` column already exists; add a
  checkbox in the Add Item form and a filter in Search.
- **Franchise grouping** — add a `series` text column, group by it on the
  Dashboard.
- **Export/Import** — write a small script using Python's `sqlite3` and
  `shutil` to zip up `mediavault.db` + `covers/` into one file.

## Troubleshooting

- **"flet: command not found"** — make sure your virtual environment is
  activated, or use `python3 -m flet run main.py`.
- **Blank cover images** — the cover only downloads if a fetch found a
  `cover_url` and the save succeeded; check your internet connection or just
  leave items without a cover (the app shows a placeholder icon instead).
- **Window doesn't appear on Linux** — install the GTK dependencies Flet
  needs: `sudo apt install libgtk-3-0` (Ubuntu/Debian) or check Flet's docs
  for your distro.
