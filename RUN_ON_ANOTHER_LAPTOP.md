# Run SQL Hero on another laptop

SQL Hero needs only **Python 3.8+**. There are no pip packages, no database server and no internet (sql.js and marked are vendored in `site/vendor/`).

## 1. Get the project onto the laptop

Pick one:

| Method | Steps |
|---|---|
| **Git** (after you push) | `git clone https://github.com/<you>/<repo>.git && cd <repo>` |
| **Zip / USB / AirDrop** | Zip the whole `int_prep` folder, copy it, unzip it. |
| **Cloud drive** | Copy the folder from Drive/OneDrive/Dropbox. |

Copy the whole folder. Required: `serve.py`, `build_site.py`, `build_topics.py`, `setup_db.py`, `questions*.py`, `qa.py`, `glossary.py`, `topics/`, `site/`.
You can skip `__pycache__/` and `practice.db` (they are regenerated).

## 2. Check Python

**macOS / Linux**
```bash
python3 --version      # needs 3.8 or newer
```
If missing: macOS `brew install python` (or python.org), Ubuntu `sudo apt install python3`.

**Windows (PowerShell)**
```powershell
py --version
```
If missing: install from https://www.python.org/downloads/ and tick **"Add Python to PATH"**.

## 3. Start the server

**macOS / Linux**
```bash
cd int_prep
python3 serve.py
```

**Windows**
```powershell
cd int_prep
py serve.py
```

On every start it rebuilds `seed.sql` and `data.json`, creates all tables and loads fresh data, then prints:

```
SQL Hero running at http://localhost:8000
On your phone (same Wi-Fi): http://192.168.x.x:8000
```

The browser opens automatically. If not, open the URL yourself.

Use another port if 8000 is busy:
```bash
python3 serve.py 8080
```

## 4. Stop the server

Press **Ctrl+C** in the terminal. To stop a background run:
```bash
lsof -ti tcp:8000      # macOS/Linux: prints the PID
kill <PID>
```
Windows: `netstat -ano | findstr :8000` then `taskkill /PID <PID> /F`.

## 5. Open on your phone (same Wi-Fi)

1. Run the server on the laptop.
2. Open the `On your phone` URL printed in the terminal.
3. If it does not load, allow Python through the firewall:
   - **Windows:** accept the "Windows Defender Firewall" prompt, or allow Python for Private networks.
   - **macOS:** System Settings -> Network -> Firewall -> allow incoming for Python.
4. Corporate/guest Wi-Fi often isolates devices. Use a home network or a phone hotspot.

## 6. Optional: regenerate the study files

```bash
python3 build_topics.py    # rewrites topics/*.md (theory, terminology, practice, Q&A)
python3 build_site.py      # rebuilds site/seed.sql and site/data.json
python3 practice.py        # command-line practice mode (uses practice.db)
```
Run these after editing `questions*.py`, `qa.py`, `glossary.py` or `setup_db.py` (`serve.py` already runs `build_site.py`).

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| Blank page / "Failed to load" | Open via `http://`, never by double-clicking `index.html` (`file://` blocks the WASM file). |
| `command not found: python3` | Use `python` or `py`, or install Python. |
| `Address already in use` | Run `python3 serve.py 8081`, or stop the other process. |
| Old content after an update | Hard refresh: Ctrl+Shift+R (Cmd+Shift+R on macOS). |
| Progress missing on the new laptop | Progress (solved ticks, drafts) is stored in each browser's localStorage and is not copied between laptops or browsers. |
| Phone cannot connect | Same Wi-Fi, firewall allowed, use the LAN IP (not `localhost`). |

## 8. No laptop at all? Host it free

See `DEPLOY.md` to publish on GitHub Pages and open it from any device by URL.
