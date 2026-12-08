# Solution Architecture Proposal: scenario_04_gaming_global

## Executive Summary
- **Client Context:** Game Studio X is launching a new real-time PvP mobile action game across Southeast Asia (Vietnam, Thailand, Indonesia, Philippines). The producer and tech lead are concerned about cross-border latency, DDoS attacks on launch day, and need auto-scaling Kubernetes orchestration with ultra-low latency data stores.
- **Domain:** Gaming / Real-time Multiplayer Mobile Game
- **Detected Scale / Metrics:** 150k DAU expected on launch day, Sub-millisecond Redis latency requirement, Auto-scaling by active match/room count

This proposal outlines a Gaming / Real-time Multiplayer Mobile Game architecture for Game Studio X is launching a new real-time PvP mobile action game across Southeast Asia (Vietnam, Thailand, Indonesia, Philippines). The producer and tech lead are concerned about cross-border latency, DDoS attacks on launch day, and need auto-scaling Kubernetes orchestration with ultra-low latency data stores.. Based on the discovery notes, 7 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Real-time PvP matchmaking across SEA regions
- Global network acceleration (EdgeOne) for low latency
- DDoS protection (Anti-DDoS) for launch day
- Kubernetes orchestration (TKE) with auto-scaling based on active matches/rooms
- Ultra-fast Redis for leaderboards, matchmaking queues, session tokens
- MongoDB for player inventory, profiles, match history with flexible JSON schemas
- Centralized log collection (CLS) for debugging
- Cloud monitoring with alerts via Telegram/Slack

### Non-Functional Requirements
- Low latency (sub-ms for Redis, cross-border ping reduction)
- High availability and DDoS resilience
- Auto-scaling based on match/room count
- Centralized logging and monitoring with alerting
- Schema flexibility for seasonal changes

### Constraints & Compliance
- Launch timeline with mandatory DDoS protection on day one
- Geographic regions: Vietnam, Thailand, Indonesia, Philippines
- Mandatory Anti-DDoS and EdgeOne services
- Preference for Tencent Cloud services (TKE, CLS, Cloud Monitor)

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes orchestration for game servers with auto-scaling based on active match/room count — Client requires Kubernetes orchestration (TKE) with auto-scaling triggered by active matches/rooms. TKE provides managed Kubernetes, multi-AZ clusters, and supports custom metrics autoscaling for game server workloads. |
| `edgeone` | Tencent Cloud EdgeOne | Edge / Security & Acceleration | Global edge acceleration and integrated WAF/DDoS mitigation for cross-border latency reduction — Client mandates EdgeOne for global network acceleration across SEA regions (Vietnam, Thailand, Indonesia, Philippines) to reduce cross-border ping and provide low-latency routing for real-time PvP traffic. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | Dedicated high-capacity DDoS scrubbing for launch day protection — Client requires mandatory Anti-DDoS protection on launch day to defend against volumetric, SYN flood, and CC attacks. Anti-DDoS Pro/Advanced provides high-capacity scrubbing separate from EdgeOne's integrated mitigation. |
| `redis` | TencentDB for Redis | Database / Cache | Ultra-low-latency in-memory store for leaderboards, matchmaking queues, session tokens — Client needs sub-millisecond Redis latency for leaderboards, matchmaking queues, and session tokens. TencentDB for Redis delivers in-memory key-value storage with sub-millisecond reads, fitting real-time gaming requirements. |
| `mongodb` | TencentDB for MongoDB | Database / NoSQL | Flexible schema document database for player inventory, profiles, match history — Client requires MongoDB for player inventory, profiles, and match history with flexible JSON schemas to accommodate seasonal content changes. TencentDB for MongoDB offers managed replica sets and sharding for scalable document storage. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized log collection, indexing, and real-time search for debugging — Client needs centralized log collection (CLS) for debugging across distributed game services. Cloud Log Service provides real-time log ingestion, indexing, and retention for audit and troubleshooting. |
| `monitor` | Cloud Monitor | Observability | Real-time metrics, dashboards, and alerting (including Telegram/Slack) for infrastructure and applications — Client requires cloud monitoring with alerts via Telegram/Slack. Cloud Monitor delivers metrics, dashboards, and alerting with webhook integrations for third-party notification channels. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph SG_EdgeSecurity["Edge & Security"]
        EdgeOne["Tencent Cloud EdgeOne"]
        AntiDDoS["Anti-DDoS Pro Advanced"]
    end
    subgraph SG_Compute["Compute"]
        TKE["Tencent Kubernetes Engine"]
    end
    subgraph SG_Data["Data Layer"]
        Redis["TencentDB for Redis"]
        MongoDB["TencentDB for MongoDB"]
    end
    subgraph SG_Observability["Observability"]
        CLS["Cloud Log Service"]
        Monitor["Cloud Monitor"]
    end

    Client["Mobile Players"] --> EdgeOne
    EdgeOne --> AntiDDoS
    AntiDDoS --> TKE
    TKE --> Redis
    TKE --> MongoDB
    TKE --> CLS
    TKE --> Monitor
    Redis --> CLS
    Redis --> Monitor
    MongoDB --> CLS
    MongoDB --> Monitor
    EdgeOne --> CLS
    EdgeOne --> Monitor
    AntiDDoS --> CLS
    AntiDDoS --> Monitor
```

## Security & High Availability
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the expected peak concurrent users (PCU) during launch, and what is the target matchmaking latency SLA?
- Are there any data residency or compliance requirements for player data in each SEA country (VN, TH, ID, PH)?
- How will you handle cross-region matchmaking and server allocation to minimize ping for players in different countries?
- What is the current CI/CD pipeline and container image registry strategy for deploying to TKE?
