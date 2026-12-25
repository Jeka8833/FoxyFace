from dataclasses import dataclass


@dataclass(slots=True)
class SocketConfig:
    """The FoxyFace module of VRCFaceTracking."""
    ip: str = "localhost"
    port: int = 25747
    auto_connect: bool = True
    udp_read_timeout: int = 2_500
