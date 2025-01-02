# LLO: TODO: This is a copy of the logic written on
# the CVD spreadsheet by Daniel Sidney.
# This is not currently being used in the codebase.
# But when it is used, it should be refactored and tested
# to make sure it works as expected - and it integrates
# well with the rest of the codebase.

# External imports
import OrcFxAPI  # type: ignore

# External imports
from typing import List, Tuple, Union, cast


def is_dredging(model: OrcFxAPI.Model) -> bool:
    profile_len = len(model.environment.SeabedProfileDistanceFromSeabedOrigin)
    return bool(profile_len > 6)


XZCoordinate = Tuple[
    float,  # x, m
    float,  # z, m
]


UndredgedSeabed = Tuple[
    XZCoordinate,
    XZCoordinate,
    XZCoordinate,
    XZCoordinate,
    XZCoordinate,
    Tuple[Union[float, None], Union[float, None]],
]

# TODO: make this a tuple
DredgedSeabed = List[XZCoordinate]


def get_dredged_seabed(
    A: float,  # m
    B: float,  # m
    C: float,  # m
    D: float,  # m
    E: float,  # m
    F: float,  # m
    undredged_seabed: UndredgedSeabed,
    vcm_flange_x: float,
) -> DredgedSeabed:
    undredged_seabed_x = [
        x
        for x, _ in undredged_seabed
        if x is not None
    ]
    undredged_seabed_z = [
        z
        for _, z in undredged_seabed
        if z is not None
    ]

    # G5 is vcm_flange_x
    # C9, C10, C11, C12, C13, C14 is undredged_seabed_x
    # D9, D10, D11, D12, D13, D14 is undredged_seabed_z
    # G26, G27, G28, G29, G30, G31 is A, B, C, D, E, F

    ############## X values ##############
    # =(G5-G26/1000)
    N13 = vcm_flange_x - A

    # =G5-G26/1000-G27/1000
    N12 = vcm_flange_x - A - B

    # =(G5-G26/1000-(G28-G29)/1000)
    N11 = vcm_flange_x - A - (C - D)

    # =G5-G26/1000-G28/1000
    N10 = vcm_flange_x - A - C

    # =IF(OR(C14>$N$13,C14<$N$10),C14,"No")
    N9 = undredged_seabed_x[-1] if (undredged_seabed_x[-1]
                                    > N13) or (undredged_seabed_x[-1] < N10) else None

    # =IF(OR(C13>$N$13,C13<$N$10),C13,"No")
    N8 = undredged_seabed_x[-2] if (undredged_seabed_x[-2]
                                    > N13) or (undredged_seabed_x[-2] < N10) else None

    # =IF(OR(C12>$N$13,C12<$N$10),C12,"No")
    N7 = undredged_seabed_x[-3] if (undredged_seabed_x[-3]
                                    > N13) or (undredged_seabed_x[-3] < N10) else None

    # =IF(OR(C11>$N$13,C11<$N$10),C11,"No")
    N6 = undredged_seabed_x[-4] if (undredged_seabed_x[-4]
                                    > N13) or (undredged_seabed_x[-4] < N10) else None

    # =IF(OR(C10>$N$13,C10<$N$10),C10,"No")
    N5 = undredged_seabed_x[-5] if (undredged_seabed_x[-5]
                                    > N13) or (undredged_seabed_x[-5] < N10) else None

    # =IF(OR(C9>$N$13,C9<$N$10),C9,"No")
    N4 = undredged_seabed_x[-6] if (undredged_seabed_x[-6]
                                    > N13) or (undredged_seabed_x[-6] < N10) else None
    ############## End of X values ##############

    ############## Z values ##############
    # =VLOOKUP(N4,$C$9:$D$14,2,FALSE)

    def find_or_none(x: Union[float, None]) -> Union[float, None]:
        if x == None:
            return None
        else:
            return undredged_seabed_z[undredged_seabed_x.index(x)]

    # =VLOOKUP(N4,$C$9:$D$14,2,FALSE)
    O4 = find_or_none(N4)

    # =VLOOKUP(N5,$C$9:$D$14,2,FALSE)
    O5 = find_or_none(N5)

    # =VLOOKUP(N6,$C$9:$D$14,2,FALSE)
    O6 = find_or_none(N6)

    # =VLOOKUP(N7,$C$9:$D$14,2,FALSE)
    O7 = find_or_none(N7)

    # =VLOOKUP(N8,$C$9:$D$14,2,FALSE)
    O8 = find_or_none(N8)

    # =VLOOKUP(N9,$C$9:$D$14,2,FALSE)
    O9 = find_or_none(N9)

    # =_linear_interpolate_or_extrapolate($C$9:$D$14,N10)
    O10 = _linear_interpolate_or_extrapolate(
        x=undredged_seabed_x, y=undredged_seabed_z, x0=N10)

    # =$O$10-G31/1000
    O11 = O10 - F

    # =_linear_interpolate_or_extrapolate($C$9:$D$14,N13)
    O13 = _linear_interpolate_or_extrapolate(
        x=undredged_seabed_x, y=undredged_seabed_z, x0=N13)

    # =$O$13-G30/1000
    O12 = O13 - E

    unsorted_values: List[
        Tuple[
            Union[float, None],
            Union[float, None]
        ]
    ] = [
        (N4, O4),
        (N5, O5),
        (N6, O6),
        (N7, O7),
        (N8, O8),
        (N9, O9),
        (N10, O10),
        (N11, O11),
        (N12, O12),
        (N13, O13),
    ]

    filtered_unsorted_values = [
        (x, z)
        for x, z in unsorted_values
        if (x is not None) and (z is not None)
    ]

    sorted_x = sorted([x for x, _ in filtered_unsorted_values])
    sorted_z = [z for _, z in sorted(filtered_unsorted_values)]

    return [
        (x, z)
        for x, z in zip(sorted_x, sorted_z)
    ]


def get_undredged_seabed(
        A0: float,
        A4_OR_5: float,
        A8_OR_10: float,
        A12: Union[float, None],
        vcm_flange_x: float,
        water_depth: float,
) -> UndredgedSeabed:
    initial_undredged_seabed = _get_initial_undredged_seabed(
        A0=A0,
        A4_OR_5=A4_OR_5,
        A8_OR_10=A8_OR_10,
        A12=A12,
        water_depth=water_depth,
    )

    filtered_initial_undredged_seabed = [
        (x+vcm_flange_x, z)
        for x, z in initial_undredged_seabed
        if (x is not None) and (z is not None)
    ]

    return cast(
        UndredgedSeabed,
        tuple(filtered_initial_undredged_seabed)
    )


def _get_initial_undredged_seabed(
        A0: float,
        A4_OR_5: float,
        A8_OR_10: float,
        A12: Union[float, None],
        water_depth: float,
) -> UndredgedSeabed:
    # TODO: make this consistent with what's used on inputs
    # Why we are using -69 here?

    if A12 is None:
        A5 = A4_OR_5
        A10 = A8_OR_10
        Z_FOR_A10 = -water_depth - (A10-A0)
        return (
            (-69.0, Z_FOR_A10),
            (-10.0, Z_FOR_A10),
            (-5.0, -water_depth - (A5-A0)),
            (0.0, -water_depth),  # VCM Flange
            (5.0, -water_depth),
            (None, None),
        )

    else:
        A4 = A4_OR_5
        A8 = A8_OR_10
        Z_FOR_A12 = -water_depth - (A12-A0)
        return (
            (-69.0, Z_FOR_A12),
            (-12.0, Z_FOR_A12),
            (-8.0, -water_depth - (A8-A0)),
            (-4.0, -water_depth - (A4-A0)),
            (0.0, -water_depth),  # VCM Flange
            (5.0, -water_depth),
        )


def _linear_interpolate_or_extrapolate(x: List[float], y: List[float], x0: float) -> float:
    if len(x) != len(y):
        raise ValueError("The lengths of x and y must be the same")
    if len(x) < 2:
        raise ValueError("At least two data points are required")

    # Handle the case where x0 is outside the range of x (extrapolation)
    if x0 <= x[0]:
        return y[0] + (x0 - x[0]) * (y[1] - y[0]) / (x[1] - x[0])
    elif x0 >= x[-1]:
        return y[-1] + (x0 - x[-1]) * (y[-1] - y[-2]) / (x[-1] - x[-2])

    # Find the interval x0 is in for interpolation
    for i in range(1, len(x)):
        if x[i-1] <= x0 <= x[i]:
            return y[i-1] + (x0 - x[i-1]) * (y[i] - y[i-1]) / (x[i] - x[i-1])

    # In case x0 does not fall in any interval (should not happen)raise ValueError("x0 does not fall within the range of x")
    raise ValueError("x0 does not fall within the range of x")
