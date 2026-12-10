# Solution Architecture Proposal: scenario_04_gaming_global

## Executive Summary
- **Client Context:** Game Studio X is launching a real-time multiplayer action mobile game in Southeast Asia (Vietnam, Thailand, Indonesia, Philippines). The producer and tech lead discussed requirements for low latency, edge acceleration, DDoS protection, containerized backend on Kubernetes, fast data stores, centralized logging, and monitoring.
- **Domain:** Gaming / Multiplayer Mobile Game
- **Detected Scale / Metrics:** 150,000 daily active users expected on launch day, Real-time PvP across 4 SEA countries, Sub-millisecond latency required for Redis operations

This proposal outlines a Gaming / Multiplayer Mobile Game architecture for Game Studio X is launching a real-time multiplayer action mobile game in Southeast Asia (Vietnam, Thailand, Indonesia, Philippines). The producer and tech lead discussed requirements for low latency, edge acceleration, DDoS protection, containerized backend on Kubernetes, fast data stores, centralized logging, and monitoring.. Based on the discovery notes, 9 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Global edge network acceleration to minimise cross‑border ping
- DDoS protection for launch day traffic spikes
- Dockerized game server backend orchestrated by Kubernetes (TKE) with auto‑scaling based on active match/room count
- Ultra‑fast Redis for leaderboards, matchmaking queues, and session tokens
- MongoDB for player inventory, profiles, and match history with evolving JSON schemas
- Centralized log collection (CLS) for crash debugging
- Cloud monitoring with alerts (CPU, RAM, network) delivered via Telegram/Slack

### Non-Functional Requirements
- High availability and rapid failover across SEA edge nodes
- Sub‑ms response time for latency‑sensitive data (Redis)
- Scalable infrastructure to handle sudden traffic spikes and DDoS attacks
- Secure handling of session tokens and player data
- Compliance with regional data residency rules (if any) for player information

### Constraints & Compliance
- Must deploy edge acceleration solution (e.g., EdgeOne) and anti‑DDoS service
- Launch timeline is fixed; services must be production‑ready by launch day
- Primary cloud platform is Tencent Kubernetes Engine (TKE) or equivalent
- Operations limited to Southeast Asian regions (VN, TH, ID, PH)

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `edgeone` | Tencent Cloud EdgeOne | Edge / Security & Acceleration | Global edge acceleration and integrated DDoS mitigation for cross‑border gaming traffic — EdgeOne provides anycast acceleration across Southeast Asia and includes built‑in DDoS protection, meeting the low‑latency and security constraints. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | Dedicated DDoS protection for launch‑day traffic spikes — Anti‑DDoS Pro offers high‑capacity scrubbing to absorb volumetric attacks, complementing EdgeOne and ensuring service availability. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes platform for containerized game servers with auto‑scaling — TKE supports Dockerized workloads, horizontal pod autoscaling based on match/room count, and multi‑AZ deployment for high availability. |
| `redis` | TencentDB for Redis | Database / Cache | Ultra‑fast in‑memory store for leaderboards, matchmaking queues, and session tokens — TencentDB for Redis delivers sub‑millisecond read/write latency, ideal for latency‑sensitive game data. |
| `mongodb` | TencentDB for MongoDB | Database / NoSQL | Document database for player inventory, profiles, and match history — TencentDB for MongoDB handles flexible JSON schemas, sharding, and replica sets, fitting evolving game data models. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized log collection and analysis for crash debugging — Cloud Log Service aggregates logs from all services, provides real‑time search and retention needed for debugging. |
| `monitor` | Cloud Monitor | Observability | Infrastructure and application monitoring with alerting to Telegram/Slack — Cloud Monitor offers metric collection, dashboards, and webhook‑based alerts for CPU, RAM, network, etc. |
| `kms` | Key Management Service (KMS) | Security | Encryption of session tokens and player data at rest and in transit — Key Management Service manages cryptographic keys for envelope encryption, ensuring secure handling of sensitive data. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Access control and compliance governance for regional data residency — Cloud Access Management provides fine‑grained RBAC, MFA, and policy enforcement to meet data residency and compliance requirements. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph EdgeSecurity["Edge & Security"]
        antiddos["Anti-DDoS Pro / Advanced"]
        edgeone["Tencent Cloud EdgeOne"]
    end

    subgraph Compute["Compute"]
        tke["Tencent Kubernetes Engine (TKE)"]
    end

    subgraph Database["Database"]
        redis["TencentDB for Redis"]
        mongodb["TencentDB for MongoDB"]
    end

    subgraph Observability["Observability"]
        cls["Cloud Log Service (CLS)"]
        monitor["Cloud Monitor"]
    end

    subgraph Governance["Governance"]
        kms["Key Management Service (KMS)"]
        cam["Cloud Access Management (CAM)"]
    end

    antiddos --> edgeone
    edgeone --> tke
    tke --> redis
    tke --> mongodb
    redis --> kms
    mongodb --> kms
    tke --> monitor
    tke --> cls
    monitor --> cam
    cls --> cam
    kms --> cam
```

## Security & High Availability
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the maximum acceptable end‑to‑end latency for player actions (e.g., 50 ms, 100 ms)?
- What is the expected peak number of concurrent matches/rooms during launch peak?
- Do you have any data residency or compliance requirements for player inventory and match history storage?
- What is the desired retention period for logs and monitoring data?
- Are there any existing cloud services or vendor contracts that must be leveraged (e.g., specific CDN, DDoS provider)?
