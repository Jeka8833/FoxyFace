import math
from dataclasses import dataclass

from blendshape_router import Parameter as P, gaze_to_quaternion
from scipy.spatial.transform import Rotation

from foxyface.stream.postprocessing.GeneralBlendShapeEnum import GeneralBlendShapeEnum as G

_SHAPES: dict[G, tuple[P, ...]] = {
    G.BrowDownLeft: (P.BROW_LOWERER_LEFT, P.BROW_PINCH_LEFT),
    G.BrowDownRight: (P.BROW_LOWERER_RIGHT, P.BROW_PINCH_RIGHT),
    G.BrowInnerUp: (P.BROW_INNER_UP_LEFT, P.BROW_INNER_UP_RIGHT),
    G.BrowOuterUpLeft: (P.BROW_OUTER_UP_LEFT,),
    G.BrowOuterUpRight: (P.BROW_OUTER_UP_RIGHT,),
    G.CheekSquintLeft: (P.CHEEK_SQUINT_LEFT,),
    G.CheekSquintRight: (P.CHEEK_SQUINT_RIGHT,),
    G.CheekSuckLeft: (P.CHEEK_SUCK_LEFT,),
    G.CheekSuckRight: (P.CHEEK_SUCK_RIGHT,),
    G.EyeBlinkLeft: (P.EYE_CLOSED_LEFT,),
    G.EyeBlinkRight: (P.EYE_CLOSED_RIGHT,),
    G.EyeSquintLeft: (P.EYE_SQUINT_LEFT,),
    G.EyeSquintRight: (P.EYE_SQUINT_RIGHT,),
    G.EyeWideLeft: (P.EYE_WIDE_LEFT,),
    G.EyeWideRight: (P.EYE_WIDE_RIGHT,),
    G.JawForward: (P.JAW_FORWARD,),
    G.JawLeft: (P.JAW_LEFT,),
    G.JawOpen: (P.JAW_OPEN,),
    G.JawRight: (P.JAW_RIGHT,),
    G.MouthClosed: (P.MOUTH_CLOSED,),
    G.MouthDimpleLeft: (P.MOUTH_DIMPLE_LEFT,),
    G.MouthDimpleRight: (P.MOUTH_DIMPLE_RIGHT,),
    G.MouthFrownLeft: (P.MOUTH_FROWN_LEFT,),
    G.MouthFrownRight: (P.MOUTH_FROWN_RIGHT,),
    G.MouthFunnel: (P.LIP_FUNNEL_UPPER_RIGHT, P.LIP_FUNNEL_UPPER_LEFT,
                    P.LIP_FUNNEL_LOWER_RIGHT, P.LIP_FUNNEL_LOWER_LEFT),
    G.MouthLeft: (P.MOUTH_UPPER_LEFT, P.MOUTH_LOWER_LEFT),
    G.MouthLowerDownLeft: (P.MOUTH_LOWER_DOWN_LEFT,),
    G.MouthLowerDownRight: (P.MOUTH_LOWER_DOWN_RIGHT,),
    G.MouthPressLeft: (P.MOUTH_PRESS_LEFT,),
    G.MouthPressRight: (P.MOUTH_PRESS_RIGHT,),
    G.MouthPucker: (P.LIP_PUCKER_UPPER_RIGHT, P.LIP_PUCKER_UPPER_LEFT,
                    P.LIP_PUCKER_LOWER_RIGHT, P.LIP_PUCKER_LOWER_LEFT),
    G.MouthRight: (P.MOUTH_UPPER_RIGHT, P.MOUTH_LOWER_RIGHT),
    G.MouthRollLower: (P.LIP_SUCK_LOWER_RIGHT, P.LIP_SUCK_LOWER_LEFT),
    G.MouthRollUpper: (P.LIP_SUCK_UPPER_RIGHT, P.LIP_SUCK_UPPER_LEFT),
    G.MouthRaiserLower: (P.MOUTH_RAISER_LOWER,),
    G.MouthRaiserUpper: (P.MOUTH_RAISER_UPPER,),
    G.MouthSmileLeft: (P.MOUTH_CORNER_PULL_LEFT,),
    G.MouthSmileRight: (P.MOUTH_CORNER_PULL_RIGHT,),
    G.MouthStretchLeft: (P.MOUTH_STRETCH_LEFT,),
    G.MouthStretchRight: (P.MOUTH_STRETCH_RIGHT,),
    G.MouthUpperUpLeft: (P.MOUTH_UPPER_UP_LEFT,),
    G.MouthUpperUpRight: (P.MOUTH_UPPER_UP_RIGHT,),
    G.NoseSneerLeft: (P.NOSE_SNEER_LEFT,),
    G.NoseSneerRight: (P.NOSE_SNEER_RIGHT,),
    G.TongueOut: (P.TONGUE_OUT,),
    G.TongueUp: (P.TONGUE_UP,),
    G.TongueDown: (P.TONGUE_DOWN,),
    G.TongueLeft: (P.TONGUE_LEFT,),
    G.TongueRight: (P.TONGUE_RIGHT,),
    G.TongueRoll: (P.TONGUE_ROLL,),
    G.TongueBendDown: (P.TONGUE_BEND_DOWN,),
    G.TongueCurlUp: (P.TONGUE_CURL_UP,),
    G.TongueSquish: (P.TONGUE_SQUISH,),
    G.TongueFlat: (P.TONGUE_FLAT,),
    G.TongueTwistLeft: (P.TONGUE_TWIST_LEFT,),
    G.TongueTwistRight: (P.TONGUE_TWIST_RIGHT,),
    G.HeadX: (P.HEAD_POSITION_X,),
    G.HeadY: (P.HEAD_POSITION_Y,),
    G.HeadZ: (P.HEAD_POSITION_Z,),
}

_SLANTS: dict[G, P] = {
    G.MouthSmileLeft: P.MOUTH_CORNER_SLANT_LEFT,
    G.MouthSmileRight: P.MOUTH_CORNER_SLANT_RIGHT,
}

_PUFFS: dict[G, P] = {
    G.CheekPuffLeft: P.CHEEK_PUFF_LEFT,
    G.CheekPuffRight: P.CHEEK_PUFF_RIGHT,
}

# Gaze of an eye: x is right, y is up
_GAZES: dict[P, tuple[G, G]] = {
    P.EYE_ROTATION_LEFT: (G.EyeXLeft, G.EyeYLeft),
    P.EYE_ROTATION_RIGHT: (G.EyeXRight, G.EyeYRight),
}

# In the order of the "zxy" Euler angles of MediaPipeProcessing, where 1.0 is 90 degrees
_HEAD: tuple[G, G, G] = (G.HeadRoll, G.HeadPitch, G.HeadYaw)

# The order of numbers in a frame
NUMBERS: tuple[P, ...] = (*(target for targets in _SHAPES.values() for target in targets),
                          *_SLANTS.values(), *_PUFFS.values())
ROTATIONS: tuple[P, ...] = (*_GAZES, P.HEAD_ROTATION)
ALL_PARAMETERS: frozenset[P] = frozenset((*NUMBERS, *ROTATIONS))


# The first axis is the first one in the calibration window
_ROTATION_AXES: dict[P, tuple[G, ...]] = {**_GAZES, P.HEAD_ROTATION: (G.HeadPitch, G.HeadRoll, G.HeadYaw)}

_RESPONSE_SOURCES: dict[P, tuple[G, ...]] = {
    **{target: (source,) for source, targets in _SHAPES.items() for target in targets},
    **{target: (source,) for source, target in _SLANTS.items()},
    **{target: (source, G.CheekPuff) for source, target in _PUFFS.items()},
    **{target: axes[:1] for target, axes in _ROTATION_AXES.items()},
}


@dataclass(frozen=True, slots=True)
class RouterFrame:
    numbers: list[float]
    # None: no data
    rotations: dict[P, list[float] | None]


def encode(shapes: dict[G, float], with_slant: bool) -> RouterFrame:
    """
    Args:
        shapes: The face. A number that is absent becomes 0, a rotation that is absent becomes None.
        with_slant: VRCFaceTracking makes a smile from two parameters: 80% pull and 20% slant. Other formats have only
            the pull, and the solver would imitate the slant with other parts of the mouth.
    """
    numbers = [shapes.get(source, 0.0) for source, targets in _SHAPES.items() for _ in targets]
    numbers += [shapes.get(source, 0.0) if with_slant else 0.0 for source in _SLANTS]
    puff = shapes.get(G.CheekPuff, 0.0)
    numbers += [shapes.get(source, puff) for source in _PUFFS]

    rotations: dict[P, list[float] | None] = {eye: _gaze(shapes.get(x), shapes.get(y))
                                              for eye, (x, y) in _GAZES.items()}
    rotations[P.HEAD_ROTATION] = _head([shapes.get(angle) for angle in _HEAD])

    return RouterFrame(numbers, rotations)


def get_parameters(shapes: set[G]) -> set[P]:
    """Parameters that these blend shapes give."""
    result = {target for source, targets in _SHAPES.items() if source in shapes for target in targets}
    result |= {target for source, target in _SLANTS.items() if source in shapes}
    result |= {target for source, target in _PUFFS.items() if source in shapes or G.CheekPuff in shapes}
    result |= {eye for eye, axes in _GAZES.items() if shapes.issuperset(axes)}
    if shapes.issuperset(_HEAD):
        result.add(P.HEAD_ROTATION)
    return result


def is_rotation(shape: G) -> bool:
    """An axis of the head or of an eye."""
    return any(shape in axes for axes in _ROTATION_AXES.values())


def get_response_owner(shape: G) -> G:
    """A rotation is filtered as a whole, so all its axes have one setting. It belongs to the first axis."""
    for axes in _ROTATION_AXES.values():
        if shape in axes:
            return axes[0]
    return shape


def get_response_sources(parameter: P) -> tuple[G, ...]:
    """Blend shapes whose filter and curve act on the parameter, the first one that has a setting wins."""
    return _RESPONSE_SOURCES[parameter]


def _gaze(x: float | None, y: float | None) -> list[float] | None:
    if x is None or y is None:
        return None
    rotation = gaze_to_quaternion(x, y)
    return [rotation.x, rotation.y, rotation.z, rotation.w]


def _head(angles: list[float | None]) -> list[float] | None:
    if None in angles:
        return None
    return Rotation.from_euler("zxy", [angle * math.pi / 2.0 for angle in angles]).as_quat().tolist()
