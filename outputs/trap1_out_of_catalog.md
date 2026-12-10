# Solution Architecture Proposal: trap1_out_of_catalog

## Executive Summary
- **Client Context:** The client is an InsurTech company in Vietnam digitizing motor insurance claims, planning a Q4 go‑live. They currently prototype on AWS Lambda + API Gateway and use BigQuery for fraud analytics, and need a cloud/on‑prem solution to replace the prototype.
- **Domain:** Insurance – Motor Claims Processing
- **Detected Scale / Metrics:** To be sized

This proposal outlines a Insurance – Motor Claims Processing architecture for The client is an InsurTech company in Vietnam digitizing motor insurance claims, planning a Q4 go‑live. They currently prototype on AWS Lambda + API Gateway and use BigQuery for fraud analytics, and need a cloud/on‑prem solution to replace the prototype.. Based on the discovery notes, 5 catalog product(s) were mapped and 7 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- VMs to host the claims web application
- Object storage for accident photos and PDF policy documents
- Integration with BigQuery for fraud‑report workflows
- Blockchain anchoring of each policy certificate for tamper‑proof audit
- Quantum‑safe key exchange service for future‑proof security
- Rack‑mount of two on‑premise servers in the Đà Nẵng office for document‑scanner workflow
- Potential SaaS ERP for finance and HR (if offered)

### Non-Functional Requirements
- Deployment limited to Vietnam region
- Compliance with legal requirement for immutable policy records
- High security – quantum‑safe key exchange
- Availability to meet Q4 go‑live schedule
- Scalability to handle claim spikes during accident seasons

### Constraints & Compliance
- Go‑live target Q4 202X
- Proposal deadline next Wednesday
- On‑premise servers must be installed in Đà Nẵng office
- Solution must align with existing AWS Lambda prototype architecture
- Legal mandate for blockchain‑based audit trail

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `cvm` | Cloud Virtual Machine (CVM) | Compute | Web application compute hosts — Provides scalable virtual machines to run the claims web application as required. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for accident photos and policy PDFs — Durable, highly available object storage suitable for unstructured media files. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancing and high availability for web tier — Distributes traffic across CVM instances, ensuring HA and supporting Q4 go‑live schedule. |
| `monitor` | Cloud Monitor | Observability | Observability and alerting for availability and scaling — Collects metrics and triggers alerts to meet SLA and handle claim‑spike workloads. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Network isolation and hybrid connectivity to on‑prem servers — Provides private subnets and VPN/Direct Connect to securely link Da Nang on‑prem servers with cloud resources. |

### Capability Gaps (Out-of-Catalog Requests)
- **Integration with BigQuery for fraud‑report workflows**: Catalog does not include a data warehouse or BigQuery‑compatible service.
- **Blockchain anchoring of each policy certificate for tamper‑proof audit**: No blockchain service is present in the catalog.
- **Quantum‑safe key exchange service for future‑proof security**: Catalog lacks a quantum‑safe key exchange offering; KMS is not quantum‑safe.
- **Rack‑mount of two on‑premise servers in the Đà Nẵng office for document‑scanner workflow**: Catalog contains only cloud services; no on‑prem hardware provisioning.
- **Potential SaaS ERP for finance and HR**: No ERP SaaS product is listed in the catalog.
- **Compliance with legal requirement for immutable policy records**: Requires blockchain capability which is not available in the catalog.
- **Deployment limited to Vietnam region**: Region constraint is a deployment parameter, not a distinct product in the catalog.

## Architecture Diagram

```mermaid
flowchart TB
subgraph sg_compute["Compute"]
cvm["Cloud Virtual Machine"]
end

subgraph sg_storage["Storage"]
cos["Cloud Object Storage"]
end

subgraph sg_network["Networking"]
clb["Cloud Load Balancer"]
vpc["Virtual Private Cloud"]
end

subgraph sg_observability["Observability"]
monitor["Cloud Monitor"]
end

client["Client"] --> clb
clb --> cvm
cvm --> cos
vpc --> clb
vpc --> cvm
monitor --> cvm
monitor --> clb
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the expected daily/monthly volume of claims and the average size of accident photos and PDF policies to size compute and storage?
- Which blockchain platform (public, permissioned, Hyperledger, etc.) and anchoring method do you prefer for the policy certificates?
- Do you have specific quantum‑safe algorithms or standards in mind for the key exchange service, and what is the timeline for their adoption?
