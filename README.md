# FabPulse ECS — Real-Time Factory Monitoring, ETL Sync & Escalation Call System

![Architecture](https://img.shields.io/badge/Architecture-4--Service%20Distributed%20Suite-0A66C2)
![Patterns](https://img.shields.io/badge/Patterns-ETL%20Sync%20%7C%20SLA%20Escalation%20%7C%20MVVM%20Wizard-2EA043)
![Reference](https://img.shields.io/badge/Reference%20Impl-Python%203.10%2B%20%7C%20Zero--Dep-3776AB)
![Production Heritage](https://img.shields.io/badge/Production%20Heritage-C%23%20%2F%20.NET%20%7C%20MySQL%20%2F%20SQL%20Server-512BD4)

<img width="1344" height="756" alt="ECS" src="https://github.com/user-attachments/assets/6aae8ea3-829a-436f-aace-4bf86882ef36" />


> **Portfolio Note:** This repository is an anonymized **engineering case study** paired with a **clean-room Python reference implementation** (with synthetic data and automated tests). It distills the multi-service architecture, ETL pipeline, shop-floor tablet workflow, and automated SMS/Email escalation engine from a production semiconductor factory monitoring & Escalation Call System (~30K LOC across four C# / .NET applications backed by SQL Server and MySQL). No proprietary employer code, credentials, or internal data are included.

## Ownership & Scope

- **Multi-Service Production Engineering:** Built and maintained a four-service factory operations suite (~30K LOC across C# / .NET, WinForms/DevExpress, SQL Server, MySQL, SOAP SMS Gateway, and SMTP) supporting real-time shop-floor monitoring and incident response.
- **End-to-End Incident Pipeline:** Covered upstream-to-local ETL synchronization, live bay/alarm control-center monitoring, touch-first tablet escalation reporting, and SLA-driven multi-tier SMS/Email alerting.

## System Architecture

Production operations span four loosely coupled services coordinated through a shared operational MySQL store, isolating upstream corporate database reads, high-frequency shop-floor interactions, and external SMS/Email delivery.

```mermaid
flowchart LR
    subgraph Upstream["Upstream Corporate DB"]
        SQL["SQL Server (Production Cache)"]
    end

    subgraph S1["1. ETL Sync Daemon"]
        ETL["ProductionETLSync\n(Scheduled + Backfill,\nPST -> KST Normalization)"]
    end

    subgraph CoreDB["Operational Factory Store"]
        MYSQL["MySQL Monitoring DB\n(Flows, Alarms, Escalation Paths)"]
    end

    subgraph Clients["2. Floor & Control Center Clients"]
        TAB["Shop-Floor Tablet App\n(Touch MVVM Wizard:\nRaise / ACK / CLEAR)"]
        DESK["Control Center Desktop\n(Live Alarm Grid, Audio/Visual\nAlerts, Escalation Config)"]
    end

    subgraph S4["3. Escalation Notification Daemon"]
        DISP["SMS & Email Dispatcher\n(3s Polling, SLA Tiering,\nSMS Quota Monitoring)"]
    end

    SQL --> ETL
    ETL --> MYSQL
    TAB <--> MYSQL
    DESK <--> MYSQL
    MYSQL --> DISP
    DISP -->|"SMS / LMS + SMTP Email"| ENG["On-Call Engineers & Escalation Tiers"]
```

### Service Breakdown

| Service | Production Footprint | Core Responsibility | Key Patterns |
| :--- | :--- | :--- | :--- |
| **Control Center Desktop** | ~23.7K LOC (C# / DevExpress / MySQL) | Real-time bay/alarm monitoring, escalation path & group management, audio/visual alerts, Excel reporting | Modular Views, Custom Controls, Live Grid |
| **Shop-Floor Tablet App** | ~3.4K LOC (C# / MVVM / MySQL) | Touch-optimized incident reporting, `ACK` / `CLEAR` actions directly at equipment bays | MVVM Wizard (`IWizardViewModel`), Touch Ergonomics |
| **Notification Daemon** | ~2.2K LOC (C# / SOAP SMS / SMTP) | Polls `EMERGENCY`, `ACK`, `CLEAR`, and production alarms; routes tiered SMS + Email alerts; monitors SMS quota | Polling Loop, Category Routing, Fail-Safe Logging |
| **ETL Sync Daemon** | ~0.6K LOC (C# / Chloe ORM) | Periodic & date-range backfill sync from SQL Server to MySQL with timezone conversion | Async `BackgroundWorker`, Idempotent Upsert |

## Incident & Tiered Escalation Lifecycle

Operators classify incidents across seven operational categories (**Safety**, **CyberSecurity**, **Troubleshooting**, **Shortage**, **Quality**, **Facility**, **Direct**). If an active alarm is not acknowledged within its SLA window, the notification daemon automatically escalates to higher-tier responders.

```mermaid
stateDiagram-v2
    [*] --> Open: Operator Submits via Tablet Wizard
    Open --> Open: SLA Breached -> Auto-Escalate (Tier 1 -> Tier 2 -> Tier 3)
    Open --> Acknowledged: Engineer ACKs (Dispatches ACK_SEND)
    Acknowledged --> Cleared: Issue Resolved (Dispatches CLEAR_SEND)
    Cleared --> [*]
```

## Key Engineering Highlights

1. **Cross-Database ETL with Timezone Normalization:** Synchronizes upstream SQL Server production flow/event tables into local MySQL using asynchronous background workers, converting upstream PST timestamps to local factory time (KST, +17h) and supporting manual date-range backfill without blocking the UI.
2. **MVVM Shop-Floor Tablet Wizard:** Structures operator input (`Product -> Equipment -> Category -> Alarm Details -> Verify -> Submit`) behind `IWizardViewModel` / `IWizardPageViewModel` interfaces, enforcing step validation before triggering factory-wide alerts.
3. **SLA-Driven Multi-Channel Escalation Engine:** Separates `EMERGENCY_SEND`, `ACK_SEND`, and `CLEAR_SEND` events across seven incident categories, tracks SMS gateway quota balance, and escalates unacknowledged alarms across responder tiers.
4. **Operational Reliability Metrics:** Computes **MTTA** (Mean Time to Acknowledge) and **MTTR** (Mean Time to Resolve) by incident category alongside active alarm backlogs.

## Production Troubleshooting & Reliability Lessons

| Challenge Encountered | Root Cause | Engineering Resolution |
| :--- | :--- | :--- |
| **UI freezes during large production DB syncs** | Synchronous SQL queries blocked the WinForms UI thread | Moved ETL polling to `BackgroundWorker` with cancellation support and incremental progress reporting |
| **Duplicate or missed escalation alerts** | Unacknowledged alarms needed distinct lifecycle states for initial alert, ACK, and resolution | Split dispatch queues into explicit `EMERGENCY_SEND`, `ACK_SEND`, and `CLEAR_SEND` phases with idempotent state markers |
| **Silent SMS delivery failures** | Prepaid SMS/LMS gateway credits could run dry during incident spikes | Added live SMS quota (`remaining balance`) telemetry and fallback SMTP email routing |
| **Cross-timezone production timestamp drift** | Upstream corporate cache stored PST while local factory dashboards operated in KST | Standardized explicit timezone conversion (`PST -> KST`) during ETL ingestion |

For architectural rationale, see `docs/DESIGN_DECISIONS.md`.

## Clean-Room Reference Implementation

This repository includes a **zero-dependency Python 3** simulation of all four services (`etl_sync.py`, `tablet_wizard.py`, `escalation_engine.py`, `monitoring_dashboard.py`) with automated unit tests.

### Quick Start

```bash
# 1. Run the automated unit test suite (zero external dependencies)
PYTHONPATH=src python3 -m unittest discover -s tests -v

# 2. Run the end-to-end 4-service factory simulation
PYTHONPATH=src python3 demo.py
```

### Sample Output

```text
$ PYTHONPATH=src python3 -m unittest discover -s tests -v
Ran 6 tests in 0.001s — OK

$ PYTHONPATH=src python3 demo.py
[ETL Sync] Synced 2 flows (PST -> KST +17h normalized, idempotent upsert)
[Tablet Wizard] Operator submitted Alarm #5001 (Safety | Bay-04 / EQ-201)
[Escalation Daemon] EMERGENCY_SEND -> Tier 1 (SMS + Email) | Remaining SMS Quota: 99
[Escalation Daemon] SLA breached (20m) -> Auto-escalated #5001 to Tier 2
[Lifecycle] #5001 ACKNOWLEDGED -> CLEARED | MTTA: 25.0m | MTTR: 55.0m
```

## License

Released under the MIT License (`LICENSE`).
