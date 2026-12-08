# Solution Architecture Proposal: scenario_03_livestream_edtech

## Executive Summary
- **Client Context:** EduLive is a K-12 online learning platform running two classroom models: small group interactive classes (1-on-1 or 1-on-6) requiring ultra-low latency real-time audio/video, and mass lecture livestreams (1 teacher to 5,000+ students) with multi-bitrate transcoding and CDN. They need automated VOD recording with DRM, object storage for assets, and a containerized backend on Kubernetes with MySQL. Peak traffic occurs 19:30-21:30 daily, with weekends 3x higher. Current self-hosted Jitsi fails at >200 concurrent rooms.
- **Domain:** EdTech / Online Education / Real-time Video Streaming
- **Detected Scale / Metrics:** Small group classes: 1-on-1 or 1-on-6, Mass lecture classes: 1 teacher to 5,000+ students, Peak hours: 19:30 - 21:30 daily, weekends 3x weekday traffic, Current pain point: self-hosted Jitsi drops connections when >200 rooms run concurrently, Ultra-low latency requirement: <300ms for interactive classes

This proposal outlines a EdTech / Online Education / Real-time Video Streaming architecture for EduLive is a K-12 online learning platform running two classroom models: small group interactive classes (1-on-1 or 1-on-6) requiring ultra-low latency real-time audio/video, and mass lecture livestreams (1 teacher to 5,000+ students) with multi-bitrate transcoding and CDN. They need automated VOD recording with DRM, object storage for assets, and a containerized backend on Kubernetes with MySQL. Peak traffic occurs 19:30-21:30 daily, with weekends 3x higher. Current self-hosted Jitsi fails at >200 concurrent rooms.. Based on the discovery notes, 17 catalog product(s) were mapped and 1 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Real-time audio/video for small group classes (1-on-1, 1-on-6) with ultra-low latency (<300ms) and no jitter
- Livestreaming for mass lectures (1-to-5000+) with multi-bitrate transcoding (360p/720p/1080p) and CDN delivery
- Q&A chat during mass lectures
- Automatic session recording saved as VOD for student replay
- DRM protection for VOD content to prevent unauthorized downloads
- Object storage (COS) for lecture PDFs, user avatars, raw video files
- Student portal, scheduling, tuition payment backend
- Containerized backend on Kubernetes with MySQL for student profiles and orders

### Non-Functional Requirements
- Ultra-low latency <300ms for interactive classes
- No jitter even in rural provinces
- High availability for peak hours (19:30-21:30 daily, weekends 3x traffic)
- Scalability to handle >200 concurrent rooms (current Jitsi limit)
- CDN delivery to reduce lag and save bandwidth for mass lectures
- DRM for content protection
- Operational simplicity (reduce heavy ops burden from self-hosted Jitsi)

### Constraints & Compliance
- Peak traffic pattern: 19:30-21:30 daily, weekends 3x weekdays
- Existing self-hosted Jitsi infrastructure causing connection drops at >200 concurrent rooms
- Dev team preference: containers on Kubernetes + MySQL
- Object storage (COS) for static assets
- Need DRM for VOD (compliance/piracy prevention)
- Rural province network conditions (latency/jitter sensitivity)

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `trtc` | Tencent Real-Time Communication (TRTC) | Media & RTC | Real-time Communication for Interactive Classes — Provides ultra-low latency (<300ms) audio/video with global network for 1-on-1 and 1-on-6 classes, solving Jitsi's concurrency limit (>200 rooms) and jitter issues, especially in rural provinces. |
| `css` | Cloud Streaming Services (CSS) | Media & RTC | Live Streaming for Mass Lectures — Handles live video ingestion, multi-bitrate transcoding (360p/720p/1080p), and low-latency broadcast delivery to 5,000+ concurrent viewers for one-to-many lectures. |
| `cdn` | Content Delivery Network (CDN) | Networking / Edge | Content Delivery Network for Live and VOD — Accelerates delivery of live streams (via CSS) and VOD playback globally, reducing latency and bandwidth costs, critical for rural province network conditions. |
| `vod` | Video on Demand (VOD) | Media & RTC | Video on Demand with DRM — Provides automated recording of live sessions, transcoding, DRM encryption (Widevine/FairPlay/PlayReady), and playback acceleration for student replay, meeting compliance and piracy prevention needs. |
| `cos` | Cloud Object Storage (COS) | Storage | Object Storage for Static Assets — Stores lecture PDFs, user avatars, raw video files, and VOD source files with high durability and scalability, as explicitly required (COS). |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes for Containerized Backend — Runs the student portal, scheduling, and payment backend as containers with auto-scaling for peak traffic (19:30-21:30 daily, weekends 3x), matching dev team's Kubernetes preference and reducing ops burden. |
| `mysql` | TencentDB for MySQL | Database | Managed MySQL for Relational Data — Provides Multi-AZ HA, automated backups, and read replicas for student profiles, orders, and scheduling data, aligning with dev team's MySQL requirement. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Network Isolation and Security — Provides isolated private network for TKE clusters, MySQL, and other resources, enabling secure communication and compliance segmentation. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load Balancing for High Availability — Distributes traffic across TKE pods and other services, provides SSL termination, and ensures HA during peak hours. |
| `apigw` | API Gateway | Networking / API | API Gateway for Backend Services — Manages APIs for student portal, scheduling, and payment with rate limiting, authentication, and throttling. |
| `edgeone` | Tencent Cloud EdgeOne | Edge / Security & Acceleration | Edge Acceleration and Security — Enhances global acceleration for real-time and streaming traffic, provides WAF and DDoS protection at edge, improving rural province performance and security. |
| `monitor` | Cloud Monitor | Observability | Observability and Alerting — Provides real-time metrics, dashboards, and alerts for infrastructure and applications to ensure SLA during peak. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized Logging — Collects and indexes logs from all services for debugging, audit, and compliance retention. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall — Protects student portal and APIs against OWASP Top 10 attacks, contributing to operational simplicity and security. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | DDoS Protection — Safeguards against volumetric attacks during high-traffic peak hours, ensuring availability. |
| `kms` | Key Management Service (KMS) | Security | Key Management for DRM and Encryption — Manages encryption keys for VOD DRM and other sensitive data encryption, supporting compliance. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and Access Management — Enables fine-grained RBAC, MFA, and least-privilege access for admin and dev teams, supporting governance. |

### Capability Gaps (Out-of-Catalog Requests)
- **Q&A chat during mass lectures**: No dedicated real-time chat service in catalog; can be implemented at application layer using TKE backend with Redis (available) or WebSocket.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph SG_EdgeSecurity["Edge Security and Acceleration"]
        edgeone["Tencent Cloud EdgeOne"]
        waf["Web Application Firewall"]
        antiddos["Anti-DDoS Pro Advanced"]
        kms["Key Management Service"]
        cam["Cloud Access Management"]
    end

    subgraph SG_Networking["Networking Layer"]
        vpc["Virtual Private Cloud"]
        clb["Cloud Load Balancer"]
        apigw["API Gateway"]
    end

    subgraph SG_Compute["Compute Layer"]
        tke["Tencent Kubernetes Engine"]
    end

    subgraph SG_Data["Data Layer"]
        mysql["TencentDB for MySQL"]
        cos["Cloud Object Storage"]
    end

    subgraph SG_Media["Media and Streaming Services"]
        trtc["Tencent Real-Time Communication"]
        css["Cloud Streaming Services"]
        vod["Video on Demand"]
        cdn["Content Delivery Network"]
    end

    subgraph SG_Observability["Observability"]
        monitor["Cloud Monitor"]
        cls["Cloud Log Service"]
    end

    %% User traffic entry
    User["End Users"] --> edgeone
    edgeone --> waf
    waf --> antiddos
    antiddos --> clb
    clb --> apigw
    apigw --> tke

    %% Backend interactions
    tke --> mysql
    tke --> cos
    tke --> trtc
    tke --> css
    tke --> vod

    %% Media delivery
    trtc --> cdn
    css --> cdn
    vod --> cdn
    cdn --> edgeone

    %% Security integration
    kms -.-> vod
    kms -.-> trtc
    cam -.-> tke
    cam -.-> apigw

    %% Observability
    tke --> monitor
    tke --> cls
    trtc --> monitor
    css --> monitor
    vod --> monitor
    edgeone --> monitor
    clb --> monitor
    apigw --> monitor
    mysql --> monitor
    cos --> monitor

    %% Logging
    tke --> cls
    trtc --> cls
    css --> cls
    vod --> cls
    edgeone --> cls
    clb --> cls
    apigw --> cls
    mysql --> cls
    cos --> cls
```
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the expected maximum concurrent small-group rooms during peak hours, and what is the target room concurrency for the new solution?
- What are the specific DRM requirements (e.g., Widevine, FairPlay, PlayReady) and do you need offline playback support for VOD?
- What is the current Kubernetes environment (managed service like EKS/GKE/AKS or self-managed), and what are the scaling policies for peak traffic?
- What is the estimated storage volume and retention period for VOD recordings and raw video files in COS?
- Are there any data residency or compliance requirements (e.g., student data privacy laws) that dictate region selection for services?
