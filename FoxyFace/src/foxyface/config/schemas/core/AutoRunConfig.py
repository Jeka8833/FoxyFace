from dataclasses import dataclass, field

from foxyface.autorun.RunStrategyEnum import RunStrategyEnum


@dataclass(frozen=True, slots=True)
class AutoRunAppConfig:
    name: str = ""
    steam_id: int = 0
    path: str = ""


@dataclass(slots=True)
class AutoRunConfig:
    apps: list[AutoRunAppConfig] = field(default_factory=list)

    vrchat_strategy: RunStrategyEnum = RunStrategyEnum.DISABLED
    vrchat_path: str = ""

    vrcft_strategy: RunStrategyEnum = RunStrategyEnum.DISABLED
    vrcft_path: str = ""
