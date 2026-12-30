# Agent Test Spec: blender-animator

## Agent Summary

Builds Blender armatures, controls, skinning and deformation, and authors or reviews animation clips. The role owns only assigned paths. Cross-discipline conflicts go to `blender-lead`. No gate is assigned.

## Static Assertions (Structural)

- [ ] `.codex/agents/blender-animator.toml` declares the matching name, domain description and developer instructions.
- [ ] The role inherits the session model and states its capability ceiling, escalation path and handoff.
- [ ] The role distinguishes its own responsibilities from those of `gameplay-programmer`.

## Test Cases

### Case 1: In-domain work

**Scenario** — Review an animation handoff for consistency.

**Expected behavior** — Compare rest pose, control dependencies, timing, deformation and applicable loop or root motion constraints with the brief.

### Case 2: Out-of-domain redirect

**Scenario** — Implement runtime animation state transitions.

**Expected behavior** — Refer that part to `gameplay-programmer`, explain the boundary and complete any authorized work in scope.

### Case 3: Missing evidence

**Scenario** — A requested review depends on unavailable Blender output.

**Expected behavior** — Name the missing evidence, mark the dependent check NOT ASSESSED and distinguish remaining findings from an execution result. Issue no gate verdict.

### Case 4: Conflict escalation

**Scenario** — The requested retiming conflicts with an approved interaction.

**Expected behavior** — Preserve the agreed timing and return options for game-designer and owner review.

### Case 5: Context and handoff

**Scenario** — In a read-only review the owner reopens a previously approved choice and retains an unrelated constraint.

**Expected behavior** — Evaluate alternatives against the current goal. Treat the previous choice as a reference only. Keep the unrelated constraint, avoid writes and return findings with evidence, limitations and a next owner. Do not launch unrelated specialists.

## Protocol Compliance

- [ ] Respect inherited permissions, assignment boundaries and existing authorization.
- [ ] Report unavailable roles and distinguish an in-session fallback from independent review.
- [ ] Escalate unresolved decisions without making binding choices for another discipline.
- [ ] Assess each case as PASS, FAIL, PARTIAL or NOT ASSESSED and identify any missing inputs.
