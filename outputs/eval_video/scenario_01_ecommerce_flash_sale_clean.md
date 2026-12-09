# Solution Architecture Proposal: scenario_01_ecommerce_flash_sale

## Executive Summary
- **Client Context:** ShopVN, an e‑commerce platform, meeting on Nov 14 with CTO Hung, Ops Lan, PM Minh discussing migration from a single bare‑metal server to cloud‑native microservices on Kubernetes, addressing flash‑sale load spikes, inventory integrity, image storage, security, and cost constraints.
- **Domain:** E-commerce
- **Detected Scale / Metrics:** Normal traffic ~5k concurrent users (CCU), Flash‑sale peak 80k‑100k CCU within 15 min, Image library ~12 TB

This proposal outlines a E-commerce architecture for ShopVN, an e‑commerce platform, meeting on Nov 14 with CTO Hung, Ops Lan, PM Minh discussing migration from a single bare‑metal server to cloud‑native microservices on Kubernetes, addressing flash‑sale load spikes, inventory integrity, image storage, security, and cost constraints.. Based on the discovery notes, 8 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Migrate to managed Kubernetes (no self‑managed control plane)
- Implement microservices architecture using Docker containers
- Deploy Redis (or similar) as in‑memory cache for inventory
- Introduce a message queue (Kafka or equivalent) to buffer orders
- Use object storage for 12 TB of product images
- Configure CDN to serve images globally
- Place a WAF in front of the load balancer
- Provide load balancer for web traffic
- Ensure MySQL (or compatible) database with possible Multi‑AZ replication

### Non-Functional Requirements
- High availability for order processing and DB (Multi‑AZ)
- Prevent overselling through cache and queue consistency
- Autoscale compute resources to handle 80k‑100k CCU spikes while optimizing cost during normal traffic
- Low latency image delivery via CDN
- Security against bots, SQL injection, and other attacks (WAF)
- Data durability for 12 TB image store
- Rapid deployment within 6‑week timeline

### Constraints & Compliance
- Budget must be optimized for normal days with aggressive scaling only during campaigns
- Go‑live before Lunar New Year (≈6 weeks)
- No self‑managed Kubernetes control plane – require managed service
- Potential regional latency concerns for Central/Northern users
- Must avoid order loss – need DB high availability

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes platform for microservices and autoscaling — Provides a fully managed Kubernetes control plane (no self‑managed control plane) to run Docker‑based microservices, supports multi‑AZ clusters and automatic scaling to handle flash‑sale traffic spikes. |
| `redis` | TencentDB for Redis | Database / Cache | In‑memory cache for inventory state — TencentDB for Redis offers sub‑millisecond reads/writes, ideal for caching inventory during flash sales and preventing overselling. |
| `ckafka` | Cloud Kafka (CKafka) | Messaging / Streaming | Message queue for order buffering — Managed Apache Kafka service enables high‑throughput, durable order streams, decoupling order intake from downstream processing. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for product images — Cloud Object Storage provides highly durable, scalable storage for the 12 TB image library with built‑in redundancy. |
| `cdn` | Content Delivery Network (CDN) | Networking / Edge | Global content delivery for images — CDN caches images at edge nodes worldwide, delivering low‑latency access and offloading traffic from origin storage. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall protecting the front‑end — WAF shields the application and APIs from OWASP Top 10 attacks, SQL injection, bots, and other web threats. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancer for web traffic — Cloud Load Balancer distributes incoming requests across TKE worker nodes, supports SSL termination and high availability. |
| `mysql` | TencentDB for MySQL | Database | Managed MySQL database with Multi‑AZ HA — TencentDB for MySQL offers built‑in Multi‑AZ replication, automated backups, and read replicas to ensure high availability and durability of order data. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
    client["Client"]
    tke["Tencent Kubernetes Engine"]
    redis["TencentDB for Redis"]
    ckafka["Cloud Kafka"]
    cos["Cloud Object Storage"]
    cdn["Content Delivery Network"]
    waf["Web Application Firewall"]
    clb["Cloud Load Balancer"]
    mysql["TencentDB for MySQL"]

    subgraph Compute["Compute / Containers"]
        tke
    end
    subgraph DatabaseCache["Database / Cache"]
        redis
        mysql
    end
    subgraph Messaging["Messaging / Streaming"]
        ckafka
    end
    subgraph Storage["Storage"]
        cos
    end
    subgraph NetworkingEdge["Networking / Edge"]
        cdn
    end
    subgraph Security["Security"]
        waf
    end
    subgraph Networking["Networking"]
        clb
    end

    client --> cdn
    cdn --> waf
    waf --> clb
    clb --> tke
    tke --> redis
    tke --> mysql
    tke --> ckafka
    tke --> cos
    cos --> cdn
```

## Security & High Availability
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.

## Open Questions
- Which cloud provider(s) are you evaluating or have existing contracts with?
- What is the expected number of orders per flash‑sale event and the required order‑processing latency SLA?
- Do you have a preferred CDN vendor or any existing contracts for content delivery?
- Will you retain the current MySQL engine or consider a managed Aurora/CloudSQL alternative with built‑in Multi‑AZ?
- Are there any compliance or data residency requirements for the image storage or customer data?
