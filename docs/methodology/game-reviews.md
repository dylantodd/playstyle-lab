# How we review a game

[Project overview](../../README.md) · Working method, December 27, 2026

A game review should help a player recognize a choice they made. A useful entry gives them room to disagree. For example, someone who built an efficient colony might enjoy writing the rules, watching the result, handling surprises, or following the characters.

## Scale the research by reviewing individual claims

1. **Index once.** Match on platform and game ID. Start with titles present in a requested library. The [Steam app list](https://partner.steamgames.com/doc/webapi/IStoreService#GetAppList) supports pagination and incremental updates. [Wikidata](https://www.wikidata.org/wiki/Property:P1733) offers a cross-reference by Steam AppID. Verify editions and expansions before joining.
2. **Collect candidates automatically.** Use the developer description, [store tags](https://partner.steamgames.com/doc/store/tags) and, where supported, achievement definitions. Record the source URL, retrieval date, language, game version when available, and the specific condition. Reuse the same game evidence across players. No player histories are required for this step.
3. **Spend human time where it helps.** For one library, sort unreviewed games by known minutes to find the largest coverage gaps. Also check the recent leader and a contrasting game with less time. This gives new interests a chance to surface. Recheck changed evidence rather than every title on every release.
4. **Review the interpretation.** What must have happened? What else could explain it? Which single question would distinguish two explanations? Document what the evidence leaves open. A reviewer can approve, narrow or reject a proposed connection.
5. **Keep decisions separate.** A reviewed catalog entry describes what a game offers. A player can confirm or reject a proposed activity. Performance on an independent work sample is a separate observation.

A future importer can draft candidates and flag changed definitions. Treat a price change alone as insufficient reason to repeat a review. Keep draft entries pending. Publish a new catalog version when approved entries change. The current code reads review statuses only. It performs no automatic catalog harvest or career scoring.

## Three Steam sources for achievements

| Source | Input | What it can establish |
| --- | --- | --- |
| [GetSchemaForGame](https://partner.steamgames.com/doc/webapi/ISteamUserStats#GetSchemaForGame) | AppID and a Web API user key | Published achievements and statistics for the game, when available |
| [GetGlobalAchievementPercentagesForApp](https://partner.steamgames.com/doc/webapi/ISteamUserStats#GetGlobalAchievementPercentagesForApp) | GameID, no individual account | Overall unlock rates for an achievement |
| [GetPlayerAchievements](https://partner.steamgames.com/doc/webapi/ISteamUserStats#GetPlayerAchievements) | AppID, key and a requesting player's SteamID | Individual recorded unlocks, subject to visibility |

Join a definition and a global percentage using the achievement's internal name within the same game. Preserve missing rates. An uncommon achievement may require a specific expansion, mode, long play or a deliberate failure. A global rate cannot provide a skill percentile among players with comparable hours.

## Two draft reviews

These examples are proposals for human review. They do not grant any personal report coverage.

### RimWorld · Steam 294100

**Evidence.** The [developer's store description](https://store.steampowered.com/app/294100/RimWorld/) describes colony management, relationships and unexpected events. Reviewed here on December 27, 2026. A player's own account of using zones and priorities can suggest a further question.

**Question for the player.** Your colony can now get through an ordinary day without you. What do you choose to do next?

- Watch it run and check whether the plan holds.
- Find the next bottleneck and change the rules.
- Wait for an emergency and take direct control.
- Follow the colonists and see how their stories unfold.
- Start a new colony, do something else or describe a different answer.

Allow more than one choice. The same player might enjoy both steady operation and occasional intervention. A player who dislikes routine manual upkeep may spend hours refining a process.

**Limit.** Lifetime hours cannot reveal game speed, use of priorities, the number of interventions or which option the player enjoyed.

### 7 Days to Die · Steam 251570

**Evidence.** The [public achievement list](https://steamcommunity.com/achievements/251570) includes milestones for crafting 1,500 items and dying 28 times. Checked December 27, 2026.

**Interpretation.** The first is a count of production. It could reflect a carefully designed supply chain or one repetitive recipe. The second records deaths. Pursuing the achievement itself could explain them.

**Question for the player.** When you needed more supplies, did you enjoy redesigning production, gathering materials, coordinating the group or something else?

**Limit.** Neither event supports a hiring decision. Retain the specific condition and leave professional ability unscored.

## What to validate next

For the same pilot library, compare questions selected by lifetime hours with questions selected by recent activity. Ask which surfaced a meaningful choice the other missed. Record a rejection as useful feedback. Test any predictive claim separately using the [research plan](../research/hypotheses.md).
