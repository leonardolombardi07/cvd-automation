# External imports
import OrcFxAPI  # type: ignore
from typing import Union

# Internal imports
from .shared_types import (
    Inputs,
    Configuration,
    AnnulusCondition,
)
from .base_model import create_base_model
from .utils import (
    adjust_annulus_condition,
    try_to_get_inputs_from_tag,
    set_static_results_tag,
    try_to_get_static_results_from_tag,
)
from .results import (
    get_results,
    validate_results,
    Results,
    Validations,
)
from .configuration import (
    get_model_configuration,
    set_model_to_configuration,
    validate_configuration,
    ConfigurationValidations,
    ConfigurationBuoySubmergedMassMatchStrategy,
    ConfigurationDeadweightMassMatchStrategy,
)
from .dynamics import run_dynamic_heave_up_simulation, DynamicHeaveUpOptions
from .statics import (
    run_statics,
    run_verticalization_study,
    VerticalizationStudyResult,
    verticalize,
    VerticalizationResult,
    DEFAULT_VERTICALIZATION_STUDY_LENGTH_STEP,
    DEFAULT_VERTICALIZATION_TIMEOUT,
    DEFAULT_SECONDS_TO_FALLBACK_TO_QUICK,
    DEFAULT_SECONDS_TO_ABORT_QUICK,
)


class DVCModel:
    def __init__(
        self,
        inputs: Union[Inputs, None] = None,
        filepath: Union[str, None] = None,
    ):
        if inputs is None and filepath is None:
            raise ValueError('Either inputs or filepath must be provided')

        if inputs is not None and filepath is not None:
            raise ValueError('Only one of inputs or filepath must be provided')

        if inputs is not None:
            avaliable_deadweights = inputs['available_deadweights']
            for deadweight in avaliable_deadweights:
                # TODO: LLO: connect this to create_base_model to be able to change the deadweight mass
                # I didn't want to touch the script that much, so I just added this check here
                if deadweight['mass'] != 0.12:
                    raise ValueError(
                        'Currently, the deadweight mass must be 0.12'
                    )

            self._inputs = inputs

            self._model = create_base_model(
                inputs=inputs,
            )

        elif filepath is not None:
            self._model = OrcFxAPI.Model(
                filename=filepath,
            )
            self._inputs = try_to_get_inputs_from_tag(
                model=self._model,
            )

    def GetModel(self) -> OrcFxAPI.Model:
        return self._model

    def GetInputs(self) -> Inputs:
        return self._inputs

    def AdjustAnnulusCondition(
        self, annulus_condition: AnnulusCondition
    ) -> None:
        adjust_annulus_condition(
            model=self._model,
            annulus_condition=annulus_condition,
        )

    def GetConfiguration(self) -> Configuration:
        return get_model_configuration(
            model=self._model,
        )

    def SetConfiguration(
        self,
        config: Configuration,
        buoy_submerged_mass_match_strategy: ConfigurationBuoySubmergedMassMatchStrategy = 'exact',
        deadweight_mass_match_strategy: ConfigurationDeadweightMassMatchStrategy = 'exact',
    ) -> None:
        # LLO: we don't validate the config here.
        # If for some reason the caller want to use an invalid config,
        # it's their responsibility to validate it before calling this method.
        set_model_to_configuration(
            model=self._model,
            config=config,
            buoy_submerged_mass_match_strategy=buoy_submerged_mass_match_strategy,
            deadweight_mass_match_strategy=deadweight_mass_match_strategy,
        )

    def ValidateConfiguration(self) -> ConfigurationValidations:
        return validate_configuration(
            config=self.GetConfiguration(),
            validation_criteria=self._inputs['validation_criteria'],
            available_buoys=self._inputs['available_buoys'],
            available_deadweights=self._inputs['available_deadweights'],
        )

    def RunVerticalizationStudy(
        self,
        length_step: int = DEFAULT_VERTICALIZATION_STUDY_LENGTH_STEP,
        seconds_to_fallback_to_quick: int = DEFAULT_SECONDS_TO_FALLBACK_TO_QUICK,
        seconds_to_abort_quick: int = DEFAULT_SECONDS_TO_ABORT_QUICK,
    ) -> VerticalizationStudyResult:
        return run_verticalization_study(
            model=self._model,
            analysis_type=self._inputs['analysis']['analysis_type'],
            seabed_profile_type=self._inputs['VCM']['seabed_profile_type'],
            length_step=length_step,
            seconds_to_fallback_to_quick=seconds_to_fallback_to_quick,
            seconds_to_abort_quick=seconds_to_abort_quick,
        )

    def Verticalize(
        self,
        initial_length: Union[float, None] = None,
        timeout: int = DEFAULT_VERTICALIZATION_TIMEOUT,
    ) -> VerticalizationResult:
        inputs = self._inputs
        validation_criteria = inputs['validation_criteria']

        verticalization_result = verticalize(
            model=self._model,
            analysis_type=inputs['analysis']['analysis_type'],
            seabed_profile_type=inputs['VCM']['seabed_profile_type'],
            expected_VCM_A0=inputs['VCM']['A0'] / 1000,
            max_vcm_rotation_2_angle=validation_criteria[
                'max_vcm_rotation_2_angle'
            ],
            min_line_vertical_seabed_clearance=validation_criteria[
                'min_line_vertical_seabed_clearance'
            ],
            initial_length=initial_length,
            timeout=timeout,
        )

        set_static_results_tag(
            model=self._model,
            results=self.GetResults(),
        )
        # LLO: we need to rerun statics, as setting the tag changed the model
        # state to Reset
        self._model.CalculateStatics()

        return verticalization_result

    def RunDynamicHeaveUp(
        self,
        options: DynamicHeaveUpOptions = {},
    ) -> None:
        def _validate_model() -> bool:
            results = self.GetResults()
            validations = self.ValidateResults(results=results)
            return validations['is_valid_model']

        return run_dynamic_heave_up_simulation(
            model=self._model,
            validate_model=_validate_model,
            options=options,
        )

    def GetResults(self) -> Results:
        return get_results(
            model=self._model,
            br_bending_moment_data=self._inputs['bending_restrictor'],
        )

    def GetStaticResults(self) -> Results:
        try:
            return try_to_get_static_results_from_tag(
                model=self._model,
            )

        except Exception:
            run_statics(
                model=self._model,
                expected_VCM_A0=self._inputs['VCM']['A0'] / 1000,
                seabed_profile_type=self._inputs['VCM']['seabed_profile_type'],
            )
            return get_results(
                model=self._model,
                br_bending_moment_data=self._inputs['bending_restrictor'],
            )

    def ValidateResults(self, results: Results) -> Validations:
        return validate_results(
            model=self._model,
            results=results,
            validation_criteria=self._inputs['validation_criteria'],
        )

    def SaveData(self, path: str) -> None:
        self._model.SaveData(  # type: ignore
            filename=path,
        )

    def SaveSimulation(self, path: str) -> None:
        self._model.SaveSimulation(  # type: ignore
            filename=path,
        )
