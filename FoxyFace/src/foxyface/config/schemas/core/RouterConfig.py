from dataclasses import dataclass, field
from enum import StrEnum, unique

from foxyface.config.schemas.core.DisabledOutputConfig import DisabledOutputConfig


@unique
class SmoothingLevel(StrEnum):
    OFF = "Off"
    LIGHT = "Light"
    STRONG = "Strong"


@unique
class VrchatConflictChoice(StrEnum):
    BOTH = "Both"
    OTHER_PROGRAM = "Other program"


@dataclass(slots=True)
class RouterConfig:
    """The address of the FoxyFace protocol is in SocketConfig."""
    vrchat: bool = True
    foxyface: bool = True
    meowface: bool = True
    ifacialmocap: bool = True
    livelink: bool = True
    babble: bool = True

    meowface_auto_connect: bool = True
    meowface_ip: str = "localhost"
    meowface_port: int = 12345
    ifacialmocap_auto_connect: bool = True
    ifacialmocap_other_device: bool = False
    ifacialmocap_ip: str = "localhost"
    ifacialmocap_port: int = 49983
    livelink_address: str = "127.0.0.1:11111"
    livelink_subject: str = "FoxyFace"
    babble_address: str = "127.0.0.1:8888"

    # A blend shape can have its own filter instead of it, see ProcessingConfig.response
    smoothing: SmoothingLevel = SmoothingLevel.LIGHT

    vrchat_conflicts: dict[str, VrchatConflictChoice] = field(default_factory=dict)

    # IP addresses of other computers that may receive the face
    allowed_devices: list[str] = field(default_factory=list)

    # The key is the name of the protocol. The settings of VRChat are in AvatarConfig, one file for each avatar.
    # The config is written in another thread, so replace the dictionaries, do not change them.
    solver_modes: dict[str, str] = field(default_factory=dict)
    solver_gains: dict[str, float] = field(default_factory=dict)
    solver_drifts: dict[str, float] = field(default_factory=dict)
    disabled_outputs: dict[str, list[DisabledOutputConfig]] = field(default_factory=dict)
