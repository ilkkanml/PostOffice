# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can players take and peel five stamps by hand?
# Date: 2026-12-28
import unreal as ue

def _boot():
    ue.log("POST: enabled")
    if "PostProbe" in ue.SystemLibrary.get_command_line():
        import PostalProbe
    elif "PostBuild" in ue.SystemLibrary.get_command_line():
        return
    elif "PostShift" in ue.SystemLibrary.get_command_line():
        import ShiftPlay
    elif "NightWalk" in ue.SystemLibrary.get_command_line():
        import NightWalk
    else:
        import Peel
        Peel.start()

_boot()
