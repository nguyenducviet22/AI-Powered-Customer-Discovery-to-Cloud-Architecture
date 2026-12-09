# Solution Architecture Proposal: scenario_04_gaming_global

## Executive Summary
- **Client Context:** Game Studio X is launching a new real-time multiplayer action mobile game in Southeast Asia (Vietnam, Thailand, Indonesia, Philippines). The meeting was with the Producer (Khai) and Tech Lead (Dat) to discuss infrastructure, performance, and security needs for launch.
- **Domain:** Gaming
- **Detected Scale / Metrics:** 150,000 daily active users expected on launch day, Real-time PvP across 4 SEA countries, Low latency requirement (sub‑ms for Redis operations)

This proposal outlines a Gaming architecture for Game Studio X is launching a new real-time multiplayer action mobile game in Southeast Asia (Vietnam, Thailand, Indonesia, Philippines). The meeting was with the Producer (Khai) and Tech Lead (Dat) to discuss infrastructure, performance, and security needs for launch.. Based on the discovery notes, 10 catalog product(s) were mapped and 1 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Edge network acceleration to minimise cross‑border ping (e.g., EdgeOne)
- DDoS protection for launch day traffic spikes
- Dockerized game server backend orchestrated with Kubernetes (TKE) and auto‑scaling by active match/room count
- Ultra‑fast Redis for leaderboards, matchmaking queues, and session tokens
- MongoDB for player inventory, profiles, and match history with evolving JSON schemas
- Centralized log collection (CLS) for crash debugging
- Cloud monitoring with alerts (CPU, RAM, network) delivered via Telegram/Slack

### Non-Functional Requirements
- High availability across multiple regions in SEA
- Sub‑millisecond latency for critical data paths
- Automatic scaling to handle sudden spikes and DDoS attacks
- Security compliance for player data and anti‑cheat measures
- Observability and rapid incident response

### Constraints & Compliance
- Solution must be production‑ready by the launch date (specific launch day)
- Must operate within Southeast Asian regions (VN, TH, ID, PH)
- Prefer use of Tencent Cloud services (TKE, CLS, Cloud Monitor) but open to compatible third‑party edge/DDoS solutions
- Budget not disclosed; solution should be cost‑effective for expected traffic

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `edgeone` | Tencent Cloud EdgeOne | Edge / Security & Acceleration | Edge acceleration and integrated DDoS mitigation for cross‑border gaming traffic — Provides anycast global acceleration to minimise ping between SEA users and backend services and includes built‑in DDoS protection, satisfying the edge network and latency requirements. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | Dedicated DDoS protection for launch‑day traffic spikes — High‑capacity scrubbing service that can absorb volumetric attacks, ensuring availability during sudden traffic surges. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes for containerised game server backend with auto‑scaling — Supports Dockerised game servers, multi‑AZ clusters, and automatic scaling based on active match/room count, meeting compute and HA needs. |
| `redis` | TencentDB for Redis | Database / Cache | Ultra‑fast in‑memory store for leaderboards, matchmaking queues, and session tokens — Sub‑millisecond read/write latency ideal for real‑time game data paths. |
| `mongodb` | TencentDB for MongoDB | Database / NoSQL | Document database for player inventory, profiles, and match history — Flexible JSON schema, replica sets and optional sharding provide the required scalability and HA for evolving game data. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralised log collection and analysis for crash debugging — Aggregates logs from game servers and services, enabling rapid incident investigation. |
| `monitor` | Cloud Monitor | Observability | Cloud monitoring with metric dashboards and alerting to Telegram/Slack — Provides real‑time CPU, RAM, network alerts and can push notifications to collaboration tools for rapid response. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancer to distribute traffic across TKE nodes across SEA regions — Ensures high availability and even traffic distribution for game server clusters. |
| `kms` | Key Management Service (KMS) | Security | Key Management Service for encryption of player data at rest — Meets security compliance by managing encryption keys for sensitive player information. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Cloud Access Management for fine‑grained RBAC and audit — Controls access to all services, supporting least‑privilege and compliance requirements. |

### Capability Gaps (Out-of-Catalog Requests)
- **Anti‑cheat measures**: The catalog does not contain a dedicated anti‑cheat service or SDK; this capability must be implemented at the application level or via third‑party solutions.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph SG_Edge["Edge / Security & Acceleration"]
        edgeone["Tencent Cloud EdgeOne"]
        antiddos["Anti-DDoS Pro / Advanced"]
    end
    subgraph SG_Network["Networking"]
        clb["Cloud Load Balancer"]
    end
    subgraph SG_Compute["Compute / Containers"]
        tke["Tencent Kubernetes Engine"]
    end
    subgraph SG_DB_Cache["Database / Cache"]
        redis["TencentDB for Redis"]
    end
    subgraph SG_DB_NoSQL["Database / NoSQL"]
        mongodb["TencentDB for MongoDB"]
    end
    subgraph SG_Observability["Observability"]
        cls["Cloud Log Service"]
        monitor["Cloud Monitor"]
    end
    subgraph SG_Security["Security"]
        kms["Key Management Service"]
    end
    subgraph SG_Governance["Security / Governance"]
        cam["Cloud Access Management"]
    end

    edgeone --> antiddos
    edgeone --> clb
    antiddos --> clb
    clb --> tke
    tke --> redis
    tke --> mongodb
    tke --> cls
    tke --> monitor
    redis --> cls
    mongodb --> cls
    redis --> monitor
    mongodb --> monitor
    tke --> kms
    redis --> kms
    mongodb --> kms
    tke --> cam
    cam --> tke
```

## Security & High Availability
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the maximum expected concurrent match count or simultaneous players during peak launch hour?
- What latency threshold (e.g., maximum round‑trip time) is acceptable for a smooth PvP experience?
- Do you have any data residency or compliance requirements for player profile and inventory data in each SEA country?
- What DDoS attack volume (Gbps) do you anticipate needing protection against on launch day?
- How long must logs be retained, and what retention compliance standards apply?
