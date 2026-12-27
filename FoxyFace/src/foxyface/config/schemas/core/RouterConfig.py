from dataclasses import dataclass, field
from enum import StrEnum, unique

from foxyface.config.schemas.core.DisabledOutputConfig import DisabledOutputConfig


@unique
class SmoothingLevel(StrEnum):
    OFF = "Off"
    LIGHT = "Light"
    STRONG = "Strong"


@dataclass(slots=True)
class RouterConfig:
    """The address of VRCFaceTracking is in SocketConfig."""
    vrchat: bool = True
    vrcft: bool = True
    ifacialmocap: bool = True
    livelink: bool = True
    babble: bool = False

    ifacialmocap_other_device: bool = False
    livelink_address: str = "127.0.0.1:11111"
    livelink_subject: str = "FoxyFace"
    babble_address: str = "127.0.0.1:8888"

    # A blend shape can have its own filter instead of it, see ProcessingConfig.response
    smoothing: SmoothingLevel = SmoothingLevel.OFF

    # IP addresses of other computers that may receive the face
    allowed_devices: list[str] = field(default_factory=list)

    # The key is the name of the protocol. The settings of VRChat are in AvatarConfig, one file for each avatar.
    # The config is written in another thread, so replace the dictionaries, do not change them.
    solver_modes: dict[str, str] = field(default_factory=dict)
    solver_gains: dict[str, float] = field(default_factory=dict)
    solver_drifts: dict[str, float] = field(default_factory=dict)
    disabled_outputs: dict[str, list[DisabledOutputConfig]] = field(default_factory=dict)
