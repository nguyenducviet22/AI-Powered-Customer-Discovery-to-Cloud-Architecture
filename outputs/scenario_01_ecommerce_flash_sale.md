# Solution Architecture Proposal: scenario_01_ecommerce_flash_sale

## Executive Summary
- **Client Context:** ShopVN is an e‑commerce platform experiencing severe crashes during flash‑sale events. They run on a single bare‑metal server with MySQL, see 5k concurrent users normally and 80‑100k during 15‑minute flash sales, and have a 12TB product image library. The team (CTO, Ops, PM) wants to move to managed Kubernetes microservices, add caching, queuing, object storage with CDN, and a WAF, while keeping costs low and launching within 6 weeks before Lunar New Year.
- **Domain:** E-commerce / Online Retail
- **Detected Scale / Metrics:** ~5,000 concurrent users (CCU) during normal operation, 80,000‑100,000 CCU spikes within 15 minutes during flash sales, 12 TB of product images and banners, Flash‑sale events on 11.11 and 12.12 causing site crashes

This proposal outlines a E-commerce / Online Retail architecture for ShopVN is an e‑commerce platform experiencing severe crashes during flash‑sale events. They run on a single bare‑metal server with MySQL, see 5k concurrent users normally and 80‑100k during 15‑minute flash sales, and have a 12TB product image library. The team (CTO, Ops, PM) wants to move to managed Kubernetes microservices, add caching, queuing, object storage with CDN, and a WAF, while keeping costs low and launching within 6 weeks before Lunar New Year.. Based on the discovery notes, 12 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Migrate monolithic app to microservices on a managed Kubernetes control plane
- Deploy Redis (or similar) as an in‑memory cache for inventory checks
- Implement a message queue (Kafka or equivalent) to buffer order writes
- Use object storage for the 12 TB image library with CDN edge caching
- Place a Web Application Firewall (WAF) in front of the load balancer
- Provision a highly available MySQL (or compatible) database with Multi‑AZ replication

### Non-Functional Requirements
- High availability with no order loss during spikes
- Automatic scaling to handle 100k+ CCU during campaigns, but cost‑optimized on normal days
- Low latency checkout experience
- Security against bots, price‑scraping, and SQL injection (WAF)
- Data durability and backup for order data
- Compliance with regional data residency if required

### Constraints & Compliance
- Budget must be optimized for baseline traffic; aggressive scaling only during campaigns
- Go‑live deadline: 6 weeks before Lunar New Year
- Do not self‑manage the Kubernetes control plane (use managed service)
- Potential need for Multi‑AZ database deployment
- Current infrastructure is a single bare‑metal server (migration window limited)

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes control plane for microservices — Provides a fully managed K8s service with autoscaling, multi‑AZ clusters, and serverless pods, matching the requirement to migrate the monolith to microservices without self‑managing the control plane. |
| `redis` | TencentDB for Redis | Database / Cache | In‑memory cache for inventory checks — TencentDB for Redis offers sub‑millisecond reads and write‑through capabilities, ideal for fast inventory look‑ups during flash‑sale spikes. |
| `ckafka` | Cloud Kafka (CKafka) | Messaging / Streaming | Message queue for order buffering — Managed Apache Kafka service delivers high‑throughput, durable streaming queues to decouple order writes and absorb traffic bursts. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for 12 TB product image library — Cloud Object Storage provides virtually unlimited, highly durable storage for large binary assets such as product images. |
| `cdn` | Content Delivery Network (CDN) | Networking / Edge | Edge CDN for caching product images — Global edge network accelerates delivery of static assets, reducing latency for end‑users and offloading bandwidth from origin storage. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall protecting inbound traffic — WAF shields the e‑commerce site from OWASP Top 10 attacks, bots, price‑scraping, and SQL injection, fulfilling the security requirement. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancer distributing traffic to TKE nodes and integrating WAF — Cloud Load Balancer offers L4/L7 traffic distribution, SSL termination, and works with WAF to ensure high availability during flash‑sale spikes. |
| `mysql` | TencentDB for MySQL | Database | Highly available MySQL database with Multi‑AZ replication — TencentDB for MySQL delivers managed, HA, multi‑AZ deployment with automated backups, meeting the need for durable order data storage. |
| `monitor` | Cloud Monitor | Observability | Observability and autoscaling metrics — Cloud Monitor provides real‑time metrics, dashboards, and alerts that drive automatic scaling policies for both compute and database layers. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized logging for audit and troubleshooting — Cloud Log Service aggregates application and infrastructure logs, supporting compliance, debugging, and incident response. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and access management for secure operations — CAM enables fine‑grained RBAC, MFA, and least‑privilege policies across all provisioned services. |
| `kms` | Key Management Service (KMS) | Security | Encryption key management for data at rest — KMS manages encryption keys for COS, MySQL, and other services, ensuring data‑residency compliance and PCI‑DSS requirements. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph SG_Network["Networking"]
        cdn["Content Delivery Network"]
        waf["Web Application Firewall"]
        clb["Cloud Load Balancer"]
    end
    subgraph SG_Compute["Compute"]
        tke["Tencent Kubernetes Engine"]
    end
    subgraph SG_Storage["Storage"]
        cos["Cloud Object Storage"]
    end
    subgraph SG_Cache["Cache"]
        redis["TencentDB for Redis"]
    end
    subgraph SG_DB["Database"]
        mysql["TencentDB for MySQL"]
    end
    subgraph SG_Messaging["Messaging"]
        ckafka["Cloud Kafka"]
    end
    subgraph SG_Security["Security"]
        cam["Cloud Access Management"]
        kms["Key Management Service"]
    end
    subgraph SG_Observability["Observability"]
        monitor["Cloud Monitor"]
        cls["Cloud Log Service"]
    end

    cdn --> waf
    waf --> clb
    clb --> tke
    tke --> redis
    tke --> mysql
    tke --> ckafka
    tke --> cos
    cos --> cdn

    monitor --> tke
    monitor --> mysql
    monitor --> redis
    monitor --> ckafka
    monitor --> clb

    cls --> tke
    cls --> mysql
    cls --> redis
    cls --> ckafka
    cls --> clb

    cam --> tke
    cam --> mysql
    cam --> redis
    cam --> ckafka
    cam --> cos

    kms --> cos
    kms --> mysql
    kms --> redis
```

## Security & High Availability
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- Which cloud provider(s) are you evaluating or have existing contracts with?
- What is the target order‑per‑second rate you need to sustain during the peak 15‑minute flash‑sale window?
- Do you have a preferred CDN vendor, or are you open to the cloud provider’s native CDN service?
- What is the maximum budget you can allocate for the managed Kubernetes and supporting services (e.g., Redis, Kafka, storage) over a year?
- Do you have any regulatory or data‑residency requirements that would dictate specific regions or Multi‑AZ configurations for the database?
- Are there existing CI/CD pipelines or tooling that need to integrate with the new Kubernetes environment?
