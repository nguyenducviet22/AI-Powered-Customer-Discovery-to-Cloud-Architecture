# Solution Architecture Proposal: trap3_reversal_conflict

## Executive Summary
- **Client Context:** EdTech Learning Platform providing online courses, planning expansion to Thailand next year. CTO Khoa and CEO Mai discussed architecture, cost constraints and availability requirements.
- **Domain:** Education Technology (Online Learning Platform)
- **Detected Scale / Metrics:** Budget $300 per month, Planned expansion to Thailand in the next year

This proposal outlines a Education Technology (Online Learning Platform) architecture for EdTech Learning Platform providing online courses, planning expansion to Thailand next year. CTO Khoa and CEO Mai discussed architecture, cost constraints and availability requirements.. Based on the discovery notes, 7 catalog product(s) were mapped and 1 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Containerized LMS backend
- MySQL database with replication
- Object storage for course video assets
- Simple message queue for event handling

### Non-Functional Requirements
- Multi‑AZ deployment for high availability
- DDoS protection
- Zero downtime during exam season
- Cost‑optimized solution within $300/month

### Constraints & Compliance
- Maximum monthly spend $300, no exceptions
- Timeline: launch Thailand expansion within the next year
- CTO unavailable Thursday and Friday for implementation discussions

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Container orchestration for the LMS backend — Managed Kubernetes provides a native environment for containerized applications, supports multi-AZ clusters, auto‑scaling and zero‑downtime deployments, fitting the need for a containerized LMS. |
| `mysql` | TencentDB for MySQL | Database | Managed MySQL database with replication — TencentDB for MySQL offers built‑in Multi‑AZ high availability and read replicas, satisfying the requirement for MySQL with replication. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for course video assets — Cloud Object Storage delivers durable, scalable storage for large video files at low cost, matching the need for video asset storage. |
| `ckafka` | Cloud Kafka (CKafka) | Messaging / Streaming | Message queue for event handling — Cloud Kafka provides a managed messaging service that can be used as a reliable queue for decoupling events, covering the simple queue requirement. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancing and HA across AZs — Cloud Load Balancer distributes traffic across TKE nodes in multiple AZs, ensuring high availability and enabling zero‑downtime deployments during peak exam periods. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | DDoS protection — Anti‑DDoS Pro offers high‑capacity scrubbing and protection against volumetric attacks, fulfilling the DDoS mitigation requirement. |
| `monitor` | Cloud Monitor | Observability | Observability and alerting — Cloud Monitor provides real‑time metrics, dashboards and alerts to track availability, performance and cost, helping achieve zero‑downtime and stay within budget. |

### Capability Gaps (Out-of-Catalog Requests)
- **Cost‑optimized solution within $300/month**: The catalog does not contain a dedicated cost‑management or budgeting service; cost control must be achieved through sizing and monitoring rather than a specific product.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph Compute["Compute / Containers"]
        tke["Tencent Kubernetes Engine"]
    end
    subgraph Database["Database"]
        mysql["TencentDB for MySQL"]
    end
    subgraph Storage["Storage"]
        cos["Cloud Object Storage"]
    end
    subgraph Messaging["Messaging / Streaming"]
        ckafka["Cloud Kafka"]
    end
    subgraph Networking["Networking"]
        clb["Cloud Load Balancer"]
    end
    subgraph Security["Security"]
        antiddos["Anti-DDoS Pro"]
    end
    subgraph Observability["Observability"]
        monitor["Cloud Monitor"]
    end
    users["End Users"]
    users --> clb
    clb --> tke
    tke --> mysql
    tke --> cos
    tke --> ckafka
    antiddos --> clb
    antiddos --> tke
    monitor --> tke
    monitor --> mysql
    monitor --> cos
    monitor --> ckafka
    monitor --> clb
```

## Security & High Availability
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the expected peak concurrent user count during exam periods?
- Approximately how many terabytes of video content will be stored and what growth rate is anticipated?
- Which cloud regions are preferred or required for data residency, especially for Thai users?
- What level of RPO/RTO is required for the MySQL replication and backups?
- Do you have any compliance or regulatory standards (e.g., GDPR, Thai PDPA) that must be met?
- What simple queue technology are you comfortable with (e.g., AWS SQS, RabbitMQ, Azure Queue)?
