"""Tool registry. Each entry becomes a tab in the main window, in this order."""

from .spindle_speed import SpindleSpeedTool
from .screwcutting import ScrewcuttingTool
from .chuck_offset import ChuckOffsetTool
from .thread_wires import ThreadWiresTool
from .drills import DrillsTool

TOOLS = [SpindleSpeedTool, ScrewcuttingTool, ChuckOffsetTool, ThreadWiresTool, DrillsTool]
