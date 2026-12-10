# Solution Architecture Proposal: scenario_01_ecommerce_flash_sale

## Executive Summary
- **Client Context:** ShopVN is an e‑commerce platform experiencing crashes during flash‑sale events. Attendees were CTO Hung, Ops lead Lan, and PM Minh. They run on a single bare‑metal server with MySQL and plan to move to a managed Kubernetes microservices architecture before Lunar New Year (6 weeks).
- **Domain:** E-commerce / Online Retail
- **Detected Scale / Metrics:** Normal traffic ~5,000 concurrent users (CCU), Flash‑sale spikes to 80,000‑100,000 CCU within 15 minutes, Product image library ~12 TB, Current single bare‑metal server hosting app and MySQL

This proposal outlines a E-commerce / Online Retail architecture for ShopVN is an e‑commerce platform experiencing crashes during flash‑sale events. Attendees were CTO Hung, Ops lead Lan, and PM Minh. They run on a single bare‑metal server with MySQL and plan to move to a managed Kubernetes microservices architecture before Lunar New Year (6 weeks).. Based on the discovery notes, 9 catalog product(s) were mapped and 2 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Migrate application to microservices on a managed Kubernetes service (no self‑managed control plane)
- Introduce an in‑memory cache (e.g., Redis) for inventory lookups
- Implement a message queue (Kafka or equivalent) to buffer order writes
- Deploy managed MySQL (or compatible) with Multi‑AZ high availability
- Store images in object storage with CDN edge caching
- Place a Web Application Firewall (WAF) in front of the load balancer
- Automated scaling to handle flash‑sale traffic bursts

### Non-Functional Requirements
- High availability for order processing (prevent overselling, Multi‑AZ DB)
- Low latency checkout during peak spikes
- Security against price‑scraping bots and SQL injection (WAF, rate limiting)
- Cost optimization on normal days with aggressive scaling only during campaigns
- Compliance with data residency (Central/Northern region performance) and any applicable local regulations
- Six‑week timeline for production go‑live

### Constraints & Compliance
- Budget focused on cost efficiency; must scale up only during campaigns
- Timeline: production ready before Lunar New Year (≈6 weeks)
- Do not self‑manage Kubernetes control plane; require managed service
- Potential need for Multi‑AZ database deployment
- Performance must improve for Central/Northern regions

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes platform for microservices with autoscaling and multi-AZ support — Provides the required managed K8s service (no self‑managed control plane) and can automatically scale pods during flash‑sale spikes. |
| `redis` | TencentDB for Redis | Database / Cache | In‑memory cache for inventory lookups — Offers sub‑millisecond read latency to cache inventory data, reducing DB load during high‑concurrency sales. |
| `ckafka` | Cloud Kafka (CKafka) | Messaging / Streaming | Managed Kafka queue for buffering order writes — Ensures reliable, high‑throughput event streaming to decouple order processing from the front‑end during traffic bursts. |
| `mysql` | TencentDB for MySQL | Database | Managed MySQL with Multi‑AZ high availability for order data — Provides a fully managed relational database with built‑in HA across zones, meeting the HA and compliance needs. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for product images — Scalable, durable storage for the 12 TB image library, serving as the origin for CDN distribution. |
| `cdn` | Content Delivery Network (CDN) | Networking / Edge | Edge CDN for accelerating image delivery — Caches static assets at edge nodes, reducing latency for users in Central/Northern regions. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall in front of the load balancer — Protects the application against OWASP Top 10 attacks, price‑scraping bots, and SQL injection. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancer distributing traffic to TKE nodes — Provides high‑availability Layer 7 load balancing and works with WAF to handle flash‑sale traffic spikes. |
| `monitor` | Cloud Monitor | Observability | Cloud Monitor for metrics, alerts, and autoscaling triggers — Collects real‑time metrics to drive automatic scaling policies and ensures SLA monitoring. |

### Capability Gaps (Out-of-Catalog Requests)
- **Compliance with data residency (Central/Northern region performance)**: Region selection is a configuration choice of the services, not a distinct product in the catalog.
- **Six‑week timeline for production go‑live**: Project schedule is a timeline constraint, not a cloud product.

## Architecture Diagram

```mermaid
flowchart TB
    user["User"]
    cdn["Content Delivery Network"]
    waf["Web Application Firewall"]
    clb["Cloud Load Balancer"]
    tke["Tencent Kubernetes Engine"]
    redis["TencentDB for Redis"]
    ckafka["Cloud Kafka"]
    mysql["TencentDB for MySQL"]
    cos["Cloud Object Storage"]
    monitor["Cloud Monitor"]

    subgraph SG_FRONTEND["Frontend"]
        cdn
        waf
        clb
    end

    subgraph SG_COMPUTE["Compute"]
        tke
    end

    subgraph SG_DATA["Data Layer"]
        redis
        ckafka
        mysql
    end

    subgraph SG_STORAGE["Storage"]
        cos
    end

    subgraph SG_OBSERV["Observability"]
        monitor
    end

    user --> cdn
    cdn --> waf
    waf --> clb
    clb --> tke
    tke --> redis
    tke --> ckafka
    tke --> mysql
    tke --> cos

    monitor --> user
    monitor --> cdn
    monitor --> waf
    monitor --> clb
    monitor --> tke
    monitor --> redis
    monitor --> ckafka
    monitor --> mysql
    monitor --> cos
```

## Security & High Availability
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- Which cloud provider(s) are you evaluating or have existing contracts with?
- What is the expected order volume (transactions per second) during the peak 15‑minute flash‑sale window?
- Do you have any compliance or data residency requirements that dictate specific regions or zones for storage and compute?
- What is the target budget range for the managed Kubernetes and supporting services (e.g., DB, cache, CDN)?
- Are you open to using a managed MySQL compatible service (e.g., Aurora, CloudSQL) or do you need to retain the current MySQL version/features?
