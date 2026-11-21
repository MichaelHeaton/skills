# Identity and avatar registry

One table of every identity Michael acts as and every automation identity (GitHub Apps), with the picture each one uses, so the screen shows who is acting. It doubles as the map of agent and service accounts: if an account is not listed here, it should not exist.

Interim home, decided 21 Nov 2026 (LAB-1335): this folder in `MichaelHeaton/skills`. The long-term home is still open.

## Automation identities (GitHub Apps)

Apps are not renamed: the name sets the slug and the `[bot]` account that workflows and rulesets may reference. Descriptions are the text set on each App's settings page on 21 Nov 2026, word for word, except where a correction is noted below the table.

| Identity | Platform | Account or slug | Purpose | Permissions | Avatar file | Colours | Badge colour | Where the avatar is set |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| michaelheaton-coding-agents | GitHub App | `michaelheaton-coding-agents` (`michaelheaton-coding-agents[bot]`) | Author identity for AI coding agents. Opens and updates pull requests via the Agent Author PR workflow in homelab-infra, so agent work is never authored as Michael and his review is a real second-party review. Write: code, pull requests. Read: actions, checks, statuses, issues. Logo: teal, code-bracket eyes. | Write: code, pull requests. Read: actions, checks, statuses, issues. | [coding-agents.svg](avatars/coding-agents/coding-agents.svg), [coding-agents.png](avatars/coding-agents/coding-agents.png) | Teal to indigo (`#5eead4` to `#6366f1`), `< >` eyes | `#131a30` | GitHub, Settings, Developer settings, GitHub Apps, the App, Display information |
| platform-bootstrap-terraform | GitHub App | `platform-bootstrap-terraform` | Terraform GitHub provider identity for platform-bootstrap. Manages repository settings, branch protection and rulesets for Michael's repos from the platform-bootstrap pipeline; applies are gated on Michael. Not used by agents. Logo: rose, block eyes. | Not confirmed here; read it from the App settings page and fill in | [platform-bootstrap-terraform.svg](avatars/platform-bootstrap-terraform/platform-bootstrap-terraform.svg), [platform-bootstrap-terraform.png](avatars/platform-bootstrap-terraform/platform-bootstrap-terraform.png) | Rose to red (`#fda4af` to `#e11d48`), square eyes | `#131a30` | Same page as above |
| homelab-semaphore-git | GitHub App | `homelab-semaphore-git` | Git access for Semaphore in the homelab. Lets Semaphore pull homelab repos to run Ansible and automation jobs. Not used by agents or for pull requests. Logo: amber, signal-light eyes. (See the correction below.) | Contents read, Metadata read, installed on `homelab-infra` only (per the homelab-infra registration runbook; the live installation is for Michael to confirm) | [homelab-semaphore-git.svg](avatars/homelab-semaphore-git/homelab-semaphore-git.svg), [homelab-semaphore-git.png](avatars/homelab-semaphore-git/homelab-semaphore-git.png) | Amber to orange (`#fde68a` to `#f97316`), round-dot eyes | `#131a30` | Same page as above |

### Correction for homelab-semaphore-git

The homelab-infra runbook `docs/runbooks/register-semaphore-git-github-app.md` and `docs/semaphore.md` say the App is used by the git-sync sidecar in the Semaphore pod, which clones `homelab-infra` only, read-only, every 5 minutes into the path Semaphore uses as its repository. It is not used by Semaphore's own job runner and holds no write scope. The text set on the App says "pull homelab repos" and does not match. Suggested replacement, for Michael to apply:

> Read-only git access for the Semaphore git-sync sidecar in the homelab. Clones the homelab-infra repository so Semaphore can run Ansible and automation jobs from it. Contents and Metadata read only, installed on homelab-infra only. Not used by agents or for pull requests. Logo: amber, signal-light eyes.

## Human identities

Michael fills these in. Rows are placeholders: no handles or pictures are guessed.

| Identity | Platform | Account or handle | Purpose | Avatar file | Colours | Where the avatar is set |
| --- | --- | --- | --- | --- | --- | --- |
| Personal | to fill | to fill | to fill | to fill | to fill | to fill |
| Adobe (work) | to fill | to fill | to fill | to fill | to fill | to fill |
| UV Cyber (work) | to fill | to fill | to fill | to fill | to fill | to fill |
| Lake Mountain Bicycle Club | to fill | to fill | to fill | to fill | to fill | to fill |
| Ride Cedar Valley | to fill | to fill | to fill | to fill | to fill | to fill |
| Gaming | to fill | to fill | to fill | to fill | to fill | to fill |

Not in scope: changing existing personal or work account pictures (Michael's call, later), and Nexus agent profile icons (NEXUS-1959).

## The shared look

One base mark per family: a robot head on a navy rounded square (background `#1b2340` to `#0d1222`), antenna node, a branch line below. Each App keeps the mark and changes the accent gradient and the eyes, so they read apart at small size in pull request lists. Badge colour `#131a30` on all.

## Files

Each App has a folder under `avatars/` holding its SVG (the source) and a 512 by 512 PNG rendered from it with headless Chromium, transparent outside the rounded corners. To change a logo, edit the SVG, re-render the PNG, and upload it in the App's settings.
