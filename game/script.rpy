# Minimal demo entry point. Merge into an existing DDLC/Ren'Py project.
# This file assumes the standard DDLC character definitions and image names.

label start:
    # Dependency overlays are installed only after the corresponding Just Monika choice.
    # The restart then resumes the entry label declared by that dependency's manifest.
    if getattr(persistent, "ci_pending_dependency_route", None):
        $ ci_pending_route = persistent.ci_pending_dependency_route
        $ persistent.ci_pending_dependency_route = None
        $ ci_set_context("just_monika")
        $ renpy.call_in_new_context(ci_pending_route)
        return

    $ ci_set_context("club")
    show screen ci_monitor_tick
    scene bg club_day
    with fade

    "The literature club is having an ordinary afternoon."
    m "Let's get started, everyone."

    menu:
        "Open the anomaly test menu":
            call screen ci_anomaly_menu
        "Continue the story":
            pass

    "The monitor keeps watching the virtual character directory."
    return

label ci_demo_early_context:
    $ ci_set_context("early")
    "This is an early-story test context."
    call screen ci_anomaly_menu
    return

label ci_demo_post_sayori_context:
    $ ci_set_context("post_sayori_event")
    "This context tests a Sayori restoration after her route event."
    call screen ci_anomaly_menu
    return

label ci_demo_just_monika_replacement:
    $ ci_set_context("just_monika")
    "Monika is the only one left. The replacement choice is now available."
    menu:
        "Replace Monika with Yuri":
            call ci_replace_monika("yuri")
        "Replace Monika with Natsuki":
            call ci_replace_monika("natsuki")
        "Replace Monika with Sayori":
            call ci_replace_monika("sayori")
        "Return to the club":
            $ ci_set_context("club")
    return
