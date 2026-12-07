# Profile metrics

The README displays animated SVGs directly on GitHub. H, E and J swing independently about their hooks, with the enamel letters hanging from their centres of mass. The project directory starts with the latest personal edit and changes its selection and illustration every four seconds. It displays six titles per page and cycles through the whole catalog. Reduced-motion mode shows the resting letters and first project. The repository disclosure provides direct links to every project. Both light and dark appearances use the cream enamel pegboard. Run `python3 scripts/build_workshop.py` to regenerate the artwork. The previous README and its dashboard art are in `README.original.md` and `assets/dashboard/`.

## Live statistics

The [standalone workshop on GitHub Pages](https://hej28.github.io/Hej28/) uses the same content. The metrics workflow publishes the HTML and its public statistics feed together after a push or when their contents change. An open workshop checks that feed every minute.

On a Mac, double-click `Live Workshop.command` to start the local service and open the workshop. An already-open copy of `index.html` can also read the service on port 8741. The visible page checks on opening, every minute, and on returning to the tab after a minute away. The service shares one observation across visitors for up to 55 seconds. A changed calendar replaces the two board layouts together. Unchanged data leaves the current round and project selection running.

GitHub supplies the contribution calendar, yearly commit and review counts, stars, PRs, issues and repository language bytes. The service uses GraphQL with a server-side GitHub token. Without one it reads GitHub's public calendar, monthly contribution activity and public REST endpoints. Rank uses the github-readme-stats formula. A saved card indicates the source could not be refreshed. The personal Languages & Tools list is profile text.

Activity covers the latest 31 dates. Pac-Man shows a rolling six calendar months through today in Asia/Shanghai. Both the local service and the scheduled workflow read daily totals from GitHub’s public profile calendar, including the anonymous private contributions enabled in the account’s contribution settings. No repository or commit details are read from the calendar. Each calendar day has a neutral outline. Coloured pellets mark active dates and disappear on contact. Their size reflects the contribution count. Each eight active dates add a runner, up to four, and each runner visits its own range of week columns.

The README uses generated images. The workflow refreshes them from GitHub and WakaTime on repository events and a five-minute schedule after deployment. For on-demand README images and a live endpoint on a hosted site, deploy `python3 scripts/serve_workshop.py --host 0.0.0.0` behind HTTPS and set the repository variable `WORKSHOP_LIVE_URL` to that service's public base URL before rebuilding. GitHub's image cache and the upstream services determine when a new observation becomes visible to a profile visitor. The portable page can fall back to the published feed or its bundled figures when the live endpoint is unavailable.

## Project discovery

The catalog includes every discovered repository with a verified edit, across owners, ordered by the most recent authored commit or PR creation time. A new project without an illustration shows its title and repository path. Custom artwork is assigned by full repository name in `scripts/workshop/projects.py`. Known private projects survive refreshes with limited credentials. To discover new private contributions on the service or in Actions, provide a read-only `PROJECTS_READ_TOKEN` with access to the relevant repositories.

The local service also checks remote-tracking branches in clones under Desktop and Documents. Run `python3 scripts/sync_projects.py` to rebuild the bundled catalog and README, optionally with `--local-root PATH`. The service serves aggregate figures and the selected project metadata. Credentials stay on the server.

WakaTime setup:
1. Install the official WakaTime VS Code extension.
2. Log in to WakaTime and configure your key through the extension’s “WakaTime API Key” command.
3. Get your personal OAuth token at https://wakatime.com/oauth and save it as this repository’s Actions secret named WAKATIME_ACCESS_TOKEN. API keys are now write-only for editor plugins and cannot read statistics. Keep the editor API key unchanged. Never commit either credential. For compatibility, a personal OAuth token stored in the older WAKATIME_API_KEY secret also works; WAKATIME_ACCESS_TOKEN takes precedence.
4. For a direct connection on macOS, open `Connect WakaTime.command` and paste your personal OAuth token in the masked connection dialog. It verifies the summaries permission before saving the token in Keychain. The local service reads only the “Hej28 Workshop WakaTime” item and checks for it at the next refresh. It can also use `WAKATIME_ACCESS_TOKEN` in its environment. Before authorization it can show the latest weekly totals published by this profile, marked **Published**.
5. Run Update profile metrics from Actions, or wait for the next scheduled run. Missing or rejected credentials show an unavailable state. A pending calculation and a connected account with no records have separate states. HTTP 401/403 requires updating the OAuth secret; transient failures retry on the next scheduled run. Diagnostics log only HTTP status codes or fixed messages, never credentials or response bodies.

Authentication reference: https://wakatime.com/developers#authentication. The integration uses the OAuth Bearer header on the official API host. The live reader aggregates language durations from daily summaries for today and the preceding six calendar days in Asia/Shanghai.

This Week publishes total tracked time, the number of distinct named projects with positive time, and public breakdowns by language, editor and activity type. Each breakdown measures the same time from a different perspective. The public label filter applies to fresh data and saved snapshots. Totals include all recorded sessions. WakaTime project names and file paths stay private. If a source is unavailable, the next run retries and the last successful observation is retained when available.
