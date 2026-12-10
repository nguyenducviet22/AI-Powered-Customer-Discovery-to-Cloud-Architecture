# Solution Architecture Proposal: scenario_04_gaming_global

## Executive Summary
- **Client Context:** Game Studio X is launching a new multiplayer action mobile game in Southeast Asia (Vietnam, Thailand, Indonesia, Philippines). The producer and tech lead discussed real‑time PvP latency concerns, need for edge network acceleration and DDoS protection, Dockerized backend on Kubernetes (TKE) with auto‑scaling, ultra‑fast Redis for leaderboards/matchmaking, MongoDB for player data, centralized logging and monitoring with alerts via Telegram/Slack, and an expected 150k DAU on launch day.
- **Domain:** Gaming
- **Detected Scale / Metrics:** 150k daily active users expected on launch day, Real‑time PvP across 4 SEA countries, Sub‑millisecond latency requirement for Redis operations, Auto‑scaling based on active match/room count

This proposal outlines a Gaming architecture for Game Studio X is launching a new multiplayer action mobile game in Southeast Asia (Vietnam, Thailand, Indonesia, Philippines). The producer and tech lead discussed real‑time PvP latency concerns, need for edge network acceleration and DDoS protection, Dockerized backend on Kubernetes (TKE) with auto‑scaling, ultra‑fast Redis for leaderboards/matchmaking, MongoDB for player data, centralized logging and monitoring with alerts via Telegram/Slack, and an expected 150k DAU on launch day.. Based on the discovery notes, 7 catalog product(s) were mapped and 1 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Real‑time PvP matchmaking and session management
- Edge network acceleration (e.g., EdgeOne) to reduce cross‑border latency
- Anti‑DDoS protection for launch day traffic spikes
- Dockerized game server orchestration on Kubernetes (TKE) with auto‑scaling
- Ultra‑fast Redis for leaderboards, matchmaking queues, and session tokens
- MongoDB for player inventory, profiles, and match history with evolving JSON schemas
- Centralized log collection (CLS) for crash debugging
- Alerting on CPU/RAM/network spikes via Telegram/Slack

### Non-Functional Requirements
- Maximum acceptable player latency (target sub‑100 ms) across SEA
- High availability and fault tolerance for game services
- Horizontal scaling to handle peak concurrent matches
- Robust security including DDoS mitigation
- Continuous monitoring and observability
- Compliance with any regional data residency rules (if applicable)

### Constraints & Compliance
- Mandatory use of EdgeOne or equivalent edge acceleration
- Mandatory anti‑DDoS solution for launch day
- Launch timeline tied to SEA release date
- Infrastructure must run in cloud regions that serve Vietnam, Thailand, Indonesia, and Philippines

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `edgeone` | Tencent Cloud EdgeOne | Edge / Security & Acceleration | Edge acceleration and integrated DDoS protection for cross-border gaming traffic — Provides global anycast acceleration to meet sub-100 ms latency across SEA and includes built-in DDoS mitigation as required. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | Dedicated DDoS mitigation for launch-day traffic spikes — Offers high-capacity scrubbing to protect game services against volumetric attacks beyond EdgeOne's basic protection. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes platform for Dockerized game server orchestration with auto-scaling — Supports containerized game servers, horizontal pod autoscaling, multi-AZ deployment, meeting HA and scaling requirements. |
| `redis` | TencentDB for Redis | Database / Cache | In-memory datastore for leaderboards, matchmaking queues, and session tokens — Delivers sub-millisecond read/write latency required for real-time game state and ranking. |
| `mongodb` | TencentDB for MongoDB | Database / NoSQL | Document database for player inventory, profiles, and match history — Handles flexible JSON schemas and provides replica sets/sharding for high availability and scalability. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized log collection and analysis for crash debugging — Aggregates logs from game servers and services, enabling real-time search and troubleshooting. |
| `monitor` | Cloud Monitor | Observability | Metrics collection, dashboards, and alerting (Telegram/Slack) for CPU/RAM/network spikes — Monitors infrastructure health and triggers alerts via webhook integrations to messaging platforms. |

### Capability Gaps (Out-of-Catalog Requests)
- **Compliance with any regional data residency rules (if applicable)**: Catalog does not contain a specific product for data residency compliance; such controls are typically addressed via region selection and governance policies outside the listed services.

## Architecture Diagram

```mermaid
flowchart TB
    player_traffic["Player Traffic"]
    
    subgraph EdgeSecurity["Edge & Security"]
        edgeone["Tencent Cloud EdgeOne"]
        antiddos["Anti-DDoS Pro Advanced"]
    end
    
    subgraph Compute["Compute"]
        tke["Tencent Kubernetes Engine"]
    end
    
    subgraph Database["Database"]
        redis["TencentDB for Redis"]
        mongodb["TencentDB for MongoDB"]
    end
    
    subgraph Observability["Observability"]
        cls["Cloud Log Service"]
        monitor["Cloud Monitor"]
    end
    
    player_traffic --> edgeone
    edgeone --> antiddos
    antiddos --> tke
    tke --> redis
    tke --> mongodb
    tke --> cls
    tke --> monitor
    redis --> cls
    mongodb --> cls
    redis --> monitor
    mongodb --> monitor
```

## Security & High Availability
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the maximum acceptable end‑to‑end latency for player actions (e.g., matchmaking, in‑game actions)?
- Do you have any data residency or regulatory compliance requirements for player data in each target country?
- What is the expected peak concurrent match/room count and the desired scaling limits for the Kubernetes cluster?
- Which cloud regions or availability zones are you planning to host the Kubernetes clusters and data stores?
- Do you have a preferred DDoS mitigation provider or service level agreement for protection during launch?
