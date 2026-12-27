# ⭐ Star categorizer :)

Fetches **all** of a GitHub user's starred repos and sorts every one into a
single category, producing:

- **`STARS.md`** — browsable, grouped largest-first, with a table of contents
- **`stars.json`** — machine-readable (`categories` + per-repo `repos` map)

A GitHub Action re-runs it on a schedule and commits the refreshed files back,
so the lists stay current as you star more. No dependencies — Python stdlib only.

## Setup (all doable from the GitHub mobile app / web)

1. Create a new repo (e.g. `star-lists`). Public or private both work.
2. Add these files, keeping the paths exactly:
   - `categorize_stars.py`
   - `known.json`
   - `.github/workflows/categorize-stars.yml`
3. Open the repo's **Actions** tab, enable workflows if prompted, pick
   **Categorize stars**, and hit **Run workflow**.
4. It fetches your stars, writes `STARS.md` + `stars.json`, and commits them.
   After that it also runs every Monday (edit the `cron` line to change that).

That's it — no token needed for public stars; the Action uses its built-in
`GITHUB_TOKEN`. The workflow targets the repo owner's account automatically.

### Private stars / another account

Create a Personal Access Token with the **`read:user`** scope, save it as a
repo secret named **`STARS_PAT`** (Settings → Secrets and variables → Actions),
and it's picked up automatically. To categorize a *different* account's stars,
change `GITHUB_USER` in the workflow.

## Run it locally (optional)

```bash
# public stars, no token (scrapes the stars page):
python3 categorize_stars.py --user mmrmfn

# with a token (faster, no rate limits, includes private stars):
GITHUB_TOKEN=ghp_xxx python3 categorize_stars.py --user mmrmfn
```

Outputs `STARS.md` and `stars.json` in the current directory. Pass `--out-md` /
`--out-json` to change paths.

## Fixing a miscategorization

Two knobs:

- **`known.json`** — `{"owner/repo": "Exact Category Name"}`. This always wins
  over the rules. Pre-seeded with the hand-verified calls (coding agents vs.
  skills vs. infra, etc.). Add a line here whenever a repo lands in the wrong
  bucket — it's the quickest fix and it never regresses.
- **`RULES`** in `categorize_stars.py` — an ordered list of
  `(category, [keywords])`. First rule with a keyword found in
  `owner/repo + description + topics` (lowercased) wins, so **order matters**
  (specific before general). Add keywords or a whole new category here.

Anything no rule matches lands in **`Misc / Standalone`**; the script prints
that list at the end of each run so you can see what to tune.

## How it classifies

Running with a token pulls each repo's `topics` too, which sharpens matching
(e.g. an OSINT tool tagged `osint` is caught even if its description doesn't say
so). The no-token scrape path gets topics when the stars page exposes them.
Classification is deterministic keyword matching — fast, free, and transparent;
there's no model call. If you'd rather have an LLM classify the long tail, the
`classify()` function is a clean seam to drop one in.
