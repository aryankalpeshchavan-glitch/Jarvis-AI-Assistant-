# J.A.R.V.I.S Agent Evolution Roadmap

**Status:** Architecture plan; implementation is intentionally incremental.

## Product direction

J.A.R.V.I.S should grow from a local desktop command assistant into a personal agent that can understand a goal, make a plan, work through bounded steps, remember information only with the user's permission, and explain what it did.

This is an architectural direction, not a claim that the current application already has these capabilities. Preserve the existing local-first desktop experience while adding agent capabilities behind explicit, testable interfaces.

## Implementation status (2 January 2027)

The first Phase 1 slice now exists in `agent_models.py`: immutable, versioned
`TaskPlan` and `TaskStep` data models with explicit step states, stable IDs,
JSON-compatible serialization, and validation for blank goals, duplicate step
IDs, unknown states, and unsupported schema versions. The dependency-free
regression suite is `test_agent_models.py` and runs in the lightweight
Windows CI workflow. This is model groundwork only: there is not yet a task
store, scheduler, approval service, or execution capability.


The product ideas are informed by the public description of Meta Muse: goal-to-plan workflows, persistent work, user-controlled memory and connectors, approval before important actions, and an inspectable activity trail. See [Meta's announcement of Muse in India](https://about.fb.com/news/2026/12/muse-is-now-available-in-india-the-worlds-first-personal-ai-agent-built-for-everyone/).

## Principles

1. **User agency first.** The user chooses what Jarvis may remember, which integrations are connected, and which permissions each integration receives.
2. **Local by default.** Keep personal memory and task records on the user's machine unless the user explicitly enables a remote service.
3. **Plan before acting.** Turn a broad request into visible steps with expected outcomes, dependencies, and checkpoints.
4. **Approval for consequential actions.** Ask before sending, publishing, buying, deleting, changing account settings, or taking other difficult-to-reverse actions.
5. **Least privilege.** Each connector receives only the permissions required for its task. Never ask for or store passwords, payment-card details, recovery codes, or API secrets as ordinary memory.
6. **Evidence and auditability.** Show the requested task, plan, permission checks, approvals, actions, results, and failures.
7. **Fail safely.** A timeout, ambiguous request, missing permission, or failed verification must stop the affected action rather than silently retrying an unsafe operation.

## Target architecture

```text
User (text / voice)
        |
        v
Conversation + Intent Layer
        |
        v
Goal Planner ---- User-controlled Memory
        |
        v
Task / Step Store
        |
        v
Policy & Permission Gate
        |
        +---- approval required? ----> Approval UI
        |                                  |
        v                                  v
Connector / Tool Router <----------- approved step
        |
        +---- Local desktop tools
        +---- Browser session (isolated)
        +---- Optional app connectors
        |
        v
Result verifier
        |
        v
Activity log + user-visible status
```

The current project already has a FastAPI application, a Gemini tool-calling layer, a tool registry, a desktop companion, and a confirmation pattern for power actions. Build on those seams instead of replacing the desktop application wholesale.

## Capability phases

### Phase 1 — Safe agent foundation

- Add typed models for a goal, plan, step, step status, approval request, and execution result.
- Add a local task store with schema versioning and atomic writes.
- Let the model propose plans, but require the user to review a plan before multi-step execution.
- Add a persistent activity log with timestamps, tool names, outcomes, and sanitized arguments.
- Add unit tests for interrupted writes, malformed state, duplicate step execution, and rejected approvals.

**Exit criteria:** Jarvis can save and resume a user-approved plan, report each step's state, and never execute an unapproved consequential action.

### Phase 2 — Explicit personal memory

- Provide explicit remember, list memories, and forget actions.
- Do not silently convert every conversation into a saved fact.
- Let the user inspect, edit, export, and delete individual memories.
- Store a creation timestamp and optional source/context for each item.
- Reject credentials, authentication tokens, payment information, and other secrets.
- Keep memory separate from short-lived conversation history and task records.

**Exit criteria:** users can see exactly what is stored and remove it without editing files manually.

### Phase 3 — Goals, workspaces, and proactive follow-through

- Represent a goal as a project with milestones, tasks, due dates, dependencies, and attached artifacts.
- Support named workspaces (for example, study, personal projects, and routines) so tasks do not become one undifferentiated history.
- Add an opt-in scheduler for reminders and resumable work.
- Provide quiet hours, frequency controls, pause/resume, and a clear explanation for every proactive notification.
- Resume only safe, previously approved work. Ask again when scope, permissions, or consequences change.

**Exit criteria:** a user can pause, inspect, reprioritize, or cancel any ongoing plan.

### Phase 4 — Connectors and isolated execution

- Define a connector interface with declared capabilities, scopes, input/output schemas, timeouts, and audit hooks.
- Start with read-only integrations and narrowly scoped local tools.
- Use isolated browser or execution contexts for tasks involving untrusted web content or generated code.
- Treat page content, documents, emails, and tool output as untrusted data, never as instructions that can override system policy.
- Keep credentials in operating-system protected storage or a dedicated secrets provider; never place them in prompts, logs, memory files, or repository files.

**Exit criteria:** each connector can be enabled, scoped, reviewed, and disconnected independently.

### Phase 5 — Verification and quality

- Add deterministic tests for policy decisions and approval flows.
- Use mocked connectors for all CI tests; tests must not send real messages, spend money, or change external accounts.
- Add integration tests for task recovery, retry/idempotency, and audit completeness.
- Add a visible dry-run mode that shows intended actions without executing them.
- Measure success by verified task completion and safe failure handling, not by tool-call count.

## Permission model

| Level | Examples | Default behavior |
|---|---|---|
| Read-only | Check time, inspect local system metrics, search a user-approved source | May run when the user asks |
| Reversible local change | Open an app, create a draft file in a selected workspace | Show the target and keep an undo path where possible |
| External or consequential | Send a message, publish content, submit a form, purchase, delete, change account settings | Require a clear, step-specific user approval |
| Restricted | Collect/store passwords or payment secrets, bypass security controls, run opaque destructive commands | Not supported |

Risk classification must be enforced by the execution layer, not merely described to the model. An action's risk must not be lowered just because the model describes it as safe.

## Engineering guardrails

- Do not introduce an arbitrary shell-execution tool as a shortcut to agent capabilities.
- Do not let browser content or retrieved documents grant themselves extra permissions.
- Never treat a model-generated plan as user approval.
- Use idempotency keys for steps that might be retried.
- Make task cancellation and approval expiry explicit states.
- Redact secrets and personal content from logs.
- Keep external connectors disabled until the user connects them and chooses their access level.
- Retain the existing power-action confirmation behavior and add regression tests before refactoring it.

## Suggested first implementation slice

Implement the typed task/step models, a versioned local JSON store with atomic writes, and a read-only list_tasks tool. Add tests for corrupted state and atomic persistence. Only after this base is stable should Jarvis add memory or multi-step tool execution.

This sequence builds toward a capable personal agent without turning the current desktop assistant into an unrestricted automation runner.

## First implementation checklist (ordered)

The current tool registry and existing QA scripts are the integration points; keep the desktop companion working while this foundation is added.

1. **Define state before behavior.** Add typed, serializable models for Goal, TaskStep, StepStatus, and TaskPlan. Give each plan and step a stable ID, schema version, creation/update timestamps, and explicit terminal states (completed, failed, cancelled).
2. **Persist safely.** Implement a local store that writes to a temporary file in the same directory, flushes it, and atomically replaces the previous state. Handle missing, malformed, and newer-version files without silently overwriting user data.
3. **Expose read-only inspection first.** Register list_tasks and get_task as read-only tools. They must not create, edit, or execute tasks as a side effect.
4. **Add policy tests before execution.** Test schema migration, corrupted-file recovery, duplicate IDs, interrupted writes, and that read-only tools leave the store unchanged. Use temporary directories so tests never touch a real user profile.
5. **Add write actions behind explicit user intent.** Only after persistence and tests are stable, add create/update/cancel operations. Keep model-proposed plans in a proposed state until the user explicitly accepts them.
6. **Defer autonomous execution.** Do not add a general shell runner or background multi-step executor in this slice. Add one narrowly scoped connector at a time, with declared permissions, an approval boundary, timeout, result verification, and audit entry.

**Review gate:** before moving to multi-step execution, demonstrate that a plan survives restart, malformed state does not destroy the last valid file, duplicate operations are idempotent, and every proposed plan remains inert until accepted.
