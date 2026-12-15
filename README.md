# Playstyle Lab

**Can the games we keep coming back to help us find work we would choose to do again?**

Playstyle Lab is a career exploration project built around a player's own gaming history. The first release will turn a Steam library into a private, inspectable report. Later versions will let players tell us what they actually enjoyed and compare those activities with the work described in job postings.

**Status** · Design and sample data. The Python importer and report are planned for `v0.1.0`.

## Why start with games?

It started with an eight-hour session of *RimWorld*. Keeping a colony alive meant balancing workloads, managing shortages and deciding what had to change before winter. Somewhere along the way, an entire evening disappeared.

Two people can put the same hours into that game for very different reasons. One keeps redesigning supply routes. Another follows the relationships between colonists. A useful career tool should know when to ask which one you are.

## A first report

This example uses an [invented six-game library](examples/library.json). All playtimes are fictional. Two titles have been selected for a sample catalog review.

| Game | Recorded hours | Catalog review |
| --- | ---: | --- |
| RimWorld | 600 | Reviewed |
| 7 Days to Die | 250 | Reviewed |
| Factorio | 100 | Pending |
| Sample game | 50 | Unmatched |
| Portal 2 | 0 | No recorded play |
| Sid Meier's Civilization VI | Unknown | Time unavailable |

**1,000 hours** of known playtime across **4 played games**. One title reports zero minutes and one has no usable time value.

| How much of this library can the catalog describe? | Coverage |
| --- | ---: |
| Share of known playtime in reviewed titles | 850 / 1,000 hours · **85%** |
| Share of known played titles reviewed | 2 / 4 games · **50%** |

Coverage describes the catalog. It says nothing about the accuracy of a career prediction. In this example, reviewing one more game could improve coverage without the player doing anything differently.

## How it fits together

```mermaid
flowchart TD
    A[Steam adapter] --> C[Library snapshot]
    B[Sample data] --> C
    C --> D[Playtime summary]
    E[Versioned game catalog] --> F[Coverage calculation]
    D --> F
    F --> G[Local report]
```

The adapter handles platform-specific details. The report works from the same snapshot format whether the input came from Steam or a local example. New platforms can supply their own adapters.

## Release plan

| Target | What a player can do |
| --- | --- |
| **v0.1.0** · Library snapshot | Run the sample offline or import a visible Steam library on request. Open a local report and inspect the totals, gaps and coverage. |
| **v0.2.0** · Player profile | Explore activity labels, see why each one appears and correct it. Share only a chosen summary. |
| **v0.3.0** · Career exploration | Compare two job descriptions, identify recurring tasks and choose one work sample to try. |

The first release needs no AI service, job-board connection or research enrollment. Future career suggestions will be exploratory. A player's hours or achievements alone cannot establish professional ability.

## Project notes

- [Steam sources, the snapshot format and coverage rules](docs/methodology/data-sources.md)
- [Known limitations and the checks that address them](docs/methodology/limitations.md)
- [Four research questions and a proposed pilot](docs/research/hypotheses.md)

Use invented examples in issues, pull requests and tests. Keep account identifiers, credentials and personal reports out of version control.
