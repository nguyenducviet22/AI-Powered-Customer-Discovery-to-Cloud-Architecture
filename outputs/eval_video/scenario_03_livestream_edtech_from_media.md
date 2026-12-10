# Solution Architecture Proposal: scenario_03_livestream_edtech_notes

## Executive Summary
- **Client Context:** EduLive operates a K12 online learning platform with two classroom models: small group interactive sessions (1‑on‑1 to 1‑on‑6) and mass lectures streaming to up to 5,000 students. They currently run a self‑hosted Jitsi cluster that fails beyond 200 concurrent rooms and want to migrate to a managed real‑time communication service while adding live streaming, VOD with DRM, object storage, Kubernetes‑based microservices, and MySQL backend.
- **Domain:** Education Technology (K12 online learning)
- **Detected Scale / Metrics:** Peak traffic daily 7:30 p.m. – 9:30 p.m. (Monday‑Sunday), Weekend traffic 3× higher than weekday volume, Mass lecture up to 5,000 concurrent students, Self‑hosted Jitsi limit: 200 concurrent rooms

This proposal outlines a Education Technology (K12 online learning) architecture for EduLive operates a K12 online learning platform with two classroom models: small group interactive sessions (1‑on‑1 to 1‑on‑6) and mass lectures streaming to up to 5,000 students. They currently run a self‑hosted Jitsi cluster that fails beyond 200 concurrent rooms and want to migrate to a managed real‑time communication service while adding live streaming, VOD with DRM, object storage, Kubernetes‑based microservices, and MySQL backend.. Based on the discovery notes, 12 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Managed real‑time audio/video solution (TRTC/WebRTC) with latency <300 ms and no jitter, supporting rural users
- Support small group classes (1‑on‑1 to 1‑on‑6) with cameras and microphones on for live interaction
- Live streaming service with multi‑bitrate transcoding (360p, 720p, 1080p) backed by CDN
- Automatic recording of every session for VOD replay with DRM protection
- Object storage for lecture PDFs, user avatars, and raw video files (e.g., COS)
- Containerized application deployment on Kubernetes
- MySQL database for student profiles and tuition payment orders
- Migration from self‑hosted Jitsi to a managed real‑time network

### Non-Functional Requirements
- Predictive autoscaling configured for evening rush and 3× weekend surge to control costs
- High availability and reliability for both real‑time and streaming services
- Security: DRM for VOD, data protection for student information
- Low latency (<300 ms) and jitter‑free experience even in rural provinces

### Constraints & Compliance
- Current Jitsi cluster cannot support >200 concurrent rooms
- Operational overhead of self‑hosted solution must be eliminated
- Potential budget considerations for managed services and scaling

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `trtc` | Tencent Real-Time Communication (TRTC) | Media & RTC | Managed real-time audio/video communication for interactive classrooms and low-latency sessions — Provides ultra-low latency (<300 ms) WebRTC/RTC SDK and global network, meeting latency, jitter, and rural user requirements, and supports small-group interactive sessions. |
| `css` | Cloud Streaming Services (CSS) | Media & RTC | Live streaming ingestion and multi-bitrate transcoding for mass lectures — Enables live video ingestion, real-time transcoding to 360p/720p/1080p, and broadcast to large audiences up to 5,000 concurrent viewers. |
| `cdn` | Content Delivery Network (CDN) | Networking / Edge | Edge delivery of live streams and VOD content — Caches and accelerates streaming and on-demand video globally, reducing latency and bandwidth for end users. |
| `vod` | Video on Demand (VOD) | Media & RTC | Automatic recording, transcoding, DRM-protected VOD playback — Records each session, transcodes, applies DRM, and provides playback acceleration for lecture replay. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for PDFs, avatars, and raw video files — Highly durable, scalable storage for unstructured media and documents. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes platform for containerized microservices — Runs the platform’s services in containers, supports autoscaling, multi-AZ high availability, and integrates with other cloud services. |
| `mysql` | TencentDB for MySQL | Database | Managed MySQL database for student profiles and payment orders — Provides a reliable, HA MySQL instance with automated backups and read replicas. |
| `monitor` | Cloud Monitor | Observability | Observability and autoscaling triggers — Collects metrics and alerts to drive predictive autoscaling during peak evenings and weekend surges. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancing for high availability of RTC and streaming services — Distributes traffic across TKE/CVM instances, ensuring HA and fault tolerance. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | DDoS protection for real-time and streaming endpoints — Mitigates volumetric attacks, supporting high availability requirements. |
| `kms` | Key Management Service (KMS) | Security | Encryption key management for data at rest and DRM keys — Secures student data and VOD DRM encryption keys. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and access management for least-privilege access — Controls permissions to storage, databases, and services, meeting security compliance. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph sg_client["Clients"]
        client["Student Device"]
    end
    subgraph sg_security["Security"]
        antiddos["Anti-DDoS Pro / Advanced"]
        kms["Key Management Service"]
        cam["Cloud Access Management"]
    end
    subgraph sg_network["Networking"]
        clb["Cloud Load Balancer"]
        cdn["Content Delivery Network"]
    end
    subgraph sg_media["Media & RTC"]
        trtc["Tencent Real-Time Communication"]
        css["Cloud Streaming Services"]
        vod["Video on Demand"]
    end
    subgraph sg_storage["Storage"]
        cos["Cloud Object Storage"]
    end
    subgraph sg_compute["Compute / Containers"]
        tke["Tencent Kubernetes Engine"]
    end
    subgraph sg_database["Database"]
        mysql["TencentDB for MySQL"]
    end
    subgraph sg_observability["Observability"]
        monitor["Cloud Monitor"]
    end

    client --> antiddos
    antiddos --> clb
    clb --> trtc
    clb --> css
    trtc --> tke
    css --> tke
    tke --> mysql
    tke --> cos
    tke --> kms
    css --> vod
    vod --> cos
    vod --> kms
    vod --> cdn
    cdn --> client

    monitor --> trtc
    monitor --> css
    monitor --> tke
    monitor --> mysql
    monitor --> cdn
    monitor --> antiddos

    cam --> trtc
    cam --> css
    cam --> tke
    cam --> mysql
    cam --> cos
    cam --> cdn
    cam --> antiddos
    cam --> kms
```

## Security & High Availability
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the expected retention period for recorded VOD content and any associated compliance requirements?
- Do you have any data residency or regional compliance constraints that dictate where storage and compute must reside?
- What SLA (availability, latency) targets are required for both real‑time classrooms and mass lecture streaming?
- Will the platform need integration with existing authentication/identity providers or LMS systems?
- What is the projected budget range for the migration and ongoing managed service consumption?
