# Conditional dependency bridge placeholder.
#
# The Just Yuri and Just Natsuki distributions are standalone DDLC mod builds,
# not standardized plug-in packages. Their files cannot safely be merged by
# blindly copying complete game/lib/update trees over a running DDLC mod.
#
# This file intentionally performs no filesystem writes. A real adapter must
# be authored and tested against a specific supported release of each mod.

init python:
    def ci_dependency_status(character_name):
        if character_name in ("yuri", "natsuki"):
            return "adapter-unavailable"
        return "unsupported"
