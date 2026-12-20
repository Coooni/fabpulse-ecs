# Architecture Decision Records (ADRs)

## ADR-001: Decoupling Four Operational Services via a Shared Operational Store
- **Context:** Coupling upstream corporate SQL Server queries, shop-floor tablet UX, and external SMS/Email gateways inside a single monolith creates cascading failures when any external dependency slows down.
- **Decision:** Split the platform into four independent services (ETL Sync, Control Center Desktop, Shop-Floor Tablet, and SMS/Email Escalation Daemon) communicating through normalized MySQL tables.
- **Consequences:** Upstream DB maintenance or SMS gateway latency never blocks shop-floor operators from logging or acknowledging alarms.

## ADR-002: Explicit Lifecycle Dispatch Queues (`EMERGENCY`, `ACK`, `CLEAR`) with SLA Tiering
- **Context:** Operators and managers need immediate confirmation when an alarm is raised, acknowledged, and cleared, plus automatic escalation if no responder acknowledges in time.
- **Decision:** Model alarm notifications as explicit lifecycle events (`EMERGENCY_SEND`, `ACK_SEND`, `CLEAR_SEND`) polled on a fixed heartbeat with per-tier SLA timers and SMS quota monitoring.
- **Consequences:** Eliminates duplicate alert storms while guaranteeing unanswered critical incidents escalate automatically.

## ADR-003: MVVM Wizard Pattern for Touch-First Shop-Floor Tablet Entry
- **Context:** Factory floor operators wear protective gear and report urgent issues on touch tablets under time pressure.
- **Decision:** Guide incident submission through a validated multi-step MVVM wizard (`Start -> Product -> Equipment -> Category -> Details -> Verify -> Submit`) with step-level completion guards.
- **Consequences:** Prevents incomplete alarm tickets (missing equipment ID or category) from reaching on-call engineers.
