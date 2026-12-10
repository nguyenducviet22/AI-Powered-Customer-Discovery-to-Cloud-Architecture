# Solution Architecture Proposal: trap1_out_of_catalog_notes

## Executive Summary
- **Client Context:** The client is a motor insurance company building an end‑to‑end claims platform for Vietnam, targeting a Q4 go‑live. They currently prototype on AWS services and need a comparable cloud solution while keeping all traffic and processing within Vietnam.
- **Domain:** Insurance – Motor Claims Processing
- **Detected Scale / Metrics:** To be sized

This proposal outlines a Insurance – Motor Claims Processing architecture for The client is a motor insurance company building an end‑to‑end claims platform for Vietnam, targeting a Q4 go‑live. They currently prototype on AWS services and need a comparable cloud solution while keeping all traffic and processing within Vietnam.. Based on the discovery notes, 5 catalog product(s) were mapped and 4 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Provide a serverless function service equivalent to AWS Lambda
- Provide an API Gateway service equivalent to AWS API Gateway
- Provision virtual machines to host the main claims web application
- Offer object storage for accident photos and PDF policy documents
- Support a SQL analytics workflow compatible with BigQuery for claim fraud reporting
- Anchor every policy certificate on a blockchain to create a tamper‑proof audit trail
- Offer a quantum‑safe key exchange service for future‑proof encryption
- Provide a ready‑made SaaS ERP solution for finance and HR

### Non-Functional Requirements
- Launch the platform in Q4

### Constraints & Compliance
- All customer traffic and claims processing must remain within Vietnam
- Rack two on‑premise servers inside the Da Nang office
- Deliver the complete proposal by next Wednesday

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `scf` | Serverless Cloud Function (SCF) | Compute / Serverless | Serverless compute for claim processing functions — Provides event-driven serverless execution equivalent to AWS Lambda, allowing code to run without provisioning servers. |
| `apigw` | API Gateway | Networking / API | Managed API gateway for exposing services — Offers API management, routing, authentication and throttling similar to AWS API Gateway. |
| `cvm` | Cloud Virtual Machine (CVM) | Compute | Virtual machines hosting the main claims web application — Scalable VMs suitable for lift‑and‑shift of the web application workload. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for accident photos and policy documents — Highly durable object storage for unstructured media such as images and PDFs. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Isolated virtual network to keep all traffic within Vietnam — Provides a private network that can be deployed in the Vietnam region, satisfying data‑residency and traffic‑locality constraints. |

### Capability Gaps (Out-of-Catalog Requests)
- **Support a SQL analytics workflow compatible with BigQuery for claim fraud reporting**: Catalog does not contain a data‑warehouse or analytics service comparable to BigQuery.
- **Anchor every policy certificate on a blockchain to create a tamper‑proof audit trail**: No blockchain or distributed ledger service is present in the catalog.
- **Offer a quantum‑safe key exchange service for future‑proof encryption**: Key Management Service (KMS) exists but does not provide quantum‑safe key exchange capabilities.
- **Provide a ready‑made SaaS ERP solution for finance and HR**: The catalog contains only infrastructure and platform services; no SaaS ERP offering is listed.

## Architecture Diagram

```mermaid
flowchart TB
client["Client"]
subgraph VPC["VPC Network"]
  subgraph Compute["Compute"]
    cvm["Cloud Virtual Machine"]
  end
  subgraph Serverless["Serverless Compute"]
    scf["Serverless Cloud Function"]
  end
  subgraph Networking["API & Network"]
    apigw["API Gateway"]
  end
  subgraph Storage["Storage"]
    cos["Cloud Object Storage"]
  end
end
client --> apigw
apigw --> scf
scf --> cos
apigw --> cvm
cvm --> cos
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.

## Open Questions
- What is the expected peak request volume (e.g., API calls per second) for the serverless functions and API Gateway?
- Do you have a preferred blockchain framework or network for anchoring policy certificates, or should we evaluate managed options?
- Which quantum‑safe key exchange algorithms are you interested in, and are there any regulatory standards you must meet?
- What are the performance and availability SLAs required for the VM‑hosted claims web application?
- Can you share the hardware specifications (CPU, RAM, storage) needed for the two on‑premise servers in Da Nang?
- Do you require integration of the SaaS ERP with existing HR or finance systems, and are there data residency constraints for ERP data?
