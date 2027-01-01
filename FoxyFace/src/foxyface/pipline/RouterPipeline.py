import logging
import time
from collections import deque
from dataclasses import dataclass
from enum import Enum, auto
from threading import Event, Lock, Thread
from typing import Callable

import blendshape_router as br

from foxyface.config.AvatarConfigManager import AvatarConfigManager
from foxyface.config.ConfigManager import ConfigManager
from foxyface.config.schemas.AvatarConfig import AvatarConfig
from foxyface.config.schemas.core.DisabledOutputConfig import DisabledOutputConfig
from foxyface.config.schemas.core.RouterConfig import RouterConfig, VrchatConflictChoice
from foxyface.pipline.ProcessingPipeline import ProcessingPipeline
from foxyface.stream.postprocessing.GeneralBlendShapeEnum import GeneralBlendShapeEnum
from foxyface.stream.router import LocalPorts, RouterFrameEncoder
from foxyface.stream.router.RouterChain import RouterChain
from foxyface.stream.router.RouterInput import RouterInput

_logger = logging.getLogger(__name__)

_IFACIALMOCAP_PORT: int = 49983
_PARTIAL_PROTOCOLS: tuple[br.Protocol, ...] = (br.Protocol.FOXYFACE, br.Protocol.MEOWFACE)

_OUTPUT_PREFIXES: dict[br.Protocol, str] = {
    br.Protocol.VRCHAT: "VRC_",
    br.Protocol.IFACIALMOCAP: "IFACIALMOCAP_",
    br.Protocol.MEOWFACE: "MEOWFACE_",
    br.Protocol.FOXYFACE: "FOXYFACE_",
    br.Protocol.LIVELINK: "LIVELINK_",
    br.Protocol.BABBLE: "BABBLE_",
}
_OUTPUTS: dict[br.Protocol, list[br.Output]] = {
    protocol: [output for output in br.Output if output.name.startswith(prefix)]
    for protocol, prefix in _OUTPUT_PREFIXES.items()
}
# Which parameters move an output
_OUTPUT_PARAMETERS: dict[br.Output, frozenset[br.Parameter]] = {
    output: frozenset((*info.upper, *info.lower)) for output, info in
    ((output, br.output_info(output)) for output in br.Output)
}
# These protocols take the position of the head as meters
_POSITION_OUTPUTS: dict[GeneralBlendShapeEnum, dict[br.Protocol, br.Output]] = {
    GeneralBlendShapeEnum.HeadX: {br.Protocol.IFACIALMOCAP: br.Output.IFACIALMOCAP_HEAD_POSITION_X,
                                  br.Protocol.MEOWFACE: br.Output.MEOWFACE_V_NYAN_POS_X},
    GeneralBlendShapeEnum.HeadY: {br.Protocol.IFACIALMOCAP: br.Output.IFACIALMOCAP_HEAD_POSITION_Y,
                                  br.Protocol.MEOWFACE: br.Output.MEOWFACE_V_NYAN_POS_Y},
    GeneralBlendShapeEnum.HeadZ: {br.Protocol.IFACIALMOCAP: br.Output.IFACIALMOCAP_HEAD_POSITION_Z,
                                  br.Protocol.MEOWFACE: br.Output.MEOWFACE_V_NYAN_POS_Z},
}

_DEFAULT_CONFIG: br.ConnectionConfig = br.ConnectionConfig.defaults()


class RouterTarget(Enum):
    VRCHAT = auto()
    FOXYFACE = auto()
    MEOWFACE = auto()
    IFACIALMOCAP = auto()
    LIVELINK = auto()
    BABBLE = auto()


_TARGET_PROTOCOLS: dict[RouterTarget, br.Protocol] = {
    RouterTarget.VRCHAT: br.Protocol.VRCHAT,
    RouterTarget.FOXYFACE: br.Protocol.FOXYFACE,
    RouterTarget.MEOWFACE: br.Protocol.MEOWFACE,
    RouterTarget.IFACIALMOCAP: br.Protocol.IFACIALMOCAP,
    RouterTarget.LIVELINK: br.Protocol.LIVELINK,
    RouterTarget.BABBLE: br.Protocol.BABBLE,
}
_PROTOCOL_TARGETS: dict[br.Protocol, RouterTarget] = {
    protocol: target for target, protocol in _TARGET_PROTOCOLS.items()
}
# Names of the protocols for the user. The programs are in the text of the state
TARGET_NAMES: dict[RouterTarget, str] = {
    RouterTarget.VRCHAT: "VRChat OSC protocol",
    RouterTarget.FOXYFACE: "FoxyFace protocol",
    RouterTarget.MEOWFACE: "MeowFace protocol",
    RouterTarget.IFACIALMOCAP: "iFacialMocap protocol",
    RouterTarget.LIVELINK: "LiveLink protocol",
    RouterTarget.BABBLE: "Babble protocol",
}
TARGET_OPTIONS: dict[RouterTarget, str] = {
    RouterTarget.VRCHAT: "vrchat",
    RouterTarget.FOXYFACE: "foxyface",
    RouterTarget.MEOWFACE: "meowface",
    RouterTarget.IFACIALMOCAP: "ifacialmocap",
    RouterTarget.LIVELINK: "livelink",
    RouterTarget.BABBLE: "babble",
}


class RouterTargetState(Enum):
    OFF = auto()
    WAITING = auto()
    ACTIVE = auto()
    PAUSED = auto()
    ERROR = auto()


@dataclass(frozen=True, slots=True)
class RouterTargetStatus:
    state: RouterTargetState
    text: str


@dataclass(frozen=True, slots=True)
class VrchatConflict:
    target: RouterTarget
    game: str
    program: str | None
    choice: VrchatConflictChoice | None


@dataclass(frozen=True, slots=True)
class DeviceRequest:
    """A program on another computer that waits for a permission."""
    target: RouterTarget
    ip: str


@dataclass(frozen=True, slots=True)
class SolverSettings:
    """How the library calculates the outputs of a connection."""
    mode: br.SolverMode
    # They limit the speed of the outputs, only for the mode SMOOTH
    gain: float = _DEFAULT_CONFIG.gain
    drift: float = _DEFAULT_CONFIG.drift


_DEFAULT_SOLVER: SolverSettings = SolverSettings(br.SolverMode.SMOOTH)


@dataclass(frozen=True, slots=True)
class _Session:
    """A router with its sources."""
    router: br.Router
    chain: RouterChain
    input: RouterInput


@dataclass(frozen=True, slots=True)
class _KnownAddress:
    """A connection that was opened by its address."""
    key: tuple
    connection_id: int
    ip: str
    port: int


class RouterPipeline:
    def __init__(self, config_manager: ConfigManager, avatar_config_manager: AvatarConfigManager,
                 processing_pipeline: ProcessingPipeline):
        self.__config_manager = config_manager
        self.__avatar_config_manager = avatar_config_manager
        self.__stream = processing_pipeline.stream_output
        self.__mixer = processing_pipeline.mixer

        self.__lock = Lock()
        self.__event_log: deque[tuple[int, str]] = deque(maxlen=500)
        self.__event_count = 0
        self.__requests: dict[tuple[br.Protocol, str], DeviceRequest] = {}
        self.__statuses: dict[RouterTarget, RouterTargetStatus] = {
            target: RouterTargetStatus(RouterTargetState.WAITING, "Starting") for target in RouterTarget}
        self.__vrchat_conflicts: list[VrchatConflict] = []

        # Only the control thread changes these fields
        self.__discoveries: dict[br.Protocol, tuple] = {}
        self.__known: dict[RouterTarget, _KnownAddress] = {}
        self.__applied_configs: dict[int, br.ConnectionConfig] = {}
        self.__retry_times: dict[object, float] = {}
        self.__errors: dict[object, str] = {}
        self.__vrchat_paused = False
        self.__ports: LocalPorts.UdpPorts | None = None
        self.__absent_parameters: frozenset[br.Parameter] = frozenset()

        self.__logged_mistakes: set[str] = set()

        # Only the UI thread changes it
        self.__seen_outputs: dict[tuple[int, str | None], set[str]] = {}

        self.__last_seen: dict[GeneralBlendShapeEnum, int] = {}
        self.__last_frame_time = 0
        self.__submit_errors = 0
        self.__last_submit_error: str | None = None

        self.__pps = 0.0
        self.__pps_time = time.perf_counter()
        self.__pps_packets: dict[int, int] = {}

        self.__restart_event = Event()
        self.__wake_event = Event()
        self.__close_event = Event()

        self.__session = self.__create_session()

        self.__control_thread = Thread(target=self.__control_loop, daemon=True, name="Router Control")
        self.__submit_thread = Thread(target=self.__submit_loop, daemon=True, name="Router Submit")
        self.__control_thread.start()
        self.__submit_thread.start()

    # ==== For UI ====

    def get_pps(self) -> float:
        return self.__pps

    def get_summary(self) -> str:
        states = [status.state for status in self.get_statuses().values()]
        active = states.count(RouterTargetState.ACTIVE)
        if active:
            return f"Sending: {active}"
        if RouterTargetState.ERROR in states:
            return "Error"
        return "Searching" if RouterTargetState.WAITING in states else "Off"

    def get_statuses(self) -> dict[RouterTarget, RouterTargetStatus]:
        with self.__lock:
            return dict(self.__statuses)

    def get_requests(self) -> list[DeviceRequest]:
        with self.__lock:
            return list(self.__requests.values())

    def allow_device(self, ip: str):
        config = self.__config_manager.config.router
        if ip not in config.allowed_devices:
            config.allowed_devices = [*config.allowed_devices, ip]
            self.__config_manager.write()
        with self.__lock:
            self.__requests = {key: request for key, request in self.__requests.items() if request.ip != ip}
        # A refused VRChat is asked again only by a new router
        self.__restart_event.set()
        self.__wake_event.set()

    def apply_config(self):
        """Saves the config and applies it without waiting for the next check."""
        self.__config_manager.write()
        self.__wake_event.set()

    def get_vrchat_conflicts(self) -> list[VrchatConflict]:
        with self.__lock:
            return list(self.__vrchat_conflicts)

    def set_vrchat_choice(self, target: RouterTarget, choice: VrchatConflictChoice):
        config = self.__config_manager.config.router
        config.vrchat_conflicts = self.__replace(config.vrchat_conflicts, target.name, choice)
        self.apply_config()

    def turn_off(self, target: RouterTarget):
        config = self.__config_manager.config.router
        config.vrchat_conflicts = self.__replace(config.vrchat_conflicts, target.name, None)
        setattr(config, TARGET_OPTIONS[target], False)
        self.apply_config()

    def has_face(self) -> bool:
        """False: the trackers do not see a face, or they do not work."""
        return time.perf_counter_ns() - self.__last_frame_time < 2_000_000_000

    def get_connections(self, *targets: RouterTarget) -> list[br.ConnectionInfo]:
        return self.__get_connections(*(_TARGET_PROTOCOLS[target] for target in targets))

    def get_program_name(self, connection: br.ConnectionInfo) -> str | None:
        if connection.protocol == br.Protocol.VRCHAT:
            return "ChilloutVR" if connection.name.startswith("ChilloutVR") else "VRChat"

        ports = self.__ports
        ip, port = self.__split(connection.address)
        if ports is None or port not in ports or not LocalPorts.is_this_computer(ip):
            return None
        return LocalPorts.get_process_name(ports[port])

    def get_outputs(self, connection: br.ConnectionInfo) -> list[br.Output]:
        """All outputs that the receiver can take, also the disabled ones."""
        if connection.protocol == br.Protocol.VRCHAT and self.__vrchat_paused:
            return []

        # An output that was turned on is not sent at once, so the ones that were seen are remembered
        seen = self.__seen_outputs.setdefault((connection.id, connection.avatar_id), set())
        seen.update(output.name for output in self.__session.router.outputs(connection.id))
        seen.update(item.output for item in self.get_disabled(connection))
        return [output for output in _OUTPUTS[connection.protocol] if output.name in seen]

    def get_disabled(self, connection: br.ConnectionInfo) -> list[DisabledOutputConfig]:
        return self.__get_disabled(connection.protocol, connection.avatar_id)

    def set_disabled(self, connection: br.ConnectionInfo, output: br.Output, part: br.OutputPart | None,
                     mode: br.DisableMode):
        """Disables a part of an output, None enables all of it. The choice is saved for the avatar or the program."""
        items = [item for item in self.get_disabled(connection) if item.output != output.name]
        if part is not None:
            items.append(DisabledOutputConfig(output.name, part.name, mode.name))
        self.__save_settings(connection, self.get_solver(connection), items)

    def get_solver(self, connection: br.ConnectionInfo) -> SolverSettings:
        return self.__get_solver(connection.protocol, connection.avatar_id)

    def set_solver(self, connection: br.ConnectionInfo, solver: SolverSettings):
        self.__save_settings(connection, solver, self.get_disabled(connection))

    def reset_settings(self, connection: br.ConnectionInfo):
        """Everything that is saved for the avatar or for the program."""
        self.__save_settings(connection, _DEFAULT_SOLVER, [])

    def start_test(self, connection_id: int, output: br.Output):
        self.__session.router.start_test(connection_id, output)

    def stop_test(self, connection_id: int):
        try:
            self.__session.router.stop_test(connection_id)
        except br.RouterErrorException as e:  # The program could be closed during the test
            _logger.info(f"Failed to stop a test: {e.error.message}")

    def events_since(self, number: int) -> tuple[int, list[str]]:
        """Returns the number of the last event and the texts of events after `number`."""
        with self.__lock:
            return self.__event_count, [text for index, text in self.__event_log if index > number]

    def debug_text(self) -> str:
        router = self.__session.router
        absent = ", ".join(sorted(parameter.name for parameter in self.__absent_parameters))
        lines = [f"Library: blendshape-router {br.version()}",
                 f"Submit errors: {self.__submit_errors}, last: {self.__last_submit_error}",
                 f"Not tracked: {absent or 'nothing'}"]

        for connection in router.connections():
            data = router.diagnostics(connection.id)
            lines += ["", f"=== {connection.id}: {connection.protocol.name} {connection.name} {connection.address} ===",
                      f"State: {connection.state.name}, avatar: {connection.avatar_id}",
                      f"Mode: {router.config(connection.id).mode.name}, outputs: {len(router.outputs(connection.id))}",
                      f"Frames: {data.frames}, skipped: {data.skipped_frames}, packets: {data.packets}",
                      f"Send errors: {data.send_errors}, solver failures: {data.solver_failures}"]
        return "\n".join(lines)

    def close(self):
        self.__close_event.set()
        self.__wake_event.set()
        self.__submit_thread.join(15.0)
        self.__control_thread.join(15.0)
        self.__session.router.shutdown()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    # ==== Submit thread ====

    def __submit_loop(self):
        while not self.__close_event.is_set():
            try:
                frame = self.__stream.poll(0.25)
                if not frame.blend_shapes:
                    continue

                for shape in frame.blend_shapes:
                    self.__last_seen[shape] = frame.timestamp_ns
                self.__last_frame_time = frame.timestamp_ns

                self.__session.input.submit(frame)
            except TimeoutError:
                continue
            except InterruptedError:
                return
            except Exception as e:
                if isinstance(e, br.RouterErrorException) and e.error.code == br.ErrorCode.CLOSED:
                    continue  # The control thread replaces the router

                if str(e) != self.__last_submit_error:  # Not 60 times per second
                    _logger.warning("Failed to submit a frame", exc_info=True, stack_info=True)
                self.__submit_errors += 1
                self.__last_submit_error = str(e)
                self.__close_event.wait(0.01)

    # ==== Control thread ====

    def __create_session(self) -> _Session:
        router = br.Router()
        router.set_connection_filter(br.callback(self.__filter_connection))
        router.set_avatar_configurator(br.callback(self.__configure_avatar))
        return _Session(router, RouterChain(router), RouterInput(router))

    def __restart(self):
        old = self.__session
        old.router.shutdown()  # Frees the ports of the discoveries

        self.__discoveries.clear()
        self.__known.clear()
        self.__applied_configs.clear()
        self.__retry_times.clear()
        self.__errors.clear()
        self.__pps_packets.clear()
        self.__session = self.__create_session()

    def __control_loop(self):
        while not self.__close_event.is_set():
            try:
                if self.__restart_event.is_set():
                    self.__restart_event.clear()
                    self.__restart()

                self.__read_events()
                self.__update()
                self.__update_pps()
            except Exception:
                _logger.warning("Failed to update the router", exc_info=True, stack_info=True)

            self.__wake_event.wait(0.5)
            self.__wake_event.clear()

    def __update(self):
        """Brings the connections in line with the config and the running programs."""
        config = self.__config_manager.config.router
        ports = self.__ports = LocalPorts.get_listening_udp_ports()

        self.__update_absent_parameters()
        self.__session.chain.update(self.__config_manager.config, self.__mixer.current_routes)

        statuses = {
            RouterTarget.BABBLE: self.__update_known(
                RouterTarget.BABBLE, config.babble, config.babble_address, (), ports,
                "an app with this protocol",
                lambda router, address: router.connect_babble(address, br.BabbleOptions.defaults())),
            RouterTarget.FOXYFACE: self.__update_foxyface(config, ports),
            RouterTarget.MEOWFACE: self.__update_meowface(config, ports),
            RouterTarget.LIVELINK: self.__update_known(
                RouterTarget.LIVELINK, config.livelink, config.livelink_address, (config.livelink_subject,), ports,
                "the Unreal Engine app or another app with this protocol",
                lambda router, address: router.connect_livelink(
                    address, br.LivelinkOptions.defaults().with_subject(config.livelink_subject))),
            RouterTarget.IFACIALMOCAP: self.__update_ifacialmocap(config, ports),
        }

        active = [target for target in RouterTarget
                  if target in statuses and statuses[target].state is RouterTargetState.ACTIVE]
        replacing = [target for target in active
                     if config.vrchat_conflicts.get(target.name) is VrchatConflictChoice.OTHER_PROGRAM]
        self.__vrchat_paused = not config.vrchat or bool(replacing)

        if config.vrchat:
            self.__discover(br.Protocol.VRCHAT, (), lambda router: router.discover_vrchat(br.VrchatOptions.defaults()))
        else:
            self.__stop_discovery(br.Protocol.VRCHAT)

        self.__update_configs()
        conflicts = self.__get_vrchat_conflicts(config, replacing or active)
        statuses[RouterTarget.VRCHAT] = self.__get_vrchat_status(config, conflicts)

        with self.__lock:
            self.__statuses = statuses
            self.__vrchat_conflicts = conflicts

    def __update_foxyface(self, config: RouterConfig, ports: LocalPorts.UdpPorts | None) -> RouterTargetStatus:
        socket_config = self.__config_manager.config.socket
        timeout = min(max(socket_config.udp_read_timeout, 500), 65535)
        options = br.FoxyfaceOptions.defaults().with_read_timeout(timeout)
        return self.__update_module(
            RouterTarget.FOXYFACE, br.Protocol.FOXYFACE, config.foxyface, socket_config.auto_connect,
            f"{socket_config.ip}:{socket_config.port}", (timeout,), ports,
            "an app with this protocol",
            lambda router: router.discover_foxyface(options),
            lambda router, address: router.connect_foxyface(address, options))

    def __update_meowface(self, config: RouterConfig, ports: LocalPorts.UdpPorts | None) -> RouterTargetStatus:
        options = br.MeowfaceOptions.defaults()
        return self.__update_module(
            RouterTarget.MEOWFACE, br.Protocol.MEOWFACE, config.meowface, config.meowface_auto_connect,
            f"{config.meowface_ip}:{config.meowface_port}", (), ports,
            "an app with this protocol",
            lambda router: router.discover_meowface(options),
            lambda router, address: router.connect_meowface(address, options))

    def __update_module(self, target: RouterTarget, protocol: br.Protocol, enabled: bool, auto_connect: bool,
                        address: str, options: tuple, ports: LocalPorts.UdpPorts | None, name: str,
                        discover: Callable[[br.Router], None],
                        connect: Callable[[br.Router, str], int]) -> RouterTargetStatus:
        by_address = enabled and not auto_connect

        known = self.__update_known(target, by_address, address, options, ports, name, connect)
        if by_address or not enabled:
            self.__stop_discovery(protocol)
            self.__disconnect_found(target, protocol)
            return known

        self.__discover(protocol, options, discover)

        # The connection stays when the program is closed, and works again when it returns
        running = [connection for connection in self.__get_connections(protocol)
                   if self.__is_running(*self.__split(connection.address), ports)]
        if running:
            return self.__get_connected_status(running)

        error = self.__errors.get(protocol)
        if error is not None:
            return RouterTargetStatus(RouterTargetState.ERROR, error)
        return RouterTargetStatus(RouterTargetState.WAITING, f"Waiting for {name}")

    def __update_ifacialmocap(self, config: RouterConfig, ports: LocalPorts.UdpPorts | None) -> RouterTargetStatus:
        # The search takes the port of the receivers, so a receiver on this computer could not start
        search = config.ifacialmocap_auto_connect and config.ifacialmocap_other_device
        address = (f"127.0.0.1:{_IFACIALMOCAP_PORT}" if config.ifacialmocap_auto_connect else
                   f"{config.ifacialmocap_ip}:{config.ifacialmocap_port}")
        known = self.__update_known(
            RouterTarget.IFACIALMOCAP, config.ifacialmocap and not search, address, (), ports,
            "the Warudo app or another app with this protocol",
            lambda router, address: router.connect_ifacialmocap(
                address, br.IfacialmocapOptions.defaults().with_facemotion3d(False)))
        if not config.ifacialmocap or not search:
            self.__stop_discovery(br.Protocol.IFACIALMOCAP)
            self.__disconnect_found(RouterTarget.IFACIALMOCAP, br.Protocol.IFACIALMOCAP)
            return known

        self.__discover(br.Protocol.IFACIALMOCAP, (),
                        lambda router: router.discover_ifacialmocap(br.IfacialmocapOptions.defaults()))
        connections = self.__get_connections(br.Protocol.IFACIALMOCAP)
        if connections:
            addresses = ", ".join(connection.address for connection in connections)
            return RouterTargetStatus(RouterTargetState.ACTIVE, f"Sending to {addresses}")

        error = self.__errors.get(br.Protocol.IFACIALMOCAP)
        if error is not None:
            return RouterTargetStatus(RouterTargetState.ERROR, error)
        own = " or ".join(
            sorted(ip for ip in LocalPorts.get_own_addresses() if not ip.startswith(("127.", "169.254."))))
        return RouterTargetStatus(RouterTargetState.WAITING,
                                  f"Enter the IP of this computer in the other app: {own}")

    def __get_connected_status(self, connections: list[br.ConnectionInfo]) -> RouterTargetStatus:
        return RouterTargetStatus(RouterTargetState.ACTIVE,
                                  f"Connected to {self.__join_program_names(connections) or 'an app'}")

    def __join_program_names(self, connections: list[br.ConnectionInfo]) -> str:
        names = {self.get_program_name(connection) for connection in connections}
        return " and ".join(f"the {name} app" for name in sorted(names - {None}))

    def __get_vrchat_conflicts(self, config: RouterConfig, targets: list[RouterTarget]) -> list[VrchatConflict]:
        games = self.__get_connections(br.Protocol.VRCHAT)
        if not config.vrchat or not games:
            return []
        return [VrchatConflict(target, self.__join_program_names(games),
                               self.__join_program_names(self.get_connections(target)) or None,
                               config.vrchat_conflicts.get(target.name)) for target in targets]

    @staticmethod
    def __describe_programs(conflicts: list[VrchatConflict]) -> str:
        return " and ".join(dict.fromkeys(conflict.program or f"the app with the {TARGET_NAMES[conflict.target]}"
                                          for conflict in conflicts))

    def __get_vrchat_status(self, config: RouterConfig, conflicts: list[VrchatConflict]) -> RouterTargetStatus:
        if not config.vrchat:
            return RouterTargetStatus(RouterTargetState.OFF, "Off")

        connections = self.__get_connections(br.Protocol.VRCHAT)
        if conflicts and self.__vrchat_paused:
            return RouterTargetStatus(
                RouterTargetState.PAUSED,
                f"Not sending now: you chose {self.__describe_programs(conflicts)} to move the avatar")

        ready = [connection for connection in connections if connection.avatar_id is not None]
        if ready:
            texts = []
            for connection in ready:
                game = self.get_program_name(connection)
                count = len(self.__session.router.outputs(connection.id))
                texts.append(f"{game} app: {count} face parameters" if count
                             else f"{game} app: this avatar has no face tracking")
            text = ", ".join(texts)
            undecided = [conflict for conflict in conflicts if conflict.choice is None]
            if undecided:
                text += f". The face shakes if the avatar is also moved by {self.__describe_programs(undecided)}"
            return RouterTargetStatus(RouterTargetState.ACTIVE, text)
        if connections:
            return RouterTargetStatus(RouterTargetState.WAITING, "Connected, waiting for the avatar")

        error = self.__errors.get(br.Protocol.VRCHAT)
        if error is not None:
            return RouterTargetStatus(RouterTargetState.ERROR, error)
        return RouterTargetStatus(RouterTargetState.WAITING,
                                  "Waiting for the game. In the VRChat app turn on OSC: round menu > Options > OSC")

    def __update_known(self, target: RouterTarget, enabled: bool, address: str, options: tuple,
                       ports: LocalPorts.UdpPorts | None, name: str,
                       connect: Callable[[br.Router, str], int]) -> RouterTargetStatus:
        """Keeps a connection to an address. On this computer only while a program listens there."""
        router = self.__session.router
        key = (address, *options)
        known = self.__known.get(target)
        if known is not None and (not enabled or known.key != key):
            self.__disconnect(target)
            known = None
        if not enabled:
            self.__errors.pop(target, None)
            return RouterTargetStatus(RouterTargetState.OFF, "Off")

        try:
            ip, port = (known.ip, known.port) if known is not None else self.__resolve(target, address)
        except ValueError as e:
            return RouterTargetStatus(RouterTargetState.ERROR, str(e))

        if not self.__is_running(ip, port, ports):
            self.__disconnect(target)
            return RouterTargetStatus(RouterTargetState.WAITING, f"Waiting for {name}")

        if known is None:
            try:
                connection_id = connect(router, f"{ip}:{port}")
            except br.RouterErrorException as e:
                return RouterTargetStatus(RouterTargetState.ERROR, e.error.message)
            self.__known[target] = _KnownAddress(key, connection_id, ip, port)

        if ports is None or not LocalPorts.is_this_computer(ip):
            return RouterTargetStatus(RouterTargetState.ACTIVE,
                                      f"Sending to {ip}:{port}, the app does not confirm it")
        return self.__get_connected_status(self.get_connections(target))

    def __disconnect(self, target: RouterTarget):
        known = self.__known.pop(target, None)
        if known is not None:
            self.__session.router.disconnect(known.connection_id)

    def __disconnect_found(self, target: RouterTarget, *protocols: br.Protocol):
        """Closes the connections that a discovery has opened."""
        known = self.__known.get(target)
        for connection in self.__get_connections(*protocols):
            if known is None or connection.id != known.connection_id:
                self.__session.router.disconnect(connection.id)

    def __resolve(self, target: RouterTarget, address: str) -> tuple[str, int]:
        """A failure is remembered for some seconds: an answer of a DNS server can take long."""
        key = (target, address)
        if time.perf_counter() < self.__retry_times.get(key, 0.0):
            raise ValueError(self.__errors.get(key))
        try:
            return LocalPorts.resolve_address(address)
        except ValueError as e:
            self.__errors[key] = str(e)
            self.__retry_times[key] = time.perf_counter() + 5.0
            raise

    def __discover(self, protocol: br.Protocol, options: tuple, start: Callable[[br.Router], None]):
        if self.__discoveries.get(protocol) == options or time.perf_counter() < self.__retry_times.get(protocol, 0.0):
            return
        try:
            start(self.__session.router)
            self.__discoveries[protocol] = options
            self.__errors.pop(protocol, None)
        except br.RouterErrorException as e:
            if self.__errors.get(protocol) != e.error.message:
                _logger.warning(f"Failed to search for {protocol.name}: {e.error.message}")
            self.__errors[protocol] = e.error.message
            self.__retry_times[protocol] = time.perf_counter() + 5.0

    def __stop_discovery(self, *protocols: br.Protocol):
        for protocol in protocols:
            self.__errors.pop(protocol, None)
            if self.__discoveries.pop(protocol, None) is not None:
                self.__session.router.stop_discovery(protocol)

    def __update_absent_parameters(self):
        """Parameters that no tracker gives: the user has disabled them or the model does not work."""
        if not self.__last_seen:
            return
        # Relative to the last frame, so nothing changes while there is no face in the camera
        present = {shape for shape, seen in self.__last_seen.copy().items()
                   if self.__last_frame_time - seen < 2_000_000_000}
        self.__absent_parameters = RouterFrameEncoder.ALL_PARAMETERS - RouterFrameEncoder.get_parameters(present)

    def __update_configs(self):
        router = self.__session.router
        connections = router.connections()
        alive = {connection.id for connection in connections}
        self.__applied_configs = {key: value for key, value in self.__applied_configs.items() if key in alive}

        for connection in connections:
            if connection.protocol == br.Protocol.VRCHAT and connection.avatar_id is None:
                continue  # The library asks for the settings itself
            config = self.__build_config(connection.protocol, connection.avatar_id)
            if self.__applied_configs.get(connection.id) == config:
                continue
            try:
                router.configure(connection.id, config)
                self.__applied_configs[connection.id] = config
            except br.RouterErrorException as e:
                if e.error.code == br.ErrorCode.NOT_FOUND:
                    continue
                self.__log_mistake(f"Failed to configure {connection.protocol.name}: {e.error.message}")

    def __build_config(self, protocol: br.Protocol, avatar_id: str | None) -> br.ConnectionConfig:
        solver = self.__get_solver(protocol, avatar_id)
        config = _DEFAULT_CONFIG.with_mode(solver.mode)
        try:
            config = config.with_smoothing(solver.gain, solver.drift)
        except br.RouterErrorException as e:  # The user can edit the file
            self.__log_mistake(f"Wrong speed of the outputs in the config: {e.error.message}")
        outputs = _OUTPUTS[protocol]

        if protocol == br.Protocol.VRCHAT and self.__vrchat_paused:
            return config.with_disabled(outputs, br.OutputPart.WHOLE, br.DisableMode.REMOVE)

        for item in self.__get_disabled(protocol, avatar_id):
            try:
                output, part = br.Output[item.output], br.OutputPart[item.part]
                if part != br.OutputPart.WHOLE and not self.__has_two_sides(output):
                    self.__log_mistake(f"Only the whole output can be disabled: {item}")
                    continue
                config = config.with_disabled([output], part, br.DisableMode[item.mode])
            except (KeyError, br.RouterErrorException):
                self.__log_mistake(f"Unknown disabled output in the config: {item}")

        removed: list[br.Output] = []
        if protocol == br.Protocol.VRCHAT:
            # Only what FoxyFace can track: the solver uses the other ones to imitate the face
            removed += [output for output in outputs if (_OUTPUT_PARAMETERS[output] & RouterFrameEncoder.ALL_PARAMETERS)
                        and _OUTPUT_PARAMETERS[output].isdisjoint(self.__present_parameters())]
        elif protocol in _PARTIAL_PROTOCOLS:
            # Other sources of the program can give the rest
            removed += [output for output in outputs if _OUTPUT_PARAMETERS[output]
                        and _OUTPUT_PARAMETERS[output].isdisjoint(self.__present_parameters())]

        calibration = {key.to_original(): option for key, option in
                       self.__config_manager.config.processing.calibration.copy().items()}
        for shape, position_outputs in _POSITION_OUTPUTS.items():
            option = calibration.get(shape)
            if protocol in position_outputs and (option is None or option.neutral_pose == 0.0):
                removed.append(position_outputs[protocol])

        if removed:
            config = config.with_disabled(removed, br.OutputPart.WHOLE, br.DisableMode.REMOVE)
        return config

    def __present_parameters(self) -> frozenset[br.Parameter]:
        return RouterFrameEncoder.ALL_PARAMETERS - self.__absent_parameters

    def __update_pps(self):
        now = time.perf_counter()
        elapsed = now - self.__pps_time
        if elapsed < 0.9:
            return

        router = self.__session.router
        packets: dict[int, int] = {}
        for connection in router.connections():
            try:
                packets[connection.id] = router.diagnostics(connection.id).packets
            except br.RouterErrorException:
                continue
        self.__pps = sum(count - self.__pps_packets.get(key, 0) for key, count in packets.items()) / elapsed
        self.__pps_packets = packets
        self.__pps_time = now

    def __read_events(self):
        for event in self.__session.router.poll_events(1024):
            text = " ".join(str(part) for part in (
                event.kind.name, event.protocol.name if event.protocol is not None else None, event.name,
                event.address, event.avatar_id, event.error.name if event.error is not None else None, event.message)
                            if part)
            _logger.log(logging.WARNING if event.kind == br.EventKind.FAILED else logging.INFO, f"Router: {text}")
            with self.__lock:
                self.__event_count += 1
                self.__event_log.append((self.__event_count, f"{time.strftime('%H:%M:%S')} {text}"))

            if event.kind == br.EventKind.AVATAR_CHANGED:
                self.__applied_configs.pop(event.connection, None)

        for record in br.poll_log(1024):
            _logger.info(f"Router log: {record.level.name} {record.message}")

    # ==== Callbacks, a thread of the library ====

    def __filter_connection(self, request: br.ConnectionRequest) -> br.Decision:
        ip, _ = self.__split(request.address)
        if request.this_computer or ip in self.__config_manager.config.router.allowed_devices:
            return br.Decision.ALLOW

        with self.__lock:
            self.__requests[(request.protocol, ip)] = DeviceRequest(_PROTOCOL_TARGETS[request.protocol], ip)
        return br.Decision.DENY

    def __configure_avatar(self, request: br.AvatarRequest) -> br.ConnectionConfig:
        self.__avatar_config_manager.load(request.avatar_id)
        return self.__build_config(br.Protocol.VRCHAT, request.avatar_id)

    # ==== Helpers ====

    def __log_mistake(self, text: str):
        if text not in self.__logged_mistakes:
            self.__logged_mistakes.add(text)
            _logger.warning(text)

    @staticmethod
    def __has_two_sides(output: br.Output) -> bool:
        info = br.output_info(output)
        return bool(info.upper) and bool(info.lower)

    def __get_connections(self, *protocols: br.Protocol) -> list[br.ConnectionInfo]:
        return [connection for connection in self.__session.router.connections() if connection.protocol in protocols]

    def __get_avatar_config(self, avatar_id: str | None) -> AvatarConfig:
        return self.__avatar_config_manager.get(avatar_id) if avatar_id is not None else AvatarConfig()

    def __get_disabled(self, protocol: br.Protocol, avatar_id: str | None) -> list[DisabledOutputConfig]:
        if protocol == br.Protocol.VRCHAT:
            return self.__get_avatar_config(avatar_id).disabled_outputs
        return self.__config_manager.config.router.disabled_outputs.get(protocol.name, [])

    def __get_solver(self, protocol: br.Protocol, avatar_id: str | None) -> SolverSettings:
        if protocol == br.Protocol.VRCHAT:
            avatar = self.__get_avatar_config(avatar_id)
            mode, gain, drift = avatar.solver_mode, avatar.solver_gain, avatar.solver_drift
        else:
            config = self.__config_manager.config.router
            mode, gain, drift = (values.get(protocol.name) for values in
                                 (config.solver_modes, config.solver_gains, config.solver_drifts))
        return SolverSettings(br.SolverMode.__members__.get(mode, _DEFAULT_SOLVER.mode),
                              _DEFAULT_SOLVER.gain if gain is None else gain,
                              _DEFAULT_SOLVER.drift if drift is None else drift)

    def __save_settings(self, connection: br.ConnectionInfo, solver: SolverSettings,
                        disabled: list[DisabledOutputConfig]):
        """Saves the settings of the avatar or of the program and applies them."""
        # The defaults are not saved, they can become better in a new version
        mode = solver.mode.name if solver.mode != _DEFAULT_SOLVER.mode else ""
        gain = solver.gain if solver.gain != _DEFAULT_SOLVER.gain else None
        drift = solver.drift if solver.drift != _DEFAULT_SOLVER.drift else None

        if connection.protocol != br.Protocol.VRCHAT:
            config = self.__config_manager.config.router
            name = connection.protocol.name
            config.solver_modes = self.__replace(config.solver_modes, name, mode or None)
            config.solver_gains = self.__replace(config.solver_gains, name, gain)
            config.solver_drifts = self.__replace(config.solver_drifts, name, drift)
            config.disabled_outputs = self.__replace(config.disabled_outputs, name, disabled or None)
            self.apply_config()
        elif connection.avatar_id is not None:
            self.__avatar_config_manager.save(connection.avatar_id, AvatarConfig(
                solver_mode=mode, solver_gain=gain, solver_drift=drift, disabled_outputs=disabled))
            self.__wake_event.set()

    @staticmethod
    def __is_running(ip: str, port: int, ports: LocalPorts.UdpPorts | None) -> bool:
        """True also if it is unknown."""
        return ports is None or port in ports or not LocalPorts.is_this_computer(ip)

    @staticmethod
    def __split(address: str) -> tuple[str, int]:
        ip, _, port = address.rpartition(":")
        return ip.strip("[]"), int(port)

    @staticmethod
    def __replace[T](values: dict[str, T], key: str, value: T | None) -> dict[str, T]:
        """None removes the key."""
        result = {**values, key: value}
        return {key: value for key, value in result.items() if value is not None}
