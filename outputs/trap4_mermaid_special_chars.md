# Solution Architecture Proposal: trap4_mermaid_special_chars

## Executive Summary
- **Client Context:** Regional bank modernizing retail banking front-end to cloud over a 12-month phased migration, integrating with on-prem Core Banking (v2.1) via dedicated line to Hà Nội DC, Card Switch (Visa/MC) Gateway #2, and legacy Report Engine (Crystal 8.5). Customer app backend uses containerized microservices with relational DB auto-failover, web tier behind WAF, audit logs to object storage with retention.
- **Domain:** Retail Banking / Financial Services
- **Detected Scale / Metrics:** To be sized

This proposal outlines a Retail Banking / Financial Services architecture for Regional bank modernizing retail banking front-end to cloud over a 12-month phased migration, integrating with on-prem Core Banking (v2.1) via dedicated line to Hà Nội DC, Card Switch (Visa/MC) Gateway #2, and legacy Report Engine (Crystal 8.5). Customer app backend uses containerized microservices with relational DB auto-failover, web tier behind WAF, audit logs to object storage with retention.. Based on the discovery notes, 8 catalog product(s) were mapped and 5 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Migrate retail banking front-end to cloud in phased approach over 12 months
- Integrate with Core Banking v2.1 (on-prem) via API-GW in Hà Nội DC over dedicated line
- Connect to Card Switch (Visa/MC) Gateway #2
- Integrate with legacy Report Engine (Crystal 8.5) for batch/nightly processing
- Deploy customer app backend as containerized microservices with relational database auto-failover
- Place web tier behind Web Application Firewall (WAF)
- Handle partner callback URL: https://partner.example.vn/cb?id=1&type=A|B
- Send audit logs to object storage with retention policy

### Non-Functional Requirements
- High availability: relational DB with auto-failover
- Security: WAF protection for web tier
- Security/compliance: audit logs stored in object storage with retention
- Network: dedicated line for Core Banking integration to Hà Nội DC
- Phased migration timeline: 12 months
- Security review required before sharing network diagram

### Constraints & Compliance
- 12-month phased migration timeline
- Core Banking remains on-prem in Hà Nội DC (region constraint)
- Dedicated line required for Core Banking connectivity
- Security review gating network diagram sharing
- Compliance: audit log retention requirements

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Container orchestration platform for customer app backend microservices — Managed Kubernetes service supporting containerized microservices, autoscaling, multi-AZ HA, and rolling updates for phased migration. |
| `mysql` | TencentDB for MySQL | Database | Managed relational database with auto-failover for customer app backend — Provides Multi-AZ high availability, automated backups, and read replicas meeting relational DB auto-failover requirement. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall protecting web tier — Protects against OWASP Top 10, SQL injection, XSS, and credential stuffing, satisfying WAF requirement for web tier security. |
| `apigw` | API Gateway | Networking / API | API Gateway for external integrations — Manages API routing, rate limiting, authentication, and throttling for Core Banking API-GW, Card Switch Gateway, and partner callback URLs. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Network isolation and hybrid connectivity — Provides private virtual network with subnets, route tables, and Direct Connect/VPN support for dedicated line to Hà Nội DC on-prem Core Banking. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for audit logs with retention — Highly durable, scalable object storage supporting retention policies for compliance audit log storage. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized log collection and audit trail retention — Collects, indexes, and retains audit logs in real-time; can ship logs to COS for long-term retention and compliance. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancer for web tier high availability — Distributes traffic across web tier instances, provides SSL termination and high availability for the web tier behind WAF. |

### Capability Gaps (Out-of-Catalog Requests)
- **Migrate retail banking front-end to cloud in phased approach over 12 months**: This is a project management timeline requirement; no product in catalog provides migration planning or phased migration orchestration.
- **Integrate with legacy Report Engine (Crystal 8.5) for batch/nightly processing**: No product in catalog specifically supports integration with legacy Crystal Reports 8.5; may require custom integration via file transfer, database replication, or on-premises connectivity not covered by catalog products.
- **Phased migration timeline: 12 months**: Project timeline constraint, not a product capability.
- **Security review required before sharing network diagram**: Governance process requirement; no product in catalog enforces security review workflows for diagram sharing.
- **Security review gating network diagram sharing**: Governance process requirement; no product in catalog enforces security review workflows for diagram sharing.

## Architecture Diagram

```mermaid
flowchart TB
  subgraph Edge["Edge Services"]
    waf["Web Application Firewall"]
    apigw["API Gateway"]
  end

  subgraph VPC["Virtual Private Cloud"]
    clb["Cloud Load Balancer"]
    tke["Tencent Kubernetes Engine"]
    mysql["TencentDB for MySQL"]
    cos["Cloud Object Storage"]
    cls["Cloud Log Service"]
  end

  waf --> clb
  apigw --> tke
  clb --> tke
  tke --> mysql
  tke --> cos
  tke --> cls
  cls --> cos
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What are the expected transaction volumes and peak loads for the retail banking front-end to size cloud resources?
- What are the specific latency and bandwidth requirements for the dedicated line to Core Banking API-GW in Hà Nội DC?
- What are the data residency and regulatory compliance requirements for audit logs stored in object storage?
- How will the legacy Report Engine (Crystal 8.5) batch/nightly integration be architected in the cloud environment?
- What are the disaster recovery and RPO/RTO requirements for the containerized microservices and relational database?
