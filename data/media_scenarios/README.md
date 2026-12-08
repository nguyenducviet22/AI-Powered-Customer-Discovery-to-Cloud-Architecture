# PoC 2 Media Scenarios

This directory stores test cases for **PoC 2 (Audio/Video Meeting Notes to Architecture Proposal)**.

## File Naming Convention
- **Media files** (ignored by Git via `.gitignore`, kept locally only):
  - Video: `<scenario_id>.mp4` / `.mkv` / `.mov`
  - Audio: `<scenario_id>.wav` / `.mp3` / `.m4a`
- **Checklist / Ground Truth & Notes** (tracked by Git):
  - `<scenario_id>.json`: Expected requirements, products, and evaluation checklist matching the media file's `<scenario_id>`.
  - `<scenario_id>.txt` / `<scenario_id>.md`: Optional transcript or scenario notes.

## Example
```text
data/media_scenarios/
├── README.md
├── media_01_cloud_migration.mp4    # Git-ignored
└── media_01_cloud_migration.json   # Tracked in Git
```
