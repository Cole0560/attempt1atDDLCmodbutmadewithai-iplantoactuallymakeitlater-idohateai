# Character Integrity developer test routes.
# This file deliberately does NOT define label start, because DDLC already has one.
# Press Shift+K during gameplay to open the test console.

label ci_demo_just_monika_replacement:
    $ ci_set_context("just_monika")
    "Monika is the only one left. The replacement test is available."
    menu:
        "Replace Monika with Yuri":
            call ci_replace_monika("yuri")
        "Replace Monika with Natsuki":
            call ci_replace_monika("natsuki")
        "Replace Monika with Sayori":
            call ci_replace_monika("sayori")
        "Return":
            pass
    return
