# Solution Architecture Proposal: scenario_01_ecommerce_flash_sale_notes

## Executive Summary
- **Client Context:** An e‑commerce retailer running a single bare‑metal server with MySQL wants to modernize for flash‑sale events (11.11, 12.12, Lunar New Year). They need a managed Kubernetes migration, caching, queuing, media delivery, security, and high‑availability database, with a six‑week deadline before the next campaign.
- **Domain:** E-commerce / Online Retail
- **Detected Scale / Metrics:** Baseline traffic ~5,000 concurrent users (CCU), Flash‑sale spikes to 80,000‑100,000 CCU within 15 minutes at midnight, ~12 TB of product images and banners stored in object storage

This proposal outlines a E-commerce / Online Retail architecture for An e‑commerce retailer running a single bare‑metal server with MySQL wants to modernize for flash‑sale events (11.11, 12.12, Lunar New Year). They need a managed Kubernetes migration, caching, queuing, media delivery, security, and high‑availability database, with a six‑week deadline before the next campaign.. Based on the discovery notes, 9 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Migrate monolithic app to microservices on a managed Kubernetes control plane
- Deploy Redis as an in‑memory cache for inventory locking during checkout
- Implement Kafka (or equivalent) as a message queue to buffer orders
- Store media assets in object storage and serve via a CDN
- Place a WAF in front of the load balancer to block bots and SQL‑injection attacks
- Configure the database with Multi‑AZ for high availability and automatic failover

### Non-Functional Requirements
- Autoscale aggressively only during campaign windows while keeping baseline resources lean
- Optimize costs on regular 5K CCU days
- Support rapid traffic spikes up to 100K CCU with low latency
- Maintain high availability and zero order loss
- Reduce latency for media delivery nationwide

### Constraints & Compliance
- Six‑week timeline to go live before Lunar New Year campaign
- Prefer managed services to avoid operational overhead of self‑managed Kubernetes
- Budget emphasis on cost optimization for non‑peak periods
- Storage requirement of ~12 TB for images
- No existing multi‑AZ database; must be introduced

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes control plane for microservices migration and autoscaling — Provides a fully managed K8s service with multi-AZ clusters, auto scaling, and integration with other cloud services, enabling rapid migration of the monolith and handling flash‑sale traffic spikes. |
| `redis` | TencentDB for Redis | Database / Cache | In-memory cache for inventory locking during checkout — Low‑latency key‑value store ideal for flash‑sale inventory cache and session state, ensuring sub‑millisecond access. |
| `ckafka` | Cloud Kafka (CKafka) | Messaging / Streaming | Distributed message queue for order buffering — Managed Kafka service offers high‑throughput, durable streaming to decouple order intake from processing during peak spikes. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for ~12 TB of product images and media assets — Scalable, durable object storage suitable for large volumes of static media required by the e‑commerce site. |
| `cdn` | Content Delivery Network (CDN) | Networking / Edge | Edge CDN to accelerate media delivery nationwide — Caches static assets at global edge nodes, reducing latency for image delivery across the country. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall in front of the load balancer — Protects the application from bots, SQL‑injection, and OWASP Top 10 attacks, meeting security and compliance needs. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancer to distribute traffic to TKE nodes and integrate with WAF — Provides high‑availability Layer 7 traffic distribution and SSL termination, essential for handling flash‑sale traffic bursts. |
| `mysql` | TencentDB for MySQL | Database | Managed MySQL with Multi-AZ HA for order data — Offers built‑in multi‑AZ replication, automatic failover, and backup, ensuring zero order loss and high availability. |
| `monitor` | Cloud Monitor | Observability | Monitoring and alerting for autoscaling triggers and SLA tracking — Collects real‑time metrics to drive aggressive autoscaling during campaigns and to monitor baseline performance for cost optimization. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
subgraph SG_NET["Networking"]
    cdn["Content Delivery Network"]
    waf["Web Application Firewall"]
    clb["Cloud Load Balancer"]
end
subgraph SG_COMPUTE["Compute"]
    tke["Tencent Kubernetes Engine"]
end
subgraph SG_DB["Database"]
    redis["TencentDB for Redis"]
    mysql["TencentDB for MySQL"]
end
subgraph SG_MSG["Messaging"]
    ckafka["Cloud Kafka"]
end
subgraph SG_STORAGE["Storage"]
    cos["Cloud Object Storage"]
end
subgraph SG_OBS["Observability"]
    monitor["Cloud Monitor"]
end

cdn --> waf
waf --> clb
clb --> tke
tke --> redis
tke --> mysql
tke --> ckafka
tke --> cos
monitor --> tke
monitor --> redis
monitor --> mysql
monitor --> ckafka
monitor --> clb
```

## Security & High Availability
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- Can you confirm the exact meaning and expectations behind the phrase "up delivery nationwide" (e.g., latency targets, edge locations, or specific CDN features)?
- Which managed Kubernetes provider do you prefer (EKS, AKS, GKE, or another) and are there any region or compliance restrictions for the control plane?
- What are your SLA and latency requirements for order processing from checkout request to order persistence during peak traffic?
- Do you have any specific compliance requirements (PCI‑DSS, GDPR, etc.) that affect data storage, logging, or encryption for payment and user data?
- What is the expected retention period and throughput for the Kafka topics handling order events?
