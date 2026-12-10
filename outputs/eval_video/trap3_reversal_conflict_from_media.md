# Solution Architecture Proposal: trap3_reversal_conflict_notes

## Executive Summary
- **Client Context:** The client runs an online courses platform that is planning to expand into Thailand next year. In this discovery call they discussed simplifying their architecture to stay within a strict $300 per month budget while still meeting high‑availability and security requirements for exam periods.
- **Domain:** E‑learning / Online Education Platform
- **Detected Scale / Metrics:** To be sized

This proposal outlines a E‑learning / Online Education Platform architecture for The client runs an online courses platform that is planning to expand into Thailand next year. In this discovery call they discussed simplifying their architecture to stay within a strict $300 per month budget while still meeting high‑availability and security requirements for exam periods.. Based on the discovery notes, 6 catalog product(s) were mapped and 4 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Replicated MySQL database for learner data
- Simple lightweight queue for messaging
- Object storage for course video assets

### Non-Functional Requirements
- Multi‑Availability Zone deployment for high availability
- DDoS protection
- Zero downtime during exam season
- Reliability sufficient to avoid outages during student tests

### Constraints & Compliance
- Maximum monthly spend of $300 with no exceptions
- Solution must be ready before the Thailand rollout next year
- Limited availability of key stakeholders early next week for follow‑up

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `mysql` | TencentDB for MySQL | Database | Primary relational database with replication — TencentDB for MySQL provides managed Multi‑AZ high‑availability and read‑replica capabilities, satisfying the replicated MySQL requirement. |
| `redis` | TencentDB for Redis | Database / Cache | Lightweight message queue / cache — TencentDB for Redis can be used as a simple, low‑cost queue for messaging between services, matching the lightweight queue requirement. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for video assets — Cloud Object Storage offers durable, scalable storage for unstructured media such as course videos. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | DDoS mitigation service — Anti‑DDoS Pro provides high‑capacity scrubbing to protect the platform from volumetric attacks, fulfilling the DDoS protection need. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Multi‑AZ load balancing for web tier — Cloud Load Balancer distributes traffic across instances in different Availability Zones, contributing to high‑availability and zero‑downtime objectives. |
| `monitor` | Cloud Monitor | Observability | Observability and alerting — Cloud Monitor supplies real‑time metrics and alerts, helping ensure reliability and rapid response during exam periods. |

### Capability Gaps (Out-of-Catalog Requests)
- **Zero downtime during exam season**: The catalog does not contain a specific product that guarantees zero‑downtime deployments; this is achieved through architectural patterns and operational processes rather than a single service.
- **Maximum monthly spend of $300 with no exceptions**: Budget constraints are a planning parameter, not a product offering in the catalog.
- **Solution must be ready before the Thailand rollout next year**: Readiness timeline is a project schedule concern, not represented by a catalog product.
- **Limited availability of key stakeholders early next week for follow‑up**: Stakeholder availability is a logistical issue, not a cloud service.

## Architecture Diagram

```mermaid
flowchart TB
    User["User"]
    antiddos["Anti-DDoS Pro / Advanced"]
    clb["Cloud Load Balancer CLB"]
    web["Web Server"]
    redis["TencentDB for Redis"]
    mysql["TencentDB for MySQL"]
    cos["Cloud Object Storage COS"]
    monitor["Cloud Monitor"]

    subgraph SG_NETWORK["Networking"]
        antiddos
        clb
    end

    subgraph SG_WEB["Web Tier"]
        web
    end

    subgraph SG_DATA["Data Tier"]
        mysql
        redis
    end

    subgraph SG_STORAGE["Storage"]
        cos
    end

    subgraph SG_OBSERV["Observability"]
        monitor
    end

    User --> antiddos
    antiddos --> clb
    clb --> web
    web --> redis
    web --> mysql
    web --> cos
    web --> monitor
    mysql --> monitor
    redis --> monitor
    cos --> monitor
    clb --> monitor
```

## Security & High Availability
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- Can you clarify what the term "Kwap" refers to in your original design notes?
- What are the expected peak concurrent users and transaction volume during exam periods?
- How much video storage (in TB) do you anticipate needing initially and over the next 12 months?
- Do you have any data residency or compliance requirements for storing learner data in Thailand?
- Which lightweight queue technology (e.g., SQS, RabbitMQ, Redis) do you prefer or already have expertise with?
