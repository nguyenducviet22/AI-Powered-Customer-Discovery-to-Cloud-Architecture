# Solution Architecture Proposal: scenario_03_livestream_edtech_notes

## Executive Summary
- **Client Context:** EduLive, a K12 education platform, is evaluating a cloud architecture to replace its self‑hosted Jitsi cluster with managed real‑time video, live‑streaming, recording, and backend services.
- **Domain:** Education technology (K12 live streaming)
- **Detected Scale / Metrics:** >200 concurrent classroom rooms, Peak traffic daily 7:30‑9:30 pm (Monday‑Sunday), Weekend traffic 3× weekday volume, Mass lecture up to 5,000 simultaneous students

This proposal outlines a Education technology (K12 live streaming) architecture for EduLive, a K12 education platform, is evaluating a cloud architecture to replace its self‑hosted Jitsi cluster with managed real‑time video, live‑streaming, recording, and backend services.. Based on the discovery notes, 8 catalog product(s) were mapped and 1 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Live streaming with multi‑transcoding at 360p, 720p, and 1080p
- CDN integration to reduce latency and bandwidth usage
- Automatic recording of each session for video‑on‑demand replay
- DRM protection on recorded videos to prevent unauthorized downloads
- Object storage for lecture PDFs, user avatars, and raw video files (e.g., COS)
- Run application containers on Kubernetes
- MySQL database for student profiles and tuition payment orders

### Non-Functional Requirements
- Managed real‑time audio/video with ultra‑low latency <300 ms and zero jitter, even in rural provinces
- Predictive autoscaling for the 7:30 pm evening rush and 3× weekend surge to control costs
- High availability and operational simplicity compared to self‑hosted Jitsi

### Constraints & Compliance
- Must replace self‑hosted Jitsi with a managed solution such as TRTC or WebRTC
- DRM must be enabled on all recorded videos
- Cost‑effective scaling required to avoid over‑paying during off‑peak periods

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `trtc` | Tencent Real-Time Communication (TRTC) | Media & RTC | Managed ultra‑low‑latency real‑time audio/video communication for classrooms — TRTC provides <300 ms latency and jitter‑free streams, directly replacing the self‑hosted Jitsi cluster as required. |
| `css` | Cloud Streaming Services (CSS) | Media & RTC | Live video ingestion and multi‑bitrate transcoding (360p/720p/1080p) — Cloud Streaming Services (CSS) supports live streaming with on‑the‑fly transcoding, matching the multi‑transcoding requirement. |
| `cdn` | Content Delivery Network (CDN) | Networking / Edge | Edge caching and bandwidth offload for live streams and VOD — CDN integrates with CSS/VOD to reduce latency and bandwidth consumption for viewers worldwide. |
| `vod` | Video on Demand (VOD) | Media & RTC | Automatic recording, DRM encryption, and on‑demand playback of sessions — VOD handles end‑to‑end video recording, DRM protection, and playback acceleration, satisfying recording and DRM constraints. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for PDFs, avatars, raw video files, and VOD assets — COS offers durable, scalable storage for unstructured educational content and raw media. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes platform for containerized backend services and scaling — TKE runs application containers, provides auto‑scaling groups, and multi‑AZ high availability for the platform. |
| `mysql` | TencentDB for MySQL | Database | Managed MySQL database for student profiles and payment orders — TencentDB for MySQL delivers HA, automated backups, and read/write capabilities needed for transactional data. |
| `monitor` | Cloud Monitor | Observability | Metrics collection and alerting to drive scaling policies — Cloud Monitor supplies real‑time metrics and alarm rules that can be used to implement cost‑effective scaling during peak and off‑peak periods. |

### Capability Gaps (Out-of-Catalog Requests)
- **Predictive autoscaling for the 7:30 pm evening rush and 3× weekend surge to control costs**: The catalog contains reactive autoscaling (TKE) and monitoring (Cloud Monitor) but no dedicated predictive autoscaling service.

## Architecture Diagram

```mermaid
flowchart TB
subgraph Media_RTC["Media & RTC"]
    trtc["Tencent Real-Time Communication"]
    css["Cloud Streaming Services"]
    vod["Video on Demand"]
end
subgraph Networking_Edge["Networking / Edge"]
    cdn["Content Delivery Network"]
end
subgraph Storage["Storage"]
    cos["Cloud Object Storage"]
end
subgraph Compute_Containers["Compute / Containers"]
    tke["Tencent Kubernetes Engine"]
end
subgraph Database["Database"]
    mysql["TencentDB for MySQL"]
end
subgraph Observability["Observability"]
    monitor["Cloud Monitor"]
end
client["Student/Teacher Client"]
client --> trtc
trtc --> css
css --> cdn
cdn --> client
css --> vod
vod --> cos
tke --> mysql
tke --> monitor
monitor --> tke
```

## Security & High Availability
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What are your projected growth rates for concurrent rooms and simultaneous viewers over the next 12‑18 months?
- Do you have specific data residency, privacy, or compliance requirements (e.g., COPPA, GDPR) for student data and recordings?
- What is the required retention period for recorded sessions and how many recordings need to be stored concurrently?
- Which cloud provider or geographic regions are preferred or mandated for your workloads?
- What SLA and availability targets do you expect for the managed real‑time video service?
