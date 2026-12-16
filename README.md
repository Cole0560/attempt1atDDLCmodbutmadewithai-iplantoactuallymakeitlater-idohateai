# DDLC: Character Integrity

A Ren'Py/DDLC mod prototype. This repository is a mod source package, not a complete standalone game.

## Can I run it?

You can test the core mod by adding the .rpy files from the game folder to a compatible desktop DDLC installation's existing game folder. Do not replace the original script.rpy, scripts.rpa, options.rpy, or other base-game files.

This project does not contain DDLC's game assets, executable, Ren'Py runtime, or original story. It cannot be launched by itself.

## Current core features

- Polls the real game/characters directory every 0.75 seconds.
- Detects removal/restoration of monika.chr, sayori.chr, yuri.chr, and natsuki.chr.
- Checks whether the characters directory appears writable using read-only permission checks.
- Detects byte-identical, non-empty .chr copies under different names.
- Detects newly added, non-duplicate .chr files.
- Runs story reactions in a new Ren'Py context.
- Press Shift+K during gameplay to open a developer test menu.

All monitoring is read-only. The mod never deletes, modifies, renames, or changes permissions on real character files.

## Install into an existing DDLC copy

1. Make a backup copy of your DDLC folder.
2. Copy character_monitor.rpy and ci_dependency_bridge.rpy from this repository's game folder into the existing DDLC game folder.
3. Do not copy or replace the original game's script.rpy, scripts.rpa, options.rpy, or other core files.
4. Launch DDLC normally.
5. During gameplay, press Shift+K to open the test console.

An optional manual test label is in ci_demo.rpy. It has a unique label name and does not replace DDLC's start label.

## Story-context hooks

The monitor cannot infer every point in DDLC's story from the character folder alone. The host story needs to set the context at key transitions. The helper labels are:

- ci_mark_early_story
- ci_mark_club_story
- ci_mark_post_sayori_event
- ci_mark_just_monika

Call the relevant label from the corresponding existing DDLC story section. In particular, call ci_mark_post_sayori_event at the point after Sayori's route event to enable the special restoration scene. If the directory has ever become non-writable before that point, the special restoration branch is suppressed.

## Optional Just Yuri / Just Natsuki integrations

These integrations are not implemented yet. The current build checks for a folder named Just Yuri or Just Natsuki under the game's dependencies/ directory when that character is selected, then displays a developer note. It does not copy or modify any third-party files.

The official Just Natsuki manual installation instructions describe a complete DDLC installation update (including game/, lib/, and update/ contents), not a small plug-in directory. That is not safe to merge automatically into another running mod without a release-specific compatibility adapter. See the official project's installation notes: https://github.com/Just-Natsuki-Team/NatsukiModDev

A compatible adapter must be developed and tested against a particular release before the game can safely activate it.

## Known limitations

- This is a core prototype, not the complete story mod.
- The Monika interruption currently uses a text glitch overlay; custom character sprites, the run-in animation, and actual dialogue-box z-fighting are not included.
- Context hooks must be inserted into the host story at the correct moments.
- The dependency integrations are placeholders.
- A real Ren'Py launch test still needs to be run against the target DDLC and Ren'Py versions.

## Testing

The developer console lets you simulate character-file events without changing files. To test real detection, use a disposable copy of the game and make changes only to that test copy's game/characters folder while the game is closed or running as appropriate.
