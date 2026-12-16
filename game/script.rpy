# Minimal demo entry point. Merge into an existing DDLC/Ren'Py project.
# This file assumes the standard DDLC character definitions and image names.

label start:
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
