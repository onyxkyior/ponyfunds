# Set up Pony Funds on your own computer

About 20 minutes the first time, mostly downloads. After that, starting the app is one
command. These steps are written for **Windows with VS Code**. Mac steps are at the end.

You need three things: **MySQL** (the database), **Python** (runs the app), and this
folder. VS Code is just the place where you open the folder and type two commands.

---

## Step 1. Install Python (5 minutes)

1. Go to <https://www.python.org/downloads/> and download **Python 3.12** (any 3.11 or newer works).
2. Run the installer. On the first screen, **tick "Add python.exe to PATH"**, then click *Install Now*.
3. Check it: in VS Code open *Terminal → New Terminal* and type `py --version`.
   You should see `Python 3.12...`.

## Step 2. Install MySQL (10 minutes)

1. Go to <https://dev.mysql.com/downloads/mysql/>, pick **Microsoft Windows**, and download
   the **MSI Installer** for **MySQL 8.4 LTS** (8.0 or newer works). You can click
   *No thanks, just start my download* to skip making an Oracle account.
2. Run it and choose the **Typical** setup. When it finishes, keep *Run MySQL Configurator*
   ticked. In the configurator keep the defaults (port **3306**, "Configure MySQL Server as
   a Windows Service", start at system startup).
3. When it asks for a **root password**, type one and write it down. You will type it once
   in Step 4. You do not need to add other users.
4. Click *Next / Execute* until it finishes. MySQL now runs in the background every time
   Windows starts.

> Already have MySQL from another class? Skip this step. You only need its root password.
> If you've forgotten it, the simplest fix is to uninstall MySQL and do this step again.

## Step 3. Open the folder in VS Code

1. Unzip `ponyfunds.zip` somewhere easy, like `Documents\ponyfunds`.
2. In VS Code: *File → Open Folder...* → pick the `ponyfunds` folder. If asked "Do you trust
   the authors?", click *Yes*.
3. Open the built-in terminal: *Terminal → New Terminal*. It opens already inside the folder.

## Step 4. Run the one-time setup (one command)

In the VS Code terminal type:

```
.\setup_windows.bat
```

It will:

1. make a private Python folder (`.venv`) and install the libraries (a few minutes the first time)
2. ask for the **MySQL server address, port, and admin user**: just press **Enter** three times to keep `localhost`, `3306`, `root`
3. ask for your **MySQL root password** (from Step 2; the letters don't show while you type)
4. ask for an **Anthropic API key**: press **Enter** to skip if you don't have one yet
5. create the `ponyfunds` database, its tables, triggers and view, load the 39 real
   records from the team's research sheet, and create the demo logins below

At the end it prints a short summary. If you run it again later, it asks you to type
`YES` before it erases and rebuilds the database.

## Step 5. Start the app (every time)

```
.\start_windows.bat
```

Your browser opens <http://localhost:8501>. If it doesn't, copy that address into a browser.
To stop the app, click in the terminal and press **Ctrl + C**.

You can also double-click `setup_windows.bat` and `start_windows.bat` in File Explorer
instead of typing them.

## Demo logins (local demo only)

| Login | Who | Password |
|---|---|---|
| `jessica` | admin | `PonyFunds-Demo-2026` |
| `raissa` | admin | `PonyFunds-Demo-2026` |
| `maya` | demo student (continuing Cox MSBA) | `PonyFunds-Demo-2026` |

This password is only for the demo database on your own laptop, and it is written here
on purpose so the instructor can sign in. It is **not** stored in the zip's settings file.
To use a different one, set it before setup: `set PONY_DEMO_PASSWORD=YourOwnPassword`
then run `.\setup_windows.bat`.

Sixteen more fictional students (`demo.student01` ... `demo.student16`) exist so the
Insights page has activity to count. The demo students are fictional; every listing is a real
SMU record from the team's research sheet, with its official source link.

## Turn on the two AI features (optional)

*Ask the Catalog* and the *Knowledge Assistant* use Claude. Without a key, everything else
works, Ask the Catalog still answers its example questions with pre-written SQL (clearly
labeled), and the assistant still finds matching listings and guide passages.

To add a key later:

1. Get one at <https://console.anthropic.com/> (*API Keys → Create Key*).
2. In VS Code open `.streamlit/secrets.toml` (the file setup created).
3. Find the `[llm]` section and paste the key between the quotes:
   ```
   [llm]
   anthropic_api_key = "sk-ant-...your key..."
   ```
4. Save the file, stop the app (Ctrl + C) and run `.\start_windows.bat` again.

Or, instead of the file, set it as an environment variable before starting the app
(Windows PowerShell: `$env:ANTHROPIC_API_KEY = "sk-ant-..."`; Mac: `export ANTHROPIC_API_KEY=sk-ant-...`).
Either way the key stays on the server: the app reads it in Python and never sends it to the browser.

Never put the key in any other file, and never share `secrets.toml`. The submission zip
does not include it.

## Reset the demo before you present

Sign in as `jessica` → *Admin* → *Demo SQL* → **Rehearsal tools** → tick the box →
*Reset demo data*. That reloads the 39 records from the team's research sheet
(`data/pony_funds_smu_seed.csv`) and the 17 demo students in a few seconds, with no duplicates. Admin logins stay as they are. Running `.\setup_windows.bat` again does a full
rebuild.

## Look inside the database with VS Code (optional, like HW2)

1. In VS Code's Extensions panel install **SQLTools** and **SQLTools MySQL/MariaDB Driver**.
2. SQLTools icon → *Add New Connection* → MySQL. Server `localhost`, port `3306`,
   database `ponyfunds`, username `root`, your root password.
3. Open a new SQL file and try, for example:
   ```sql
   SELECT title, award_amount, deadline FROM scholarships ORDER BY deadline LIMIT 10;
   SELECT * FROM listing_changes ORDER BY changed_at DESC;   -- filled by triggers
   SELECT * FROM v_listing_engagement ORDER BY saves DESC;    -- the saved view
   ```
   `sql/queries.sql` has every query the app runs.

## If something goes wrong

| What you see | What to do |
|---|---|
| `Python 3.11 or newer was not found` | Do Step 1 again and tick "Add python.exe to PATH". Close and reopen VS Code. |
| `Access denied for user 'root'` | The root password was mistyped. Run `.\setup_windows.bat` again. |
| `Can't connect to MySQL server` | MySQL isn't running. Press the Windows key, type **Services**, find the one named **MySQL84** or **MySQL80**, click *Start*. |
| `running scripts is disabled on this system` | You're in PowerShell with scripts blocked. Type `cmd` and press Enter, then run the command again. |
| The page says it can't reach the database | Run `.\setup_windows.bat` again (it rewrites the settings file). |
| Port 8501 is busy | Another copy of the app is running. Close that terminal, or use the address it printed (for example 8502). |
| Signed out after refreshing the page | Sign in again and wait for "Signing you in..." to finish before clicking. |

---

## Mac

1. **Python:** download Python 3.12 from <https://www.python.org/downloads/> and install it.
2. **MySQL:** download the macOS DMG from <https://dev.mysql.com/downloads/mysql/>, install it,
   choose "Use Strong Password Encryption", set the root password and keep "Start MySQL
   Server" ticked. (With Homebrew instead: `brew install mysql && brew services start mysql`;
   the root password is then empty, so just press Enter when asked.)
3. Open the folder in VS Code, open *Terminal → New Terminal*, and run:
   ```
   ./setup_mac.command
   ./start_mac.command
   ```
   (You can also double-click them in Finder. If macOS says it can't verify the file,
   right-click → *Open*.)

Everything else (logins, API key, reset, troubleshooting) is the same as above.

## Other ways to run it

People comfortable with a terminal can do it by hand: `python -m venv .venv`,
`pip install -r requirements.txt`, `python scripts/setup_local.py`,
`streamlit run streamlit_app.py`. With [uv](https://docs.astral.sh/uv/) installed,
the setup scripts use it automatically.
