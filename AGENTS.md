# Working in XC Forecaster

This repository stands alone. Ridgecast is a read-only source of flight metadata. Do not change Ridgecast or Isobar. No tracks, pilot reports, manual observations or new flight scraping. Weather comes from separate documented archives.

## One assignment per session

1. Read the [task index](docs/tasks.md). Pick one ready ID. Read only its linked workstream, the relevant [contracts](docs/contracts.md) and its direct dependencies. For statistical work also read the relevant section of [metrics](docs/metrics.md).
2. Check open PRs and remote branches. Claim the ID by creating `task/<ID>` on GitHub from current main before editing. If it exists, coordinate with its owner or choose another. If operating offline, use an explicitly assigned ID. A branch means claimed, a merged PR means complete. Remove merged branches.
3. Keep to the task's owned paths and matching tests. The integrator owns root configuration, shared schemas, workflows and this plan. Request changes to those in a separate small PR. Use synthetic fixtures while independent producers are in progress. Never silently change a shared field.
4. Aim for one reviewable behavior, one focused test command and one PR. If it grows beyond a few files or needs a new data source, split at a tested boundary. Avoid pasting large JSON, logs or datasets into context. Use filtered samples and summary counts. No network backfills in ordinary tests.
5. Include the ID in the PR title and commit message. Explain why, inputs, units, assumptions, verification and limitations. Link the dependency commits. If unfinished, leave a short PR handoff with the last passing command, blocker and exact next step. Don't edit a shared progress log.

## Review checklist

- Reproduce from a clean checkout. Record the exact commands run and checks skipped. See README.md for the locked offline test command.
- Keep raw inputs, credentials, pilot names, model binaries and generated archives out of Git. Use tiny synthetic examples. Publish aggregates only.
- Preserve missingness, time zones and source provenance. Never use future results, participation or observed weather in a forecast backtest.
- A scored flight is evidence about a recorded outcome. It cannot establish launch safety, the true onset of lift or intended route.
- Stop at the assigned acceptance test. No deployment, scheduled jobs or large downloads as side effects of unrelated tasks.
