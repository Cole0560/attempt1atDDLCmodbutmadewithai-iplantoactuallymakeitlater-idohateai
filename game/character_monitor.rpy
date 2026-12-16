# Character Integrity Monitor
# Character events use simulated state. Optional dependency overlays are installed only
# when the Just Monika replacement branch explicitly requests Just Yuri or Just Natsuki.

default ci_story_context = "club"
default ci_character_state = {
    "monika": True,
    "sayori": True,
    "yuri": True,
    "natsuki": True,
}
default ci_folder_locked = False
default ci_seen_duplicates = []
default ci_extra_characters = []
default ci_replacement = None
default ci_last_event = None
default ci_monitor_enabled = True

init python:
    import time

    CI_POLL_INTERVAL = 0.5
    CI_KNOWN_CHARACTERS = ("monika", "sayori", "yuri", "natsuki")

    # Snapshot represents the virtual character directory, not the OS filesystem.
    ci_virtual_snapshot = dict((name, True) for name in CI_KNOWN_CHARACTERS)
    ci_pending_events = []
    ci_last_poll = 0.0

    def ci_queue_event(kind, character=None, payload=None):
        ci_pending_events.append({
            "kind": kind,
            "character": character,
            "payload": payload or {},
        })

    def ci_set_context(context):
        global ci_story_context
        ci_story_context = context

    def ci_poll():
        """Process queued virtual directory events at a steady interval."""
        global ci_last_poll, ci_last_event

        now = time.time()
        if now - ci_last_poll < CI_POLL_INTERVAL:
            return
        ci_last_poll = now

        while ci_pending_events:
            event = ci_pending_events.pop(0)
            ci_handle_event(event["kind"], event["character"], event["payload"])

    def ci_handle_event(kind, character=None, payload=None):
        global ci_folder_locked, ci_last_event, ci_replacement
        payload = payload or {}
        ci_last_event = kind

        if kind == "remove" and character in ci_character_state:
            ci_character_state[character] = False
            ci_virtual_snapshot[character] = False
            if character == "monika":
                renpy.call_in_new_context("ci_monika_removed")
            elif character == "sayori" and ci_story_context == "post_sayori_event":
                renpy.call_in_new_context("ci_sayori_restored_scene")
            return

        if kind == "restore" and character in ci_character_state:
            was_present = ci_character_state[character]
            ci_character_state[character] = True
            ci_virtual_snapshot[character] = True
            if character == "sayori" and not was_present and ci_story_context == "post_sayori_event":
                renpy.call_in_new_context("ci_sayori_restored_scene")
            return

        if kind == "lock":
            ci_folder_locked = True
            renpy.call_in_new_context("ci_monika_interruption")
            return

        if kind == "unlock":
            ci_folder_locked = False
            return

        if kind == "duplicate" and character:
            # Record an anomaly; never create a second character object.
            ci_seen_duplicates.append(character)
            renpy.call_in_new_context("ci_duplicate_crash")
            return

        if kind == "extra" and character:
            ci_extra_characters.append(character)
            if ci_story_context == "club":
                renpy.call_in_new_context("ci_extra_character_entry", character)
            return

        if kind == "replace_monika" and character:
            ci_replacement = character
            renpy.call_in_new_context("ci_replace_monika", character)
            return

    def ci_queue_remove(character):
        ci_queue_event("remove", character)

    def ci_queue_restore(character):
        ci_queue_event("restore", character)

    def ci_queue_lock():
        ci_queue_event("lock")

    def ci_queue_duplicate(character):
        ci_queue_event("duplicate", character)

    def ci_queue_extra(filename):
        # The visible character name is derived from the supplied filename.
        name = filename.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        ci_queue_event("extra", name)

    def ci_queue_replacement(character):
        ci_queue_event("replace_monika", character)

screen ci_monitor_tick():
    zorder 200
    if ci_monitor_enabled:
        timer 0.25 repeat True action Function(ci_poll)

screen ci_anomaly_menu():
    tag menu
    modal True
    frame:
        xalign 0.5
        yalign 0.5
        xsize 760
        padding (28, 24)
        vbox:
            spacing 12
            text "CHARACTER INTEGRITY // TEST CONSOLE" size 26
            text "Story context: [ci_story_context]"
            text "Virtual folder locked: [ci_folder_locked]"
            text "Last event: [ci_last_event or 'none']"
            text "Character events are simulated; dependency activation is conditional." size 16 color "#aaaaaa"
            hbox:
                spacing 10
                textbutton "Context: Club" action SetVariable("ci_story_context", "club")
                textbutton "Context: Just Monika" action SetVariable("ci_story_context", "just_monika")
            hbox:
                spacing 10
                textbutton "Context: Early" action SetVariable("ci_story_context", "early")
                textbutton "Context: After Sayori event" action SetVariable("ci_story_context", "post_sayori_event")
            hbox:
                spacing 10
                textbutton "Remove Monika" action Function(ci_queue_remove, "monika")
                textbutton "Remove Sayori" action Function(ci_queue_remove, "sayori")
            hbox:
                spacing 10
                textbutton "Restore Sayori" action Function(ci_queue_restore, "sayori")
                textbutton "Lock folder" action Function(ci_queue_lock)
                textbutton "Unlock folder" action Function(ci_queue_event, "unlock")
            hbox:
                spacing 10
                textbutton "Duplicate Yuri" action Function(ci_queue_duplicate, "yuri")
                textbutton "Add mystery.chr" action Function(ci_queue_extra, "mystery.chr")
            hbox:
                spacing 10
                textbutton "Replace Monika: Yuri" action Function(ci_queue_replacement, "yuri")
                textbutton "Replace Monika: Natsuki" action Function(ci_queue_replacement, "natsuki")
                textbutton "Replace Monika: Sayori" action Function(ci_queue_replacement, "sayori")
            textbutton "Close" action Return()

label ci_monika_interruption:
    # Overlay-style interruption is staged above the current narration.
    show monika at truecenter
    with vpunch
    m "Why?"
    m "Why are you trying to keep me out?"
    hide monika
    "The room settles. Something in the story has changed."
    return

label ci_monika_removed:
    if ci_story_context == "early":
        "The script searches for its narrator."
        "A new voice tries to take control, but the handoff fails."
        s "I... I don't know what this command is supposed to do..."
        "EXCEPTION: narrator handoff failed."
        return
    "The game notices that Monika is missing."
    "The remaining characters do not understand what has changed."
    return

label ci_sayori_restored_scene:
    show sayori at truecenter
    with dissolve
    s "I missed you so much..."
    s "I thought I wouldn't get another chance to say that."
    "The scene continues on a route the original script never planned."
    return

label ci_duplicate_crash:
    "TRACEBACK: duplicate character identity detected."
    "The story cannot decide which instance should own this scene."
    "The prototype is stopping this run safely."
    $ renpy.full_restart()

label ci_extra_character_entry(character_name):
    "A new file has appeared: [character_name]."
    show expression Solid("#000000") as anomaly_bg
    with hpunch
    "A stranger rushes into the club, lets out a startled scream, and collapses."
    hide anomaly_bg
    "The script has no dialogue or route data for this character."
    return

label ci_replace_monika(character_name):
    # Dependency mods are consulted ONLY from the Just Monika replacement branch.
    if ci_story_context != "just_monika":
        "This replacement event is only available during the Just Monika sequence."
        return

    if character_name == "sayori":
        $ ci_character_state["sayori"] = False
        "Sayori reaches for the narrator controls."
        s "I can do this. I think I can..."
        "EXCEPTION: narrator handoff failed."
        $ renpy.full_restart()
        return

    if character_name == "yuri" or character_name == "natsuki":
        $ ci_dependency_result = ci_activate_dependency(character_name)

        if ci_dependency_result == "installed":
            "The selected compatibility files have been installed."
            "The game must restart to load the new script and assets."
            $ renpy.quit(relaunch=True)
        elif ci_dependency_result == "already-installed":
            "The selected Just [character_name.capitalize()] integration is already active."
            "The replacement sequence can now continue."
            return
        else:
            call ci_dependency_install_note(character_name, ci_dependency_result)
            return

    "DEVELOPER NOTE: No dependency integration exists for that character."
    return
