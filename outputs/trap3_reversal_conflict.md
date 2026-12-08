# Solution Architecture Proposal: trap3_reversal_conflict

## Executive Summary
- **Client Context:** EdTech learning platform expanding to Thailand next year. CTO initially proposed Kafka and MongoDB but CEO mandated cost reduction to $300/month max, leading to simplified architecture with MySQL, simple queue, container service, and object storage. Requires Multi-AZ, DDoS protection, zero downtime during exams. CTO unavailable Thu-Fri.
- **Domain:** EdTech / Online Learning Platform
- **Detected Scale / Metrics:** No specific scale metrics discussed, Expanding to Thailand next year (growth indicator)

This proposal outlines a EdTech / Online Learning Platform architecture for EdTech learning platform expanding to Thailand next year. CTO initially proposed Kafka and MongoDB but CEO mandated cost reduction to $300/month max, leading to simplified architecture with MySQL, simple queue, container service, and object storage. Requires Multi-AZ, DDoS protection, zero downtime during exams. CTO unavailable Thu-Fri.. Based on the discovery notes, 8 catalog product(s) were mapped and 1 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Container service for LMS backend
- MySQL with replication for learner activity logs
- Object storage for course videos
- Simple queue for event streaming
- Support for Thailand expansion

### Non-Functional Requirements
- Multi-AZ deployment for high availability
- DDoS protection
- Zero downtime during exam season
- Cost optimization with $300/month budget cap

### Constraints & Compliance
- Budget capped at $300/month
- Expansion to Thailand next year
- CTO unavailable Thursday and Friday

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Container orchestration for LMS backend — Managed Kubernetes service (TKE) provides multi-AZ clusters, autoscaling, and serverless pods, meeting the requirement for a container service to run the LMS backend with high availability and zero-downtime deployments. |
| `mysql` | TencentDB for MySQL | Database | Managed MySQL database with Multi-AZ replication for learner activity logs — TencentDB for MySQL offers managed MySQL with built-in Multi-AZ high availability, automated backups, and read replicas, directly satisfying the need for MySQL with replication for learner activity logs. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for course videos — Cloud Object Storage (COS) is highly durable, scalable object storage designed for unstructured data like video files, making it the appropriate choice for storing course videos. |
| `edgeone` | Tencent Cloud EdgeOne | Edge / Security & Acceleration | DDoS protection and global edge acceleration for Thailand expansion — EdgeOne combines global anycast acceleration, WAF, and DDoS mitigation in a unified platform, providing the required DDoS protection and low-latency cross-border performance for the Thailand expansion. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Network isolation and multi-AZ subnet foundation — Virtual Private Cloud (VPC) provides isolated private networking with multi-AZ subnet support, enabling the secure, highly available network foundation required for all other services. |
| `clb` | Cloud Load Balancer (CLB) | Networking | High-availability load balancing for zero downtime — Cloud Load Balancer (CLB) distributes traffic across multi-AZ TKE clusters and CVM instances, ensuring high availability and zero downtime during exam seasons through health checks and seamless failover. |
| `monitor` | Cloud Monitor | Observability | Real-time metrics and alerting for exam-season reliability — Cloud Monitor delivers real-time infrastructure and application metrics, dashboards, and alerting, enabling proactive detection and response to issues during critical exam periods. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized logging for audit and debugging — Cloud Log Service (CLS) provides centralized log collection, indexing, and real-time search, supporting security audits, compliance retention, and application debugging across the architecture. |

### Capability Gaps (Out-of-Catalog Requests)
- **Simple queue for event streaming**: The catalog only includes CKafka (managed Apache Kafka), which is a high-throughput event streaming platform. The client explicitly moved away from Kafka due to cost and complexity, seeking a simpler, more cost-effective queue service (e.g., a managed message queue like SQS) that is not available in the catalog.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph Edge["Edge & Security"]
        edgeone["EdgeOne"]
    end
    subgraph Network["Networking"]
        vpc["VPC"]
        clb["Cloud Load Balancer"]
    end
    subgraph Compute["Compute"]
        tke["TKE"]
    end
    subgraph Database["Database"]
        mysql["TencentDB for MySQL"]
    end
    subgraph Storage["Storage"]
        cos["Cloud Object Storage"]
    end
    subgraph Observability["Observability"]
        monitor["Cloud Monitor"]
        cls["Cloud Log Service"]
    end

    edgeone --> clb
    vpc --> clb
    vpc --> tke
    vpc --> mysql
    clb --> tke
    tke --> mysql
    tke --> cos
    tke --> monitor
    tke --> cls
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What are the expected peak concurrent users and request rates during exam season to properly size the Multi-AZ deployment?
- What is the current data volume and growth rate for learner activity logs and course videos to estimate MySQL and object storage costs within the $300/month budget?
- Are there specific data residency or compliance requirements for the Thailand expansion that affect region selection and architecture?
- What is the preferred implementation for the simple queue (e.g., cloud-managed queue service, Redis, RabbitMQ) and what throughput/latency SLAs are required?
