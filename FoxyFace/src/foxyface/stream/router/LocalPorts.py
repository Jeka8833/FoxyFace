import ipaddress
import logging
import os
import socket

import psutil

_logger = logging.getLogger(__name__)


def get_listening_udp_ports() -> set[int] | None:
    """Returns UDP ports that other programs of this computer have opened, or None if the system does not tell."""
    try:
        own_pid = os.getpid()
        return {connection.laddr.port for connection in psutil.net_connections("udp")
                if connection.laddr and connection.pid != own_pid}
    except Exception as e:  # macOS allows it only for root
        _logger.debug(f"Failed to read the list of UDP ports: {e}")
        return None


def get_own_addresses() -> set[str]:
    return {address.address for addresses in psutil.net_if_addrs().values() for address in addresses
            if address.family == socket.AF_INET}


def is_this_computer(ip: str) -> bool:
    return ipaddress.ip_address(ip).is_loopback or ip in get_own_addresses()


def resolve_address(address: str) -> tuple[str, int]:
    """Turns "localhost:11111" into ("127.0.0.1", 11111). Can wait for a DNS server."""
    host, separator, port = address.strip().rpartition(":")
    if not separator or not host or not port.isdecimal() or not 0 < int(port) < 65536:
        raise ValueError(f"\"{address}\" is not an address, example: 127.0.0.1:11111")
    try:
        return socket.gethostbyname(host), int(port)
    except OSError as e:
        raise ValueError(f"Computer \"{host}\" is not found") from e
