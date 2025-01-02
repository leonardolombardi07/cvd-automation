# External imports
from typing import (
    TypedDict,
    Literal,
    Union,
    List,
    Any,
    Optional,
    Dict,
    Sequence,
)

# Internal imports
from ..shared_types import (
    Configuration,
    ConfigurationBuoyPosition,
    ConfigurationBuoy,
    ConfigurationDeadweight,
    ValidationCriteria,
    AvaliableBuoy,
    AvaliableDeadweight,
)


# Types
ComponentMass = Union[float, int]
Position = ConfigurationBuoyPosition
PositionMap = Dict[
    Position, List[Union[ConfigurationBuoy, ConfigurationDeadweight]]
]

# LLO: this is a duplication of the code from results
# But I'm not sure (yet) that this API for validating
# the configuration. So I prefer to duplicate the code
# and have flexibility to change it later.
# If we find that this is a good API, we can move
# validation logic and types to a shared module.

Unit = Union[Literal['m', 'kN', 'kN.m', 'te', 'deg'], None]
ValidationType = Literal['exact', 'range']
ValidationLimit = Optional[float]


class BaseValidation(TypedDict):
    type: ValidationType
    unit: Unit
    is_valid: bool


class RangeValidation(BaseValidation):
    lower_limit: ValidationLimit
    value: float
    upper_limit: ValidationLimit


class ExactValidation(BaseValidation):
    value: Any
    expected_value: Any
    tolerance: float


Validation = Union[RangeValidation, ExactValidation]


class ConfigurationValidations(TypedDict):
    is_valid: bool

    # Position type validations
    buoy_position_types: List[ExactValidation]
    deadweight_position_types: List[ExactValidation]

    # Distance validations
    buoy_min_positions: List[RangeValidation]
    deadweight_min_positions: List[RangeValidation]
    distance_between_buoys: RangeValidation
    distance_between_deadweights: RangeValidation

    # Component limits
    max_buoys_count_per_position: RangeValidation
    max_deadweights_count_per_position: RangeValidation
    max_buoy_submerged_mass_per_position: RangeValidation
    max_deadweight_mass_per_position: RangeValidation

    # Overlap validation
    position_on_top_of_bending_restrictor_end: List[ExactValidation]


def validate_configuration(
    config: Configuration,
    validation_criteria: ValidationCriteria,
    available_buoys: List[AvaliableBuoy],
    available_deadweights: List[AvaliableDeadweight],
) -> ConfigurationValidations:
    buoys = config['buoys']
    deadweights = config['deadweights']

    result: ConfigurationValidations = {
        'is_valid': True,  # This will be updated
        'buoy_position_types': validate_position_types(buoys),
        'deadweight_position_types': validate_position_types(deadweights),
        'buoy_min_positions': validate_min_distances(
            components=buoys,
            min_distance=validation_criteria[
                'min_distance_between_buoys_and_vcm_flange'
            ],
        ),
        'deadweight_min_positions': validate_min_distances(
            components=deadweights,
            min_distance=validation_criteria[
                'min_distance_between_deadweights_and_vcm_flange'
            ],
        ),
        'distance_between_buoys': validate_component_spacing(
            components=buoys,
            min_spacing=validation_criteria[
                'min_distance_between_buoy_positions'
            ],
        ),
        'distance_between_deadweights': validate_component_spacing(
            components=deadweights,
            min_spacing=validation_criteria[
                'min_distance_between_deadweight_positions'
            ],
        ),
        'max_buoys_count_per_position': validate_count_per_position(
            components=buoys,
            available_components=available_buoys,
            mass_key='submerged_mass',
        ),
        'max_deadweights_count_per_position': validate_count_per_position(
            components=deadweights,
            available_components=available_deadweights,
            mass_key='mass',
        ),
        'max_buoy_submerged_mass_per_position': validate_mass_per_position(
            components=buoys,
            max_mass_per_position=validation_criteria[
                'max_buoys_submerged_mass_per_position'
            ],
            mass_key='submerged_mass',
        ),
        'max_deadweight_mass_per_position': validate_mass_per_position(
            components=deadweights,
            max_mass_per_position=validation_criteria[
                'max_deadweights_mass_per_position'
            ],
            mass_key='mass',
        ),
        'position_on_top_of_bending_restrictor_end': [
            _get_exact_validation(
                unit='m',
                value=position,
                expected_value=validation_criteria[
                    'bending_restrictor_end_position'
                ],
                tolerance=0,
            )
            for position in {component[0] for component in buoys + deadweights}
        ],
    }

    # Validate overall config
    buoy_types_valid = validate_component_types(
        buoys, available_buoys, 'submerged_mass'
    )
    deadweight_types_valid = validate_component_types(
        deadweights, available_deadweights, 'mass'
    )

    result['is_valid'] = all(
        [
            all(v['is_valid'] for v in result['buoy_position_types']),
            all(v['is_valid'] for v in result['deadweight_position_types']),
            all(v['is_valid'] for v in result['buoy_min_positions']),
            all(v['is_valid'] for v in result['deadweight_min_positions']),
            result['distance_between_buoys']['is_valid'],
            result['distance_between_deadweights']['is_valid'],
            result['max_buoys_count_per_position']['is_valid'],
            result['max_deadweights_count_per_position']['is_valid'],
            result['max_buoy_submerged_mass_per_position']['is_valid'],
            result['max_deadweight_mass_per_position']['is_valid'],
            all(
                not v['is_valid']
                for v in result['position_on_top_of_bending_restrictor_end']
            ),
            buoy_types_valid,
            deadweight_types_valid,
        ]
    )

    return result


def group_components_by_position(
    components: Sequence[Union[ConfigurationBuoy, ConfigurationDeadweight]],
) -> PositionMap:
    """Groups components by their position."""

    position_map: PositionMap = {}
    for component in components:
        position = component[0]
        positions = [position] if isinstance(position, int) else position
        for position in positions:
            if position not in position_map:
                position_map[position] = []
            position_map[position].append(component)
    return position_map


def get_max_component_count(position_map: PositionMap) -> int:
    """Returns the maximum number of components at any position."""
    return max(
        (len(components) for components in position_map.values()), default=0
    )


def get_max_mass_at_position(
    components: List[Union[ConfigurationBuoy, ConfigurationDeadweight]],
    mass_key: Literal['mass', 'submerged_mass'],
) -> ComponentMass:
    """Calculates total mass for a group of components."""
    return sum(component[mass_key] for component in components)  # type: ignore


def validate_position_types(
    components: Sequence[Union[ConfigurationBuoy, ConfigurationDeadweight]],
) -> List[ExactValidation]:
    """Validates that min_positions are integers."""
    return [
        _get_exact_validation(
            unit='m',
            value=type(position).__name__,
            expected_value='int',
            tolerance=0,
        )
        for position, _ in components
    ]


def validate_min_distances(
    components: Sequence[Union[ConfigurationBuoy, ConfigurationDeadweight]],
    min_distance: float,
) -> List[RangeValidation]:
    """Validates minimum distance requirements."""

    return [
        _get_range_validation(
            unit='m',
            lower_limit=min_distance,
            value=_get_min_buoy_position(position),
            upper_limit=None,
        )
        for position, _ in components
    ]


def validate_component_spacing(
    components: Sequence[Union[ConfigurationBuoy, ConfigurationDeadweight]],
    min_spacing: float,
) -> RangeValidation:
    """Validates minimum spacing between components."""
    min_positions = sorted(
        _get_min_buoy_position(position) for position, _ in components
    )
    distances = (
        [
            min_positions[i + 1] - min_positions[i]
            for i in range(len(min_positions) - 1)
        ]
        if len(min_positions) > 1
        else []
    )

    return _get_range_validation(
        unit='m',
        lower_limit=min_spacing,
        value=min(distances) if distances else float('inf'),
        upper_limit=None,
    )


def _get_min_buoy_position(position: ConfigurationBuoyPosition) -> int:
    return min(position) if isinstance(position, tuple) else position


def validate_component_types(
    components: Sequence[Union[ConfigurationBuoy, ConfigurationDeadweight]],
    available_components: Sequence[Union[AvaliableBuoy, AvaliableDeadweight]],
    mass_key: Literal['mass', 'submerged_mass'],
) -> bool:
    """Validates that components match available types."""
    available_masses: Dict[ComponentMass, None] = {
        comp[mass_key]  # type: ignore
        for comp in available_components
    }  # type: ignore
    return all(
        component[mass_key] in available_masses  # type: ignore
        for component in components
    )


def validate_count_per_position(
    components: Sequence[Union[ConfigurationBuoy, ConfigurationDeadweight]],
    available_components: Sequence[Union[AvaliableBuoy, AvaliableDeadweight]],
    mass_key: Literal['mass', 'submerged_mass'],
) -> RangeValidation:
    """Validates maximum components allowed per position."""
    position_map = group_components_by_position(components)
    max_count = get_max_component_count(position_map)

    # Calculate position limits
    position_limits: List[int] = []
    for components_at_position in position_map.values():
        used_masses: Dict[ComponentMass, int] = {
            comp[mass_key]  # type: ignore
            for comp in components_at_position
        }
        matching_types = [
            avail_comp
            for avail_comp in available_components
            if avail_comp[mass_key] in used_masses  # type: ignore
        ]
        position_limits.append(
            min(comp['max_per_position'] for comp in matching_types)
        )

    return _get_range_validation(
        unit=None,
        lower_limit=None,
        value=max_count,
        upper_limit=min(position_limits) if position_limits else float('inf'),
    )


def validate_mass_per_position(
    components: Sequence[Union[ConfigurationBuoy, ConfigurationDeadweight]],
    max_mass_per_position: float,
    mass_key: Literal['mass', 'submerged_mass'],
) -> RangeValidation:
    """Validates maximum total mass at any position."""
    position_map = group_components_by_position(components)

    max_mass = max(
        (
            get_max_mass_at_position(components_at_position, mass_key)
            for components_at_position in position_map.values()
        ),
        default=0.0,
    )

    return _get_range_validation(
        unit='te',
        lower_limit=None,
        value=max_mass,
        upper_limit=max_mass_per_position,
    )


def _get_range_validation(
    unit: Unit,
    lower_limit: ValidationLimit,
    value: float,
    upper_limit: ValidationLimit,
) -> RangeValidation:
    """Creates a range validation result."""
    is_valid = bool(
        (True if lower_limit is None else value >= lower_limit)
        and (True if upper_limit is None else value <= upper_limit)
    )

    return {
        'type': 'range',
        'unit': unit,
        'lower_limit': lower_limit,
        'value': value,
        'upper_limit': upper_limit,
        'is_valid': is_valid,
    }


def _get_exact_validation(
    unit: Unit,
    value: Any,
    expected_value: Any,
    tolerance: float,
) -> ExactValidation:
    """Creates an exact validation result."""

    def _get_is_valid() -> bool:
        if isinstance(value, list) and isinstance(expected_value, list):
            return all(
                abs(v - ev) <= tolerance  # type: ignore
                for v, ev in zip(value, expected_value)  # type: ignore
            )
        return abs(value - expected_value) <= tolerance  # type: ignore

    return {
        'type': 'exact',
        'unit': unit,
        'value': value,
        'expected_value': expected_value,
        'tolerance': tolerance,
        'is_valid': _get_is_valid(),
    }
