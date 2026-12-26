# Brief: <what to build>

<!-- A human writes this. The planner and reviewer personas read it (the personas README explains the terms: docs/personas/README.md, or ~/.claude/personas/README.md).
     Replace every <...>, delete what does not apply. A short brief beats a long one: two or three lines per section. -->

prototype: <yes or no>

## 1. Intent and outcome

<Why this exists, who benefits and how. Give the outcome as a number with a unit or a change someone can see, and where it stands today.>

- Intent: <one or two sentences>
- Outcome: <number and unit, or an observable change>
- Current value: <where the outcome stands today, even rough, or a known unknown below>
- Measure: <what shows after launch that it worked, where it is read, who owns it, the review date>
- Stops being done: <the form, spreadsheet or manual step that goes away>

## 2. Stakeholders

<One row per group of people affected, including the ones who only approve, operate or inherit the result.>

| Group | Size | Frequency | Device or channel | Skill | Expectation |
|---|---|---|---|---|---|
| <user group> | <how many> | <how often> | <device or channel> | <skill level> | <what they expect> |

## 3. Boundaries

<What must not happen, and what is out of scope, each with the reason.>

- Must not: <...>
- Out of scope: <...>

## 4. Behaviour

<Numbered lines a user or an operator can observe, each serving a group in section 2, including what they see when a step fails.>

1. <When X happens, the system does Y and the user sees Z.>

## 5. Acceptance criteria

<One check per line that someone other than the author can run. Each behaviour line needs at least one.>

- AC-1: <behaviour line number, the check and the expected result>

## 6. Quality bar

<Standards the result must meet: accessibility, language, devices, performance, with a number where there is one.>

## 7. Baseline

<The limits the work must fit. Plans are sized against these rows.>

| Item | Value |
|---|---|
| Team size | <people who build and run it> |
| Peak scale | <requests, users or records at the busiest time> |
| Run budget | <cost per month, including support effort> |
| Availability target | <for example a percentage and the hours it applies to> |
| Existing systems | <platform, runtimes and managed services already run, which the work may reuse> |

## 8. Known unknowns

<Open points that could change the work. Each has a size, an owner and a date or a trigger. No bare TBD.>

| Unknown | Size | Owner | Date or trigger |
|---|---|---|---|
| <the open point> | <small, medium or large> | <who answers it> | <date, or the event that forces an answer> |

## 9. Build budget

<The effort you will spend (days or weeks) and the date the first user should benefit.>

## 10. Bindings and protected areas

<Only a human decides these: ADRs (docs/adr/), security, compliance, UX standards, data class, AI impact. List each that applies and what it requires.>

- <ADR-NNN or area>: <what it binds for this work>
