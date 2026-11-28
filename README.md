# FinanceBuddy

FinanceBuddy is an authenticated personal finance dashboard built with Python, Streamlit, Supabase PostgreSQL, Pandas, and Plotly.

The project follows Clean Architecture so the domain models, parser, categorizer, analytics, and repository can be mapped to Swift, SwiftData, and SwiftUI later without moving business logic out of the UI.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
streamlit run app.py
```

## Supabase setup and authentication

FinanceBuddy uses one Supabase project for authentication and durable PostgreSQL storage.
No Supabase secret/service-role key is used by the app. Each database request carries the
signed-in user's short-lived access token, so PostgreSQL row-level security is the final
authority for every read and write.

1. Create a Supabase project and link it with `supabase link --project-ref <project-ref>`.
2. Apply the checked-in migrations with `supabase db push --linked --skip-vault` before
   deploying this version of the app. For an existing project where the first migration
   was applied manually, verify its schema before marking it applied in migration history;
   do not run that schema migration a second time.
3. Under **Project Settings → API**, copy the project URL and publishable key. Do not use a
   secret key or legacy `service_role` key.
4. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and set the project
   URL, publishable key, and local `public_app_url`.
5. Under **Authentication → URL Configuration**, set the Site URL to the final deployed
   HTTPS app URL (for example `https://financebuddy.streamlit.app`) and allowlist that exact URL. Do not allowlist localhost in the
   production Supabase project; use a separate development project for local email-link
   testing. Keep `PUBLIC_APP_URL` identical to the allowlisted production URL.
6. Keep **Confirm email** enabled. Under **Authentication → Emails → Templates**, use
   `supabase/templates/confirm-sign-up.html` for **Confirm sign up** and
   `supabase/templates/reset-password.html` for **Reset password**. These templates offer
   a one-click link and a code fallback; FinanceBuddy exchanges the one-time link token
   with Supabase, removes it from the address bar, and then opens the dashboard or reset form.
7. Configure the existing SendGrid account under **Authentication → SMTP Settings**. Use
   SendGrid host `smtp.sendgrid.net`, port `587`, username `apikey`, the SendGrid API key
   as the password, and the verified From address.

Supabase Auth provides account creation, email verification, login, logout, token refresh,
and password recovery. Session tokens live only in server-side Streamlit session state; passwords and
Supabase secret keys are never stored by FinanceBuddy.

Security boundaries implemented by the app include:

- Complete authentication gate before financial UI or data access
- Per-user transaction, budget, goal, settings, backup, and Plaid rows
- PostgreSQL row-level security based on the immutable Supabase Auth user UUID
- Explicit ownership filters in addition to database policies for defense in depth
- Encrypted Plaid access tokens and server-side public-token exchange
- CORS and cross-site request-forgery protection enabled in Streamlit
- No application password database; password hashing, recovery, verification, and optional MFA stay with Supabase Auth

The earlier local SQLite files are no longer used by the running app. Export them as a JSON
backup and restore that backup after signing in to migrate legacy activity deliberately.

```bash
python -m scripts.export_sqlite data/finance.db financebuddy-backup.json
```

After logging in with the intended Supabase account, open **Settings → Backup &
restore** and upload that JSON file. This deliberately assigns the imported rows to that
authenticated Supabase user; the migration never guesses account ownership.

## Dashboard features

A sticky menu across the top moves among Overview, Transactions, Budgets & goals, Compare,
Accounts, and Settings. Each item has an icon, and resting the pointer on it for 3 seconds
shows a one-line description of what it is for. Transactions shows how many still need a
category. On phones the menu scrolls sideways. **Add data** (connect a bank or upload a statement) and **Account**
(guide, log out) sit at the top right. Each view keeps its place after saving.

Light and dark themes are both built in. The app follows the device setting, and anyone can
switch under **⋮ → Settings → Theme**. Charts and custom styling change with it. Blue marks
money in and good news; orange marks money out and things that need attention, so meaning
never depends on red versus green. Public Sans and Newsreader are self-hosted from
`static/fonts` (SIL Open Font License), so no third-party font service is contacted.

- Account-aware metrics for checking and credit-card statements, each compared with the matching previous period
- Transfers and credit-card payments are left out of income and spending (with a toggle under **Filters**) so card purchases are not counted twice; older card payments saved as Debt Payments can be moved with one click
- Plain-language insight cards, such as price increases, fast-growing categories, and yearly subscription cost
- Overview tabs: **Summary** (spending, income and net totals, the top five categories, five recent transactions, at most one insight or review action, and charts you pin with **Add a chart**), **Spending** (where it went, top merchants, a category explorer, what changed, when you spend, unusual expenses, and detailed tables), **Trends** (money in vs out, savings rate, fixed vs flexible, category by month, daily spending with a 7-day average), **Bills & income** (the next 30 days, schedule-aware recurring charges with price changes, next month's estimate, pay frequency and income stability), and **Balances** for connected banks (net worth and its trend, cash available, safe-to-spend before payday, credit utilization per card)
- Chart cards show a title and a one-sentence takeaway; how to read each chart sits in its ⓘ tooltip
- One filter row above Overview and Transactions: date range (this month, last month, 30 days, 3 months, year to date, 12 months, all, or custom), merchant search, and a **Filters** panel for accounts, categories, money in/out, minimum amount, tag, and transfers. Chips show what is active, with one Reset
- Transactions views show their counts (Needs a category, Pending, Possible duplicates); **Export** downloads the filtered CSV in one click
- Switchable chart styles: money in vs out as columns, lines, or net; spending by category as bars, a donut, a tile map, or a flow chart; fixed vs flexible stacked or side by side; category trend as a heat map or lines; top merchants as bars or a table. Choices are saved with the account
- **Add a chart** on Summary to pin extra charts (running total, savings rate, daily spending, cash flow, weekday, time of month, top merchants, income, and more)
- Responsive desktop tables and phone/tablet transaction cards with a direct Edit action. Editing opens a focused form, with merchant rules under **Categorize similar transactions**; single-page lists omit pagination controls
- Transactions quick views (All, Needs a category, Pending, Possible duplicates); click a row to edit its category, create a reusable merchant rule, or split it
- Monthly budgets with pace tracking (projected month-end spend and a daily allowance) and a six-month budget history
- Savings goals that show the monthly amount needed and a projected finish date based on recent net savings
- Unusual-expense review and a next-month estimate built from expected recurring charges plus typical variable spending
- Comparison of up to six statements with automatic date ordering
- Multi-account append or account-scoped replacement with import preview, duplicate detection, and confirmation; a current-session undo is available for unchanged appended rows
- Filtered CSV export plus full JSON backup and restore
- Secure Plaid Link connections with encrypted access-token storage and incremental transaction sync
- Interactive spending donut plus a zero-baseline gain/loss cash-flow chart

## Plaid setup

FinanceBuddy supports Plaid alongside statement imports. Plaid credentials and permanent access tokens are never sent to the browser. The browser receives only a short-lived Link token, and the one-time public token is exchanged in Python.

1. Create a Plaid application and copy `.env.example` to `.env`.
2. Add `PLAID_CLIENT_ID`, your **Production** secret, and `PLAID_ENV=production`. Plaid Trial uses the Production environment and real institution data; its ten-Item allowance is enforced by Plaid.
3. Set a private `PLAID_TOKEN_ENCRYPTION_KEY`. Keep this value stable when rotating Plaid secrets, because it encrypts stored access tokens.
4. Run the app and open **Accounts → Bank connections**.

For a hosted deployment, configure the same values in the host's encrypted secret settings instead of committing `.env`. Streamlit secrets are also supported with this shape:

```toml
[plaid]
client_id = "..."
secret = "..."
environment = "production"
country_codes = ["US"]
token_encryption_key = "..."
```

The current embedded Plaid Link UI does not resume an OAuth redirect after returning to
FinanceBuddy. Leave `PLAID_REDIRECT_URI` unset; OAuth-only institutions are not supported
by this release. Production access and institution availability are controlled in Plaid.

Each sync also stores Plaid's cached account balances and a daily balance snapshot, which power
the Balances tab. Synced transactions keep Plaid's merchant name, detailed category, payment
channel, location, and pending status for the Spending tab and drill-downs; statement imports
simply leave those details empty.

The first Transactions Sync response can contain no activity while Plaid prepares transaction history. Use **Sync transactions** again after Plaid finishes processing; subsequent syncs use a saved cursor and apply added, modified, and removed records without overwriting a category you corrected manually.

> Deployment note: this repository is a Streamlit/Python app, not a Next.js app. A Vercel preset that expects `next` in `package.json` will fail. Deploy it to a Streamlit-capable host, or wrap/migrate the UI to a framework Vercel supports as a persistent web app.

## Test

```bash
python -m pytest
```

Database regression checks can run in an isolated PostgreSQL WASM runtime without
connecting to a Supabase project. Node.js is needed only for this optional check:

```bash
npm install --prefix /tmp/financebuddy-sql --no-audit --no-fund @electric-sql/pglite@0.5.9
node scripts/test_database.mjs /tmp/financebuddy-sql/node_modules/@electric-sql/pglite/dist/index.js
```

This applies every migration, checks legacy split recovery, and executes rollback,
sync, token, category-rule, allocation isolation, restore reconciliation, and
statement-import checks.
It supplies a minimal Auth schema; also verify the flow in a development Supabase
project before production rollout.

## Source transactions, splits, and restore

Apply `202610130001_source_splits_and_reconciliation.sql` while the app is stopped,
then deploy the matching app version. Older app versions do not render the new
allocation table. Export a backup before the migration and retain it until rollout
verification is complete.

Splitting keeps the original bank/import transaction and saves its category
allocations separately. Bank updates refresh the source; bank removals delete its
allocations together. If an update changes the total so the allocations no longer
match, the dashboard counts the current source total once and Transactions prompts
for review. Splitting that source again replaces its allocations.

The migration recovers complete legacy split pairs, including nested splits, and
keeps a source already re-created by an earlier sync authoritative. Incomplete or
edited pairs are retained for manual review. It associates old bank transactions
with provider accounts only when the current account label matches uniquely.

New JSON backups use version 3 (see the rollout section below) and contain canonical transactions, allocations, and
provider item/account IDs. Version 1 backups still import, recovering complete split
pairs. Settings, credentials, and bank connections remain excluded.

Restore, full replacement, and connected-account removal reset affected
bank cursors and require reconciliation. Use **Accounts → Bank connections → Sync
transactions** after restore. The sync waits for Plaid's complete historical pull,
fetches all available pages, then atomically updates bank rows, removes stale rows
for that item, preserves surviving allocations/categories, and saves the new cursor.
Statement imports and other bank items are not pruned. A generation check rejects
syncs started before the restore, even when both cursors were empty.

Plaid may still be preparing history, in which case restored data and the reset
cursor remain intact and the UI asks you to sync again. Readiness uses
[`transactions_update_status` in Plaid's API](https://plaid.com/docs/api/products/transactions/).
An older backup with unmapped bank rows cannot be restored over active connections
when account matching is ambiguous: sync those connections first, or reconcile the
legacy account identities in a development copy before retrying. Disconnected
historical records with explicit provider IDs remain portable.

## Statement identity and format choices

Apply `202610130002_statement_import_identity.sql` after the split/reconciliation
migration while the app is stopped, then deploy the matching code. This adds import
row history and changes the append RPC. Existing transactions keep their IDs,
categories, amounts, and allocations; the migration does not reinterpret old files.

New statement IDs identify a file, account/format interpretation, and source row.
Two identical legitimate purchases in one file therefore get different IDs.
Retrying or renaming that same file does not add extra rows. Import history survives
JSON backup/restore and records matches to existing bank or legacy transactions.

Append consumes each matching saved occurrence once. For example, importing three
identical purchases when two are already saved adds one. Matching requires the same
date, amount, description, account name, and account type; surrounding ASCII spaces
and ASCII letter case are ignored consistently in Python and SQL. A bank transaction
reference takes precedence. Different references can represent genuinely different
purchases; conflicting details for an existing reference stop the append.

The preview marks rows as **New purchase**, **Already saved**, or **Matched bank
transaction**. When identical rows in another file are genuinely separate purchases,
select **Keep matching rows as separate purchases**. File/row and bank-reference
identities still prevent retries from creating duplicates. If Reference contains
shared labels such as ACH rather than transaction IDs, turn off **Use bank
transaction references** before reviewing the import.

Exact matching also works when statements are imported before a bank is connected:
sync transfers categories, allocations, and import aliases to the provider record,
so spending stays counted once. Rows explicitly kept separate are excluded from
this reconciliation. Non-exact merchant/date/account matches need review; matching
does not guess that two different descriptions or account labels are one purchase.
Use Append for connected accounts. Replacing their history with a statement is
blocked until the bank is disconnected, to prevent a later sync recreating it beside
the statement rows.

For **Debit/Credit columns**, direction comes from the columns, even when an Amount
column is also present. Descriptions such as PAYMENT, REFUND, and CREDIT never change
the sign. Rows with both nonzero Debit and Credit reject the file for review.
For a **single Amount column**, checking defaults to money out being negative;
credit cards require an explicit choice between money out being negative or positive.
For example, a card export with positive purchases and negative payments uses
**Money out is positive**. The same controls apply to comparison files and PDFs.

Select month/day or day/month dates and `1,234.56` or `1.234,56` numbers. ISO dates
remain supported. A year can be supplied for yearless dates. PDFs infer a year only
from clear statement header information, not transaction amounts; a dated statement
period can resolve December/January rollover. Ambiguous yearless dates require a
year choice or a source with complete dates. Malformed grouping/decimal separators are rejected instead of
being stripped into different amounts. The optional statement-total check compares
parsed money in minus money out with the declared movement total, not the closing
balance. A mismatch prevents import. Correct older ambiguous imports by reviewing
their source and deliberately replacing an unconnected account after backup;
their stored signs/dates are not silently changed.

Append commits occurrence matching, inserted rows, and import history in one
transaction and returns the exact newly inserted rows for undo. Undo refuses changed
rows or splits. A later bank reconciliation changes their source identity, so an
older undo snapshot is also refused. PDF processing starts a fresh interpreter,
retains the existing timeout and Linux resource limits, and passes format options
through stdin without importing the Streamlit UI.

## Production deployment

FinanceBuddy is deployed on the free tier of Streamlit Community Cloud, which runs `app.py`
straight from GitHub, installs `requirements.txt`, and redeploys on every push. The app is
stateless: all durable state lives in Supabase. See
[`docs/STREAMLIT_CLOUD_DEPLOY.md`](docs/STREAMLIT_CLOUD_DEPLOY.md) for the full walkthrough.

Apply every migration in `supabase/migrations` before deploying a new app version. The
`202609240001_spending_insights.sql` migration adds the optional transaction detail columns,
account balances, and the `account_balances` history table that the Balances tab reads.

1. At <https://share.streamlit.io>, create an app from this repository with branch `main`,
   main file `app.py`, and Python 3.12 (under **Advanced settings**).
2. Paste the secrets from `docs/STREAMLIT_CLOUD_DEPLOY.md` into **Advanced settings →
   Secrets**, including `FINANCEBUDDY_ENV = "production"` at the top. `public_app_url`
   must be the exact `https://<name>.streamlit.app` URL. The app will intentionally refuse
   to start until that value is valid.
3. Set the Plaid `client_id` and `secret`, and a private `token_encryption_key`. Keep that
   value stable: rotating it makes existing encrypted bank tokens unreadable. When moving
   from another host, copy the existing key rather than generating a new one.
4. Keep the Plaid `environment = "production"`; use the Production secret supplied for the Plaid Trial.
   Leave `redirect_uri` unset until the OAuth return flow is implemented. Set
   `webhook_url` only if you run a separate HTTPS webhook receiver for automatic
   Transactions updates; Link tokens will register it with Plaid.
5. Keep Supabase **Confirm email** enabled, configure SendGrid custom SMTP, and install
   the two email templates above before inviting real users. Review the available CAPTCHA,
   rate limits, and MFA policies for your threat model.
6. Verify login, email verification, Plaid Link, sync, disconnect, export, and restore on
   the deployed HTTPS URL. Export periodic encrypted backups; Supabase Free does not include
   automatic database backups and may pause after low activity.
7. Once this app version is deployed and Plaid connections have been tested, run the
   reviewed cleanup in `supabase/staged/drop_public_plaid_token_after_app_rollout.sql`.
   It removes the compatibility ciphertext column from the public Data API. Do not run it
   while an older app version still reads that column.

Required production settings are the Supabase `url`, `publishable_key`, and
`public_app_url`, and the Plaid `client_id`, `secret`, and `token_encryption_key`. Each can
come from Streamlit secrets or the matching environment variable (`SUPABASE_URL`,
`SUPABASE_PUBLISHABLE_KEY`, `PUBLIC_APP_URL`, `PLAID_CLIENT_ID`, `PLAID_SECRET`,
`PLAID_TOKEN_ENCRYPTION_KEY`). The app refuses to start when these are missing, Supabase or
application URLs are unsafe, or Plaid is not in Production.

To self-host instead, the included `Dockerfile` builds a non-root image whose
`scripts/start.py` assembles `.streamlit/secrets.toml` from those environment variables.

Before public launch, verify sign-up, confirmation link and code, password recovery,
cross-account isolation, Plaid Link, transaction sync, and disconnect on the deployed
HTTPS URL. The free Streamlit Community Cloud app sleeps after about 12 hours without
visitors and has an ephemeral filesystem; Supabase Free does not provide downloadable database backups. These free tiers are useful
for a pilot but do not provide always-on availability or managed backup recovery.

## CSV import behavior

The importer accepts CSV and text-based PDF statements. It detects common delimiters and encodings, extracts PDF tables or date-description-amount text rows, maps common bank header names, supports signed `Amount` or `Debit`/`Credit` columns, and refuses to commit an import when fewer than 80% of data rows are valid. Image-only/scanned PDFs are not supported yet because they require OCR.

Choose `Checking` or `Credit Card` and the file's sign/format conventions before importing. Explicit Debit/Credit columns determine direction; descriptions do not. The preview reports the period, parsed/skipped rows, and save action for each displayed row. Append matches saved occurrences while preserving legitimate repeated purchases. Undo removes only newly inserted unchanged rows. Replacement is limited to an unconnected owned account and is not undoable; download a backup first.

The dashboard includes expanded categories, accessible cash-flow and category charts, a category share table, and an optional monthly category heatmap. Comparison statements are sorted automatically by their detected transaction dates.

Transaction IDs for new statement rows come from file/row identity. Content matching is separate from identity, so re-imports stay idempotent without collapsing repeated purchases.


## Money, account identity, recovery, and bounded queries

The remaining architecture findings are implemented by migrations
`202610130003_money_accounts_and_provenance.sql`,
`202610130004_recoverable_operations_and_backups.sql`, and
`202610130005_transaction_queries.sql`, applied in that order after the previous
October 13 migrations while writes are stopped. The October 29 features (merchant
triage, duplicate merging, sample data, manual entries, notes and tags) add
`202610290001_operation_extensions.sql` and
`202610290002_annotations_and_manual_transactions.sql`; see
`docs/DATA_MIGRATION_ROLLOUT.md`.

FinanceBuddy now enforces USD and exact cents, stores stable owned account IDs and
category provenance, transfers pending transaction annotations to posted records,
and records durable results for logical writes. Recent import receipts can be
recovered after a session ends; undo rejects edited, newly claimed, or restored
rows. Disconnect persists its removal choice and supports recovery after a failed
provider/database response.

Version 3 exports a consistent snapshot of transactions/allocations, import
mappings, accounts, budgets, goals, rules, settings, and retained USD balance
history. It excludes credentials and enforces the same limits as restore. Older
portable formats remain readable. Transaction pages use server filters and keyset
pagination; exports are prepared explicitly, Overview renders the selected view,
and recurring/Plan analysis uses a bounded history window. Choosing All time still
loads the requested detailed history. Repository Protocols and application services
keep processing policy outside Streamlit.

**Follow [the migration rollout guide](docs/DATA_MIGRATION_ROLLOUT.md)** for money
preflight/reconciliation, complete database backup and rollback requirements,
matching/provenance policy, local benchmark results, and deployment verification.
No live Supabase migration is performed by these source changes.
