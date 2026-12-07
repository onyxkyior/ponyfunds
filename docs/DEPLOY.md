> **Start with [`HOSTING.md`](../HOSTING.md)** for the step-by-step website setup. This file keeps the older
> technical notes and the round 1 upgrade steps.

# Putting Pony Funds online

The simplest free setup is **Streamlit Community Cloud** for the app plus a hosted
**MySQL** database. Plan about 30 minutes the first time.

## 1. Get a MySQL database

Any MySQL 8 host works, for example Aiven (has a free plan), Railway, Azure Database
for MySQL, or AWS RDS. Create a database named `ponyfunds` and a user for the app.
Write down the host, port, user name, and password. Most hosts require SSL; that is
what `ssl = "true"` in the secrets file is for.

## 2. Create the tables and load the sample catalog

From your own computer (with this folder and Python set up as in the README):

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # fill in the cloud database details
python scripts/init_db.py
python scripts/create_admin.py --username jessica --name "Jessica" --email <jessica's email>
python scripts/create_admin.py --username raissa  --name "Raissa"  --email <raissa's email>
```

If you prefer MySQL Workbench: run `sql/schema.sql`, then `sql/reference_data.sql`, then `sql/seed_sample.sql`.
You still need `create_admin.py` for the admin logins, because passwords must be hashed.

## Upgrading from round 1 (keeps real listings and student saves)

If your database already has the round 1 tables, upgrade it in place instead of
running `init_db.py` (which starts fresh):

1. Back it up first (in MySQL Workbench: Server > Data Export; or `mysqldump ponyfunds > backup.sql`).
2. Run `sql/migrate_v1_to_v2.sql`, then `sql/reference_data.sql`.
3. Optional: reload the fictional catalog with the new fields:
   `python scripts/import_listings.py data/sample_catalog.csv --sample --update-existing`.

What the upgrade does: adds schools, programs, and award criteria tables; copies each
listing's `official_url` into both `info_url` and `application_url`; sets each
existing listing to "Separate application", "Incoming and continuing", and
"Needs verification"; moves `eligibility_notes` into eligibility criteria; and widens
the saved-status choices. Existing listings then appear under **Manage Scholarships >
Needs review** so you can confirm the details. This was tested on MariaDB 10.11 and
MySQL 8.0 (`tests/test_migration.sh`).

## Try a short test import

Before importing real data, import the 2-row test file with the sample catalog kept:
`python scripts/import_listings.py data/test_import_short.csv --keep-samples`. Check the two
"TEST ... (delete me)" listings in Find Scholarships, then delete them in Manage Scholarships.

## 3. Put the code on GitHub

Create a GitHub repository and upload this folder. `.gitignore` keeps
`.streamlit/secrets.toml` out of it. Double-check that file is NOT in the repo.

## 4. Deploy on Streamlit Community Cloud

1. Go to share.streamlit.io and sign in with GitHub.
2. Click **Create app**, pick the repository, branch `main`, main file `streamlit_app.py`.
3. Under **Advanced settings**, choose Python 3.12 or 3.13.
4. Paste the full contents of your `secrets.toml` into the **Secrets** box.
5. Click **Deploy**. The first start takes a few minutes while packages install.

## 5. After it is live

* Open the app link while signed out: it should land on the Home page.
* Sign in as an admin and open **Demo SQL** to confirm the database is connected.
* If the page says it cannot reach its database, check the host, password, and SSL
  setting in Secrets, and that the database host allows outside connections
  (some hosts need you to allow all IP addresses, `0.0.0.0/0`, for Streamlit Cloud).

## Turning on the AI features (optional)

Both AI features (Scholarship Assistant and Ask the Catalog) use one Anthropic API key.

1. Make a key at console.anthropic.com (API keys). Add a small amount of credit; a class demo costs very little.
2. Put it in Secrets under `[llm]` as `anthropic_api_key = "..."`.
3. Optional extra lock for Ask the Catalog: open `sql/sql_chat_readonly_user.sql`, change the
   password (and the database name if yours is not `ponyfunds`), run it in MySQL Workbench as
   your admin database user, then add this to Secrets:

   ```toml
   [sql_chat]
   user = "ponyfunds_reader"
   password = "the password you chose"
   ```

   Some free hosts don't let you create extra logins. That's fine: leave `[sql_chat]` out and
   Ask the Catalog still checks each query and runs it read-only.
4. Open **Ask the Catalog** and press one of the example questions. You should see an answer,
   the SQL, and a table of rows.

## Before the class demo

* Restart the app from the Streamlit Cloud menu the morning of the demo, so it is awake.
* Have one student account and one admin account ready, and keep the preview link as a backup.
* If an API key is set, try one question in Ask the Catalog and one in the Scholarship Assistant before class.
