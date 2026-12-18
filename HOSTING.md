# Put Pony Funds online (its own website, with a real MySQL database)

**Live now (Dec 7, 2026): <https://ponyfunds-smu.streamlit.app>.** The steps below are how it was set up.

When you finish, Pony Funds has its own web address (like `https://ponyfunds-smu.streamlit.app`)
that anyone can open, with a real MySQL database behind it. Nobody has to install anything.

It uses three free services. Each one does one job:

| Service | Its job | Cost |
|---|---|---|
| **Azure for Students** (Microsoft) | Runs the MySQL database in the cloud | Free with your SMU email, no credit card |
| **GitHub** | Holds a copy of the code so the website can read it | Free |
| **Streamlit Community Cloud** | Runs the Pony Funds website itself | Free, you sign in with GitHub |

About 30 minutes in total, mostly waiting for Azure. **You never run a command.** The first time the
website opens, it builds the tables, triggers and view, and loads the listings and demo students by itself.

> **Why not a free MySQL from another company?** Aiven stopped giving out free MySQL databases in
> November 2026. Its paid "MySQL Developer" plan ($5 a month, needs a card) also works with these
> steps. See "Other database hosts" at the end.

---

## Part 1. The database (Azure for Students, about 15 minutes)

1. Go to <https://azure.microsoft.com/free/students> → **Start free**. Sign in with your
   **SMU email** and follow the student check. No credit card is asked for.
2. Open the Azure portal (<https://portal.azure.com>). In the search bar at the top, type
   **Azure Database for MySQL flexible servers** and open it. Click **+ Create**, then
   **Flexible server** (if it asks).
3. Fill in the **Basics** tab:
   * **Resource group:** click *Create new*, name it `ponyfunds`
   * **Server name:** `ponyfunds-smu` (if it's taken, add a number, like `ponyfunds-smu-5`)
   * **Region:** *Denmark East* (that is what our live server uses). Azure for Students only allows
     some regions, and MySQL refused East US, Central US, North Central US, Canada Central and Norway
     East on our subscription. If you see "not allowed" or "restricted", pick another region.
   * **MySQL version:** 8.0 (or 8.4)
   * **Workload type:** click **Dev/Test** (not *Standard* or *Enterprise*: those turn on paid extras
     and the estimate jumps to about $400 a month)
   * **Compute + storage:** click *Configure server* and check it says **Burstable, Standard_B1ms**, storage
     **20 GB**, IOPS left at the default, **Auto scale IOPS off**. Save.
   * **High availability:** leave it **off** (unticked). It alone adds about $200 a month.
   * Tick **Add firewall rule for current IP address**.
   * **Check the price box on the right before you continue:** the *Estimated total* should now be small
     (about $20 a month or less). Azure for Students pays for this from your free student credit, and it
     has no credit card on file, so it can't charge you. If the estimate is still in the hundreds, one of
     the settings above is still on.
   * **Authentication:** *MySQL authentication only*
   * **Admin username:** `ponyadmin`
   * **Password:** make a strong one and **write it down**
4. **Networking** tab:
   * Choose **Public access**
   * Tick **Allow public access from any Azure service**
   * Click **+ Add 0.0.0.0 - 255.255.255.255**. Azure warns that this allows every address.
     That's needed here because the Streamlit website doesn't have a fixed address. The
     database is still protected by your password and an encrypted connection.
5. Click **Review + create**, then **Create**. Wait about 10 minutes until it says
   *Your deployment is complete*. Click **Go to resource**.
6. On the server's **Overview** page, copy the **Server name**. It looks like
   `ponyfunds-smu.mysql.database.azure.com`. You need it in Part 3.

You don't need to create a database or any tables. Pony Funds does that by itself.

*Optional:* under **Server parameters**, search `log_bin_trust_function_creators`, set it to
**ON** and click **Save**. Then MySQL's own triggers record the change log. If you skip this,
Pony Funds records exactly the same history itself.

## Part 2. GitHub (about 5 minutes)

1. Make a free account at <https://github.com/signup> (any email works).
2. Then **either**:
   * **Easiest:** connect GitHub to Claude at <https://claude.ai/connect-github> and tell Claude
     "go ahead". Claude makes a private repository called `ponyfunds` in your account and uploads
     the code. **or**
   * **By hand:** on GitHub click **+ → New repository**, name it `ponyfunds`, choose **Private**,
     click *Create*. Then click *uploading an existing file* and drag in everything from the
     unzipped `ponyfunds` folder (not the `.venv` folder, and never `.streamlit/secrets.toml`).

## Part 3. The website (Streamlit Community Cloud, about 10 minutes)

1. Go to <https://share.streamlit.io> and click **Continue with GitHub**. Allow it to see your
   repositories (including private ones, if it asks).
2. Click **Create app** → **Deploy a public app from GitHub** (the *app* is public, the code
   can stay private).
3. Choose:
   * **Repository:** `your-github-name/ponyfunds`
   * **Branch:** `main`
   * **Main file path:** `streamlit_app.py`
   * **App URL:** something short, like `ponyfunds-smu`
4. Click **Advanced settings**. Pick **Python 3.12**. In the **Secrets** box, paste this and fill
   in the four parts in CAPITALS:

   ```toml
   [mysql]
   host = "YOUR-SERVER-NAME.mysql.database.azure.com"
   port = 3306
   user = "ponyadmin"
   password = "YOUR AZURE ADMIN PASSWORD"
   database = "ponyfunds"
   ssl = "true"

   [auth]
   cookie_name = "ponyfunds_auth"
   cookie_key = "ANY 40 OR MORE RANDOM LETTERS AND NUMBERS"

   [setup]
   auto_setup = "true"
   demo_password = "A NEW PASSWORD FOR JESSICA, RAISSA AND MAYA"

   [llm]
   gemini_api_key = ""
   model = "gemini-flash-latest"
   ```

   * `demo_password` is the password for the logins `jessica`, `raissa` (admins) and `maya`
     (student) on the website. Use at least 10 characters, and **not** the password printed in
     SETUP.md: this site is public, and anyone with the admin password can edit the catalog.
   * Have a free Gemini API key (aistudio.google.com)? Paste it between the quotes of `gemini_api_key`.
5. Click **Save**, then **Deploy**. It installs for about 3 minutes.
6. When it opens, the first visit shows *"Setting up the database for the first time"* for about a
   minute. Then the Home page appears with the listings. Done!

7. **Make it open for everyone.** New apps start private (visitors see "You do not have access").
   On share.streamlit.io open the app's **⋮ menu → Settings → Sharing** and choose **This app is
   public and searchable**, then **Save**.
8. If Streamlit says it can't see your repository, it needs permission for private repositories:
   allow it when GitHub asks.

Your website: `https://YOUR-APP-URL.streamlit.app` (ours: <https://ponyfunds-smu.streamlit.app>).
Share it with Raissa and your instructor.

## Good to know

* **Before class:** free Streamlit apps go to sleep after a few days with no visitors. Open the link
  10 minutes before you present. If it says the app is asleep, click **Yes, get this app back up**
  and wait a minute.
* **Changing a secret later** (like adding the API key): on share.streamlit.io, open your app's
  **⋮ menu → Settings → Secrets**, edit, **Save**. The app restarts by itself.
* **Speed:** the database is in Denmark, so the app keeps connections open and remembers results in memory.
  After the first visit following a restart, pages open in under a second. If you change data outside the
  app (for example with the import script), the site notices within about a minute; to see it at once,
  use **⋮ → Reboot** on share.streamlit.io.
* **Your data stays.** The database lives in Azure, so listings, saved awards and the change log
  survive restarts. The first-time setup only runs on an empty database; it never erases data.
* **Reset before a demo:** sign in as `jessica` → *Admin* → *Demo SQL* → *Reset demo data*.
* **Azure for Students** gives you free services for 12 months. When the class is over, delete the
  `ponyfunds` resource group in the Azure portal so nothing keeps running.
* **Something went wrong?** On share.streamlit.io open the app → **Manage app** (bottom right) →
  the log shows the reason. The most common one is a typo in the host or password in Secrets.

## Other database hosts

Any MySQL 8 server reachable from the internet works with the same Secrets block (change host,
user and password):

* **Aiven "MySQL Developer"** (<https://aiven.io/mysql>): $5 a month, needs a card. Create the
  service, then copy *Host*, *Port* (not 3306 there), *User* (`avnadmin`) and *Password* from its
  Overview page. Keep `ssl = "true"`.
* **Not suitable:** TiDB Cloud (MySQL-like, but no triggers or CHECK rules) and PostgreSQL-only
  services (a different database).

## What we tested

We rehearsed this setup on a cloud-style MySQL 8.0 server: binary logging on, an admin account
without special rights (so triggers were refused, like on Azure), encrypted connections required,
and an empty server with no database. The app created its database, built everything, and passed
all 45 click-through checks (`docs/e2e_round3_cloud_rehearsal.txt`). The database tests also pass
with triggers turned off (`docs/test_features_*_no_triggers.txt`). We could not test Azure,
GitHub or Streamlit Cloud themselves from here, because they need your accounts.
