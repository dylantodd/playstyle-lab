# Steam import and local privacy

[Project overview](../README.md) · Developer preview · December 27, 2026

## Try it without an account

From the repository root, run `py -m playstyle --steam-demo --open` on Windows or `python3 -m playstyle --steam-demo --open` on macOS or Linux. This uses [invented data](../examples/steam-owned-games.json) and the same response parser and report renderer as a live import. No request leaves the computer.

## Request your own library

1. Review [Valve's API terms](https://steamcommunity.com/dev/apiterms) and the notice below. Use an API key registered for this application through [Steam Community](https://steamcommunity.com/dev/apikey). If registration is pending, use the demo.
2. Run `py -m playstyle --steam` for terminal output or `py -m playstyle --steam --open` to save and open a report. Run from an interactive terminal. Replace `py` with `python3` outside Windows.
3. At the hidden prompt, paste your 17-digit SteamID64 or your full Steam Community profile URL. Both `/profiles/` and `/id/` forms work. A display name or login name alone is insufficient. Check the pasted address before submitting.
4. At the next hidden prompt, enter your Steam Web API key. If you already set `STEAM_WEB_API_KEY` in the current environment, Playstyle uses it instead. The program never needs a Steam password, login code or browser cookie. No characters appear as you type. Press Ctrl+C to cancel.

Keep credentials and profile details out of command arguments, source files, issue reports and chat. The program does not load a .env file. No OpenAI key or paid service is used.

## Privacy notice

Use this prototype for your own requested import. The importer sends your key in an HTTPS header to the public Steam Web API host. A custom URL requires a lookup of its profile slug before the library request. Steam receives the numeric ID when Playstyle requests games, including played free games. Steam determines which records are visible. Public visibility alone does not authorize someone else's import.

For a nonempty library, Playstyle also requests the store's public software list with the same key. That request contains store filters and a pagination cursor when needed. It sends no profile ID, owned titles or playtime. Playstyle compares IDs locally and discards the list after the run. A failed store request leaves the library usable with a visible fallback notice.

With `--steam --suggest-activities`, Playstyle makes at most three additional [GetSchemaForGame](https://partner.steamgames.com/doc/webapi/ISteamUserStats#GetSchemaForGame) requests for the most-played unmapped titles. These requests include the key, one AppID and the language. Steam can associate the requested titles with the key. They omit the profile ID, playtime and individual unlocks. A draft can include the text of a visible achievement. Skip this flag to keep the analysis on the built-in examples. Offline commands never request schemas.

Playstyle processes responses in memory on the computer where you run it. The analysis uses game IDs, titles, recorded minutes and optional activity dates. There is no Playstyle server, logging service, account database, tracking script or research upload. The importer cannot verify account ownership. This is a personal, local prototype.

By default, Playstyle prints to your terminal. With `--json`, output can also contain dates and titles. Your terminal, redirection settings and other software may retain output. With `--html` or `--open`, you choose to store a new, unencrypted HTML file in the local `reports/` folder in the country where you run the program. The file remains until you delete it. It contains play history and can be identifying. Keep it in a private location. Avoid synced or shared folders if you want a local-only copy. Browsers may retain file history. Opening the report requires no external assets.

The report excludes account identifiers, raw responses and credentials. The repository already ignores `reports/` and `private/`. Use fictional data in screenshots, commits and support requests. Importing a library does not enroll a player in research or send their information to an employer.

## First live check

Run the demo first. When a key is available, compare your own report with the Steam client on the same day. Check the visible game count, one played free title if available, a long-played title and one recent title. Compare lifetime minutes with Steam's displayed precision. Dates are in UTC and can differ from a local calendar date. Record only which checks matched, which were unavailable and the category of any discrepancy. Leave account details and game histories out of the pull request.

| Result | Interpretation |
| --- | --- |
| Unavailable | Steam did not confirm a count. Check Game details visibility or try later. No estimate is made. |
| Zero games | The response explicitly reported a count of zero with no conflicting records. |
| Unknown time | The response omitted that value. An explicit zero is displayed separately. |
| Lookup failed | Check the full profile URL or use your numeric ID. |
| Authentication or access failure | Check the key and its permissions. A denial may have multiple causes. |
| Library request fails | Wait and retry later. No partial library is analyzed. |
| Software lookup unavailable | The report uses the built-in list and manual exclusions. Compare excluded apps with Steam's Software view. |

## Data limitations

Playstyle Lab is independent of Valve. Steam data is supplied as available and as is. Valve and its suppliers give no express or implied warranties, including accuracy, completeness, availability, merchantability, fitness for a particular purpose or noninfringement. Use is at your own risk. To the extent permitted by law, Valve and its suppliers disclaim liability for damages associated with the API and data, including indirect, incidental, special, consequential and punitive damages. See [Valve's terms, sections 7 and 8](https://steamcommunity.com/dev/apiterms). Revisit permissions and privacy before hosted deployment or third-party distribution.
