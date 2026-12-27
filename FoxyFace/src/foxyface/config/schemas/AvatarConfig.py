from dataclasses import dataclass, field

from dataclass_wizard import JSONWizard

from foxyface.AppConstants import AppConstants
from foxyface.config.schemas.core.DisabledOutputConfig import DisabledOutputConfig


@dataclass(slots=True)
class AvatarConfig(JSONWizard):
    file_version: str = str(AppConstants.VERSION)

    solver_mode: str = ""  # Name of blendshape_router.SolverMode, empty: the default one
    solver_gain: float | None = None
    solver_drift: float | None = None
    disabled_outputs: list[DisabledOutputConfig] = field(default_factory=list)
