# DDLC: Character Integrity

A Ren'Py/DDLC mod prototype. This repository is a source add-on, not a complete standalone game.

## Can I run it?

**The core monitor can be tested inside an existing desktop DDLC 1.1.x installation.** This repository does not contain DDLC's executable, assets, Ren'Py runtime, or archived original story, so it cannot launch by itself. I have not run the project inside the Ren'Py launcher yet.

## Install into a test copy

1. Make a backup copy of an existing DDLC installation.
2. Copy these files from this repository's `game/` folder into the test installation's existing `game/` folder:
   - `character_monitor.rpy`
   - `ci_dependency_bridge.rpy`
   - `ci_demo.rpy` (optional; adds a uniquely named test route)
3. **Do not copy or replace** the original `script.rpy`, `scripts.rpa`, `options.rpy`, or any other base-game file.
4. Launch the original DDLC executable.
5. During gameplay, press **Shift+K** to open the Character Integrity test console.

There is intentionally no `game/script.rpy` in this repository, because defining a second `label start` or replacing the original story would make this add-on conflict with DDLC.

## What works in this prototype

- Polls `game/characters/` every 0.75 seconds.
- Detects character-file removal and restoration for `monika.chr`, `sayori.chr`, `yuri.chr`, and `natsuki.chr`.
- Detects added `.chr` files and byte-identical duplicates, including files present at first launch.
- Automatically infers the Just Monika context when `monika.chr` is the only original character file left, and recognizes a replacement `monika.chr` when its contents match the original Sayori, Yuri, or Natsuki file.
- Checks directory write/search permissions using the operating system's permission API (write access on Windows; write plus search on POSIX). This is only an estimate of whether files can be removed; it does not try deleting a character file as a test.
- The first scan makes a recovery copy of the original `monika.chr` in Ren'Py's save directory (when the file is present). If Sayori is selected as the Just Monika replacement, the mod restores this backup and saves a persistent binary-grid corruption effect for the next launch.
- Folder-restriction history and the Sayori-after-story event are stored persistently across restarts. A folder that is already non-writable on first launch also counts as restricted. Use **Reset mod test flags** in the test console to clear these flags between test runs.
- The test console can simulate removal, restoration, folder restriction, duplicate data, extra character files, and Just Monika replacement choices. Selecting Sayori in the replacement branch backs up Sayori's original file, removes the live copy if it is still present, restores Monika, and closes the game.

The monitor itself is read-only. The deliberate Sayori replacement is the exception: it preserves Sayori's original `.chr` in Ren'Py's save directory, removes the live `sayori.chr` if it is still present, restores the backed-up original `monika.chr` into `game/characters/`, then closes the game. A test-menu button can restore Sayori from her backup. The permission check uses `os.access` as an estimate; the mod does not try deleting a character file to prove that deletion is possible.

## Story-context hooks

The folder monitor cannot determine the narrative chapter just from the file list. The host story needs to call these labels at the correct transitions:

- `ci_mark_early_story`
- `ci_mark_club_story`
- `ci_mark_post_sayori_event`
- `ci_mark_just_monika`

In particular, call `ci_mark_post_sayori_event` after Sayori's route event. This enables the special Sayori restoration scene. If the folder has ever become non-writable before then, the persistent restriction flag prevents that scene.

The Just Monika context can also be inferred when only `monika.chr` remains. Other story contexts still need hooks or can be selected manually in the developer console.

## Optional Just Yuri / Just Natsuki integrations

These mods are not loaded during normal gameplay. The current prototype checks for a folder named `Just Yuri` or `Just Natsuki` under the game's `dependencies/` directory only when that character is selected during the Just Monika context. It then displays whether the folder is missing or found-but-not-yet-integrated.

**Their actual integrations are not implemented.** Just Natsuki's official manual instructions install a complete game update by copying its `game/`, `lib/`, and `update/` contents into a fresh DDLC installation, replacing files. That is not a safe plug-in overlay for an already modified game. Just Yuri has its own submod metadata conventions, but those also need a version-specific adapter. See the current project documentation: [Just Natsuki installation notes](https://github.com/Just-Natsuki-Team/NatsukiModDev) and [Just Yuri submod metadata example](https://github.com/Inui-senpai/JustYuri/blob/main/game/docs/submods/Setting%20Up%20Modinfo.txt).

No third-party files are copied or overwritten by this prototype.

## Known limitations

- This is a core technical prototype, not the finished story mod.
- Folder write access is approximated with `os.access`; it cannot guarantee that every individual file can be deleted under all ACL/security configurations.
- The Monika interruption is a glitch-text overlay, not yet a full sprite run-in with real dialogue-box z-fighting.
- The story-context hooks still need to be added to the original DDLC story at the appropriate points.
- Just Yuri and Just Natsuki adapters and their replacement routes are not complete.
- The raw binary-grid corruption is a persistent visual overlay; the original `.chr` file is restored from a backup, rather than being damaged.
- A real Ren'Py parse-and-launch test remains necessary on the target DDLC/Ren'Py release.

## Test safely

Use a disposable copy of DDLC. The developer console can exercise the story events without touching character files. To test actual detection, make changes only in that copy's `game/characters/` folder.

From a clone of this repository, run `python tools/check_rpy.py` to compile the Python blocks and check the add-on's labels/screens for duplicate names. This is a static source check, not a substitute for the Ren'Py launcher lint or an in-game test.
