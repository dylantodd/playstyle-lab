# Steam sources and the library snapshot

[Project overview](../../README.md) · Working contract for v0.1.0

The first deliverable is a local report built from a player-requested import or an invented example. The report must work with no network access once the snapshot exists.

## What crosses the boundary

A platform adapter handles identity, access, requests and response parsing. The main request produces a library snapshot. Store software IDs and public achievement descriptions are separate inputs. The activity catalog and any review catalog have independent versions. Neither input requires an account identifier.

| Snapshot field | Meaning |
| --- | --- |
| `schema_version` | Integer format version. The first version is 1. |
| `synthetic` | True only for invented examples. |
| `source` | Platform name, initially `steam`. |
| `games[].source_game_id` | Platform ID as text. On Steam this is an AppID. Match using the pair of source and ID, never a title. |
| `games[].title` | Display text. Use the source ID internally if missing. Show an untitled placeholder in reports. Escape all imported text in HTML. |
| `games[].minutes` | Nonnegative whole minutes or `null` for unavailable time. A reported zero is distinct from missing data. |
| `games[].last_played_at` | Optional UTC Unix seconds. A missing value or timestamp zero means unknown. |
| `games[].minutes_2weeks` | Optional minutes in Steam’s two-week window. Missing means unknown. A reported zero is preserved. |

See the [sample snapshot](../../examples/library.json) and [separate example catalog](../../examples/catalog.json). AppID `0` is an intentionally unmatched placeholder in this sample only. The review statuses illustrate the calculation. They do not represent completed behavioral studies.

Keep a single record per source and game ID in a snapshot. Reject duplicate keys and negative times with a clear error. Do not add cumulative playtime across snapshots. A future platform with different time units must document conversion in its adapter. Keep platform totals separate until we can rule out double counting.

## Steam adapter

Use the [public Web API host](https://partner.steamgames.com/doc/webapi_overview) with an appropriate Steam Web API user key. Do not assume access to publisher-only methods. The local prototype can accept a numeric SteamID64 as text, a Steam Community profile URL, or a custom profile URL resolved through [ResolveVanityURL](https://partner.steamgames.com/doc/webapi/ISteamUser#ResolveVanityURL). A display name or login name is insufficient. A hosted version can later verify identity with [Steam OpenID](https://partner.steamgames.com/doc/features/auth). Visibility is still a separate check.

| Source | Planned use | Limit |
| --- | --- | --- |
| [GetOwnedGames](https://partner.steamgames.com/doc/webapi/IPlayerService#GetOwnedGames) | Request app information and played free games explicitly. Read the AppID, title and available lifetime minutes. | Visible records only. A hidden or ambiguous response cannot establish an empty library. |
| [GetAppList](https://partner.steamgames.com/doc/webapi/IStoreService#GetAppList) | Request software only during live imports. Match by AppID locally. | Unlisted or misclassified apps can escape detection. |
| [Store tags](https://partner.steamgames.com/doc/store/tags) | Candidate labels for a dated, attributed game catalog. | Tags overlap and change. A store feature, a genre and a player activity are separate fields. |
| [GetSchemaForGame](https://partner.steamgames.com/doc/webapi/ISteamUserStats#GetSchemaForGame) | Optional drafts from public English objectives for up to three games. | A published objective reveals no player unlocks or preferences. |
| [O*NET database](https://www.onetcenter.org/database.html) | Later comparison to tasks and work activities, with source version and attribution. | A mapping is a hypothesis, subject to separate evaluation. |

The importer uses the [key header](https://partner.steamgames.com/doc/webapi_overview/auth) over HTTPS. Both the live path and the invented response use the same parser. An explicit count is required. Reject mismatches, redirects and duplicate records. Verify the response fields against one authorized import before freezing the parser.

The [player protocol definition](https://github.com/SteamTracking/SteamTracking/blob/master/Protobufs/steammessages_player.steamclient.proto) lists optional `rtime_last_played` and `playtime_2weeks` fields. Interpret the former as [RTime32](https://partner.steamgames.com/doc/api/steam_api) and show the UTC date. Their availability in a Web API response is uncertain. No second request is made to fill gaps.

The two-week window overlaps lifetime minutes. When the two counters are comparable, a positive two-week value smaller than lifetime implies some time on each side of that window. A single session might span the boundary. A larger two-week value than lifetime is flagged for investigation. Keep recent activity with missing lifetime time in `other_activity` outside coverage. Preserve the game ID inside the model and omit it from the report and JSON.

Convert a supplied lifetime value in `playtime_forever` to `minutes` without rounding. Never invent a zero for a missing field. Report an explicitly confirmed empty library separately from unavailable data, invalid credentials, lookup failure and network errors. If Steam does not reveal why data is unavailable, say so.

## Steam utilities

For each nonempty live library, request `GetAppList` with `include_games=false` and `include_software=true`. Page in AppID order, up to eight pages of 10,000. Discard the whole index on malformed, out-of-order or failed pages, or if the response includes a known game used to detect an ignored filter. JSON reports `software_lookup` as `checked`, `unavailable` or `offline`.

Before ranking games or measuring coverage, [separate software](../../playstyle/utilities.py) by platform and AppID. Each row records the first matching reason.

1. `steam` matches the fetched software list.
2. `built_in` covers [Borderless Gaming](https://store.steampowered.com/app/388080/), [Wallpaper Engine](https://store.steampowered.com/app/431960/), [Soundpad](https://store.steampowered.com/app/629520/) and [Lossless Scaling](https://store.steampowered.com/app/993090/), even offline.
3. `manual` matches an additional `--exclude-steam-app APPID` for this run.

Keep every other record. An app can be missing from the store, and genre tags can overlap.

The snapshot stays intact. Excluded utilities appear separately in the terminal, HTML and JSON (`excluded_utilities`). They contribute to neither game counts nor game activity. A utility and a game can run simultaneously, so subtracting the utility's duration from the game's own minutes would distort the result. The counters alone cannot establish how long the player was actively engaged.

## Playtime concentration

After exclusions, rank games by known positive lifetime minutes. Break ties by case-insensitive title, then exact title, then ID. With at least four games, report the first three games' combined share of recorded time. The second view removes the first game's minutes from both numerator and denominator. It keeps games two and three fixed. The JSON `concentration` object carries both ratios and their minute counts. It is `null` with fewer than four played games.

This is a sensitivity check. It cannot estimate idle time, and the first title in a tie has no special significance. The switch also recomputes the shared activities and their mapping coverage. Recent play, independent review coverage and the saved history remain unchanged.

## Game activities

The JSON `activities` field contains the [activity catalog](game-reviews.md#activity-catalog) version, the full view, a comparison without the leader when available and up to three unmapped games. Each view reports the played and mapped game counts and minute totals. A pattern contains a question and concrete examples with ranks in the full library. Unmapped games stay in coverage denominators. No Steam history with positive lifetime minutes means no activity analysis.

Gap status is `not_requested` by default. Optional discovery distinguishes `unavailable`, `no_objectives`, `no_match` and `draft`. Each draft pairs an activity code with one public objective. The tool never treats a draft as a catalog entry.

## Catalog and coverage

The report joins the snapshot to a catalog version using `(source, source_game_id)`. In this version, a catalog review means a human has checked the title's proposed activities against a dated source and documented what those activities can and cannot show. The [review guide](game-reviews.md) explains which evidence needs checking. Only `reviewed` records count toward coverage. Unmatched and pending games still count in the denominator.

1. Keep games with positive known minutes for both coverage denominators. Count zero and unknown values separately.
2. **Time coverage** equals reviewed minutes divided by all known positive minutes.
3. **Title coverage** equals reviewed played titles divided by all known played titles.
4. If no positive time exists, display “Unavailable” for both ratios. Round only for display.
5. A personal library without a real catalog has undefined coverage. A real, empty catalog gives zero coverage when positive playtime exists.
6. Show the catalog version. The same library can have different coverage after a catalog update.

For the invented example, 36,000 + 15,000 reviewed minutes out of 60,000 gives 85%. Two reviewed games out of four played gives 50%. These are descriptive statistics with different denominators.

A game tagged both strategy and simulation can appear in both category views. Never sum overlapping categories into a pie chart. If a future chart must sum to 100%, define an explicit allocation rule and include an unclassified segment.

## What stays private

Review the [Steam Web API terms](https://steamcommunity.com/dev/apiterms) before enabling live imports. Retrieve a player's data only on request. Make the purpose, storage location and retention clear. Keep the key outside source control and out of browser code, generated HTML, logs and exception messages.

Follow the [import notice](../steam-import.md). Process inputs in memory and write only an explicitly requested local report in `reports/`. Never forward account data to an AI service. Keep real snapshots, screenshots, reports, profile URLs and identifiers out of GitHub. Use the fictional examples for tests. A hosted service, research dataset and third-party distribution each require a separate review of permissions and data handling.
