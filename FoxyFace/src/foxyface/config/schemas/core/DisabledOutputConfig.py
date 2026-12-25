from dataclasses import dataclass


@dataclass(slots=True)
class DisabledOutputConfig:
    output: str = ""  # Name of blendshape_router.Output
    part: str = "WHOLE"  # Name of blendshape_router.OutputPart
    mode: str = "REPLACE"  # Name of blendshape_router.DisableMode
