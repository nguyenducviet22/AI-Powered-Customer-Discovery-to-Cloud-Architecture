# Solution Architecture Proposal: scenario_01_ecommerce_flash_sale

## Executive Summary
- **Client Context:** ShopVN is an e-commerce platform experiencing site crashes during flash sales (11.11, 12.12) due to traffic spikes from ~5k CCU to 80k-100k CCU within 15 minutes. Currently on a single bare-metal server with MySQL. CTO Hung wants to migrate to microservices on managed Kubernetes (Dockerfiles ready). Ops Lan is concerned about negative inventory and MySQL write bottlenecks, proposing Redis cache and Kafka message queue. They have ~12TB of product images loading slowly in Central/Northern regions, needing object storage + CDN. They've suffered price-scraping bots and SQL injection, requiring WAF. Budget must optimize cost on normal days, scale aggressively during campaigns. Timeline: go-live before Lunar New Year (6 weeks). They are very worried about losing orders, so Multi-AZ DB needs confirmation. Attendees: Hung (CTO), Lan (Ops), Minh (PM).
- **Domain:** E-commerce / Flash Sales Platform
- **Detected Scale / Metrics:** Normal traffic: ~5,000 concurrent users (CCU), Flash sale peak: 80,000-100,000 CCU within 15 minutes, Product image library: ~12 TB of images and banners, Current infrastructure: 1 bare-metal server with co-located MySQL

This proposal outlines a E-commerce / Flash Sales Platform architecture for ShopVN is an e-commerce platform experiencing site crashes during flash sales (11.11, 12.12) due to traffic spikes from ~5k CCU to 80k-100k CCU within 15 minutes. Currently on a single bare-metal server with MySQL. CTO Hung wants to migrate to microservices on managed Kubernetes (Dockerfiles ready). Ops Lan is concerned about negative inventory and MySQL write bottlenecks, proposing Redis cache and Kafka message queue. They have ~12TB of product images loading slowly in Central/Northern regions, needing object storage + CDN. They've suffered price-scraping bots and SQL injection, requiring WAF. Budget must optimize cost on normal days, scale aggressively during campaigns. Timeline: go-live before Lunar New Year (6 weeks). They are very worried about losing orders, so Multi-AZ DB needs confirmation. Attendees: Hung (CTO), Lan (Ops), Minh (PM).. Based on the discovery notes, 15 catalog product(s) were mapped and 1 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Migrate to microservices architecture on managed Kubernetes (no self-managed control plane)
- Implement in-memory cache (Redis) to handle concurrent checkout reads and prevent negative inventory
- Introduce message queue (Kafka or equivalent) to buffer orders and decouple from direct MySQL writes
- Offload static assets to object storage with CDN for improved latency in Central/Northern regions
- Deploy Web Application Firewall (WAF) in front of load balancer to mitigate price-scraping bots and SQL injection
- Enable auto-scaling that optimizes cost on normal days and scales aggressively during flash sale campaigns

### Non-Functional Requirements
- High availability: zero downtime during flash sales, no order loss
- Data consistency: prevent overselling (negative inventory) under extreme concurrency
- Low latency: fast image delivery across all regions (Central, Northern)
- Security: protect against automated scraping and injection attacks
- Scalability: handle 20x traffic spike within minutes
- Cost efficiency: minimal baseline cost, pay-for-burst during campaigns

### Constraints & Compliance
- Go-live deadline: 6 weeks (before Lunar New Year)
- Budget: optimize for normal-day cost, allow aggressive scaling only during campaigns
- Existing Dockerfiles ready for microservices
- Must use managed Kubernetes service (no control plane management)
- Multi-AZ database deployment required? (client very worried about losing orders)
- Compliance: likely need data residency in Vietnam regions

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes platform for microservices — Provides fully managed Kubernetes control plane, multi-AZ cluster deployment, horizontal pod autoscaling (HPA), and cluster autoscaler to handle 20x traffic spikes within minutes. Supports existing Dockerfiles and serverless pods for cost optimization on normal days. |
| `cvm` | Cloud Virtual Machine (CVM) | Compute | Auto Scaling worker nodes for TKE cluster — Underlying compute instances for Kubernetes pods; supports Auto Scaling groups, spot/on-demand mix, and flexible CPU/memory configurations to optimize baseline cost and scale aggressively during flash sales. |
| `redis` | TencentDB for Redis | Database / Cache | In-memory cache for inventory and session management — Sub-millisecond reads/writes with atomic operations (Lua scripts) to prevent negative inventory under extreme concurrency; supports replication and Multi-AZ for high availability during flash sales. |
| `ckafka` | Cloud Kafka (CKafka) | Messaging / Streaming | Message queue for order buffering and async decoupling — Managed Apache Kafka with high throughput and durability to buffer order spikes, decouple microservices from direct MySQL writes, and ensure no order loss during traffic surges. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for product images and banners — Highly durable, scalable storage for 12 TB of static assets; integrates with CDN for edge caching and supports multi-region replication for data residency. |
| `cdn` | Content Delivery Network (CDN) | Networking / Edge | Content Delivery Network for low-latency image delivery — Global edge caching network with nodes in Central/Northern Vietnam to accelerate static asset delivery, reduce origin load, and improve user experience during flash sales. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall for application-layer protection — Protects against OWASP Top 10, SQL injection, and price-scraping bots; deployed in front of load balancer to inspect and filter malicious traffic before it reaches microservices. |
| `clb` | Cloud Load Balancer (CLB) | Networking | High-availability Layer 4/7 load balancer — Distributes traffic across TKE pods and CVM instances, provides SSL termination, health checks, and seamless scaling during traffic spikes; essential for zero-downtime flash sales. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Isolated network foundation with multi-AZ subnets — Provides private network segmentation, route tables, NAT Gateway, and VPN/Direct Connect for hybrid/compliance needs; enables multi-AZ deployment for all managed services. |
| `mysql` | TencentDB for MySQL | Database | Managed MySQL with Multi-AZ HA for order persistence — Offers automated Multi-AZ failover, read replicas for scaling reads, and ACID transactions to guarantee order consistency; addresses client's fear of losing orders. |
| `monitor` | Cloud Monitor | Observability | Real-time metrics, dashboards, and alerting — Provides infrastructure and application metrics (CPU, memory, latency) to drive autoscaling policies, detect anomalies, and ensure SLA compliance during campaigns. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized log collection and audit trail — Aggregates logs from all microservices, databases, and network components for security auditing, debugging, and compliance retention. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and access management for least-privilege control — Enables fine-grained RBAC, MFA, and policy-based access to cloud resources, reducing risk of unauthorized changes during high-pressure events. |
| `kms` | Key Management Service (KMS) | Security | Managed cryptographic key lifecycle for data encryption — Secures sensitive data (PII, payment info) with envelope encryption, automatic key rotation, and compliance with data protection regulations. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | Volumetric DDoS protection for flash sale availability — High-capacity scrubbing against SYN floods, CC attacks, and volumetric DDoS that could accompany flash sale traffic, ensuring network-layer availability. |

### Capability Gaps (Out-of-Catalog Requests)
- **Compliance: likely need data residency in Vietnam regions**: Data residency is achieved by deploying resources in a Vietnam region; no specific product in the catalog enforces residency—it is a region selection and contractual matter.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph SG_EDGE["Edge Security"]
        antiddos["Anti-DDoS Pro Advanced"]
        waf["Web Application Firewall"]
    end
    subgraph SG_NETWORK["Network Layer"]
        clb["Cloud Load Balancer"]
        vpc["Virtual Private Cloud"]
    end
    subgraph SG_COMPUTE["Compute Layer"]
        tke["Tencent Kubernetes Engine"]
        cvm["Cloud Virtual Machine"]
    end
    subgraph SG_DATA["Data Layer"]
        redis["TencentDB for Redis"]
        mysql["TencentDB for MySQL"]
        ckafka["Cloud Kafka"]
    end
    subgraph SG_STORAGE["Storage & Delivery"]
        cos["Cloud Object Storage"]
        cdn["Content Delivery Network"]
    end
    subgraph SG_OBSERVABILITY["Observability"]
        monitor["Cloud Monitor"]
        cls["Cloud Log Service"]
    end
    subgraph SG_SECURITY["Security & Governance"]
        cam["Cloud Access Management"]
        kms["Key Management Service"]
    end

    User((User)) --> antiddos
    antiddos --> waf
    waf --> clb
    clb --> vpc
    vpc --> tke
    tke --> cvm
    tke --> redis
    tke --> mysql
    tke --> ckafka
    tke --> cos
    cos --> cdn
    cdn --> User

    tke -.-> monitor
    tke -.-> cls
    redis -.-> monitor
    redis -.-> cls
    mysql -.-> monitor
    mysql -.-> cls
    ckafka -.-> monitor
    ckafka -.-> cls
    cos -.-> monitor
    cos -.-> cls
    cdn -.-> monitor
    cdn -.-> cls
    clb -.-> monitor
    clb -.-> cls
    vpc -.-> monitor
    vpc -.-> cls

    cam --> tke
    cam --> redis
    cam --> mysql
    cam --> ckafka
    cam --> cos
    cam --> cdn
    cam --> clb
    cam --> vpc
    kms --> redis
    kms --> mysql
    kms --> cos
    kms --> ckafka
```
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- Which managed Kubernetes service do you prefer (e.g., EKS, GKE, AKS, or local provider) and what are the networking/VPC requirements?
- For the order buffering queue: what are the acceptable latency and durability guarantees? Do you need exactly-once processing or at-least-once with idempotency?
- Regarding Multi-AZ MySQL: is synchronous replication required, or is asynchronous with automated failover sufficient? What is the RPO/RTO target?
- Which CDN provider and edge locations cover Central/Northern Vietnam adequately? Do you need signed URLs or token authentication for images?
- What WAF rule sets and bot mitigation policies are needed beyond OWASP Top 10? Should we integrate with a threat intelligence feed?
