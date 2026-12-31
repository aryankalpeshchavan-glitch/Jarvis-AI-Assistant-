# Muse-inspired agent architecture for J.A.R.V.I.S.

**Status:** target design and staged implementation plan. This document describes work
to build; it does not claim that Jarvis already has Muse's security boundary.

## What the public Muse design teaches us

Meta's public engineering write-up describes two security domains rather than
an LLM process with unrestricted host access:

1. An agent runtime contains the harness, workspace, browser and task tools.
2. A separate host-side Sentinel is the authority for connector actions and
   network egress. The agent can propose an action but cannot grant itself
   permission.
3. Credential services keep real credentials outside the agent runtime and
   expose narrowly scoped operations.
4. Connector workers are isolated and receive only the credentials and
   capabilities they need.
5. User-facing approvals, revocable connector permissions and an activity log
   make the agent's behavior inspectable.

Sources:
- [Meta: How We Built Safety Into Muse](https://muse.ai/blog/security-and-safety-for-ai-agents-our-approach-with-muse)
- [Meta: Introducing Muse](https://about.fb.com/news/2026/09/introducing-muse-personal-ai-agent/)
- [Meta: Muse guidance and approvals](https://www.meta.com/gu-in/help/superintelligence/1385290430137537/)

Jarvis should learn from these boundaries, not copy Meta's private implementation
or claim equivalent isolation. The first target is a Windows desktop assistant
with a separately testable policy service and narrowly scoped local workers.

## Proposed Jarvis architecture

```text
Desktop UI / voice input
        |
        v
Conversation + intent parser
        |
        v
Goal planner ---- explicit user-controlled memory
        |
        v
Versioned task store + scheduler
        |
        v
Policy authority (Sentinel-style, deterministic)
        |                         |
        | needs approval          +--> audit event
        v
Approval UI
        |
        v
Connector broker / capability router
        |
        +--> read-only local connectors
        +--> isolated task worker (restricted workspace)
        +--> optional user-connected services
        |
        v
Result verifier --> audit trail --> desktop status UI
```

### Trust boundaries and rules

- **Model is a proposer, never the permission authority.** Model output is
  untrusted input. Deterministic policy code classifies each requested action.
- **Three permission tiers:** read-only; reversible local changes; consequential
  external or destructive actions. Consequential actions require a step-specific
  approval describing target, data, and effect.
- **Credential isolation:** connectors must not return raw credentials to the
  model or task planner. Use Windows Credential Manager / DPAPI-backed storage
  when connector credentials are introduced. Never put secrets in memory,
  prompts, logs, task JSON, or repository files.
- **Execution isolation:** no general-purpose shell tool. Future workers should
  run under a restricted Windows identity or supported sandbox, use an explicit
  workspace allowlist, have timeouts and resource limits, and receive typed
  requests over a narrow broker interface. A normal child process is not a
  security sandbox.
- **Network egress:** external requests must pass a policy-controlled connector
  boundary. A connector declares its host, methods, scopes, data classes, and
  timeout; unapproved destinations fail closed.
- **Prompt-injection defense:** emails, pages, documents and tool output are
  data, not instructions. Retrieved content cannot change permission tiers,
  connector scopes, or approval state.
- **Auditability:** record plan/step IDs, requested capability, policy decision,
  approval identity/time, sanitized arguments, outcome, and verification.
  Never log message bodies, tokens, or secrets.
- **Memory is opt-in:** explicit remember/list/edit/forget; keep it separate from
  chat history and task state; let the user inspect and export it.
- **Proactive work is opt-in:** reminders and scheduled jobs have pause/resume,
  quiet hours, clear provenance, cancellation, and renewed approval if scope
  or consequences change.

## Desktop experience: listening indicator

The companion should add a slim, always-on-top wave strip centered at the top
edge of the primary display. It is visible only while the microphone state is
`LISTENING`; it hides for idle, thinking, speaking, offline and error states.
The animation is a visual status indicator, not an audio recorder and not a
permission bypass. The existing microphone toggle remains the user's control.
The indicator must not steal keyboard focus and must not intercept clicks.

## Delivery phases

| Phase | Deliverable | Exit condition |
|---|---|---|
| 0 | UI status indicator and architecture tests | Listening state shows/hides indicator; desktop companion remains usable |
| 1 | Typed Goal, TaskPlan, TaskStep, Approval and AuditEvent models | Serialization, IDs, state transitions and schema version covered by tests |
| 2 | Atomic local task store + read-only list/get tools | Corrupt state cannot overwrite last valid state; inspection is side-effect free |
| 3 | Deterministic policy authority + approval records | Model cannot execute an unapproved consequential action |
| 4 | Explicit memory controls + reminder scheduler | User can inspect, edit, forget, pause and cancel |
| 5 | Connector broker + restricted workers | Per-connector capabilities, egress controls, timeouts and audit verified |
| 6 | Result verification and recovery | Idempotent retries, stop/cancel and full audit tested |

## Current repository integration points

- `main.py`, `ai_brain.py`, `ai_provider.py`: conversation and model layer.
- `tools.py`: existing tool registry; keep capability checks outside model prompts.
- `companion.py`, `desktop_companion.py`, `jarvis_widget.py`: desktop UI and
  microphone/status presentation.
- `test_engine.py`, `test_api.py`, `test_lifecycle.py`: existing regression
  coverage that must continue passing.

## Non-goals for the first slices

Do not add autonomous arbitrary shell execution, background browsing with
unrestricted credentials, self-modifying production code, automatic email
sending, purchases, destructive cleanup, or silent memory extraction. These
require explicit product design, capability-specific approvals and security
review before implementation.
