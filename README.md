# DDLC: Character Integrity

A Ren'Py fourth-wall-breaking DDLC horror mod prototype.

## Optional integrations (conditional, not global dependencies)

- Just Yuri
- Just Natsuki

Neither mod is loaded or required during normal gameplay. The bridge checks for a dependency **only when the player selects that character as Monika's replacement during the Just Monika sequence**.

- Select Yuri during Just Monika: look for Just Yuri in `dependencies/Just Yuri/`, then apply only its declared compatibility overlay.
- Select Natsuki during Just Monika: look for Just Natsuki in `dependencies/Just Natsuki/`, then apply only its declared compatibility overlay.
- Select Sayori: run the Sayori-specific failed handoff/crash event. It does not load either dependency.
- Any other story event: neither Just Yuri nor Just Natsuki is consulted.

## Dependency integration package

The extracted dependency itself belongs under the game's `dependencies/` folder. To merge safely into this modded DDLC install, the dependency also needs a Character Integrity compatibility overlay:

```text
DDLC/
├── game/
│   ├── character_monitor.rpy
│   └── ci_dependency_bridge.rpy
└── dependencies/
    ├── Just Yuri/
    │   └── character_integrity_overlay/
    │       ├── ci_overlay.json
    │       └── files/...
    └── Just Natsuki/
        └── character_integrity_overlay/
            ├── ci_overlay.json
            └── files/...
```

The manifest format is `ddlc-character-integrity-overlay-v1`. Each entry maps a file within the overlay to a destination relative to DDLC's `game/` directory. The bridge validates paths, backs up overwritten files in `game/.character_integrity_backups/`, and rolls back files changed by a failed copy attempt. It never copies an entire standalone mod folder wholesale.

Example:

```json
{
  "format": "ddlc-character-integrity-overlay-v1",
  "dependency": "just_yuri",
  "entry_label": "just_yuri_character_integrity_entry",
  "files": [
    {
      "source": "files/yuri_integration.rpy",
      "target": "yuri_integration.rpy"
    }
  ]
}
```

For Just Natsuki, set `dependency` to `just_natsuki` and supply its own `entry_label`. The entry label must be defined by the overlay after it is copied. The `source` path is relative to `character_integrity_overlay/`; `target` is relative to the game's `game/` folder. After copying, the game restarts and resumes the dependency's declared entry label.

**Compatibility caveat:** A normal standalone Just Yuri or Just Natsuki release is not automatically a merge-ready overlay. The actual overlay file list and integration scripts must be authored and tested against the specific releases being supported. The repository currently provides the conditional loader/installer framework, not those third-party compatibility patches.

## Prototype mechanics

- Simulated character removal/restoration, folder-lock interruption, duplicate detection, extra-character events, and story-context reactions.
- Dependency activation is isolated to the Just Monika replacement branch.
- A developer test menu can switch between Club, Early, After Sayori Event, and Just Monika contexts.

## Setup

1. Use a compatible DDLC/Ren'Py mod project.
2. Copy the files in `game/` into that project's `game/` folder, merging rather than blindly replacing existing core scripts.
3. Put extracted Just Yuri and Just Natsuki folders under the install's `dependencies/` directory only when you intend to test those replacement choices.
4. Add the matching compatibility overlay package.
5. Test on a disposable copy of the game first.

## Status

Early prototype. Full story routing, authentic Just Yuri/Just Natsuki compatibility patches, custom visuals/audio, and comprehensive rollback/uninstall support remain to be completed.
