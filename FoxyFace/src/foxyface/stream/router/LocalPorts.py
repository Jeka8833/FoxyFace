import ipaddress
import logging
import os
import socket

import psutil

_logger = logging.getLogger(__name__)

type UdpPorts = dict[int, int | None]


def get_listening_udp_ports() -> UdpPorts | None:
    """Returns UDP ports that other programs of this computer have opened with the numbers of their processes,
    or None if the system does not tell."""
    try:
        own_pid = os.getpid()
        return {connection.laddr.port: connection.pid for connection in psutil.net_connections("udp")
                if connection.laddr and connection.pid != own_pid}
    except Exception as e:  # macOS allows it only for root
        _logger.debug(f"Failed to read the list of UDP ports: {e}")
        return None


def get_process_name(pid: int | None) -> str | None:
    if pid is None:
        return None
    try:
        return psutil.Process(pid).name().removesuffix(".exe") or None
    except psutil.Error as e:
        _logger.debug(f"Failed to read the name of a process: {e}")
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
        ip = socket.gethostbyname(host)
        return "127.0.0.1" if ip == "0.0.0.0" else ip, int(port)
    except OSError as e:
        raise ValueError(f"Computer \"{host}\" is not found") from e
