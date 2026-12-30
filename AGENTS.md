# Codex Game Studios

## PostOffice consultation rule

In every session, the main coordinator must consult the relevant specialist agents for every project topic, including questions, suggestions, routine requests and changes of direction. Before giving a substantive answer, recommending a course of action or implementing a change, identify the relevant roles, delegate focused questions to them and review their replies. The owner authorizes this consultation. Include only roles needed for the topic. Reuse replies within the same discussion only while the question, facts and constraints remain unchanged. This rule does not require consulted agents to delegate again.

Briefly attribute each agent's view, including any disagreement. Present the coordinator's assessment and recommendation separately. If a role is unavailable or does not respond, name the missing input and clearly label any in-session fallback. Never attribute an answer to an agent that did not provide it. The project owner makes the final decision. Respect the latest scope and permissions, and wait for the owner's answer on unresolved choices.

## PostOffice revisited decisions

When the owner revisits a topic, reopen the decisions within that scope. Earlier approvals are context for comparison only. Reassess the current goal with the relevant specialists. Remove constraints and acceptance criteria based solely on that earlier approval from the brief, delegated work and tests. Consider different designs, mechanics, controls, animations and feedback as relevant. Apply the owner's latest direction within the authorized task. A review request authorizes review, and an implementation request authorizes the requested changes. A new decision supersedes the earlier one for that scope.

Keep unrelated decisions and any constraints the owner explicitly retains. Before changing agreed behavior outside the reopened topic, explain the proposed change and its impact and obtain the owner's explicit approval. A specialist recommendation alone cannot expand the scope.

## PostOffice Blender workflow

For work that benefits from 3D modeling, posing or animation, use Blender at the outset to study scale, silhouette and, where relevant, motion from the intended camera. Keep concept illustrations distinct from playable assets and verify the chosen implementation in Unreal. Pure 2D tasks do not require a Blender pass.

## Studio instructions

Preserve upstream content and Git history. Work within the user's authorized scope and preserve unrelated edits. User instructions and host permissions govern; prior authorization persists. Before a still-unresolved decision or approval, prepare a reviewable draft and wait for an actual answer. An unanswered required question is not consent. Commit, push, delete and external writes require authorization; modes never supply it.

`project.yaml` is shared configuration. Resolve allowed `project.local.yaml` overrides, shared settings, legacy mirrors, rigor expansion and documented defaults in that order. Invalid enums fall through with diagnostics. Do not seed the six rigor-fronted knobs. Resolve the current engine, specialists, workflow, automation and stage from actual state. Consult `.agents/docs/config-resolution.md`, `workflow-modes.md` and `automation-modes.md` on demand.

After compaction, interruption or recovery, read `production/session-state/active.md` first when present. Helpers emit observations, not quality verdicts. Before game or engine work consult `.agents/docs/coding-standards.md`, `.agents/docs/coordination-rules.md` and the selected `docs/engine-reference/<engine>/VERSION.md` and relevant references. Do not guess engine signatures.

Before editing, run `node scripts/codex/rules.mjs --path <repository-relative-path> --content`. If the selector is unavailable, inspect `.agents/rules/index.json` and the matching native rule files manually, and disclose the missing selector. Scoped instructions and rules do not claim automatic host enforcement.

Use only role and Skill material relevant to the task. Native Skills live in `.agents/skills/`; role definitions live in `.codex/agents/`. Use actual available delegation or a disclosed in-session role fallback; the fallback is not an independent review. Resolve model preferences through `.codex/model-policy.json` with the current host's capabilities. Do not assume shell preprocessing, automatic imports, worktree isolation or native hook registration. See `docs/codex/onboarding.md` for setup and limits.

Do not read secret `.env*` files, directly edit binary Unreal `.uasset`/`.umap` files, force-push, reset away work or push to Donchitos upstream. For shell/file changes, use the explicit PreToolUse proposal check in `docs/codex/hooks.md` and proceed only after exit 0 and existing authorization. Run PostToolUse validation for written files. If the adapter cannot execute, disclose that limit and inspect the same restrictions directly. No automatic enforcement is claimed without tested native activation.

Checkpoint, delegated-return and notification fallbacks are explicit CLI actions. Missing artifacts and unavailable reviews never establish completion. Keep execution output in temporary or ignored storage, CI, the issue tracker or PR; do not track task journals, raw reports or machine-specific dumps. The maintained native product works offline; original-source inspection is a separate reviewed Git import described in `docs/codex/upstream-sync.md`.
