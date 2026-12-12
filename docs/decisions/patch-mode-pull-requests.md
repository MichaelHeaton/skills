# Pull requests in patch mode

## Decision

An agent never pushes a branch or opens a pull request itself. It makes the change on a local branch, then dispatches the Agent Author PR job in patch mode with the repository, a branch name `claude/<slug>`, a title, a body and the patch. To change an open pull request it dispatches again with the same slug and a patch against the pull request's head. Workflow files go through the same job. Only new executables, mode changes and executable deletes cannot travel in a patch; those are attached to the ticket for the owner.

## Why

The job re-commits the tree as the coding agents App, so every agent change is attributed to the App and never to the owner, and the owner's review is requested automatically. Pushing from a session would skip that and could land commits under the owner's name.

## What enforces it

Rule 4 of [coordinator-agent-rules](../../rules/coordinator-agent-rules.md) states it. The Agent Author PR job refuses a patch made against an outdated head and refuses repositories and branch names outside its allowed set.
