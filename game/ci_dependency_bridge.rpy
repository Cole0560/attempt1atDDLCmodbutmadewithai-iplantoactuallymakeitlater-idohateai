# Conditional Just Yuri / Just Natsuki integration bridge.
#
# This module is intentionally called only by ci_replace_monika, which guards
# the Just Monika story context. Normal routes never inspect or load these mods.
#
# Expected dependency layout:
#   DDLC/
#     dependencies/
#       Just Yuri/
#         character_integrity_overlay/
#           ci_overlay.json
#           files/...
#       Just Natsuki/
#         character_integrity_overlay/
#           ci_overlay.json
#           files/...
#
# The manifest explicitly lists the files to merge into DDLC/game. A complete
# standalone DDLC mod folder is NOT a safe overlay by itself.

default ci_dependency_result = None

init python:
    import os
    import json
    import shutil
    import tempfile

    CI_DEPENDENCY_CONFIG = {
        "yuri": {
            "folder": "Just Yuri",
            "id": "just_yuri",
            "display": "Just Yuri",
        },
        "natsuki": {
            "folder": "Just Natsuki",
            "id": "just_natsuki",
            "display": "Just Natsuki",
        },
    }

    def ci_inside(root, candidate):
        root_real = os.path.realpath(root)
        candidate_real = os.path.realpath(candidate)
        return candidate_real == root_real or candidate_real.startswith(root_real + os.sep)

    def ci_safe_relative(value):
        if not isinstance(value, str) or not value or os.path.isabs(value):
            return False
        normalized = os.path.normpath(value)
        return normalized not in (".", "..") and not normalized.startswith(".." + os.sep)

    def ci_find_dependency_folder(expected_name):
        dependencies_root = os.path.join(config.basedir, "dependencies")
        if not os.path.isdir(dependencies_root):
            return None
        try:
            for entry in os.listdir(dependencies_root):
                candidate = os.path.join(dependencies_root, entry)
                if os.path.isdir(candidate) and entry.casefold() == expected_name.casefold():
                    return candidate
        except OSError:
            return None
        return None

    def ci_activate_dependency(character_name):
        """Apply the selected character's explicit overlay, with backups and rollback."""
        if ci_story_context != "just_monika":
            return "wrong-context"

        settings = CI_DEPENDENCY_CONFIG.get(character_name)
        if settings is None:
            return "unsupported"

        installed = list(getattr(persistent, "ci_installed_dependencies", []))
        active_dependency = getattr(persistent, "ci_active_dependency", None)
        entry_labels = dict(getattr(persistent, "ci_dependency_entry_labels", {}))

        if active_dependency == settings["id"] or settings["id"] in installed:
            entry_label = entry_labels.get(settings["id"])
            if not isinstance(entry_label, str) or not entry_label.isidentifier():
                return "missing-route-label"
            persistent.ci_pending_dependency_route = entry_label
            return "already-installed"

        dependency_dir = ci_find_dependency_folder(settings["folder"])
        if dependency_dir is None:
            return "missing-folder"

        overlay_root = os.path.join(dependency_dir, "character_integrity_overlay")
        manifest_path = os.path.join(overlay_root, "ci_overlay.json")
        if not os.path.isfile(manifest_path):
            return "missing-overlay"

        try:
            with open(manifest_path, "r", encoding="utf-8") as handle:
                manifest = json.load(handle)
        except Exception:
            return "invalid-manifest"

        if not isinstance(manifest, dict):
            return "invalid-manifest"
        if manifest.get("format") != "ddlc-character-integrity-overlay-v1":
            return "invalid-manifest"
        if manifest.get("dependency") != settings["id"]:
            return "wrong-manifest"
        entries = manifest.get("files")
        entry_label = manifest.get("entry_label")
        if not isinstance(entry_label, str) or not entry_label.isidentifier():
            return "missing-route-label"
        if not isinstance(entries, list) or not entries:
            return "empty-overlay"

        game_root = os.path.realpath(config.gamedir)
        backup_root = os.path.join(game_root, ".character_integrity_backups", settings["id"])
        plan = []

        # Validate the entire file list before changing anything.
        for entry in entries:
            if not isinstance(entry, dict):
                return "invalid-manifest"
            source_rel = entry.get("source")
            target_rel = entry.get("target")
            if not ci_safe_relative(source_rel) or not ci_safe_relative(target_rel):
                return "invalid-manifest"

            source = os.path.realpath(os.path.join(overlay_root, source_rel))
            target = os.path.realpath(os.path.join(game_root, target_rel))
            backup = os.path.realpath(os.path.join(backup_root, target_rel))

            if not ci_inside(overlay_root, source) or not os.path.isfile(source):
                return "missing-overlay-file"
            if not ci_inside(game_root, target) or not ci_inside(backup_root, backup):
                return "invalid-manifest"

            plan.append((source, target, backup))

        # Do not disturb the current character integration until the selected
        # dependency has been found and its complete overlay has been validated.
        if active_dependency and active_dependency != settings["id"]:
            if not ci_restore_dependency(active_dependency):
                return "switch-restore-error"

        completed = []
        journal = []
        try:
            for source, target, backup in plan:
                target_parent = os.path.dirname(target)
                os.makedirs(target_parent, exist_ok=True)

                if os.path.isdir(target):
                    raise IOError("Overlay target is a directory: %s" % target)

                had_original = os.path.isfile(target)
                if had_original:
                    os.makedirs(os.path.dirname(backup), exist_ok=True)
                    # Refresh this dependency's backup each time it is activated.
                    shutil.copy2(target, backup)

                fd, temp_path = tempfile.mkstemp(prefix=".ci-install-", dir=target_parent)
                os.close(fd)
                try:
                    shutil.copy2(source, temp_path)
                    os.replace(temp_path, target)
                finally:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)

                completed.append((target, backup, had_original))
                journal.append({
                    "target": os.path.relpath(target, game_root),
                    "had_original": had_original,
                })

        except Exception:
            # Best-effort rollback of files changed during this attempt.
            for target, backup, had_original in reversed(completed):
                try:
                    if had_original and os.path.isfile(backup):
                        shutil.copy2(backup, target)
                    elif os.path.exists(target):
                        os.remove(target)
                except Exception:
                    pass
            return "install-error"

        installed.append(settings["id"])
        persistent.ci_installed_dependencies = installed
        entry_labels[settings["id"]] = entry_label
        persistent.ci_dependency_entry_labels = entry_labels

        journals = dict(getattr(persistent, "ci_dependency_journals", {}))
        journals[settings["id"]] = journal
        persistent.ci_dependency_journals = journals
        persistent.ci_active_dependency = settings["id"]
        persistent.ci_pending_dependency_route = entry_label
        return "installed"

    def ci_restore_dependency(dependency_id):
        """Restore original files from a previously activated overlay journal."""
        known_ids = [item["id"] for item in CI_DEPENDENCY_CONFIG.values()]
        if dependency_id not in known_ids:
            return False
        journals = dict(getattr(persistent, "ci_dependency_journals", {}))
        journal = journals.get(dependency_id)
        if not isinstance(journal, list):
            return False

        game_root = os.path.realpath(config.gamedir)
        backup_root = os.path.join(game_root, ".character_integrity_backups", dependency_id)

        try:
            for entry in reversed(journal):
                target_rel = entry.get("target")
                if not ci_safe_relative(target_rel):
                    return False
                target = os.path.realpath(os.path.join(game_root, target_rel))
                backup = os.path.realpath(os.path.join(backup_root, target_rel))
                if not ci_inside(game_root, target) or not ci_inside(backup_root, backup):
                    return False

                if entry.get("had_original"):
                    if not os.path.isfile(backup):
                        return False
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    shutil.copy2(backup, target)
                elif os.path.exists(target):
                    if os.path.isdir(target):
                        return False
                    os.remove(target)
        except Exception:
            return False

        installed = list(getattr(persistent, "ci_installed_dependencies", []))
        if dependency_id in installed:
            installed.remove(dependency_id)
        persistent.ci_installed_dependencies = installed
        persistent.ci_active_dependency = None
        return True

label ci_dependency_install_note(character_name, reason):
    $ ci_dependency_display = CI_DEPENDENCY_CONFIG[character_name]["display"]

    if reason == "missing-folder":
        "DEVELOPER NOTE:"
        "Install [ci_dependency_display] into the game's dependencies folder:"
        "[config.basedir]/dependencies/[ci_dependency_display]/"
    elif reason == "missing-overlay":
        "DEVELOPER NOTE:"
        "[ci_dependency_display] was found, but it has no Character Integrity compatibility overlay."
        "Add its character_integrity_overlay/ci_overlay.json integration package."
    elif reason == "missing-route-label":
        "DEVELOPER NOTE:"
        "The [ci_dependency_display] integration needs a valid entry_label in ci_overlay.json."
    elif reason == "switch-restore-error":
        "DEVELOPER NOTE:"
        "The previous character integration could not be restored safely."
        "No new dependency was installed."
    else:
        "DEVELOPER NOTE:"
        "The [ci_dependency_display] integration package could not be installed ([reason])."
        "Check its compatibility manifest and file list."

    "The game is paused here. No other dependency is loaded."
    return
