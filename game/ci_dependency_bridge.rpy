# Conditional dependency detection.
#
# This checks whether the optional mod folders are present, but does not copy
# or modify their files. The two projects are standalone DDLC mod builds, not
# standard plug-in packages. A release-specific compatibility adapter is
# still required before activation can safely happen.

init python:
    import os

    CI_DEPENDENCY_FOLDERS = {
        "yuri": "Just Yuri",
        "natsuki": "Just Natsuki",
    }

    def ci_dependency_status(character_name):
        expected = CI_DEPENDENCY_FOLDERS.get(character_name)
        if expected is None:
            return "unsupported"

        root = os.path.join(config.basedir, "dependencies")
        if not os.path.isdir(root):
            return "missing-folder"

        try:
            for entry in os.listdir(root):
                candidate = os.path.join(root, entry)
                if os.path.isdir(candidate) and entry.lower() == expected.lower():
                    return "adapter-unavailable"
        except Exception:
            return "check-failed"

        return "missing-folder"
