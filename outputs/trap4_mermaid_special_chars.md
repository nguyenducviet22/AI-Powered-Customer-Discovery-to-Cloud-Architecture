# Solution Architecture Proposal: trap4_mermaid_special_chars

## Executive Summary
- **Client Context:** Regional Bank is modernizing its retail banking front‑end by migrating it to the cloud over a 12‑month phased program. The solution must integrate with on‑prem Core Banking (v2.1) via a dedicated line to the Hanoi data centre, connect to a Visa/MC Card Switch gateway, and consume a legacy nightly Crystal Reports engine. The backend consists of containerised microservices and a relational database with auto‑failover. The web tier must sit behind a WAF and audit logs are required to be stored in object storage with retention.
- **Domain:** Banking / Retail Financial Services
- **Detected Scale / Metrics:** 12‑month phased migration timeline, nightly batch jobs for legacy report engine, dedicated line connectivity to Hanoi DC, containerised microservices (unspecified count), relational DB with auto‑failover

This proposal outlines a Banking / Retail Financial Services architecture for Regional Bank is modernizing its retail banking front‑end by migrating it to the cloud over a 12‑month phased program. The solution must integrate with on‑prem Core Banking (v2.1) via a dedicated line to the Hanoi data centre, connect to a Visa/MC Card Switch gateway, and consume a legacy nightly Crystal Reports engine. The backend consists of containerised microservices and a relational database with auto‑failover. The web tier must sit behind a WAF and audit logs are required to be stored in object storage with retention.. Based on the discovery notes, 10 catalog product(s) were mapped and 1 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Migrate retail banking front‑end to cloud
- Integrate with on‑prem Core Banking v2.1 via API‑GW over dedicated line
- Connect to Card Switch (Visa/MC) gateway
- Consume legacy Crystal Reports 8.5 batch engine (nightly)
- Deploy containerised microservices backend
- Provide relational database with automatic failover
- Place web tier behind a Web Application Firewall (WAF)
- Support partner callback URL https://partner.example.vn/cb?id=1&type=A|B
- Ship audit logs to object storage with defined retention

### Non-Functional Requirements
- High availability for database (auto‑failover)
- Security: WAF, dedicated line, audit logging, compliance with banking regulations
- Data residency: logs and data stored in Vietnam region
- Scalability of microservices to handle peak retail traffic
- Retention policy for audit logs (duration to be defined)
- Low latency for API calls to Core Banking and Card Switch

### Constraints & Compliance
- Migration must be completed within 12 months
- Integration uses dedicated line to Hanoi data centre
- All data and logs must remain within Vietnam jurisdiction
- Compliance with local banking security standards

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes platform to run the containerised microservices backend, providing autoscaling and multi-AZ high availability. — TKE directly supports microservices deployment, autoscaling, and high availability required for the retail banking backend. |
| `tdsql` | TDSQL (Distributed MySQL) | Database | Managed distributed relational database with automatic failover for core transactional data. — TDSQL offers financial‑grade HA and multi‑AZ replication, matching the requirement for a relational DB with auto‑failover. |
| `cvm` | Cloud Virtual Machine (CVM) | Compute | Virtual machines to host the front‑end web tier and to execute the nightly Crystal Reports 8.5 batch jobs. — CVM provides flexible compute for legacy Windows‑based batch workloads and can serve as the web servers behind the load balancer. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Layer‑7 load balancer to distribute traffic to the CVM‑based web tier and terminate SSL. — CLB ensures high‑availability traffic distribution and works together with WAF for inbound web traffic. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall protecting the web tier and APIs against OWASP Top 10 attacks and supporting PCI‑DSS compliance. — WAF satisfies the security requirement to place the web tier behind a firewall and meet banking security standards. |
| `apigw` | API Gateway | Networking / API | API Gateway to expose APIs to the on‑prem Core Banking system, the Visa/MC Card Switch, and to handle the partner callback URL. — APIGW provides routing, authentication, rate limiting, and can be configured over the dedicated line for secure integration. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Isolated virtual network with Direct Connect/VPN to establish the dedicated line to the Hanoi data centre and to keep all traffic within the Vietnam region. — VPC enables hybrid connectivity, network isolation, and compliance with data‑residency constraints. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage bucket for persisting audit logs with durability and regional storage in Vietnam. — COS meets the requirement to ship audit logs to object storage and retain them according to policy. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized log service to collect, index, and retain audit logs from WAF, APIGW, and application components. — CLS provides searchable audit trails and configurable retention, fulfilling the logging and compliance need. |
| `kms` | Key Management Service (KMS) | Security | Key Management Service to encrypt data at rest in COS and CLS and to manage cryptographic keys for compliance. — KMS adds encryption capability required for banking‑grade data protection and supports PCI‑DSS key‑rotation. |

### Capability Gaps (Out-of-Catalog Requests)
- **Compliance certifications (e.g., ISO 27001, PCI DSS) that the solution must satisfy**: Catalog lists services that may be certified, but there is no separate product representing the certification itself.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph vpc["Virtual Private Cloud"]
        vpc["Virtual Private Cloud"]
        subgraph compute["Compute"]
            cvm["Cloud Virtual Machine"]
            tke["Tencent Kubernetes Engine"]
        end
        subgraph database["Database"]
            tdsql["TDSQL Distributed MySQL"]
        end
        subgraph networking["Networking"]
            clb["Cloud Load Balancer"]
            apigw["API Gateway"]
        end
        subgraph security["Security"]
            waf["Web Application Firewall"]
            kms["Key Management Service"]
        end
        subgraph storage["Storage"]
            cos["Cloud Object Storage"]
        end
        subgraph observability["Observability"]
            cls["Cloud Log Service"]
        end
    end

    user["Internet User"] --> waf
    waf --> clb
    clb --> cvm
    clb --> tke
    apigw --> tke
    apigw --> tdsql
    tke --> tdsql
    cvm --> tdsql
    waf --> cls
    apigw --> cls
    tke --> cls
    cos --> cls
    kms --> cos
    kms --> cls
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the expected peak transaction volume (TPS) for the front‑end and API calls?
- What specific retention period is required for audit logs in object storage?
- Which authentication/authorization mechanisms are required for the API‑GW and Card Switch integration?
- Are there any bandwidth or latency SLAs for the dedicated line to the Hanoi DC?
- What are the compliance certifications (e.g., ISO 27001, PCI DSS) that the solution must satisfy?
