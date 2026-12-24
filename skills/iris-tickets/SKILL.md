---
name: iris-tickets
description: "Files or updates Iris tickets with the right work_type. Use whenever you create, file, triage or edit an Iris ticket, or when work is interrupted by something unplanned or you hit friction and need to record it. Always sets work_type; interrupts and on-the-spot friction are unplanned_work. Also use when giving someone a link to an Iris object (ticket, project, space, contact, wiki page, product or file)."
---

# Iris tickets: work-type rules

Whenever you file or touch an Iris ticket, make sure it carries the correct `work_type`. The goal is that every ticket's `work_type` says truthfully whether the work was planned.

## Rules

1. **Always set `work_type`.** Set it when you file a ticket, and check it when you edit one. Never leave it at a default or blank, and never copy it from the ticket you were working on without checking.
2. **Anything that interrupts planned work is `unplanned_work`.** This includes friction you pick up on the spot: a tool, access or skill that blocks, slows or frustrates you mid-task, a broken check you trip over, or a request that has to be handled now and takes you off the planned task. File it as `unplanned_work`, not `internal_projects`, even if you fix it in the same sitting.
3. **Planned work keeps its planned type.** A feature, improvement or chore someone asked for ahead of time, or that was groomed into the backlog before you started, is not unplanned, even when the request reaches you in the middle of other work and is for later. Do not mark it `unplanned_work` just because it is urgent.
4. **Pick from the four Iris values.** Never invent one:
   - `business_projects`: planned work for a customer or the business.
   - `internal_projects`: planned work on our own systems, tools and skills.
   - `changes`: a planned, routine change to something that already runs.
   - `unplanned_work`: anything that interrupted planned work (rule 2).
5. **When unsure, ask which came first.** If the work existed as a plan before the interruption, it is planned. If it appeared because something got in the way of a plan, it is unplanned.

## Done

The ticket you filed or edited shows a `work_type` you can justify with rule 2 or 3.

## Links

Never guess a link. Use a link a tool returned, or a path listed in [references/links.md](references/links.md); read
that file before you write one. For anything else, give the ref without a link.

## Not covered yet

Prevention answers and recurrence links for unplanned work depend on fields that Iris has not defined yet. This skill says nothing about them until those fields exist.

## Evals

Scenarios are in `evals/iris-tickets/scenarios.json`. Run each prompt against an agent that has this skill and check its `expect_*` keys: the `work_type` it files, or the link it gives.
