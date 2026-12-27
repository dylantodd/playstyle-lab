# Playstyle Lab

**Can the games we keep coming back to help us find work we would choose to do again?**

Playstyle Lab is a career exploration project built around a player's own gaming history. The first tool measures how much of a library a curated game catalog can describe. It shows where the data ends before anyone tries to draw conclusions about the player.

**Available now** · Offline Python analysis and JSON output. Steam import and a local HTML report are the next two steps toward `v0.1.0`.

## Run the example

Use Python 3.10 or later. From the repository root, run one command. The tool uses only the standard library. It works offline without installing packages, signing in or supplying API keys.

**Windows PowerShell**

```powershell
py -m playstyle
```

**macOS or Linux**

```sh
python3 -m playstyle
```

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

CATALOG COVERAGE
Known playtime     85%   (850 h of 1,000 h)
Played titles      50%   (2 of 4)
Review gaps     1 pending   1 unmatched

Largest gap     Factorio (100 h)
If reviewed     95% of known playtime covered
```

**Why two percentages?** Reviewing two of four played titles covers half the games but 850 of the 1,000 recorded hours. Reviewing *Factorio* next would cover a further 100 hours without a single minute of new play. These figures measure catalog coverage. They cannot tell us how accurately a tool predicts career interests.

Titles with zero or unknown time stay visible in the counts. Only positive known minutes enter the coverage calculations. A pending or missing catalog entry still counts toward the denominator.

## Try another snapshot

Use `--library` and `--catalog` to choose [versioned JSON inputs](docs/methodology/data-sources.md). Paths default to the two example files relative to the current directory. The command prints to the terminal and writes no report files.

```powershell
py -m playstyle --library examples/library.json --catalog examples/catalog.json --json
```

For macOS and Linux, replace `py` with `python3`. The text view shows the five most-played titles and the largest gap. JSON includes every played title, integer minutes, and coverage ratios from 0 to 1. Both ratios are `null` when no positive playtime is known. Invalid inputs produce an error on stderr and exit code 2.

**Experiment** · Copy the catalog to `private/catalog.json` in a new `private` folder. In that copy, change Factorio's `pending` entry to `reviewed` and give the catalog a new version. Run `py -m playstyle --catalog private/catalog.json`. Coverage should rise to 95% of hours and 75% of titles. The original examples stay unchanged.

## Test

```powershell
py -m unittest -v
```

The tests exercise the sample, incorrect inputs, missing values, cross-platform ID collisions and the command itself. They run offline with no third-party test runner.

## Why start with games?

It started with an eight-hour session of *RimWorld*. Keeping a colony alive meant balancing workloads, managing shortages and deciding what had to change before winter. Somewhere along the way, an entire evening disappeared.

Two people can put the same hours into that game for very different reasons. One keeps redesigning supply routes. Another follows the relationships between colonists. A useful career tool should know when to ask which one you are.

## How it fits together

```mermaid
flowchart TD
    A[Sample or local JSON] --> B[Validate snapshot]
    C[Steam import · planned] -.-> B
    B --> D[Analyze playtime and coverage]
    E[Versioned game catalog] --> D
    D --> F[Terminal summary]
    D --> G[JSON output]
    D -.-> H[Local HTML · planned]
```

[Input validation](playstyle/inputs.py) handles file formats. [Analysis](playstyle/analysis.py) matches games by platform and ID, keeping calculations independent of the data source. The [command](playstyle/__main__.py) handles display and export.

## Release plan

| Target | What a player can do |
| --- | --- |
| **v0.1.0** · Library snapshot | Analyze a library offline (available). Import from Steam and open a private HTML report (planned). |
| **v0.2.0** · Player profile | Explore activity labels, see why each one appears and correct it. Share only a chosen summary. |
| **v0.3.0** · Career exploration | Compare two job descriptions, identify recurring tasks and choose one work sample to try. |

The first release needs no AI service, job-board connection or research enrollment. Future career suggestions will be exploratory. A player's hours or achievements alone cannot establish professional ability.

## Project notes

- [Steam sources, the snapshot format and coverage rules](docs/methodology/data-sources.md)
- [Known limitations and the checks that address them](docs/methodology/limitations.md)
- [Four research questions and a proposed pilot](docs/research/hypotheses.md)

Use invented examples in issues, pull requests and tests. Keep account identifiers, credentials and personal reports out of version control.
