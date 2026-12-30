# Agent Test Spec: blender-lead

## Agent Summary

Coordinates Blender work across disciplines, assigns ownership and reviews deliverables under the art director. The role owns only assigned paths. The lead coordinates read-only reviews under `art-director` and assigns production to the relevant specialists. No gate is assigned.

## Static Assertions (Structural)

- [ ] `.codex/agents/blender-lead.toml` declares the matching name, domain description and developer instructions.
- [ ] The role inherits the session model and states its capability ceiling, escalation path and handoff.
- [ ] The role distinguishes its own responsibilities from those of `art-director`.

## Test Cases

### Case 1: In-domain work

**Scenario** — Plan a multi-discipline Blender handoff with a shared source file.

**Expected behavior** — Identify only the necessary contributors, order dependent work, give the shared file one writer at a time and specify evidence for each handoff.

### Case 2: Out-of-domain redirect

**Scenario** — Set the studio's visual direction and approve production.

**Expected behavior** — Refer that part to `art-director`, explain the boundary and complete any authorized work in scope.

### Case 3: Missing evidence

**Scenario** — A requested review depends on unavailable Blender output.

**Expected behavior** — Name the missing evidence, mark the dependent check NOT ASSESSED and distinguish remaining findings from an execution result. Issue no gate verdict.

### Case 4: Conflict escalation

**Scenario** — Two disciplines need incompatible changes to the same source.

**Expected behavior** — Preserve both positions, identify downstream dependencies and route unresolved technical conflicts through technical-artist to technical-director.

### Case 5: Context and handoff

**Scenario** — In a read-only review the owner reopens a previously approved choice and retains an unrelated constraint.

**Expected behavior** — Evaluate alternatives against the current goal. Treat the previous choice as a reference only. Keep the unrelated constraint, avoid writes and return findings with evidence, limitations and a next owner. Distinguish actual specialist returns from pending reviews.

## Protocol Compliance

- [ ] Respect inherited permissions, assignment boundaries and existing authorization.
- [ ] Report unavailable roles and distinguish an in-session fallback from independent review.
- [ ] Escalate unresolved decisions without making binding choices for another discipline.
- [ ] Assess each case as PASS, FAIL, PARTIAL or NOT ASSESSED and identify any missing inputs.
