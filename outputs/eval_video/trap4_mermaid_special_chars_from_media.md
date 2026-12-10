# Solution Architecture Proposal: trap4_mermaid_special_chars_notes

## Executive Summary
- **Client Context:** Regional bank migrating its retail banking front‑end to the cloud over a 12‑month phased rollout. Requires hybrid connectivity, seamless integration with on‑prem core banking v2.1, a dedicated line to the Hanoi API gateway, connectivity to Visa/MasterCard card switch via gateway 2, nightly batch jobs on a legacy Crystal 8.5 report engine, a containerized microservices backend backed by a relational database with automatic failover, a Web Application Firewall for the web tier, allow‑listing of a partner callback URL, immutable audit‑log storage in object storage, and receipt of the current network diagram after security review.
- **Domain:** Banking / Financial Services – Retail Banking Application Modernization
- **Detected Scale / Metrics:** 12‑month phased migration timeline

This proposal outlines a Banking / Financial Services – Retail Banking Application Modernization architecture for Regional bank migrating its retail banking front‑end to the cloud over a 12‑month phased rollout. Requires hybrid connectivity, seamless integration with on‑prem core banking v2.1, a dedicated line to the Hanoi API gateway, connectivity to Visa/MasterCard card switch via gateway 2, nightly batch jobs on a legacy Crystal 8.5 report engine, a containerized microservices backend backed by a relational database with automatic failover, a Web Application Firewall for the web tier, allow‑listing of a partner callback URL, immutable audit‑log storage in object storage, and receipt of the current network diagram after security review.. Based on the discovery notes, 8 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Integrate cloud environment with on‑prem core banking version 2.1
- Use a dedicated line to connect to the API gateway in the Hanoi data center
- Connect to Visa and MasterCard card switch via gateway number two
- Maintain integration with legacy Crystal 8.5 report engine for nightly batch jobs
- Build customer app backend on containerized microservices
- Provide relational database with automatic failover for high availability
- Place entire web tier behind a Web Application Firewall (WAF)
- Allow‑list and secure partner callback URL https://partner.example.vn/cb/id=1&type=a/b through the gateway layer
- Ship all audit logs directly to object storage with immutable retention

### Non-Functional Requirements
- Hybrid connectivity must be maintained throughout the 12‑month migration
- Dedicated line must deliver consistent, low‑latency connectivity to Hanoi
- Audit logs must have immutable retention policies preventing alteration or premature deletion

### Constraints & Compliance
- Phased rollout must be completed within the next 12 months
- Security team must provide the current network diagram after completing the security review

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `vpc` | Virtual Private Cloud (VPC) | Networking | Hybrid connectivity and dedicated low‑latency line to Hanoi data center for on‑prem core banking integration — VPC provides isolated network with VPN/Direct Connect capabilities, enabling secure hybrid links and dedicated circuits required for continuous integration with the on‑prem core banking system and the Hanoi API gateway. |
| `apigw` | API Gateway | Networking / API | API gateway for routing to Visa/MasterCard card switch and for allow‑listing partner callback URL — API Gateway offers managed routing, authentication, and allow‑list policies, making it suitable for connecting to external card switches and securing the specific partner callback endpoint. |
| `cvm` | Cloud Virtual Machine (CVM) | Compute | Host legacy Crystal 8.5 report engine to run nightly batch jobs — Cloud Virtual Machines support lift‑and‑shift of legacy monolithic workloads and batch processing, providing the required OS and runtime environment for the Crystal reporting engine. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes platform for containerized microservices backend — Tencent Kubernetes Engine delivers a fully managed, multi‑AZ Kubernetes environment ideal for deploying and scaling microservice‑based applications. |
| `tdsql` | TDSQL (Distributed MySQL) | Database | Highly available relational database with automatic failover — TDSQL offers distributed MySQL with strong consistency and built‑in HA/failover, meeting the requirement for a resilient relational datastore. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall protecting the entire web tier — WAF provides OWASP Top 10 protection, API security, and PCI‑DSS relevant controls, securing the public‑facing web applications. |
| `cos` | Cloud Object Storage (COS) | Storage | Immutable object storage for audit‑log archival — Cloud Object Storage supports immutable retention policies, ensuring audit logs cannot be altered or prematurely deleted. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized log collection before forwarding to COS — Cloud Log Service aggregates logs from services and can forward them to COS for long‑term immutable storage. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph sg_network["Networking"]
        vpc["Virtual Private Cloud VPC"]
        apigw["API Gateway"]
        waf["Web Application Firewall"]
    end

    subgraph sg_compute["Compute"]
        cvm["Cloud Virtual Machine"]
        tke["Tencent Kubernetes Engine"]
    end

    subgraph sg_database["Database"]
        tdsql["TDSQL Distributed MySQL"]
    end

    subgraph sg_storage["Storage"]
        cos["Cloud Object Storage"]
    end

    subgraph sg_observability["Observability"]
        cls["Cloud Log Service"]
    end

    vpc --> waf
    waf --> apigw
    apigw --> tke
    apigw --> cvm
    vpc --> cvm
    tke --> tdsql
    cvm --> tdsql
    tdsql --> cls
    cls --> cos
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What are the expected peak transaction volumes and latency requirements for the card switch integration?
- Do you have any specific compliance frameworks (e.g., PCI DSS, ISO 27001) that must be reflected in the WAF and logging configurations?
- What size and performance characteristics are required for the relational database (e.g., storage capacity, read/write throughput) to support automatic failover?
- Will the dedicated line to Hanoi be a leased fiber circuit, and are there redundancy expectations for that link?
- Are there any additional third‑party APIs or partners besides the listed callback URL that need allow‑listing or secure gateway handling?
