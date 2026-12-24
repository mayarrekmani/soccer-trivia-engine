# Put Soccer Trivia Engine online

Do the steps in order. Plan about 60 minutes. Everything here is **new and separate** from the NFL game: one new Supabase project (the database), one new Render web service (the API) and one new Vercel project (the website), all from the `soccer-trivia-engine` repository. Never reuse the NFL database, service or secrets.

You need: this project on your computer, set up with `npm run setup` (Docker, Node and Python 3.14), and your GitHub, Supabase, Render and Vercel logins. No secret on this page belongs in git, in a chat or in a screenshot.

## A. The database (Supabase)

1. In Supabase press **New project**. Name it `soccer-trivia`, make a strong database password and save it in your password manager. Pick the region you will also pick on Render. Wait until the project is ready. (If the free plan refuses a second project, see section E.)
2. Press **Connect** at the top, choose **Session pooler** and copy the connection string. Put your database password into it.
3. In the project folder, make a file `.env.supabase` with one line, `DATABASE_URL=<that string>`. Git ignores this file. Check: `git status` must not list it.
4. Open the project folder in File Explorer, click the address bar, type `powershell` and press Enter. Point this window, and only this window, at the live database:

   ```powershell
   cd backend
   $env:DATABASE_URL = ((Get-Content ..\.env.supabase) -match '^DATABASE_URL=') -replace '^DATABASE_URL=', ''
   ```

   In this window run only the commands on this page. Never run the tests here: they create and drop databases.
5. Create the tables. The second command must print `0005 (head)`:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m alembic upgrade head
   .\.venv\Scripts\python.exe -m alembic current
   ```

6. Load the data. It downloads the open dataset, takes several minutes and ends with row counts and the database size (about 31 MB):

   ```powershell
   .\.venv\Scripts\python.exe -m ingest
   ```

7. Disconnect: run `Remove-Item Env:DATABASE_URL`, then close the window.
8. Lock the tables. **Do not skip this: they hold password hashes.** In Supabase click **SQL Editor**, paste this and click **Run**:

   ```sql
   do $$ declare t text; begin
     for t in select tablename from pg_tables where schemaname = 'public' loop
       execute format('alter table public.%I enable row level security', t);
       execute format('revoke all on public.%I from anon, authenticated', t);
     end loop;
   end $$;
   ```

9. Check the lock. Run this in the same place. It must return `0`:

   ```sql
   select count(*) from pg_class c
   where c.relnamespace = 'public'::regnamespace and c.relkind = 'r'
     and (not c.relrowsecurity or has_table_privilege('anon', c.oid, 'select')
          or has_table_privilege('authenticated', c.oid, 'select'));
   ```

## B. The API (Render)

10. Make the shared secret. Run this in PowerShell in the project folder and save the result in your password manager:

    ```powershell
    backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
    ```

11. In Render press **New**, **Web Service**, connect GitHub and choose `soccer-trivia-engine`. Set:

    | Setting | Value |
    |---|---|
    | Name | `soccer-trivia-api` |
    | Branch | `main` |
    | Root directory | `backend` |
    | Runtime | Python 3 |
    | Build command | `pip install -r requirements.txt` |
    | Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
    | Instance type | Free |
    | Health check path (under Advanced) | `/health` |

12. Under **Environment Variables** add:

    | Name | Value |
    |---|---|
    | `DATABASE_URL` | The Session pooler string from step 2 |
    | `CORS_ORIGINS` | `http://localhost:3000` for now; step 18 changes it |
    | `CLIENT_IP_HEADER` | `CF-Connecting-IP` |
    | `PROXY_SECRET` | The secret from step 10 |
    | `PYTHON_VERSION` | `3.14.0` |
    | `WIKIMEDIA_CONTACT` | `https://github.com/mayarrekmani/soccer-trivia-engine` (without it no photo loads) |

    `FEATURES` is not needed: everything is on.
13. Press **Create Web Service** and wait for **Live**. Copy the service address (like `https://soccer-trivia-api.onrender.com`). Open `<that address>/health`: it must say `ok`.

## C. The website (Vercel)

14. In Vercel press **Add New**, **Project**, and import `soccer-trivia-engine`.
15. Set **Root Directory** to `frontend`. Vercel detects Next.js. Leave the build settings alone.
16. Add two **Environment Variables** for Production:

    | Name | Value |
    |---|---|
    | `NEXT_PUBLIC_API_URL` | The Render address from step 13, with no `/` at the end |
    | `PROXY_SECRET` | The same secret as on Render |

    `PROXY_SECRET` must **not** start with `NEXT_PUBLIC_`, or the secret would be sent to every browser.
17. Press **Deploy** and wait for **Ready**. Copy the site address (like `https://soccer-trivia-engine.vercel.app`).

## D. Connect them and test

18. Order matters. In Render, open **Environment**, set `CORS_ORIGINS` to the Vercel address (no `/` at the end), save, and wait for **Live**. If you ever change `NEXT_PUBLIC_API_URL` or `PROXY_SECRET` on Vercel, redeploy there too (**Deployments**, **...**, **Redeploy**).
19. Open the website. The first load can take up to a minute, because the free server sleeps.

- [ ] **Home** lists eight modes and says **Open your first pack!**. The footer shows a data date.
- [ ] **Who's That Player:** on **Easy** shows a photo with a credit line and four names.
- [ ] **Career Detective:** start a round, press **Next clue**, give up, see the player.
- [ ] **Grid:** fill one square, then **Give up**.
- [ ] **Connections:** pick a choice, see **The connection**.
- [ ] **Dream Team:** start the draft, spin, pick one player, **Give up**, see a grade.
- [ ] **Endless:** pass three times, see **Run over**.
- [ ] **Daily Challenge:** play the three rounds, reload, they stay played.
- [ ] **Milestones:** **Give up**, see the list of players.
- [ ] **Difficulty:** on **Easy** the answers are players you know.
- [ ] **Packs:** open the free Starter pack (five cards). Then answer rounds until you have 100 coins and buy a **Standard** pack: the odds were visible first and the coins drop by 100 once. A reload buys nothing.
- [ ] **Album:** your cards are stuck in; turn pages with the arrow keys; open a card and press **F**.
- [ ] **Squad:** pick cards, **Save squad**, reload, they are still there. **Download squad image** saves a PNG.
- [ ] **Account:** create a test account (your cards come with you), log out, log in, change the password, then delete it.
- [ ] **Profile:** pick a favorite club and jersey number, save, reload: they stay.
- [ ] **On a phone:** play one round over mobile data. Nothing scrolls sideways.

## E. If something goes wrong, and the limits of the free plans

- **Go back to older code:** on Vercel open an older deployment's **...** menu and choose **Instant Rollback**. On Render open **Events** and use **Rollback** on an older deploy.
- **Never run `alembic downgrade` on the live database.** It deletes accounts, scores and cards.
- **The website says it cannot reach the server:** check `<API address>/health`, then that `CORS_ORIGINS` is exactly the Vercel address.
- **Sign-up answers "too many tries" at once:** `PROXY_SECRET` differs between Render and Vercel, or Vercel was not redeployed after adding it.
- **Sleep:** a free Render service sleeps after 15 minutes without visitors and needs up to a minute to wake. Its 750 free hours a month are **shared with your NFL service** ([Render free plan](https://render.com/docs/free)). Two services that rarely sleep would run out; check **Billing** in the first month.
- **Supabase:** free plans allow a limited number of active projects (your NFL project is one), pause after about a week with little activity ([project pausing](https://supabase.com/docs/guides/platform/free-project-pausing)), allow 500 MB, and have **no automatic backups** ([pricing](https://supabase.com/pricing)). The data can be imported again; accounts, cards and coins cannot.
- **Backup:** with Docker running, do steps 4's two commands, run the line below, then step 7. The file holds password hashes, so keep it private.

  ```powershell
  docker run --rm -e DB=$env:DATABASE_URL -v "${HOME}:/out" postgres:17 sh -c 'pg_dump -n public -f /out/soccer-trivia-backup.sql $DB'
  ```

- **Request limits** are counted in the server's memory. Keep one instance.
- **Forgotten passwords:** there is no reset, because no email is stored.
- **Updating the data later:** steps 4, 6 and 7. Cards players own stay theirs.

## F. Refresh player photos and pageview fame

The photo links and fame scores are already in the repository, so a new deployment gets them in step 6 and can skip this section. Use it to refresh them. Wikimedia wants a contact in every request; the repository address is enough. Do this on your computer against the **local** database first.

20. In PowerShell in the project folder (Docker running, data loaded with `npm run ingest`):

    ```powershell
    cd backend
    $env:WIKIMEDIA_CONTACT = "https://github.com/mayarrekmani/soccer-trivia-engine"
    .\.venv\Scripts\python.exe -m photos
    .\.venv\Scripts\python.exe -m fame
    .\.venv\Scripts\python.exe -m ingest --offline
    .\.venv\Scripts\python.exe -m catalogue
    .\.venv\Scripts\python.exe -m ingest --offline
    Remove-Item Env:WIKIMEDIA_CONTACT
    ```

    `photos` takes a while. `fame` changes who counts as Easy, so `catalogue` then rebuilds the cards; if it lists problems instead, stop and keep the text.
21. Read `docs/fame-tiers.md`: the Easy list should be players you would call famous.
22. Run `npm run check`. Then commit `backend/photos/photos.csv`, `backend/fame/fame.csv`, `backend/catalogue/cards.json` and the changed files in `docs`, and push.
23. Load the live database: steps 4, 6 and 7.
24. On Render add `WIKIMEDIA_CONTACT` (the API fetches each round photo itself, so the address never names the player) and redeploy.
25. Test: **Who's That Player** on **Easy** shows a photo with a credit line and four names.
