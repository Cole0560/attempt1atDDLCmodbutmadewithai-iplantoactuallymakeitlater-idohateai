# DDLC: Character Integrity

A Ren'Py starter scaffold for a fourth-wall-breaking DDLC horror mod.

## Dependencies

- Just Yuri
- Just Natsuki

The starter is deliberately self-contained and does not bundle either dependency. Install compatible copies according to their own instructions. The current scaffold records these as intended integrations; it does not assume either mod's internal labels or APIs.

## Current implementation

- A simulated character-directory monitor with a polling loop.
- Events for character removal, restoration, permission lock, duplicate detection, extra character data, and Just Monika replacement.
- Story-context-specific reactions.
- A developer menu for testing anomalies without editing real files.

## Safety and compatibility

The monitor operates on an in-memory model only. It never deletes, restores, clones, edits, or changes permissions on files in the DDLC installation. This avoids corrupting the base game and makes the events deterministic for testing.

## Install

1. Start with a compatible Ren'Py/DDLC mod project.
2. Copy `game/character_monitor.rpy` into its `game/` directory.
3. Merge the sample `game/script.rpy` into your project rather than overwriting an existing script.
4. Launch the project and use **Anomaly test menu** to trigger simulated events.

## Status

Early prototype. Yuri and Natsuki dependency-specific integrations, full route writing, portraits, sound, and polished transitions remain to be implemented.
