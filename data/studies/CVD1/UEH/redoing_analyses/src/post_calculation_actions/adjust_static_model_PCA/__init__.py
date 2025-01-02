ADJUST_STATIC_MODEL_PCA_AS_STR = r"""'''Post Calculation Action to automatically adjust the VCM flange distance to seabed (A0) and the seabed profile before running the'''

import math
from typing import Any, TypedDict, Literal, cast, List, Union


'''Ideally, we would have a stub file that would define these types
without needing to import OrcFxAPI (as it is forbidden for Post Calculation Actions)'''
OrcaflexModel = Any
OrcaflexObject = Any
OrcFxAPIType = Any


class PostCalculationActionInfo:
    '''
    This is the single parameter that the Execute function of a Post Calculation Action receives.   
    By convention, this parameter is named "info".

    See:
    https://www.orcina.com/webhelp/OrcaFlex/Content/html/Generaldata,Postcalculationactions.htm     
    '''

    model: OrcaflexModel
    '''OrcFxAPI model object'''

    modelFileName: str
    '''Absolute path of the Orcaflex file from where the PCA was invoked'''

    modelDirectory: str
    '''Absolute path of the directory where the Orcaflex file is located'''

    params: Union[str, None]
    '''Parameters passed to the PCA via the Orcaflex user interface
    (if action source is external file)'''


def Execute(info: PostCalculationActionInfo):
    '''
    For an Orcaflex Post Calculation Action, the docs say:
    "The script must define a function named Execute which receives a single parameter."

    See:
    https://www.orcina.com/webhelp/OrcaFlex/Content/html/Generaldata,Postcalculationactions.htm     
    '''

    try:
        # Let's start by using specified starting shape to make the PCA faster
        _use_specified_starting_shape(model=info.model)
        _smart_calculate_statics(model=info.model)

        '''
        Reason of type: ignore on "OrcFxAPI" below: OrcFxAPI is implicitly imported by OrcaFlex.    
        The docs say:
        "[...] you must not explicitly import the OrcFxAPI module in post calculation action code.  
        This import is performed automatically by the host OrcaFlex process"
        '''
        _try_to_adjust_static_model(
            info=info,
            OrcFxAPI=OrcFxAPI,  # type: ignore
        )
    except Exception as exception:
        final_message = '''If you want to temporarily disable this Post Calculation Action, go to   
Model Browser -> General -> Post Calculation Actions, select this action and uncheck the "RunAfter" 
checkboxes.'''
        complete_exception = Exception(
            '\n\n' + str(exception) + '\n\n' + final_message
        )
        # We are using "raise from None" to avoid the exception chaining
        # See: https://peps.python.org/pep-0409/
        raise complete_exception from None


def _try_to_adjust_static_model(info: PostCalculationActionInfo, OrcFxAPI: OrcFxAPIType) -> None:   
    model = info.model

    model_data = _get_model_data(info=info, OrcFxAPI=OrcFxAPI)

    _adjust_VCM_A0(model_data=model_data)
    _smart_calculate_statics(model=model)

    _adjust_seabed(model_data=model_data)
    _smart_calculate_statics(model=model)


############## Model Data ##############

AnalysisType = Literal['CVD1a', 'CVD2a']

SeabedProfileType = Literal[
    '0, 4, 8, 12m from flange',
    '0, 5, 10m from flange',
]

ParsedModelGeneralTags = TypedDict('ParsedModelGeneralTags', {
    'expected_VCM_A0': float,
})

OrcaflexModelData = TypedDict("OrcaflexModelData", {
    "analysis_type": AnalysisType,
    "OrcFxAPI": Any,
    "model": OrcaflexModel,
    "line": OrcaflexObject,
    "vcm_link": OrcaflexObject,
    "humpback_link": Union[OrcaflexObject, None],
    "is_dredging": bool,
    "seabed_profile_type": SeabedProfileType,
    "parsed_model_general_tags": ParsedModelGeneralTags,
})


def _get_model_data(info: PostCalculationActionInfo, OrcFxAPI: Any) -> OrcaflexModelData:
    '''Model data serves as a centralized place to get all the data we need from the model.'''      
    return {
        "analysis_type": _get_analysis_type(info=info),
        "OrcFxAPI": OrcFxAPI,
        "model": info.model,
        "line": _get_line(model=info.model),
        "vcm_link": info.model["VCMLink"],
        "humpback_link": info.model["HumpbackLink"] if "HumpbackLink" in info.model else None,      
        "is_dredging": _get_is_dredging(info=info),
        "seabed_profile_type": _get_seabed_profile_type(model=info.model),
        "parsed_model_general_tags": _parse_model_general_tags(model=info.model)
    }


def _get_analysis_type(info: PostCalculationActionInfo) -> AnalysisType:
    if "CVD1" in info.modelFileName:
        return "CVD1a"
    elif "CVD2" in info.modelFileName:
        return "CVD2a"
    else:
        raise ValueError(
            f'''Invalid analysis type. To identify the type of analysis, your Orcaflex file must contain either "CVD1" or "CVD2" in its name. The file name is "{info.modelFileName}".'''
        )


def _get_line(model: OrcaflexModel) -> OrcaflexObject:
    possible_line_names = ["AN", "PO", "UEH"]
    for line_name in possible_line_names:
        try:
            return model[line_name]
        except:
            continue

    raise ValueError(
        f"No valid line found in the model. We were assumming that you have a named with one of these names: {possible_line_names}. If you didn't rename your line but still couldn't find its name on this list of names given, please ask to include the name of your line in the code.")


def _get_is_dredging(info: PostCalculationActionInfo) -> bool:
    model = info.model

    MIN_NUM_OF_POINTS_TO_BE_CONSIDERED_DREDGING = 6

    num_of_points = model.environment.SeabedProfileNumberOfPoints
    if num_of_points > MIN_NUM_OF_POINTS_TO_BE_CONSIDERED_DREDGING:
        _write_txt_file(
            directory_path=info.modelDirectory,
            filename="warning",
            content=f'''Your model was identified as being dredged. This is because the seabed profile of your model (model -> environment -> SeabedProfileNumberOfPoints) has {num_of_points} points.  
            We consider a model with more than {MIN_NUM_OF_POINTS_TO_BE_CONSIDERED_DREDGING} points 
to be dredged. If this is not the case, ask a developer to adjust the code.'''
        )
        return True

    return False


def _get_seabed_profile_type(model: OrcaflexModel) -> SeabedProfileType:
    seabed_profile_x: List[float] = model.environment.SeabedProfileDistanceFromSeabedOrigin

    not_adjusted_VCM_flange_x = seabed_profile_x[-2]
    not_adjusted_x_before_VCM_flange_x = seabed_profile_x[-3]
    diff = not_adjusted_VCM_flange_x - not_adjusted_x_before_VCM_flange_x

    # diff might be a floating number, like 4.00000001, so we need to use math.isclose
    abs_tol = 0.1
    if math.isclose(diff, 4, abs_tol=abs_tol):
        return "0, 4, 8, 12m from flange"

    elif math.isclose(diff, 5, abs_tol=abs_tol):
        return "0, 5, 10m from flange"

    else:
        raise ValueError(
            f'''We could not identify the seabed profile type of your model.
            The difference between the last two points of the seabed profile should be either 4 or 5 meters, with a tolerance of {abs_tol} meters.
            Found {diff} meters.
            Go to Model Browser -> Environment -> Seabed Profile and make sure the last two points of the seabed profile are 4 or 5 meters apart.''')


def _parse_model_general_tags(model: OrcaflexModel) -> ParsedModelGeneralTags:
    general = model.general
    try:
        return {
            "expected_VCM_A0": float(general.tags["VCM A0 (m)"]),
        }

    except Exception:
        raise ValueError(f'''Error while parsing the model general tags.
        Go to Model Browser -> General -> Tags and make sure you have the following tags:
        "VCM A0 (m)" = number (e.g 4.45)''')
############## End of model Data ##############


############## Orcaflex ##############


def _adjust_VCM_A0(model_data: OrcaflexModelData):
    print('Adjusting VCM A0...')

    model = model_data["model"]
    vcm_link = model_data["vcm_link"]
    humpback_link = model_data["humpback_link"]
    line = model_data["line"]
    expected_VCM_A0 = model_data["parsed_model_general_tags"]['expected_VCM_A0']

    current_VCM_A0: float = model.environment.WaterDepth + \
        _get_VCM_flange_position(
            model_data=model_data)[2]

    diff = current_VCM_A0 - expected_VCM_A0
    print(f'''Current VCM A0: {current_VCM_A0}m
                        Expected VCM A0: {expected_VCM_A0}m
                        VCM A0' difference: {diff}m''')

    old_unstretched_length = vcm_link.UnstretchedLength
    new_unstretched_length = old_unstretched_length + diff
    vcm_link.UnstretchedLength = new_unstretched_length
    print(
        f'VCM link unstretched length adjusted from {old_unstretched_length}m to {new_unstretched_length}m')

    # It is desired to adjust the Line/Humpback Link length to try to keep the VCM angle constant   
    if model_data['analysis_type'] == "CVD2a" and humpback_link is not None:
        old_length = humpback_link.UnstretchedLength
    else:
        old_length = line.CumulativeLength[-1]

    new_length = old_length + diff
    _adjust_length(
        model_data=model_data,
        new_length=new_length
    )
    print(
        f'Line/Humpback link length adjusted from {old_length}m to {new_length}m')


def _adjust_length(model_data: OrcaflexModelData, new_length: float) -> None:
    analysis_type = model_data['analysis_type']

    line = model_data['line']
    humpback_link = model_data['humpback_link']

    if analysis_type == 'CVD1a':
        _adjust_line_length(line=line, new_length=new_length)

    elif analysis_type == 'CVD2a' and humpback_link is not None:
        humpback_link.UnstretchedLength = new_length

    else:
        raise ValueError(
            f'''Invalid analysis type. The analysis type must be either "CVD1a" or "CVD2a".''')     


def _adjust_line_length(line: OrcaflexObject, new_length: float) -> None:
    def _get_section_with_biggest_target_segment_length_index(line: OrcaflexObject) -> int:
        return list(line.TargetSegmentLength).index(
            max(line.TargetSegmentLength)
        )

    # HEADS UP: this way, the section could be smaller than 0
    # if its current length is small or the target length is small
    # TODO: we need to fix this somehow

    current_line_length = line.CumulativeLength[-1]

    line.Length[_get_section_with_biggest_target_segment_length_index(
        line=line
    )] += (
        new_length - current_line_length
    )


def _adjust_seabed(model_data: OrcaflexModelData):
    print('Adjusting seabed...')

    if model_data["is_dredging"]:
        raise NotImplementedError(
            "Your model was identified as being dredged. This Post Calculation Action is not prepared to adjust the seabed for dredging models.")

    model = model_data["model"]
    seabed_profile_type = model_data["seabed_profile_type"]

    VCM_flange_x: float = _get_VCM_flange_position(
        model_data=model_data)[0]

    if seabed_profile_type == "0, 4, 8, 12m from flange":
        new_seabed_profile = [
            VCM_flange_x - 60,
            VCM_flange_x - 12,
            VCM_flange_x - 8,
            VCM_flange_x - 4,
            VCM_flange_x,
            VCM_flange_x + 5
        ]

    else:  # "0, 5, 10m from flange"
        new_seabed_profile = [
            VCM_flange_x - 60,
            VCM_flange_x - 50,
            VCM_flange_x - 10,
            VCM_flange_x - 5,
            VCM_flange_x,
            VCM_flange_x + 5
        ]

    old_seabed_profile = list(
        model.environment.SeabedProfileDistanceFromSeabedOrigin)
    model.environment.SeabedProfileDistanceFromSeabedOrigin = new_seabed_profile
    print(
        f'''Seabed profile adjusted from
                    {old_seabed_profile}
                    to
                    {new_seabed_profile}''')


def _get_VCM_flange_position(model_data: OrcaflexModelData):
    OrcFxAPI = model_data["OrcFxAPI"]
    line = model_data["line"]

    def get_position_result(varName: str):
        analysis_type = model_data["analysis_type"]
        oe = OrcFxAPI.oeEndB if analysis_type == "CVD1a" else OrcFxAPI.oeEndA  # type: ignore       

        return cast(
            float,
            line.StaticResult(varName, oe)  # type: ignore
        )

    return (
        get_position_result("X"),
        get_position_result("Y"),
        get_position_result("Z")
    )


def _smart_calculate_statics(model: OrcaflexModel):
    model.CalculateStatics()
    _use_specified_starting_shape(model=model)
    model.CalculateStatics()


def _use_specified_starting_shape(model: OrcaflexModel):
    '''
    Equivalent to ALT+M+U keyboard shortcut on Orcaflex User Interface
    Menu -> Use Specified Starting Shape for lines (Static State)
    '''
    model.UseCalculatedPositions(
        SetLinesToUserSpecifiedStartingShape=True)


############## End of Orcaflex ##############

# Utils


def _write_txt_file(
        directory_path: str,
        filename: str,
        content: str
):
    with open(f'{directory_path}/{filename}.txt', 'w') as f:
        f.write(content)


############# End of Utils #############"""
