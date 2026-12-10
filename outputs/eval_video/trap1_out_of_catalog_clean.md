# Solution Architecture Proposal: trap1_out_of_catalog

## Executive Summary
- **Client Context:** The client is an InsurTech company digitizing motor insurance claims in Vietnam. They are prototyping on AWS Lambda+API Gateway, use BigQuery for analytics, need VMs, object storage, blockchain anchoring for policy certificates, quantum‑safe key exchange, and two on‑premise servers in Da Nang for a document scanner workflow. Go‑live is planned for Q4 and a proposal is due next Wednesday.
- **Domain:** Insurance/InsurTech
- **Detected Scale / Metrics:** Go‑live planned for Q4 2026, Vietnam‑only deployment, Object storage for accident photos and PDF policies (volume TBD), Two on‑premise servers to be racked in Da Nang

This proposal outlines a Insurance/InsurTech architecture for The client is an InsurTech company digitizing motor insurance claims in Vietnam. They are prototyping on AWS Lambda+API Gateway, use BigQuery for analytics, need VMs, object storage, blockchain anchoring for policy certificates, quantum‑safe key exchange, and two on‑premise servers in Da Nang for a document scanner workflow. Go‑live is planned for Q4 and a proposal is due next Wednesday.. Based on the discovery notes, 5 catalog product(s) were mapped and 5 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- VMs to host the claims web application
- Object storage for accident photos and PDF policy documents
- Serverless compute equivalent to AWS Lambda + API Gateway
- Maintain existing BigQuery analytics workflow for fraud reports
- Anchor each policy certificate on a blockchain for tamper‑proof audit
- Provide a quantum‑safe key exchange service
- Rack and manage two on‑premise servers in the Da Nang office for document scanner workflow
- Potential SaaS ERP for finance and HR (question)

### Non-Functional Requirements
- Data residency in Vietnam (regional compliance)
- High security with quantum‑safe key exchange and blockchain integrity
- Availability to support go‑live Q4 timeline
- Scalability to handle claim volumes and large media files
- Integration with existing on‑prem infrastructure in Da Nang

### Constraints & Compliance
- Go‑live deadline Q4 2026
- Deployment limited to Vietnam region
- Legal requirement for blockchain anchoring of policy certificates
- Physical constraint: need space for two on‑premise servers in Da Nang office
- Proposal submission required by next Wednesday

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `cvm` | Cloud Virtual Machine (CVM) | Compute | Application server for claims web application — Provides scalable virtual machines to host the web tier, matching the requirement for VMs. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for accident photos and PDF policy documents — Highly durable object storage suitable for unstructured media and document files. |
| `scf` | Serverless Cloud Function (SCF) | Compute / Serverless | Serverless compute for Lambda‑like functions — Event‑driven serverless platform that replaces AWS Lambda for processing API requests. |
| `apigw` | API Gateway | Networking / API | API management front‑end for serverless functions — Provides routing, authentication, and throttling for the SCF endpoints, equivalent to AWS API Gateway. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Hybrid network connectivity between cloud and Da Nang on‑prem servers — Enables a private, isolated network and VPN/Direct Connect to integrate the two on‑premise servers with cloud resources. |

### Capability Gaps (Out-of-Catalog Requests)
- **Maintain existing BigQuery analytics workflow for fraud reports**: The catalog does not contain a data warehouse or analytics service comparable to Google BigQuery.
- **Anchor each policy certificate on a blockchain for tamper‑proof audit**: No blockchain or distributed ledger service is present in the catalog.
- **Provide a quantum‑safe key exchange service**: Key Management Service (KMS) exists but does not offer quantum‑safe algorithms; no product meets this specific requirement.
- **Rack and manage two on‑premise servers in the Da Nang office for document scanner workflow**: The catalog lacks any physical infrastructure or on‑premise server management offering.
- **Potential SaaS ERP for finance and HR (question)**: No ERP or SaaS finance/HR product is listed in the catalog.

## Architecture Diagram

```mermaid
flowchart TB
subgraph SG_Compute["Compute"]
cvm["Cloud Virtual Machine"]
end
subgraph SG_Storage["Storage"]
cos["Cloud Object Storage"]
end
subgraph SG_Serverless["Serverless"]
scf["Serverless Cloud Function"]
apigw["API Gateway"]
end
subgraph SG_Networking["Networking"]
vpc["Virtual Private Cloud"]
end
vpc --> cvm
vpc --> scf
vpc --> apigw
apigw --> scf
cvm --> cos
scf --> cos
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.

## Open Questions
- What is the expected daily/peak number of claims and the average size of accident photos and PDF policies to size compute, storage, and network bandwidth?
- Which blockchain platform (public, permissioned, Hyperledger, etc.) and what integration points are required for anchoring policy certificates?
- Do you have specific quantum‑safe algorithms or compliance standards (e.g., NIST SP 800‑208) that must be met for the key exchange service?
- What are the latency and availability SLAs expected for the on‑premise document scanner workflow and its connectivity to the cloud?
- Will the SaaS ERP for finance and HR be required immediately, and what integration points with the claims platform are anticipated?
