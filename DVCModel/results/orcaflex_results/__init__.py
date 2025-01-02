# External imports
import OrcFxAPI  # type: ignore
from typing import List, Union, cast, Dict

# Internal imports
from .shared_types import (
    RangeGraphResultToExtract,
    TimeHistoryResultToExtract,
    ExtractedRangeGraphResult,
    ExtractedTimeHistoryResult,
    Period,
    ObjectExtra,
    ArcLengthRange,
    LinePointNode,
    RadialPosition,
)


def extract_time_history_result(
    model: OrcFxAPI.Model,
    result_to_extract: TimeHistoryResultToExtract,
) -> ExtractedTimeHistoryResult:
    obj = model[result_to_extract['object_name']]
    var_name = result_to_extract['variable_name']
    object_extra = _object_extra_to_orcfx(
        obj=obj,
        obj_extra=result_to_extract.get('object_extra', None)
    )
    period = _period_to_orcfx(
        period=result_to_extract.get('period', None),
        model=model,
    )

    time: List[float] = list(model.general.TimeHistory(  # type: ignore
        varNames="Time",
        period=period
    ))

    y = obj.TimeHistory(  # type: ignore
        varNames=var_name,
        period=period,
        objectExtra=object_extra,
    )
    y = cast(List[float], list(y))  # type: ignore

    static_value: float = obj.StaticResult(  # type: ignore
        varNames=var_name,
        objectExtra=object_extra,
    )

    return {
        'time': time,
        'y': y,
        'static_value': static_value,
    }


def extract_range_graph_result(
    model: OrcFxAPI.Model,
    result_to_extract: RangeGraphResultToExtract,
) -> ExtractedRangeGraphResult:
    obj = model[result_to_extract['object_name']]
    var_name = result_to_extract['variable_name']
    object_extra = _object_extra_to_orcfx(
        obj=obj,
        obj_extra=result_to_extract.get('object_extra', None)
    )
    period = _period_to_orcfx(
        period=result_to_extract.get('period', None),
        model=model,
    )

    obj = cast(
        Union[OrcFxAPI.OrcaFlexLineObject, OrcFxAPI.OrcaFlexTurbineObject],
        obj
    )

    range_graph = obj.RangeGraph(
        varName=var_name,
        period=period,
        objectExtra=object_extra,
        arclengthRange=_arclength_to_orcfx(
            arclength=result_to_extract.get('arc_length_range', None)
        ),
        stormDurationHours=result_to_extract.get(
            'storm_duration_hours',
            None
        ),
    )
    range_graph = cast(OrcFxAPIRangeGraph, range_graph)

    static_range_graph = obj.RangeGraph(  # type: ignore
        varName=var_name,
        period=OrcFxAPI.Period(
            OrcFxAPI.PeriodNum.StaticState
        ),
        objectExtra=object_extra,
        arclengthRange=_arclength_to_orcfx(
            arclength=result_to_extract.get('arc_length_range', None)
        ),
    )
    static_range_graph = cast(OrcFxAPIRangeGraph, static_range_graph)

    return {
        'arc_length': list(range_graph.X),
        'y_min': list(range_graph.Min),
        'y_mean': list(range_graph.Mean),
        'y_max': list(range_graph.Max),
        'y_static': list(static_range_graph.Mean),
    }


class OrcFxAPIRangeGraph:
    Min: List[float]
    Mean: List[float]
    Max: List[float]
    X: List[float]


def _period_to_orcfx(
    period: Union[Period, None],
    model: OrcFxAPI.Model,
) -> OrcFxAPI.Period:
    if period is None:
        if model.state == OrcFxAPI.ModelState.InStaticState:
            # In static state
            return OrcFxAPI.Period(OrcFxAPI.PeriodNum.StaticState)

        elif model.simulationComplete:
            # Simulation completed
            return OrcFxAPI.Period(OrcFxAPI.PeriodNum.WholeSimulation)

        else:
            # Simulation paused, or rested
            # If reseted, this will raise an error
            simulation = model.simulationTimeStatus
            return OrcFxAPI.Period(
                OrcFxAPI.PeriodNum.SpecifiedPeriod,
                FromTime=simulation.StartTime,
                ToTime=simulation.CurrentTime,
            )

    if period['type'] == 'Whole Simulation':
        return OrcFxAPI.Period(OrcFxAPI.PeriodNum.WholeSimulation)

    elif period['type'] == 'Static State':
        return OrcFxAPI.Period(OrcFxAPI.PeriodNum.StaticState)

    elif period['type'] == 'Latest Wave':
        return OrcFxAPI.Period(OrcFxAPI.PeriodNum.LatestWave)

    elif period['type'] == 'Build Up':
        return OrcFxAPI.Period(OrcFxAPI.PeriodNum.BuildUp)

    elif period['type'] == 'Stage':
        return OrcFxAPI.Period(period['stage_number'])

    elif period['type'] == 'Specified Period':
        return OrcFxAPI.Period(
            OrcFxAPI.PeriodNum.SpecifiedPeriod,
            FromTime=period['from_time'],
            ToTime=period['to_time']
        )

    else:
        raise ValueError(
            f'Unsupported period type: "{period["type"]}"'
        )


def _arclength_to_orcfx(
    arclength: Union[ArcLengthRange, None]
) -> Union[OrcFxAPI.ArclengthRange, None]:
    if arclength is None:
        return None

    if arclength['type'] == 'Specified Arclengths':
        return OrcFxAPI.arSpecifiedArclengths(
            FromArclength=arclength['from_arc'],
            ToArclength=arclength['to_arc'],
        )

    elif arclength['type'] == 'Specified Sections':
        return OrcFxAPI.arSpecifiedSections(
            FromSection=arclength['from_section'],
            ToSection=arclength['to_section'],
        )

    else:
        raise ValueError(
            f'Unsupported arclength type: "{arclength["type"]}"'
        )


def _object_extra_to_orcfx(
    obj: OrcFxAPI.OrcaFlexObject,
    obj_extra: Union[ObjectExtra, None]
) -> Union[OrcFxAPI.ObjectExtra, None]:
    if obj_extra is None:
        return None

    obj_type = obj.type

    clearance_line_name = obj_extra.get('clearance_line_name', None)

    if obj_type == OrcFxAPI.ObjectType.Environment:
        return OrcFxAPI.oeEnvironment(
            *obj_extra.get('position', [])
        )

    elif obj_type == OrcFxAPI.ObjectType.Vessel:
        return OrcFxAPI.oeVessel(
            *obj_extra.get('position', [])
        )

    elif obj_type in [
        OrcFxAPI.ObjectType.Buoy3D,
        OrcFxAPI.ObjectType.Buoy6D,
    ]:
        return OrcFxAPI.oeBuoy(
            *obj_extra.get('position', [])
        )

    elif obj_type == OrcFxAPI.ObjectType.Winch:
        return OrcFxAPI.oeWinch(
            WinchConnectionPoint=obj_extra.get('connection_point', None)
        )

    elif obj_type == OrcFxAPI.ObjectType.Turbine:
        return OrcFxAPI.oeTurbine(
            BladeIndex=obj_extra.get('blade_index', None),
            ArcLength=obj_extra.get('arc_length', 0),
            ClearanceLineName=clearance_line_name,
        )

    elif obj_type == OrcFxAPI.ObjectType.Line:
        _node = obj_extra.get('node', None)

        if _node is None:
            node_num = 0
            line_point = OrcFxAPI.LinePoint.ArcLength

        elif isinstance(_node, int):
            node_num = _node
            line_point = OrcFxAPI.LinePoint.NodeNum

        elif isinstance(_node, str):
            node_num = 0
            _node = cast(LinePointNode, _node)
            line_point = OE_LINE_POINT_MAP[_node]

        else:
            raise ValueError(
                f'Unsupported node type: "{_node}"'
            )

        rad_pos = obj_extra.get('radial_position', None)

        return OrcFxAPI.oeLine(
            LinePoint=line_point,
            ArcLength=obj_extra.get('arc_length', 0),
            NodeNum=node_num,
            Theta=obj_extra.get('theta', 0),
            RadialPos=OE_RADIAL_POS_MAP[rad_pos] if rad_pos is not None else OrcFxAPI.RadialPos.Inner,
            ClearanceLineName=clearance_line_name,
            ExternalResultText=obj_extra.get('external_result_text', None)
        )

    else:
        raise ValueError(
            f'Unsupported object type: "{obj_type}"'
        )


OE_LINE_POINT_MAP: Dict[LinePointNode, OrcFxAPI.LinePoint] = {
    'EndA': OrcFxAPI.LinePoint.EndA,
    'EndB': OrcFxAPI.LinePoint.EndB,
    'Touchdown': OrcFxAPI.LinePoint.Touchdown,
}

OE_RADIAL_POS_MAP: Dict[RadialPosition, OrcFxAPI.RadialPos] = {
    'Inner': OrcFxAPI.RadialPos.Inner,
    'Mid': OrcFxAPI.RadialPos.Mid,
    'Outer': OrcFxAPI.RadialPos.Outer,
}
