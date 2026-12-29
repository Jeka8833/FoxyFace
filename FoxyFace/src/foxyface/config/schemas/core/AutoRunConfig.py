from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class AutoRunAppConfig:
    name: str = ""
    steam_id: int = 0
    path: str = ""


@dataclass(slots=True)
class AutoRunConfig:
    apps: list[AutoRunAppConfig] = field(default_factory=list)
