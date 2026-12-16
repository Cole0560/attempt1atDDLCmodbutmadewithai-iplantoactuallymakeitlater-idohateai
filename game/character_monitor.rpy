# DDLC: Character Integrity
# Read-only monitor for DDLC's game/characters directory.
# The one recovery action copies the backed-up original monika.chr back after
# the special Sayori replacement event; monitoring itself never edits files.

default ci_story_context = "early"
default ci_character_state = {
    "monika": True,
    "sayori": True,
    "yuri": True,
    "natsuki": True,
}
default ci_folder_locked = False
default ci_ever_locked = False
default persistent.ci_ever_locked = False
default persistent.ci_sayori_was_removed = False
default persistent.ci_monika_binary_corruption = False
default persistent.ci_monika_backup_path = None
default persistent.ci_sayori_backup_path = None
default persistent.ci_character_fingerprints = {}
default ci_handled_monika_fingerprint = None
default ci_sayori_was_removed = False
default ci_monika_recovery_result = None
default ci_monika_self_aware = True
default ci_last_event = None
default ci_monitor_error = None
default ci_fs_snapshot = None
default ci_character_fingerprints = {}
default ci_last_write_access = True
default ci_pending_events = []
default ci_duplicate_signatures = []
default ci_extra_characters = []
default ci_monitor_dispatching = False

init python:
    import os
    import hashlib
    import shutil

    CI_CHARACTER_NAMES = ("monika", "sayori", "yuri", "natsuki")
    CI_POLL_INTERVAL = 0.75

    def ci_set_context(context_name):
        """Call this from story labels as the story advances."""
        global ci_story_context
        ci_story_context = context_name

    def ci_character_directory():
        # DDLC stores character files in game/characters/.
        return os.path.join(config.gamedir, "characters")

    def ci_make_directories(path):
        # Python 2.7 compatibility for the Ren'Py version shipped with classic DDLC.
        if os.path.isdir(path):
            return
        try:
            os.makedirs(path)
        except OSError:
            if not os.path.isdir(path):
                raise

    def ci_monika_backup_path():
        # Keep the recovery copy outside the game install, in Ren'Py's save area.
        save_root = config.savedir or config.basedir
        return os.path.join(save_root, "character_integrity_backup", "monika.chr")

    def ci_sayori_backup_path():
        save_root = config.savedir or config.basedir
        return os.path.join(save_root, "character_integrity_backup", "sayori.chr")

    def ci_backup_character_if_needed(files, character_name, backup_path):
        """Preserve an original character file for reversible story events."""
        try:
            character_data = files.get(character_name)
            if not character_data:
                return False

            if os.path.isfile(backup_path):
                return True

            ci_make_directories(os.path.dirname(backup_path))
            shutil.copy2(character_data["path"], backup_path)
            return True
        except Exception as e:
            global ci_monitor_error
            ci_monitor_error = "%s recovery backup could not be created: %s" % (character_name.capitalize(), e)
            return False

    def ci_remove_sayori_for_replacement():
        """Back up Sayori's file, then remove the live copy for the story event."""
        try:
            target_path = os.path.join(ci_character_directory(), "sayori.chr")
            backup_path = ci_sayori_backup_path()

            if not os.path.isfile(target_path):
                # In the Just Monika section Sayori's file may already be gone.
                # Treat that as complete when the original backup exists.
                return os.path.isfile(backup_path)

            if not os.path.isfile(backup_path):
                ci_make_directories(os.path.dirname(backup_path))
                shutil.copy2(target_path, backup_path)

            os.remove(target_path)
            persistent.ci_sayori_backup_path = backup_path
            renpy.save_persistent()
            return True
        except Exception as e:
            global ci_monitor_error
            ci_monitor_error = "Sayori's character file could not be moved to backup: %s" % e
            return False

    def ci_restore_sayori_from_backup():
        """Restore Sayori's backed-up file for testing or recovery."""
        try:
            backup_path = getattr(persistent, "ci_sayori_backup_path", None)
            if not backup_path or not os.path.isfile(backup_path):
                backup_path = ci_sayori_backup_path()

            if not os.path.isfile(backup_path):
                return False

            target_path = os.path.join(ci_character_directory(), "sayori.chr")
            ci_make_directories(os.path.dirname(target_path))
            shutil.copy2(backup_path, target_path)
            return True
        except Exception as e:
            global ci_monitor_error
            ci_monitor_error = "Sayori recovery failed: %s" % e
            return False

    def ci_backup_monika_if_needed(files):
        """Preserve the initial Monika file for the Sayori replacement recovery."""
        try:
            monika_data = files.get("monika")
            if not monika_data:
                return False

            backup_path = ci_monika_backup_path()
            if os.path.isfile(backup_path):
                persistent.ci_monika_backup_path = backup_path
                return True

            ci_make_directories(os.path.dirname(backup_path))
            shutil.copy2(monika_data["path"], backup_path)
            persistent.ci_monika_backup_path = backup_path
            renpy.save_persistent()
            return True
        except Exception as e:
            global ci_monitor_error
            ci_monitor_error = "Monika recovery backup could not be created: %s" % e
            return False

    def ci_restore_monika_from_backup():
        """Restore the initial Monika character file from the separate save backup."""
        try:
            backup_path = getattr(persistent, "ci_monika_backup_path", None)
            if not backup_path or not os.path.isfile(backup_path):
                backup_path = ci_monika_backup_path()

            if not os.path.isfile(backup_path):
                return False

            target_path = os.path.join(ci_character_directory(), "monika.chr")
            ci_make_directories(os.path.dirname(target_path))
            shutil.copy2(backup_path, target_path)
            return True
        except Exception as e:
            global ci_monitor_error
            ci_monitor_error = "Monika recovery failed: %s" % e
            return False

    def ci_scan_character_directory():
        """Return a read-only snapshot of .chr files and directory write access."""
        global ci_monitor_error

        directory = ci_character_directory()
        if not os.path.isdir(directory):
            ci_monitor_error = "Characters folder was not found."
            return None

        try:
            # Deleting a file on POSIX requires write + search access on its
            # parent directory. Windows does not use POSIX execute bits.
            required_access = os.W_OK
            if os.name != "nt":
                required_access |= os.X_OK
            can_modify = os.access(directory, required_access)
        except Exception:
            can_modify = None

        files = {}
        digest_map = {}

        try:
            entries = os.listdir(directory)
        except Exception as e:
            ci_monitor_error = "Cannot list characters folder: %s" % e
            return {
                "files": None,
                "digests": {},
                "can_modify": can_modify,
            }

        for filename in entries:
            full_path = os.path.join(directory, filename)
            if not os.path.isfile(full_path):
                continue

            stem, extension = os.path.splitext(filename)
            if extension.lower() != ".chr":
                continue

            key = stem.lower()
            try:
                if os.path.getsize(full_path) == 0:
                    fingerprint = None
                else:
                    digest = hashlib.sha256()
                    with open(full_path, "rb") as handle:
                        while True:
                            chunk = handle.read(65536)
                            if not chunk:
                                break
                            digest.update(chunk)
                    fingerprint = digest.hexdigest()
            except Exception:
                fingerprint = None

            files[key] = {
                "filename": filename,
                "path": full_path,
                "fingerprint": fingerprint,
            }

            if fingerprint:
                digest_map.setdefault(fingerprint, []).append(filename)

        ci_monitor_error = None
        return {
            "files": files,
            "digests": digest_map,
            "can_modify": can_modify,
        }

    def ci_queue_event(kind, character=None, payload=None):
        ci_pending_events.append({
            "kind": kind,
            "character": character,
            "payload": payload or {},
        })

    def ci_queue_remove(character):
        ci_queue_event("remove", character)

    def ci_queue_restore(character):
        ci_queue_event("restore", character)

    def ci_queue_lock():
        ci_queue_event("lock")

    def ci_queue_duplicate(character):
        ci_queue_event("duplicate", character)

    def ci_queue_extra(filename):
        ci_queue_event("extra", filename)

    def ci_queue_replacement(character):
        ci_queue_event("replace_monika", character)

    def ci_reset_test_flags():
        """Reset only this mod's persistent test flags, not game files or backups."""
        global ci_ever_locked, ci_sayori_was_removed
        global ci_folder_locked, ci_last_write_access
        ci_ever_locked = False
        ci_sayori_was_removed = False
        ci_folder_locked = False
        ci_last_write_access = True
        persistent.ci_ever_locked = False
        persistent.ci_sayori_was_removed = False
        persistent.ci_monika_binary_corruption = False
        renpy.save_persistent()

    def ci_detect_changes(snapshot):
        """Compare current files with the previous poll and queue story events."""
        global ci_fs_snapshot, ci_last_write_access, ci_folder_locked
        global ci_ever_locked, ci_character_state, ci_duplicate_signatures
        global ci_character_fingerprints, ci_story_context
        global ci_handled_monika_fingerprint

        current_files = snapshot["files"]

        # If directory listing is blocked, still process the permission result
        # below, but do not mistake an unreadable directory for mass deletion.
        if current_files is not None:
            current_names = set(current_files.keys())

            # In Just Monika, the original game has removed the other three
            # character files. This gives the monitor a filesystem-based
            # context signal even before a story hook has been installed.
            if ci_story_context == "early" and "monika" in current_names:
                other_characters = set(("sayori", "yuri", "natsuki"))
                if not (current_names & other_characters):
                    ci_story_context = "just_monika"

        if current_files is not None and ci_fs_snapshot is None:
            # Establish the file baseline, but still react to important anomalies
            # that already exist when the game starts.
            ci_fs_snapshot = dict(current_files)

            # Keep the first-seen original character hashes across game runs.
            # This lets the monitor recognize a replacement during Just Monika
            # even if the game is relaunched after the other files were removed.
            stored_fingerprints = dict(getattr(persistent, "ci_character_fingerprints", {}))
            ci_character_fingerprints = dict(stored_fingerprints)
            for name, data in current_files.items():
                fingerprint = data.get("fingerprint")
                if fingerprint and name not in ci_character_fingerprints:
                    ci_character_fingerprints[name] = fingerprint

            persistent.ci_character_fingerprints = dict(ci_character_fingerprints)
            renpy.save_persistent()
            ci_backup_monika_if_needed(current_files)
            ci_backup_character_if_needed(
                current_files, "sayori", ci_sayori_backup_path()
            )

            for name in CI_CHARACTER_NAMES:
                ci_character_state[name] = name in current_names

            # A missing Monika at startup is meaningful: the player may have
            # removed her before launching the game.
            if "monika" not in current_names:
                ci_queue_event("remove", "monika")

            # Detect already-present duplicates and additional .chr files.
            duplicated_names = set()
            for fingerprint, filenames in snapshot["digests"].items():
                if len(filenames) > 1:
                    ci_duplicate_signatures.append(fingerprint)
                    ci_queue_event("duplicate", filenames[1])
                    for filename in filenames:
                        duplicated_names.add(os.path.splitext(filename)[0].lower())

            for name in sorted(current_names - set(CI_CHARACTER_NAMES)):
                if name not in duplicated_names:
                    ci_extra_characters.append(current_files[name]["filename"])
                    ci_queue_event("extra", current_files[name]["filename"])

        elif current_files is not None:
            previous_names = set(ci_fs_snapshot.keys())

            for name in CI_CHARACTER_NAMES:
                was_present = name in previous_names
                is_present = name in current_names

                if was_present and not is_present:
                    ci_queue_event("remove", name)
                    ci_character_state[name] = False
                elif not was_present and is_present:
                    ci_queue_event("restore", name)
                    ci_character_state[name] = True

            # During Just Monika, replacing monika.chr with another character's
            # original binary data identifies the selected replacement. If the
            # same data still exists under its original name, duplicate handling
            # below takes priority and closes the run instead.
            duplicate_hashes = set(
                fingerprint for fingerprint, filenames in snapshot["digests"].items()
                if len(filenames) > 1
            )
            monika_data = current_files.get("monika")
            if monika_data and monika_data.get("fingerprint"):
                monika_hash = monika_data["fingerprint"]
                original_monika_hash = ci_character_fingerprints.get("monika")

                if original_monika_hash and monika_hash == original_monika_hash:
                    ci_handled_monika_fingerprint = None

                elif monika_hash not in duplicate_hashes and ci_story_context == "just_monika":
                    if monika_hash != ci_handled_monika_fingerprint:
                        for replacement_name in ("sayori", "yuri", "natsuki"):
                            if ci_character_fingerprints.get(replacement_name) == monika_hash:
                                ci_queue_event("replace_monika", replacement_name)
                                ci_handled_monika_fingerprint = monika_hash
                                break
                        else:
                            ci_queue_event("replace_monika", "unknown")
                            ci_handled_monika_fingerprint = monika_hash

            # Detect byte-for-byte duplicate .chr files even if the copied
            # file has been renamed. Empty files are ignored.
            for fingerprint, filenames in snapshot["digests"].items():
                if len(filenames) > 1 and fingerprint not in ci_duplicate_signatures:
                    ci_duplicate_signatures.append(fingerprint)
                    ci_queue_event("duplicate", filenames[1])

            duplicated_names = set()
            for fingerprint, filenames in snapshot["digests"].items():
                if len(filenames) > 1:
                    for filename in filenames:
                        duplicated_names.add(os.path.splitext(filename)[0].lower())

            # Any new, non-duplicate .chr file becomes an extra character.
            for name in sorted(current_names - previous_names):
                if name not in CI_CHARACTER_NAMES and name not in duplicated_names:
                    ci_extra_characters.append(current_files[name]["filename"])
                    ci_queue_event("extra", current_files[name]["filename"])

            ci_fs_snapshot = dict(current_files)

        can_modify = snapshot["can_modify"]
        if can_modify is not None:
            ci_folder_locked = not can_modify
            if ci_last_write_access and not can_modify:
                ci_ever_locked = True
                persistent.ci_ever_locked = True
                renpy.save_persistent()
                # A permission restriction takes priority over other changes
                # detected in the same polling interval.
                ci_pending_events.insert(0, {
                    "kind": "lock",
                    "character": None,
                    "payload": {},
                })
            ci_last_write_access = can_modify

    def ci_dispatch_event(event):
        """Run one queued event in a new context from the overlay screen."""
        global ci_monitor_dispatching, ci_last_event

        if ci_monitor_dispatching:
            return

        kind = event.get("kind")
        character = event.get("character")
        ci_last_event = kind

        if kind == "lock":
            global ci_folder_locked, ci_ever_locked
            ci_folder_locked = True
            ci_ever_locked = True
            persistent.ci_ever_locked = True
            renpy.save_persistent()

        labels = {
            "remove": "ci_event_character_removed",
            "restore": "ci_event_character_restored",
            "lock": "ci_event_folder_locked",
            "duplicate": "ci_event_duplicate_character",
            "extra": "ci_event_extra_character",
            "replace_monika": "ci_replace_monika",
        }

        label = labels.get(kind)
        if not label:
            return

        ci_monitor_dispatching = True
        try:
            # Keep this call compatible with the Ren'Py 6.99.12 engine bundled
            # with classic DDLC. The parent context is restored after the event.
            renpy.call_in_new_context(label, character)
        finally:
            ci_monitor_dispatching = False

    def ci_poll():
        """Poll and dispatch one event; preserve queued events during active interruptions."""
        if ci_monitor_dispatching:
            return

        snapshot = ci_scan_character_directory()
        if snapshot is not None:
            ci_detect_changes(snapshot)

        if ci_pending_events:
            ci_dispatch_event(ci_pending_events.pop(0))

    # Add the poller without replacing DDLC's original start label or screens.
    if "ci_monitor_tick" not in config.overlay_screens:
        config.overlay_screens.append("ci_monitor_tick")


transform ci_glitch_jitter:
    xoffset 2
    yoffset -1
    linear 0.045 xoffset -3 yoffset 2
    linear 0.045 xoffset 1 yoffset -2
    repeat


screen ci_monitor_tick():
    timer CI_POLL_INTERVAL repeat True action Function(ci_poll)
    key "shift_K" action Show("ci_anomaly_menu")
    if persistent.ci_monika_binary_corruption:
        use ci_monika_binary_corruption_overlay


screen ci_monika_glitch_overlay():
    zorder 1000
    text "MONIKA" xalign 0.5 yalign 0.28 size 64 color "#ffffff" at ci_glitch_jitter
    text "WHY?" xalign 0.5 yalign 0.42 size 76 color "#ff3030" at ci_glitch_jitter


screen ci_monika_binary_corruption_overlay():
    zorder 900
    frame:
        xalign 0.5
        yalign 0.5
        background "#000000dd"
        padding (24, 20)
        vbox:
            spacing 12
            text "MONIKA.CHR // RECOVERED" color "#74ff9b" size 22
            text "BINARY IMAGE DATA // PARTIAL READ" color "#74ff9b" size 14
            grid 10 10:
                spacing 2
                for row in range(10):
                    for column in range(10):
                        if 3 <= row <= 6 and 3 <= column <= 6:
                            text "    " size 13
                        else:
                            text "0101" size 13 color "#74ff9b"


screen ci_anomaly_menu():
    tag menu
    modal True

    frame:
        xalign 0.5
        yalign 0.5
        xsize 820
        padding (28, 24)

        vbox:
            spacing 12
            text "CHARACTER INTEGRITY // TEST CONSOLE" size 26
            text "Story context: [ci_story_context]"
            text "Characters folder writable: [not ci_folder_locked]"
            text "Folder was ever locked: [ci_ever_locked or persistent.ci_ever_locked]"
            text "Last event: [ci_last_event or 'none']"
            if ci_monitor_error:
                text "Monitor warning: [ci_monitor_error]" color "#ff7070"
            text "Shift+K opens this menu. Sayori replacement removes her live .chr after backing it up." size 16 color "#ffcc88"

            hbox:
                spacing 10
                textbutton "Context: Early" action SetVariable("ci_story_context", "early")
                textbutton "Context: Club" action SetVariable("ci_story_context", "club")
                textbutton "Context: After Sayori event" action SetVariable("ci_story_context", "post_sayori_event")
                textbutton "Context: Just Monika" action SetVariable("ci_story_context", "just_monika")

            hbox:
                spacing 10
                textbutton "Simulate Monika removal" action Function(ci_queue_remove, "monika")
                textbutton "Simulate Sayori removal" action Function(ci_queue_remove, "sayori")
                textbutton "Simulate Sayori restore" action Function(ci_queue_restore, "sayori")

            hbox:
                spacing 10
                textbutton "Simulate folder lock" action Function(ci_queue_lock)
                textbutton "Simulate duplicate Yuri" action Function(ci_queue_duplicate, "yuri")
                textbutton "Simulate mystery.chr" action Function(ci_queue_extra, "mystery.chr")

            hbox:
                spacing 10
                textbutton "Replace Monika: Yuri" action Function(ci_queue_replacement, "yuri")
                textbutton "Replace Monika: Natsuki" action Function(ci_queue_replacement, "natsuki")
                textbutton "Replace Monika: Sayori" action Function(ci_queue_replacement, "sayori")

            textbutton "Restore Sayori file from backup" action Function(ci_restore_sayori_from_backup)
            textbutton "Reset mod test flags" action Function(ci_reset_test_flags)
            textbutton "Close" action Hide("ci_anomaly_menu")


label ci_event_folder_locked(character=None):
    $ ci_ever_locked = True
    $ persistent.ci_ever_locked = True
    $ renpy.save_persistent()
    show screen ci_monika_glitch_overlay
    with hpunch
    m "Why?"
    m "Why are you trying to keep me out?"
    hide screen ci_monika_glitch_overlay
    $ ci_monika_self_aware = False
    $ ci_story_context = "post_monika_interruption"
    "Monika disappears. The story continues without her awareness."
    return


label ci_event_character_removed(character):
    if character == "monika":
        $ ci_character_state["monika"] = False
        jump ci_event_monika_removed

    if character == "sayori":
        $ ci_character_state["sayori"] = False
        if ci_story_context == "post_sayori_event":
            $ ci_sayori_was_removed = True
            $ persistent.ci_sayori_was_removed = True
            $ renpy.save_persistent()
    return


label ci_event_character_restored(character):
    if character == "sayori":
        $ ci_character_state["sayori"] = True
        if persistent.ci_sayori_was_removed and ci_story_context == "post_sayori_event" and not persistent.ci_ever_locked:
            jump ci_event_sayori_restored
    elif character in CI_CHARACTER_NAMES:
        $ ci_character_state[character] = True
    return


label ci_event_monika_removed:
    if ci_story_context == "early":
        "The script looks for someone to take Monika's place."
        s "I... I think I can control this."
        s "Wait. That's not the command I meant to run..."
        "EXCEPTION: narrator handoff failed."
        $ renpy.quit()
        return

    "Monika's character file is missing."
    "The game continues, but the story has lost its intended narrator."
    return


label ci_event_sayori_restored:
    s "I missed you so much..."
    s "I thought I wouldn't get another chance to see you."
    "The scene continues on a route the original script never planned."
    $ ci_sayori_was_removed = False
    $ persistent.ci_sayori_was_removed = False
    $ renpy.save_persistent()
    return


label ci_event_duplicate_character(character):
    "TRACEBACK:"
    "Duplicate character data detected: [character]"
    "The game cannot decide which character instance owns this scene."
    $ renpy.quit()
    return


label ci_event_extra_character(filename):
    if ci_story_context == "club":
        "A new character file has appeared: [filename]."
        "Someone rushes into the club, screams, and collapses."
        "The script has no route data for this character."
    return


label ci_replace_monika(character):
    if ci_story_context != "just_monika":
        "This replacement event only occurs during the Just Monika sequence."
        return

    if character == "sayori":
        $ ci_character_state["sayori"] = False
        "Sayori reaches for the narrator controls."
        s "I can do this. I think I can..."
        "EXCEPTION: narrator handoff failed."
        $ ci_sayori_recovery_result = ci_remove_sayori_for_replacement()
        $ ci_monika_recovery_result = ci_restore_monika_from_backup()
        $ persistent.ci_monika_binary_corruption = True
        $ renpy.save_persistent()
        if not ci_monika_recovery_result:
            "RECOVERY WARNING: the original Monika character backup was not found."
        if not ci_sayori_recovery_result:
            "RECOVERY WARNING: Sayori's character file could not be moved to backup."
        $ renpy.quit()
        return

    if character == "yuri" or character == "natsuki":
        $ ci_dependency_result = ci_dependency_status(character)
        if ci_dependency_result == "missing-folder":
            "DEVELOPER NOTE: Install the selected Just [character.capitalize()] folder under:"
            "[config.basedir]/dependencies/"
        elif ci_dependency_result == "adapter-unavailable":
            "DEVELOPER NOTE: The selected Just [character.capitalize()] folder was found."
            "A release-specific compatibility adapter is still required before it can be activated."
        else:
            "DEVELOPER NOTE: The selected dependency folder could not be checked."
        "No third-party files were changed."
        return

    "DEVELOPER NOTE: No character integration exists for that selection."
    return


# Story integration points. Add a call to ci_set_context("post_sayori_event")
# at the appropriate point in the host DDLC story to enable the Sayori restore branch.
label ci_mark_early_story:
    $ ci_set_context("early")
    return

label ci_mark_club_story:
    $ ci_set_context("club")
    return

label ci_mark_post_sayori_event:
    $ ci_set_context("post_sayori_event")
    if not ci_character_state.get("sayori", True):
        $ persistent.ci_sayori_was_removed = True
        $ renpy.save_persistent()
    return

label ci_mark_just_monika:
    $ ci_set_context("just_monika")
    return
