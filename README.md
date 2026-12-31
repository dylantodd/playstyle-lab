# Playstyle Lab

**Can the games we keep coming back to help us find work we would choose to do again?**

Playstyle Lab turns a game library into a local report. See where your hours went, set aside your most-played game to compare the rest, and try a work scenario drawn from activities that several games offer.

**Developer preview · v0.1.0.dev3** · The offline demo works without a key. The Steam importer can generate a personal report. The software list and optional achievement suggestions still need live verification.

## Open a report

Use Python 3.10 or later from the repository root. The application uses only the standard library.

**Windows PowerShell**

```powershell
py -m playstyle --steam-demo --open
```

**macOS or Linux**

```sh
python3 -m playstyle --steam-demo --open
```

Switch from **Lifetime** to **Last 2 weeks**. In the [invented Steam response](examples/steam-owned-games.json), RimWorld leads on lifetime hours while 7 Days to Die leads on recent minutes. A missing value stays unknown. The two-week totals overlap lifetime hours.

Try **Set aside RimWorld**. The three leading games account for 95% of 1,000 recorded hours. Set the first game aside and the other two account for 350 of the remaining 400 hours (87.5%). The toggle also recalculates **Shared activities**. With fewer than four played games the concentration chart stays hidden.

Open **Automate routine work** under **Shared activities**. Compare a cooking threshold, a motion sensor and a factory arm. Three different games offer ways to set up a task that runs on its own. Only the player can say which choices they made or enjoyed.

Under **Which part would you replay?**, open a choice to explore a venue staffing problem. This [first experimental question](docs/methodology/game-reviews.md#one-question-across-games) appears when at least two of the leading three games have a matching example. Answers stay unscored and Playstyle saves nothing you select.

![Earlier demo showing a moonlit colony, ranked playtimes and two catalog coverage measures](docs/images/steam-demo.png)

## Use your own library

Read the [import and privacy guide](docs/steam-import.md) first. When you have a Steam Web API key, run `py -m playstyle --steam --open`. Enter your own profile URL or SteamID64 and key at the hidden prompts. Keep both out of shell arguments. Personal reports ignore the synthetic catalog.

| Option | Result |
| --- | --- |
| No output option | Terminal summary. No report file is written. |
| `--json` | Structured analysis on standard output |
| `--html` | Save a new self-contained HTML file in `reports/` |
| `--open` | Save the file and open it in your browser |

### Find activities in more games

The [starter catalog](playstyle/activities.json) contains 35 examples across 12 Steam games. Each activity needs at least two played games to appear. Games count once per activity, however long they ran. A game can support multiple activities. The report also shows what fraction of games and recorded minutes the catalog covers.

For optional help with the three largest gaps, run this command.

```powershell
py -m playstyle --steam --suggest-activities --open
```

This asks Steam for public achievement descriptions by AppID. Short English rules look for actions such as building defenses or assigning workers. Suggestions appear as drafts under **Catalog coverage**. They never affect the analysis. No player unlocks, AI service or paid API are required. See [how evidence is handled](docs/methodology/game-reviews.md#activity-catalog).

### When a utility shows up as a game

Steam can record time for a companion app while a game runs. Live imports automatically check [Steam's software list](docs/methodology/data-sources.md#steam-utilities) by AppID. The report explains each exclusion and leaves the game's own recorded minutes intact. Unrecognized apps stay in the totals. Offline reports use a short built-in list, as do live imports when the lookup fails.

To exclude another tool for one run, replace `12345` with the number after `/app/` in its Steam store URL. Repeat the option for additional tools.

```powershell
py -m playstyle --steam --exclude-steam-app 12345 --open
```

## Inspect the original example

Run `py -m playstyle` or `python3 -m playstyle` for the original offline snapshot.

The [sample library](examples/library.json) contains six titles with invented playtimes. A separate [example catalog](examples/catalog.json) marks two as reviewed. This is the actual command output.

```text
PLAYSTYLE LAB   /   Library snapshot
Synthetic library (steam)   |   Synthetic catalog example-1

Recorded time   1,000 h
Titles          6 total   4 played   1 zero   1 unknown

Most played                           Time    Share   Catalog
RimWorld                             600 h      60%   reviewed
7 Days to Die                        250 h      25%   reviewed
Factorio                             100 h      10%   pending
Sample game                           50 h       5%   unmatched

Top three       95% of recorded time (950 h)
Without RimWorld, games 2 and 3 account for 87.5% of the remaining 400 h.

GAME ACTIVITIES   /   2026.12.1
Mapped 3 of 4 games (95% of recorded time).
Automate routine work    3 games
Manage supplies          3 games
Plan infrastructure      3 games
Prepare defenses         3 games
Unmapped   Sample game (50 h)

CATALOG COVERAGE
Known playtime     85%   (850 h of 1,000 h)
Played titles      50%   (2 of 4)
Review gaps     1 pending   1 unmatched

Largest gap     Factorio (100 h)
If reviewed     95% of known playtime covered
```

**Why are the activity and review percentages different?** The activity catalog has examples for three games. The separate, optional review catalog tracks completed reviews. Reviewing two of four played titles covers half the games but 850 of the 1,000 recorded hours. Reviewing *Factorio* next would cover a further 100 hours without a single minute of new play. These figures measure catalog coverage. They cannot tell us how accurately a tool predicts career interests.

Titles with zero or unknown time stay visible in the counts. Only positive known minutes enter the coverage calculations. A pending or missing catalog entry still counts toward the denominator.

## Try another snapshot

Use `--library` and `--catalog` to choose [versioned JSON inputs](docs/methodology/data-sources.md). Paths are relative to the current directory. The example catalog is used by default only for synthetic libraries.

```powershell
py -m playstyle --library examples/library.json --catalog examples/catalog.json --json
```

For macOS and Linux, replace `py` with `python3`. The text view shows the five most-played titles and the largest gap. JSON includes every played title, integer minutes, and coverage ratios from 0 to 1. Both ratios are `null` without an applicable catalog or positive lifetime minutes. If every duration is missing, total minutes are also `null`. Invalid inputs produce an error on stderr and exit code 2.

**Experiment** · Copy the catalog to `private/catalog.json` in a new `private` folder. In that copy, change Factorio's `pending` entry to `reviewed` and give the catalog a new version. Run `py -m playstyle --catalog private/catalog.json`. Coverage should rise to 95% of hours and 75% of titles. The original examples stay unchanged.

## Test

```powershell
py -m unittest -v
```

The tests exercise the sample, incorrect inputs, missing values, cross-platform ID collisions and the command itself. The suite also checks the Steam adapter, credential handling, overlapping time windows and HTML output. [GitHub Actions](.github/workflows/tests.yml) runs the offline suite on Linux and Windows.

## Why start with games?

It started with an eight-hour session of *RimWorld*. Keeping a colony alive meant balancing workloads, managing shortages and deciding what had to change before winter. Somewhere along the way, an entire evening disappeared.

When routines work, you can turn the speed up to 3× and watch. You can also keep refining defenses or step in when disaster strikes. Designing a process, watching it hold up and handling exceptions may each be rewarding for different reasons. The [game review method](docs/methodology/game-reviews.md) turns that distinction into a question a player can answer.

## How it fits together

```mermaid
flowchart TD
    A[Sample or local JSON] --> B[Validate snapshot]
    C[Steam response or offline demo] --> B
    B --> I[Separate known utilities]
    I --> D[Analyze playtime and coverage]
    E[Activity examples and optional reviews] --> D
    D --> F[Terminal summary]
    D --> G[JSON output]
    D --> H[Local HTML report]
```

[Steam import](playstyle/steam.py) and [input validation](playstyle/inputs.py) produce a common snapshot. [Analysis](playstyle/analysis.py) matches games by platform and ID, keeping calculations independent of the data source. The [command](playstyle/__main__.py) and [HTML renderer](playstyle/report.py) consume the same summary.

## Release plan

| Target | What a player can do |
| --- | --- |
| **v0.1.0** · Library snapshot | Compare lifetime and recent play locally. Validate the live Steam path before the first release. |
| **v0.2.0** · Player profile | Explore activity labels, see why each one appears and correct it. Share only a chosen summary. |
| **v0.3.0** · Career exploration | Compare two job descriptions, identify recurring tasks and choose one work sample to try. |

The first release needs no AI service, job-board connection or research enrollment. Future career suggestions will be exploratory. A player's hours or achievements alone cannot establish professional ability.

## Project notes

- [Steam sources, the snapshot format and coverage rules](docs/methodology/data-sources.md)
- [Known limitations and the checks that address them](docs/methodology/limitations.md)
- [Four research questions and a proposed pilot](docs/research/hypotheses.md)

Use invented examples in issues, pull requests and tests. Keep account identifiers, credentials and personal reports out of version control.
