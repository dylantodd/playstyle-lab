# Steam sources and the library snapshot

[Project overview](../../README.md) · Proposed contract for v0.1.0

The first deliverable is a local report built from a player-requested import or an invented example. The report must work with no network access once the snapshot exists.

## What crosses the boundary

A platform adapter handles identity, access, requests and response parsing. Its only successful output for the analysis layer is a library snapshot. The catalog is a second, independently versioned input. Neither input requires an account identifier.

| Snapshot field | Meaning |
| --- | --- |
| `schema_version` | Integer format version. The first version is 1. |
| `synthetic` | True only for invented examples. |
| `source` | Platform name, initially `steam`. |
| `games[].source_game_id` | Platform ID as text. On Steam this is an AppID. Match using the pair of source and ID, never a title. |
| `games[].title` | Display text. Fall back to the source ID if a title is missing. Escape it in HTML. |
| `games[].minutes` | Nonnegative whole minutes or `null` for unavailable time. A reported zero is distinct from missing data. |

See the [sample snapshot](../../examples/library.json) and [separate example catalog](../../examples/catalog.json). AppID `0` is an intentionally unmatched placeholder in this sample only. The review statuses illustrate the calculation. They do not represent completed behavioral studies.

Keep a single record per source and game ID in a snapshot. Reject duplicate keys and negative times with a clear error. Do not add cumulative playtime across snapshots. A future platform with different time units must document conversion in its adapter. Keep platform totals separate until we can rule out double counting.

## Steam adapter

Use the [public Web API host](https://partner.steamgames.com/doc/webapi_overview) with an appropriate Steam Web API user key. Do not assume access to publisher-only methods. The local prototype can accept a numeric SteamID64 as text, a Steam Community profile URL, or a custom profile URL resolved through [ResolveVanityURL](https://partner.steamgames.com/doc/webapi/ISteamUser#ResolveVanityURL). A display name or login name is insufficient. A hosted version can later verify identity with [Steam OpenID](https://partner.steamgames.com/doc/features/auth). Visibility is still a separate check.

| Source | Planned use | Limit |
| --- | --- | --- |
| [GetOwnedGames](https://partner.steamgames.com/doc/webapi/IPlayerService#GetOwnedGames) | Request app information and played free games explicitly. Read the AppID, title and available lifetime minutes. | Visible records only. A hidden or ambiguous response cannot establish an empty library. |
| [GetAppList](https://partner.steamgames.com/doc/webapi/IStoreService#GetAppList) | Optional catalog lookup in later versions. | App identity alone cannot describe player behavior. Bulk downloading is unnecessary for the pilot. |
| [Store tags](https://partner.steamgames.com/doc/store/tags) | Candidate labels for a dated, attributed game catalog. | Tags overlap and change. A store feature, a genre and a player activity are separate fields. |
| [Player achievements, game schemas and global rates](https://partner.steamgames.com/doc/webapi/ISteamUserStats) | Later evidence for individual accomplishments where available. | Global percentages lack player-level co-occurrence and comparable-hours groups. |
| [O*NET database](https://www.onetcenter.org/database.html) | Later comparison to tasks and work activities, with source version and attribution. | A mapping is a hypothesis, subject to separate evaluation. |

Verify the actual response fields against one authorized import before freezing the parser. Convert a supplied lifetime value in `playtime_forever` to `minutes` without rounding. Never invent a zero for a missing field. Report an explicitly confirmed empty library separately from unavailable data, invalid credentials, lookup failure and network errors. If Steam does not reveal why data is unavailable, say so.

## Catalog and coverage

The report joins the snapshot to a catalog version using `(source, source_game_id)`. In this version, a catalog review means a human has checked the title's proposed activities against a dated source and documented what those activities can and cannot show. Only `reviewed` records count toward coverage. Unmatched and pending games still count in the denominator.

1. Keep games with positive known minutes for both coverage denominators. Count zero and unknown values separately.
2. **Time coverage** equals reviewed minutes divided by all known positive minutes.
3. **Title coverage** equals reviewed played titles divided by all known played titles.
4. If no positive time exists, display “Unavailable” for both ratios. Round only for display.
5. Show the catalog version. The same library can have different coverage after a catalog update.

For the invented example, 36,000 + 15,000 reviewed minutes out of 60,000 gives 85%. Two reviewed games out of four played gives 50%. These are descriptive statistics with different denominators.

A game tagged both strategy and simulation can appear in both category views. Never sum overlapping categories into a pie chart. If a future chart must sum to 100%, define an explicit allocation rule and include an unclassified segment.

## What stays private

Review the [Steam Web API terms](https://steamcommunity.com/dev/apiterms) before enabling live imports. Retrieve a player's data only on request. Make the purpose, storage location and retention clear. Keep the key outside source control and out of browser code, generated HTML, logs and exception messages.

For the prototype, process inputs in memory and write only an explicitly requested local report in `reports/`. Never forward account data to an AI service. Keep real snapshots, screenshots, reports, profile URLs and identifiers out of GitHub. Use the fictional examples for tests. A hosted service, research dataset and third-party distribution each require a separate review of permissions and data handling.
