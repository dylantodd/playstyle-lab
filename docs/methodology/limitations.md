# What the data can support

[Project overview](../../README.md) · Working limitations register

Use this register when a new claim or source is proposed. Each row names a failure case and a check that would catch it. Offline tests cover the parser, calculations and report. A live Steam comparison and the behavioral research remain open.

## Required for the first report

| Risk | Handling | Acceptance check |
| --- | --- | --- |
| Hidden library or hidden playtime | Mark the affected data unavailable. Keep an explicit zero separate. | An ambiguous empty response produces no hours estimate. A confirmed zero stays visible. |
| Unmapped games | Keep their minutes in totals and show the unmatched count. | The sample reports 1,000 hours, including the 50 hours with no catalog match. |
| One game dominates | Report coverage by hours and by game count side by side. | The sample shows 85% and 50%. Neither value is labeled accuracy. |
| Duplicate or invalid records | Reject duplicates, negative minutes and inconsistent types. | One repeated AppID cannot inflate total hours. No positive denominator produces no percentage. |
| Last played and two-week totals | Record available dates in UTC and keep overlapping time windows separate. | Recent minutes never inflate lifetime hours. Missing lifetime minutes do not erase known recent activity. |
| Example reviews applied to a personal library | Suppress the synthetic catalog. | The same title can have illustrative demo coverage and unavailable personal coverage. |
| Idle time, shared use or a game left open | Describe recorded playtime. Allow later player corrections. | No claim about active attention, work ethic or individual session length appears in the report. |
| Untrusted display text | Escape imported titles. Keep report assets local. | A title containing HTML renders as text. Opening a report offline makes no external request. |
| Sensitive data in diagnostics | Keep the player's identity and key outside the snapshot. | Error paths, screenshots and test output contain no real account details, credentials or request URLs. |

## Before interpreting play

| Case | Defensible observation | Question or next check |
| --- | --- | --- |
| [RimWorld](https://store.steampowered.com/app/294100/RimWorld/) lists no Steam achievements | Recorded time can still inform playtime and catalog coverage. | Ask which activities held the player's attention. Never treat absent achievement support as zero proficiency. |
| [7 Days to Die](https://steamcommunity.com/achievements/251570) rewards both crafting and repeated deaths | Unlocks can describe events with very different meanings. | Review each condition before counting it as evidence of a specific activity. |
| [Killing Floor 2](https://steamcommunity.com/achievements/232090) has a “Win Hard” achievement | The account recorded a qualifying win on Hard. | Do not infer usual difficulty, individual contribution or time spent on Hard. Check mode and conditions. |
| [Factorio](https://steamcommunity.com/achievements/427520) separates base and DLC sets | Completion depends on the available content. | Compare equivalent sets. Leave eligibility unknown when ownership or version is unclear. |
| Two achievements each have a 50% unlock rate | Players may all have one each, or half may have both and half neither. | Global rates alone cannot identify a player's overall percentile. Use an appropriate comparison sample for any future ranking. |
| Same title, different roles | A player may organize a group, trade, explore or play alone. | Ask about the actual activity. Include “none of these.” A genre alone cannot establish a person's role. |
| Cross-platform progression | Linked platforms may describe the same sessions and unlocks. | Keep records separate until overlap can be identified. Never reward linking more accounts by increasing a skill score. |
| Career transfer | A gaming accomplishment may suggest a work task worth trying. | Use independent work samples to test the connection. Keep user corrections separate from evidence used to evaluate the model. |

## Catalog review rule

An entry should record the source and date, the game or achievement ID, the exact condition observed, a proposed activity, an alternative explanation and the review status. Keep an event's occurrence separate from any proposed interpretation. Revisit the record when a title changes its achievement set or eligibility rules.

For the current definitions, see [data sources and coverage](data-sources.md). Questions about the relationship to work belong in the [research notes](../research/hypotheses.md).
