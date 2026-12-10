# Solution Architecture Proposal: trap4_mermaid_special_chars

## Executive Summary
- **Client Context:** Regional bank is modernizing its retail banking front‑end by migrating it to the cloud over a 12‑month phased program. The new architecture will consist of containerized microservices backed by a relational database with auto‑failover, a web tier protected by a WAF, and integration points to an on‑prem Core Banking system (v2.1) via a dedicated line to the Hanoi data centre, a Card Switch gateway (Visa/MC), and a legacy nightly Crystal Reports engine. Audit logs must be stored in object storage with retention.
- **Domain:** Banking - Retail Banking
- **Detected Scale / Metrics:** 12‑month phased migration timeline, Nightly batch processing for legacy report engine

This proposal outlines a Banking - Retail Banking architecture for Regional bank is modernizing its retail banking front‑end by migrating it to the cloud over a 12‑month phased program. The new architecture will consist of containerized microservices backed by a relational database with auto‑failover, a web tier protected by a WAF, and integration points to an on‑prem Core Banking system (v2.1) via a dedicated line to the Hanoi data centre, a Card Switch gateway (Visa/MC), and a legacy nightly Crystal Reports engine. Audit logs must be stored in object storage with retention.. Based on the discovery notes, 10 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Integrate cloud front‑end with on‑prem Core Banking (v2.1) via dedicated line
- Connect to Card Switch gateway (Visa/MC)
- Consume legacy Crystal Reports engine batch jobs nightly
- Deploy containerized microservices backend
- Use relational database with automatic failover
- Place web tier behind a Web Application Firewall (WAF)
- Expose partner callback URL https://partner.example.vn/cb?id=1&type=A|B
- Ship audit logs to object storage with defined retention

### Non-Functional Requirements
- High availability for database (auto‑failover)
- Security controls: WAF, dedicated private line, audit logging
- Data retention compliance for audit logs
- Network isolation between cloud and on‑prem core banking
- Scalability to support retail banking traffic growth

### Constraints & Compliance
- Migration must be completed within 12 months
- Integration must use existing dedicated line to Hanoi DC
- Core Banking system version fixed at v2.1 (on‑prem)
- Audit logs retention policy to be defined by security team
- All services must reside in Vietnam region to meet data residency

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Container orchestration platform for microservices — Managed Kubernetes service provides autoscaling, multi-AZ clusters and native support for containerized workloads, matching the requirement to deploy containerized microservices backend. |
| `mysql` | TencentDB for MySQL | Database | Managed relational database with Multi-AZ high availability — TencentDB for MySQL offers automatic failover, automated backups and read/write splitting, satisfying the need for a relational database with auto‑failover. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall protecting the web tier — Provides OWASP Top 10 protection, PCI‑DSS compliance and integrates with web servers, fulfilling the requirement to place the web tier behind a WAF. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for audit logs with retention — Highly durable object storage supports configurable lifecycle policies, enabling secure storage of audit logs with defined retention. |
| `apigw` | API Gateway | Networking / API | API gateway for partner callback URL and Card Switch integration — Manages HTTPS endpoint, authentication, rate limiting and routing, covering the partner callback exposure and secure integration with the Card Switch gateway. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Isolated virtual network and hybrid connectivity hub — Provides private subnets, routing and VPN/Direct Connect capabilities to connect the cloud VPC to the on‑prem Core Banking system over the existing dedicated line, ensuring network isolation. |
| `cvm` | Cloud Virtual Machine (CVM) | Compute | Virtual machines for legacy nightly Crystal Reports batch jobs — CVM instances can run the legacy Crystal Reports engine and schedule nightly batch processing, meeting the requirement to consume legacy reports. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancer for web tier high availability — Distributes inbound traffic across CVM/TKE nodes, provides SSL termination and ensures continuous availability of the front‑end services. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized log collection and retention service — Collects audit logs in real time, supports indexing and retention policies, and can forward logs to COS for long‑term storage. |
| `monitor` | Cloud Monitor | Observability | Monitoring and alerting for performance, SLA and autoscaling — Provides metrics, dashboards and alerts to monitor database HA, traffic growth and service health, supporting scalability and compliance monitoring. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph VPC_Network["Virtual Private Cloud"]
        vpc["Virtual Private Cloud"]
        apigw["API Gateway"]
        waf["Web Application Firewall"]
        clb["Cloud Load Balancer"]
        tke["Tencent Kubernetes Engine"]
        cvm["Cloud Virtual Machine"]
    end

    subgraph Database["Database"]
        mysql["TencentDB for MySQL"]
    end

    subgraph Storage["Storage"]
        cos["Cloud Object Storage"]
    end

    subgraph Observability["Observability"]
        cls["Cloud Log Service"]
        monitor["Cloud Monitor"]
    end

    vpc --> apigw
    apigw --> waf
    waf --> clb
    clb --> tke
    clb --> cvm
    tke --> mysql
    tke --> cos
    tke --> cls
    cvm --> mysql
    cvm --> cos
    tke --> monitor
    cvm --> monitor
    cls --> monitor
    mysql --> monitor
    cos --> monitor
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the expected peak transaction volume (TPS) for the retail front‑end and any latency SLAs for the Card Switch integration?
- What specific retention period and format are required for audit logs, and are there any regulatory standards (e.g., PCI‑DSS, local banking regulations) to comply with?
- Can you provide details on the authentication/authorization mechanisms required for the API‑GW and partner callback endpoint?
- What bandwidth is provisioned on the dedicated line to the Hanoi data centre, and is there a need for redundancy?
- Are there any upcoming regulatory or compliance audits that could impact the cloud architecture choices?
