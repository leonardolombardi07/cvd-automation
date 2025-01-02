# -*- coding: utf-8 -*-
"""
Version
=======
1.0.0, September, 2022
 - First version

2.0.0, December, 2023
 - R07 Spreadsheet

2.1.0, October, 2024
 - LLO: Adding tags and embedding post calculation actions to the model
 - LLO: Adding types for better developer experience

Description
===========
This script contains functions related to CVD modelling.

Classes
=======
None.

Functions
=========
*

Authors
=======

* ss7b2321 - Danielly Batista <danielly.batista@subsea7.com>

Edited
=======

* SS7B2680 - Fernanda Paradella <fernanda.paradella@subsea7.com>
* SS7B2682 - Daniel Sidney <daniel.sidney@subsea7.com>
* S7630666 - Leonardo Lombardi <leonardo.lombardi@subsea7.com>
"""

# External imports
from typing import Any, Tuple, Union
import OrcFxAPI  # type: ignore
import json
import pandas as pd
import sys
import glob
import time
import traceback
import os

# Internal imports
from post_calculation_actions import embed_post_calculation_actions
from tags import create_tags

# TODO: actually type this
Data = Any
BSData = Any


def create_base_model(
    data: Data, bs_data: BSData, workbook_path: str
) -> OrcFxAPI.Model:
    model = OrcFxAPI.Model()

    _general_cvd(model, bs_data)
    _environment_cvd(model, data)
    _variable_data_cvd(model, bs_data, data)
    _line_handle_cvd(model, data)
    _vcm_cvd(model, data)
    _clump_types_cvd(model, data)
    _line_cvd(model, data)
    _vcm_3d_buoys(model, data)
    _winch_cvd(model, data)
    _links_cvd(model, data)

    for obj in model.objects:
        # LLO: This is very important for dynamics convergence
        if obj.name == 'HumpbackWinchBuoy':
            obj.CharacteristicForce = 0.5
            obj.CharacteristicLength = 0.5
        elif obj.name == 'HumpbackSlingBuoy':
            obj.CharacteristicForce = 0.5
            obj.CharacteristicLength = 0.5
        else:
            pass

    _add_additional_features(model=model, workbook_path=workbook_path)
    return model


def _general_cvd(model: OrcFxAPI.Model, bs_data: BSData):
    "Setting General....."

    # statics configuration

    model.general.WholeSystemStaticsEnabled = 'Yes'
    model.general.BuoysIncludedInStatics = 'Individually Specified'
    model.general.WholeSystemStaticsMaxIterations = 5000
    model.general.WholeSystemStaticsTolerance = 25e-6
    model.general.WholeSystemStaticsMinDamping = 10
    model.general.WholeSystemStaticsMaxDamping = 100

    # dynamics configuration

    model.general.StageDuration = [1, 2.25, 30]
    model.general.LogPrecision = 'Single'
    model.general.TargetLogSampleInterval = 0.1

    # integration
    model.general.SimulationIntegrationMethod = 'Implicit'
    model.general.ImplicitUseVariableTimeStep = 'Yes'
    model.general.ImplicitVariableMaxTimeStep = 0.01

    line_type = bs_data['Line Type']

    if line_type == 'Umbilical (UEH)':
        model.general.ImplicitVariableMaxTimeStep = 0.005

    model.general.ImplicitVariableMaxNumOfIterations = 100
    model.general.ImplicitTolerance = 1e-6


def _environment_cvd(model: OrcFxAPI.Model, data: Data):
    "Setting environment..."

    model.environment.WaterSurfaceZ = 0
    model.environment.KinematicViscosity = 1.2e-6
    model.environment.SeaTemperature = 4
    model.environment.ReynoldsNumberCalculation = 'Cross Flow'

    # orcfxapidefaultreal replaces '~'
    model.environment.HorizontalWaterDensityFactor = (
        OrcFxAPI.OrcinaDefaultReal()
    )
    model.environment.VerticalDensityVariation = 'Constant'

    # user input
    model.environment.Density = 1.025

    # seabed
    model.environment.VerticalDensityVariation = 'Constant'
    model.environment.SeabedType = 'Profile'

    model.environment.SeabedOriginX = 0
    model.environment.SeabedOriginY = 0

    model.environment.SeabedSlopeDirection = 0
    model.environment.SeabedProfileInterpolation = 'Linear'

    seabedprofile = data[-2]

    df_seabed = pd.DataFrame(seabedprofile, index=[0])

    df_helper_1 = df_seabed[df_seabed.columns[1:7]]

    df_helper_1 = df_helper_1.values.tolist()  # type: ignore

    df_helper_1 = df_helper_1[0]

    # user input
    model.environment.SeabedProfileDistanceFromSeabedOrigin = df_helper_1

    df_helper_2 = df_seabed[df_seabed.columns[7:13]]

    df_helper_2 = df_helper_2.values.tolist()  # type: ignore

    df_helper_2 = df_helper_2[0]

    model.environment.SeabedProfileZ = df_helper_2

    model.environment.SeabedModel = 'Linear'
    model.environment.SeabedNormalStiffness = 100
    model.environment.SeabedShearStiffness = 10e3

    # waves

    model.environment.SimulationTimeOrigin = 0
    model.environment.WaveName[0] = 'Wave1'
    model.environment.WaveType = 'Dean Stream'
    model.environment.WaveDirection = 180
    model.environment.WaveHeight = 0
    model.environment.WavePeriod = 8
    model.environment.WaveOriginX = 0
    model.environment.WaveOriginY = 0
    model.environment.WaveTimeOrigin = 0
    model.environment.WaveStreamFunctionOrder = 10

    # WaveCalculation
    model.environment.WaveKinematicsCutoffDepth = OrcFxAPI.OrcinaInfinity()
    model.environment.WaveCalculationMethod = 'Instantaneous Position (exact)'


def _variable_data_cvd(model: OrcFxAPI.Model, bs_data: BSData, data: Data):
    # create variable data

    line_type = bs_data['Line Type']

    if line_type == 'Umbilical (UEH)':
        variable_data = model.CreateObject(OrcFxAPI.ObjectType.BendingStiffness)

        variable_data.Name = 'UEH_Datasheet&BR'

        variable_data.IndependentValue = bs_data['Curvature [rad/m]']
        variable_data.DependentValue = bs_data['Bending Moment [kN.m]']

    if line_type == 'Annulus Line (AN)':
        if data[0]['Wellstream?'] is False:
            variable_data1 = model.CreateObject(
                OrcFxAPI.ObjectType.BendingStiffness
            )

            variable_data1.Name = 'AN_BS_DryAnnulus'

            variable_data1.IndependentValue = bs_data[
                'AN_BS_Dry_Annulus_Curvature [rad/m]'
            ]
            variable_data1.DependentValue = bs_data[
                'AN_BS_Dry_Annulus_Bend Moment [kN.m]'
            ]

            if data[0]['BR_Presence'] is True:
                variable_data2 = model.CreateObject(
                    OrcFxAPI.ObjectType.BendingStiffness
                )

                variable_data2.Name = 'AN_BS_DryAnnulus&BR'

                variable_data2.IndependentValue = bs_data[
                    'AN_BS_Dry_Annulus&BR_Curvature [rad/m]'
                ]
                variable_data2.DependentValue = bs_data[
                    'AN_BS_Dry_Annulus&BR_Bend Moment [kN.m]'
                ]

            variable_data3 = model.CreateObject(
                OrcFxAPI.ObjectType.BendingStiffness
            )

            variable_data3.Name = 'AN_BS_FloAnnulus'

            variable_data3.IndependentValue = bs_data[
                'AN_BS_Flo_Annulus_Curvature [rad/m]'
            ]
            variable_data3.DependentValue = bs_data[
                'AN_BS_Flo_Annulus_Bend Moment [kN.m]'
            ]

            if data[0]['BR_Presence'] is True:
                variable_data4 = model.CreateObject(
                    OrcFxAPI.ObjectType.BendingStiffness
                )

                variable_data4.Name = 'AN_BS_FloAnnulus&BR'

                variable_data4.IndependentValue = bs_data[
                    'AN_BS_Flo_Annulus&BR_Curvature [rad/m]'
                ]
                variable_data4.DependentValue = bs_data[
                    'AN_BS_Flo_Annulus&BR_Bend Moment [kN.m]'
                ]
        else:
            variable_data1 = model.CreateObject(
                OrcFxAPI.ObjectType.BendingStiffness
            )

            variable_data1.Name = 'AN_BS_FloAnnulus'

            variable_data1.IndependentValue = bs_data[
                'AN_BS_Flo_Annulus_Curvature [rad/m]'
            ]
            variable_data1.DependentValue = bs_data[
                'AN_BS_Flo_Annulus_Bend Moment [kN.m]'
            ]
            if data[0]['BR_Presence'] is True:
                variable_data2 = model.CreateObject(
                    OrcFxAPI.ObjectType.BendingStiffness
                )

                variable_data2.Name = 'AN_BS_FloAnnulus&BR'

                variable_data2.IndependentValue = bs_data[
                    'AN_BS_Flo_Annulus&BR_Curvature [rad/m]'
                ]
                variable_data2.DependentValue = bs_data[
                    'AN_BS_Flo_Annulus&BR_Bend Moment [kN.m]'
                ]

    if line_type == 'Production Line (PO)':
        if data[0]['Wellstream?'] is False:
            variable_data1 = model.CreateObject(
                OrcFxAPI.ObjectType.BendingStiffness
            )

            variable_data1.Name = 'PO_BS_DryAnnulus'

            variable_data1.IndependentValue = bs_data[
                'PO_BS_Dry_Annulus_Curvature [rad/m]'
            ]
            variable_data1.DependentValue = bs_data[
                'PO_BS_Dry_Annulus_Bend Moment [kN.m]'
            ]

            if data[0]['BR_Presence'] is True:
                variable_data2 = model.CreateObject(
                    OrcFxAPI.ObjectType.BendingStiffness
                )

                variable_data2.Name = 'PO_BS_DryAnnulus&BR'

                variable_data2.IndependentValue = bs_data[
                    'PO_BS_Dry_Annulus&BR_Curvature [rad/m]'
                ]
                variable_data2.DependentValue = bs_data[
                    'PO_BS_Dry_Annulus&BR_Bend Moment [kN.m]'
                ]

            variable_data3 = model.CreateObject(
                OrcFxAPI.ObjectType.BendingStiffness
            )

            variable_data3.Name = 'PO_BS_FloAnnulus'

            variable_data3.IndependentValue = bs_data[
                'PO_BS_Flo_Annulus_Curvature [rad/m]'
            ]
            variable_data3.DependentValue = bs_data[
                'PO_BS_Flo_Annulus_Bend Moment [kN.m]'
            ]

            if data[0]['BR_Presence'] is True:
                variable_data4 = model.CreateObject(
                    OrcFxAPI.ObjectType.BendingStiffness
                )

                variable_data4.Name = 'PO_BS_FloAnnulus&BR'

                variable_data4.IndependentValue = bs_data[
                    'PO_BS_Flo_Annulus&BR_Curvature [rad/m]'
                ]
                variable_data4.DependentValue = bs_data[
                    'PO_BS_Flo_Annulus&BR_Bend Moment [kN.m]'
                ]
        else:
            variable_data1 = model.CreateObject(
                OrcFxAPI.ObjectType.BendingStiffness
            )

            variable_data1.Name = 'PO_BS_FloAnnulus'

            variable_data1.IndependentValue = bs_data[
                'PO_BS_Flo_Annulus_Curvature [rad/m]'
            ]
            variable_data1.DependentValue = bs_data[
                'PO_BS_Flo_Annulus_Bend Moment [kN.m]'
            ]

            if data[0]['BR_Presence'] is True:
                variable_data2 = model.CreateObject(
                    OrcFxAPI.ObjectType.BendingStiffness
                )

                variable_data2.Name = 'PO_BS_FloAnnulus&BR'

                variable_data2.IndependentValue = bs_data[
                    'PO_BS_Flo_Annulus&BR_Curvature [rad/m]'
                ]
                variable_data2.DependentValue = bs_data[
                    'PO_BS_Flo_Annulus&BR_Bend Moment [kN.m]'
                ]

    damping = model.CreateObject(
        OrcFxAPI.ObjectType.RayleighDampingCoefficients
    )
    damping.Name = 'Damping1'
    damping.Mode = 'Stiffness Proportional'
    damping.DampingRatio = 5
    damping.Period1 = 8.6


def _line_handle_cvd(model: OrcFxAPI.Model, data: Data):
    # inicial data

    lda_tramo = data[0]['LDA_tramo']
    N_adapter = data[0]['N_adapter']
    BR_Presence = data[0]['BR_Presence']

    # create line handle
    i = 1
    a = 3 + int(N_adapter) + int(lda_tramo) + int(BR_Presence)

    while i < a:
        line_type_handle = model.CreateObject(OrcFxAPI.ObjectType.LineType)

        'Setting geometry and mass...'

        line_type_handle.Name = data[i]['Name_Line_Type']
        line_type_handle.Category = 'General'
        line_type_handle.OD = data[i]['Outer Diameter [m]']
        line_type_handle.ID = data[i]['Inner Diameter [m]']
        line_type_handle.CentreofMassX = 0
        line_type_handle.CentreofMassY = 0
        line_type_handle.BulkModulus = OrcFxAPI.OrcinaInfinity()
        line_type_handle.MassPerUnitLength = data[i]['MassPerUnitLength']

        'Setting limits....'

        line_type_handle.CompressionIsLimited = 'No'
        line_type_handle.AllowableTension = OrcFxAPI.OrcinaDefaultReal()
        if (
            data[i]['Name_Line_Type'] == 'A&R200T'
            or data[i]['Name_Line_Type'] == 'A&R600T'
            or data[i]['Name_Line_Type'] == 'A&R450T'
            or data[i]['Name_Line_Type'] == 'A&R125T'
        ):
            line_type_handle.XMinRadius = OrcFxAPI.OrcinaDefaultReal()
        else:
            line_type_handle.XMinRadius = data[i]['Minimum Bend Radii X [m]']
        line_type_handle.YMinRadius = OrcFxAPI.OrcinaDefaultReal()

        'Setting structure.....'

        line_type_handle.EIx = data[i]['Bending Stiffness X [kN.m2]']
        line_type_handle.EIy = OrcFxAPI.OrcinaDefaultReal()
        line_type_handle.EA = data[i]['Axial Stiffness [kN]']
        line_type_handle.PoissonRatio = 0.3
        line_type_handle.GJ = 70

        'Setting Drag, Lift, Added Mass & Inertia...'

        line_type_handle.Cdx = 1.0
        line_type_handle.Cdy = OrcFxAPI.OrcinaDefaultReal()
        line_type_handle.Cdz = 0.008
        line_type_handle.Cl = 0
        if (
            data[i]['Name_Line_Type'] == 'A&R200T'
            or data[i]['Name_Line_Type'] == 'A&R600T'
            or data[i]['Name_Line_Type'] == 'A&R450T'
            or data[i]['Name_Line_Type'] == 'A&R125T'
        ):
            line_type_handle.NormalDragLiftDiameter = (
                OrcFxAPI.OrcinaDefaultReal()
            )
        else:
            line_type_handle.NormalDragLiftDiameter = data[i][
                'Drag Lift Normal Diameter [m]'
            ]
        line_type_handle.AxialDragLiftDiameter = OrcFxAPI.OrcinaDefaultReal()
        line_type_handle.Cax = 1
        line_type_handle.Cay = OrcFxAPI.OrcinaDefaultReal()
        line_type_handle.Caz = 0
        line_type_handle.Cmx = OrcFxAPI.OrcinaDefaultReal()
        line_type_handle.Cmy = OrcFxAPI.OrcinaDefaultReal()
        line_type_handle.Cmz = OrcFxAPI.OrcinaDefaultReal()

        'Setting Contacts...'

        if (
            data[i]['Name_Line_Type'] == 'A&R200T'
            or data[i]['Name_Line_Type'] == 'A&R600T'
            or data[i]['Name_Line_Type'] == 'A&R450T'
            or data[i]['Name_Line_Type'] == 'A&R125T'
        ):
            line_type_handle.NormalDragLiftDiameter = (
                OrcFxAPI.OrcinaDefaultReal()
            )
        else:
            line_type_handle.OuterContactDiameter = data[i][
                'Contact Diameter [m]'
            ]
        line_type_handle.InnerContactDiameter = OrcFxAPI.OrcinaDefaultReal()
        line_type_handle.ClashStiffness = 0

        'Setting Stress...'

        line_type_handle.StressOD = OrcFxAPI.OrcinaDefaultReal()
        line_type_handle.StressID = OrcFxAPI.OrcinaDefaultReal()
        line_type_handle.AllowableStress = OrcFxAPI.OrcinaDefaultReal()
        line_type_handle.TensileStressLoadingFactor = 1
        line_type_handle.BendingStressLoadingFactor = 1
        line_type_handle.ShearStressLoadingFactor = 1
        line_type_handle.TorsionalStressLoadingFactor = 1

        'Setting Friction...'

        line_type_handle.SeabedNormalFrictionCoefficient = 0.9  # check ET
        line_type_handle.SeabedAxialFrictionCoefficient = 0.35  # check ET

        'Setting structural damping...'

        line_type_handle.RayleighDampingCoefficients = 'Damping1'

        'Drawing'

        if i == 1:
            line_type_handle.PenWidth = 3
            line_type_handle.PenStyle = 'Solid'
            line_type_handle.PenColour = 16711680  # hexa for blue

        elif 'Line&BR' in data[i]['Name_Line_Type']:
            line_type_handle.PenWidth = 3
            line_type_handle.PenStyle = 'Solid'
            line_type_handle.PenColour = 65535  # hexa for yellow

        elif 'Connector' in data[i]['Name_Line_Type']:
            line_type_handle.PenWidth = 3
            line_type_handle.PenStyle = 'Solid'
            line_type_handle.PenColour = 12632256  # hexa for silver

        elif 'Adapter' in data[i]['Name_Line_Type']:
            line_type_handle.PenWidth = 3
            line_type_handle.PenStyle = 'Solid'
            line_type_handle.PenColour = 8388736  # hexa for purple

        elif 'A&R200T' in data[i]['Name_Line_Type']:
            line_type_handle.PenWidth = 3
            line_type_handle.PenStyle = 'Solid'
            line_type_handle.PenColour = 16776960  # hexa for aqua

        i = i + 1


def _vcm_cvd(model: OrcFxAPI.Model, data: Data):
    # Inicial data
    lda_tramo = data[0]['LDA_tramo']
    N_adapter = data[0]['N_adapter']
    BR_Presence = data[0]['BR_Presence']

    'Setting VCM parameters...'
    i = 3 + int(N_adapter) + int(lda_tramo) + int(BR_Presence)

    vcm_6d_buoy = model.CreateObject(OrcFxAPI.ObjectType.Buoy6D)

    vcm_6d_buoy.Name = 'VCM'
    vcm_6d_buoy.BuoyType = 'Lumped Buoy'
    vcm_6d_buoy.Connection = 'Free'
    vcm_6d_buoy.DegreesOfFreedomInStatics = 'All'
    vcm_6d_buoy.DampingRelativeTo = 'Earth'
    # vcm_6d_buoy.DisturbanceVessel = 'none'
    vcm_6d_buoy.LumpedBuoyAddedMassMethod = 'Diagonal values'

    vcm_6d_buoy.InitialX = data[i]['Initial Position X']
    vcm_6d_buoy.InitialY = data[i]['Initial Position Y']
    vcm_6d_buoy.InitialZ = data[i]['Initial Position Z']

    vcm_6d_buoy.InitialRotation1 = data[i]['Initial Attitude X']
    vcm_6d_buoy.InitialRotation2 = data[i]['Initial Attitude Y']
    vcm_6d_buoy.InitialRotation3 = data[i]['Initial Attitude Z']

    'Setting VCM Inertia...'

    vcm_6d_buoy.Mass = data[i]['Mass']
    vcm_6d_buoy.MassMomentOfInertiaX = data[i]['Moments of Inertia X']
    vcm_6d_buoy.MassMomentOfInertiaY = data[i]['Moments of Inertia Y']
    vcm_6d_buoy.MassMomentOfInertiaZ = data[i]['Moments of Inertia Z']
    vcm_6d_buoy.CentreOfMassX = data[i]['Centre of Mass X']
    vcm_6d_buoy.CentreOfMassY = data[i]['Centre of Mass Y']
    vcm_6d_buoy.CentreOfMassZ = data[i]['Centre of Mass Z']

    'Setting vcm geometry properties...'

    vcm_6d_buoy.Volume = data[i]['Volume']
    vcm_6d_buoy.BulkModulus = OrcFxAPI.OrcinaInfinity()
    vcm_6d_buoy.Height = data[i]['Height']
    vcm_6d_buoy.MassMomentOfInertiaZ = data[i]['Moments of Inertia Z']
    vcm_6d_buoy.CentreOfVolumeX = data[i]['Centre Of Volume X']
    vcm_6d_buoy.CentreOfVolumeY = data[i]['Centre Of Volume Y']
    vcm_6d_buoy.CentreOfVolumeZ = data[i]['Centre Of Volume Z']

    'Setting vcm translation properties...'

    vcm_6d_buoy.UnitDampingForceX = 0
    vcm_6d_buoy.UnitDampingForceY = 0
    vcm_6d_buoy.UnitDampingForceZ = 0

    vcm_6d_buoy.DragAreaX = 0
    vcm_6d_buoy.DragAreaY = 0
    vcm_6d_buoy.DragAreaZ = 0

    vcm_6d_buoy.DragForceCoefficientX = 0
    vcm_6d_buoy.DragForceCoefficientY = 0
    vcm_6d_buoy.DragForceCoefficientZ = 0

    vcm_6d_buoy.HydrodynamicMassX = OrcFxAPI.OrcinaDefaultReal()
    vcm_6d_buoy.HydrodynamicMassY = OrcFxAPI.OrcinaDefaultReal()
    vcm_6d_buoy.HydrodynamicMassZ = OrcFxAPI.OrcinaDefaultReal()

    vcm_6d_buoy.AddedMassCoefficientX = 0
    vcm_6d_buoy.AddedMassCoefficientY = 0
    vcm_6d_buoy.AddedMassCoefficientZ = 0

    vcm_6d_buoy.FluidAccelerationForceCoefficientX = (
        OrcFxAPI.OrcinaDefaultReal()
    )
    vcm_6d_buoy.FluidAccelerationForceCoefficientY = (
        OrcFxAPI.OrcinaDefaultReal()
    )
    vcm_6d_buoy.FluidAccelerationForceCoefficientZ = (
        OrcFxAPI.OrcinaDefaultReal()
    )

    'Setting vcm rotational properties...'

    vcm_6d_buoy.UnitDampingMomentX = 0
    vcm_6d_buoy.UnitDampingMomentY = 0
    vcm_6d_buoy.UnitDampingMomentZ = 0

    vcm_6d_buoy.DragAreaMomentX = 0
    vcm_6d_buoy.DragAreaMomentY = 0
    vcm_6d_buoy.DragAreaMomentZ = 0

    vcm_6d_buoy.DragMomentCoefficientX = 0
    vcm_6d_buoy.DragMomentCoefficientY = 0
    vcm_6d_buoy.DragMomentCoefficientZ = 0

    vcm_6d_buoy.HydrodynamicInertiaX = 0
    vcm_6d_buoy.HydrodynamicInertiaY = 0
    vcm_6d_buoy.HydrodynamicInertiaZ = 0

    vcm_6d_buoy.AddedInertiaCoefficientX = 0
    vcm_6d_buoy.AddedInertiaCoefficientY = 0
    vcm_6d_buoy.AddedInertiaCoefficientZ = 0

    'Setting vcm slam properties'

    vcm_6d_buoy.LumpedBuoySlamArea = 0
    vcm_6d_buoy.LumpedBuoyCs = 0
    vcm_6d_buoy.LumpedBuoyCe = 0

    'Setting vcm contact properties'

    vcm_6d_buoy.SeabedFrictionCoefficient = 0
    vcm_6d_buoy.TotalContactArea = OrcFxAPI.OrcinaDefaultReal()

    'Setting vcm drawing properties'

    vcm_6d_buoy.PenWidth = 3
    vcm_6d_buoy.PenStyle = 'Solid'
    vcm_6d_buoy.PenColour = 255

    vcm_6d_buoy.VertexX = data[i]['Vertex_X']
    vcm_6d_buoy.VertexY = data[i]['Vertex_Y']
    vcm_6d_buoy.VertexZ = data[i]['Vertex_Z']

    vcm_6d_buoy.EdgeFrom = data[i]['EdgeFrom']
    vcm_6d_buoy.EdgeTo = data[i]['EdgeTo']

    # workaround
    edgeto_len = len(data[i]['EdgeTo'])
    # workaround
    vcm_6d_buoy.EdgeDiameter = [OrcFxAPI.OrcinaDefaultReal()] * edgeto_len

    'Setting  shapes parameteres'

    shape_vcm = model.CreateObject(OrcFxAPI.ObjectType.Shape)

    shape_vcm.name = 'CG'
    shape_vcm.ShapeType = 'Elastic Solid'
    shape_vcm.Shape = 'Cylinder'
    shape_vcm.Connection = 'VCM'

    'Setting shape geometry...'

    shape_vcm.name = 'CG'
    shape_vcm.ShapeType = 'Elastic Solid'
    shape_vcm.Shape = 'Cylinder'
    shape_vcm.Connection = 'VCM'

    shape_vcm.OriginX = data[i]['Origin_SHAPES_X']
    shape_vcm.OriginY = data[i]['Origin_SHAPES_Y']
    shape_vcm.OriginZ = data[i]['Origin_SHAPES_Z']

    shape_vcm.azimuth = 90
    shape_vcm.declination = 90
    shape_vcm.length = 0.01
    shape_vcm.outerdiameter = 0.05
    shape_vcm.innerdiameter = 0

    'Setting shape stiffness and damping...'

    shape_vcm.normalstiffness = 100
    shape_vcm.shearstiffness = OrcFxAPI.OrcinaDefaultReal()

    'Setting shape drawing...'

    shape_vcm.OutsidePenWidth = 2
    shape_vcm.OutsidePenStyle = 'Solid'
    shape_vcm.OutsidePenColour = 65280  # hexa for green

    shape_vcm.InsidePenWidth = 3
    shape_vcm.InsidePenStyle = 'Solid'
    shape_vcm.InsidePenColour = 65280  # hexa for green

    shape_vcm.NumberOfLines = 50

    'Setting Lift Point parameters...'

    lift_vcm = model.CreateObject(OrcFxAPI.ObjectType.Shape)

    lift_vcm.name = 'LiftPoint'
    lift_vcm.ShapeType = 'Elastic Solid'
    lift_vcm.Shape = 'Cylinder'
    lift_vcm.Connection = 'VCM'

    'Setting shape geometry...'

    lift_vcm.OriginX = data[i]['Origin_LIFT_X']
    lift_vcm.OriginY = data[i]['Origin_LIFT_Y']
    lift_vcm.OriginZ = data[i]['Origin_LIFT_Z']

    lift_vcm.azimuth = 90
    lift_vcm.declination = 90
    lift_vcm.length = 0.01
    lift_vcm.outerdiameter = 0.05
    lift_vcm.innerdiameter = 0

    'Setting shape stiffness and damping...'

    lift_vcm.normalstiffness = 100
    lift_vcm.shearstiffness = OrcFxAPI.OrcinaDefaultReal()

    'Setting shape drawing...'

    lift_vcm.OutsidePenWidth = 2
    lift_vcm.OutsidePenStyle = 'Solid'
    lift_vcm.OutsidePenColour = 65280  # hexa for green

    lift_vcm.InsidePenWidth = 3
    lift_vcm.InsidePenStyle = 'Solid'
    lift_vcm.InsidePenColour = 65280  # hexa for green

    lift_vcm.NumberOfLines = 50


def _clump_types_cvd(model: OrcFxAPI.Model, data: Data):
    # Inicial Data
    n_clumps = data[0]['N_clumps']

    N_clumps = int(n_clumps)

    i = -2 - N_clumps

    while i < -2:
        clump_types_handle = model.CreateObject(OrcFxAPI.ObjectType.ClumpType)

        clump_types_handle.Name = data[i]['Name_clump']

        print('Now creating...', data[i]['Name_clump'])

        clump_types_handle.Mass = data[i]['Mass_clump']
        clump_types_handle.Volume = data[i]['Volume_clump']
        clump_types_handle.Height = data[i]['Height_clump']
        clump_types_handle.Offset = 0
        clump_types_handle.AlignWith = 'Global Axes'
        clump_types_handle.DragAreaX = data[i]['Drag_Area_X_clump']
        if data[i]['Name_clump'] == 'DeadWeight':
            clump_types_handle.DragAreaY = OrcFxAPI.OrcinaDefaultReal()
        else:
            clump_types_handle.DragAreaY = data[i]['Drag_Area_Y_clump']
        clump_types_handle.DragAreaZ = data[i]['Drag_Area_Z_clump']
        clump_types_handle.CdX = data[i]['Cd_X_clump']
        clump_types_handle.CdY = OrcFxAPI.OrcinaDefaultReal()
        clump_types_handle.CdZ = data[i]['Cd_Z_clump']
        clump_types_handle.CaX = data[i]['Ca_X_clump']
        clump_types_handle.CaY = OrcFxAPI.OrcinaDefaultReal()
        clump_types_handle.CaZ = data[i]['Ca_Z_clump']

        clump_types_handle.PenColour = 16711935
        clump_types_handle.PenWidth = 10
        clump_types_handle.PenStyle = 'Solid'

        i = i + 1


def _line_cvd(model: OrcFxAPI.Model, data: Data):
    # Inicial Data
    cvd_type = data[0]['CVD_Type']
    lda_tramo = data[0]['LDA_tramo']
    n_clumps = data[0]['N_clumps']
    N_adapter = data[0]['N_adapter']
    BR_Presence = data[0]['BR_Presence']

    if cvd_type == 'CVD2a':
        CVD2 = True
    elif cvd_type == 'CVD1a':
        CVD2 = False  # type: ignore
    else:
        raise ValueError('CVD Type not recognized')

    N_clumps = int(n_clumps)

    'Setting Lines parameters...'

    i = 4 + int(N_adapter) + int(lda_tramo) + int(BR_Presence)

    line_handle = model.CreateObject(OrcFxAPI.ObjectType.Line)

    line_handle.name = data[i]['Name_line']
    print('Now creating...', data[i]['Name_line'])
    line_handle.IncludeTorsion = 'No'
    line_handle.TopEnd = 'End A'
    line_handle.PyModel = '(none)'

    'Setting fluid loads parameters...'

    line_handle.DragFormulation = 'Standard'

    'Setting VIV parameters... No VIV'

    line_handle.StaticsVIV = 'None'
    line_handle.DynamicsVIV = 'None'

    'Setting Connections...'

    line_handle.EndAConnection = data[i]['Connection_A']
    line_handle.EndBConnection = data[i]['Connection_B']

    line_handle.EndAX = data[i]['Connection_A_X']
    line_handle.EndAY = data[i]['Connection_A_Y']
    line_handle.EndAZ = data[i]['Connection_A_Z']
    line_handle.EndAAzimuth = data[i]['Connection_A_Azm']
    line_handle.EndADeclination = data[i]['Connection_A_Dec']
    line_handle.EndAGamma = data[i]['Connection_A_Gamma']
    line_handle.EndAReleaseStage = OrcFxAPI.OrcinaDefaultWord

    line_handle.EndBX = data[i]['Connection_B_X']
    line_handle.EndBY = data[i]['Connection_B_Y']
    line_handle.EndBZ = data[i]['Connection_B_Z']
    line_handle.EndBAzimuth = data[i]['Connection_B_Azm']
    line_handle.EndBDeclination = data[i]['Connection_B_Dec']
    line_handle.EndBGamma = data[i]['Connection_B_Gamma']
    line_handle.EndBReleaseStage = OrcFxAPI.OrcinaDefaultWord

    'Setting connection stiffness...'

    if CVD2 is True:
        line_handle.EndAxBendingStiffness = OrcFxAPI.OrcinaInfinity()
        line_handle.EndAyBendingStiffness = OrcFxAPI.OrcinaDefaultReal()

    if CVD2 is False:
        line_handle.EndBxBendingStiffness = OrcFxAPI.OrcinaInfinity()
        line_handle.EndByBendingStiffness = OrcFxAPI.OrcinaDefaultReal()

    'Setting Structure Sections...'

    s = 0
    j = 5 + int(lda_tramo) + int(N_adapter) + int(BR_Presence)
    nsec = 7 + int(lda_tramo)
    a = j + nsec

    line_handle.NumberOfSections = nsec
    while s < nsec:
        while j < a:
            print(data[j]['Line_Type'])
            line_handle.LineType[s] = data[j]['Line_Type']
            line_handle.Length[s] = data[j]['Length']
            line_handle.TargetSegmentLength[s] = data[j]['TargetSegmentLength']
            j = j + 1
            break
        s = s + 1

    'Setting content parameters ...'

    line_handle.ContentsMethod = 'Uniform'
    line_handle.IncludeAxialContentsInertia = 'Yes'
    line_handle.ContentsDensity = data[a]['Contents_Density']
    line_handle.ContentsPressureRefZ = OrcFxAPI.OrcinaDefaultReal()
    line_handle.ContentsPressure = 0
    line_handle.ContentsFlowRate = 0

    'Setting statics parameters...'

    line_handle.IncludedInStatics = 'Yes'
    line_handle.StaticsStep1 = 'Analytic catenary'
    line_handle.StaticsStep2 = 'None'
    line_handle.StaticsSeabedFrictionPolicy = 'None'

    'Setting drawing parameters...'

    line_handle.DrawNodesAsDiscs = 'Yes'

    'Setting Atttachments When Line Section < WD...'

    if data[0]['LDA_tramo'] is True:
        line_handle.NumberofAttachments = N_clumps - 1
        k = -2 - N_clumps
        a = -2
        x = 0
        while k < a:
            if k != -4:
                line_handle.AttachmentType[x] = data[k]['Name_clump']
                line_handle.AttachmentzRelativeTo[x] = 'End B'
                line_handle.Attachmentz[x] = data[0]['LS_Length']
                x += 1
            k += 1


def _vcm_3d_buoys(model: OrcFxAPI.Model, data: Data):
    # Inicial Data
    cvd_type = data[0]['CVD_Type']
    n_clumps = data[0]['N_clumps']

    if cvd_type == 'CVD2a':
        CVD2 = True
    elif cvd_type == 'CVD1a':
        CVD2 = False  # type: ignore
    else:
        raise ValueError('CVD Type not recognized')

    N_clumps = int(n_clumps)

    'Setting vcm 3d buoy parameter....'
    if CVD2 is True:
        i = -15 - N_clumps
        k = i + 5
    elif CVD2 is False:
        i = -10 - N_clumps
        k = i + 3
    else:
        raise ValueError('CVD Type not recognized')

    while i < k:
        vcm_3d_buoy = model.CreateObject(OrcFxAPI.ObjectType.Buoy3D)

        vcm_3d_buoy.Name = data[i]['Name_buoy']

        print('Now creating...', data[i]['Name_buoy'])
        vcm_3d_buoy.IncludedInStatics = 'Yes'
        vcm_3d_buoy.InitialX = data[i]['InitialPositionX']
        vcm_3d_buoy.InitialY = data[i]['InitialPositionY']
        vcm_3d_buoy.InitialZ = data[i]['InitialPositionZ']

        'Setting vcm 3d properties....'

        if data[i]['Name_buoy'] == 'HumpbackSlingBuoy':
            vcm_3d_buoy.Mass = 0.01
            vcm_3d_buoy.Volume = 0.01

        elif data[i]['Name_buoy'] == 'HumpbackWinchBuoy':
            vcm_3d_buoy.Mass = 0.01
            vcm_3d_buoy.Volume = 0.01

        else:
            vcm_3d_buoy.Mass = data[i]['Mass']
            vcm_3d_buoy.Volume = data[i]['Volume']

        vcm_3d_buoy.BulkModulus = OrcFxAPI.OrcinaInfinity()
        vcm_3d_buoy.Height = data[i]['Height']
        vcm_3d_buoy.SeabedFrictionCoefficient = 0
        vcm_3d_buoy.ContactArea = OrcFxAPI.OrcinaDefaultReal()

        vcm_3d_buoy.DragAreaX = data[i]['Drag_Area_X']
        vcm_3d_buoy.DragAreaY = data[i]['Drag_Area_Y']
        vcm_3d_buoy.DragAreaZ = data[i]['Drag_Area_Z']
        vcm_3d_buoy.CdX = data[i]['Cd_X']
        vcm_3d_buoy.CdY = data[i]['Cd_Y']
        vcm_3d_buoy.CdZ = data[i]['Cd_Z']
        vcm_3d_buoy.CaX = data[i]['Ca_X']
        vcm_3d_buoy.CaY = data[i]['Ca_Y']
        vcm_3d_buoy.CaZ = data[i]['Ca_Z']

        'Setting vcm drawing properties...'

        vcm_3d_buoy.PenWidth = 4
        vcm_3d_buoy.PenStyle = 'Solid'
        vcm_3d_buoy.PenColour = 16711680  # hexa for blue

        i = i + 1


def _winch_cvd(model: OrcFxAPI.Model, data: Data):
    # Inicial Data
    cvd_type = data[0]['CVD_Type']
    n_clumps = data[0]['N_clumps']

    if cvd_type == 'CVD2a':
        CVD2 = True
    elif cvd_type == 'CVD1a':
        CVD2 = False  # type: ignore
    else:
        raise ValueError('CVD Type not recognized')

    N_clumps = int(n_clumps)
    n = -N_clumps - 3

    winch_handle = model.CreateObject(OrcFxAPI.ObjectType.Winch)

    winch_handle.Name = data[n]['Name_winch']

    print('Now creating...', data[n]['Name_winch'])

    winch_handle.WinchType = 'Simple'
    winch_handle.Connection[0] = data[n]['WinchType_Connection1']
    winch_handle.ConnectionX[0] = data[n]['Connection_X_Fixed']
    winch_handle.ConnectionY[0] = data[n]['Connection_Y_Fixed']
    winch_handle.ConnectionZ[0] = data[n]['Connection_Z_Fixed']

    winch_handle.Connection[1] = data[n]['WinchType_Connection2']
    if CVD2 is True:
        winch_handle.ConnectionX[1] = data[n]['Connection_X']
        winch_handle.ConnectionY[1] = data[n]['Connection_Y']
    winch_handle.ConnectionZ[1] = data[n]['Connection_Z']

    winch_handle.Stiffness = data[n]['Stiffness']
    winch_handle.Damping = data[n]['Damping']

    winch_handle.ReleaseStage = OrcFxAPI.OrcinaDefaultWord
    winch_handle.WinchControlType = 'By stage'

    winch_handle.StageMode[0] = 'Specified Length'
    winch_handle.StageMode[1] = 'Specified Payout'
    winch_handle.StageMode[2] = 'Specified Payout'
    winch_handle.StageMode[3] = 'Specified Payout'

    winch_handle.StageValue[0] = 50
    winch_handle.StageValue[1] = 0

    if CVD2 is True:
        winch_handle.StageValue[2] = -0.5
    elif CVD2 is False:
        winch_handle.StageValue[2] = data[n]['StageMode_Specified_Payout3']

    winch_handle.StageValue[3] = 0


def _links_cvd(model: OrcFxAPI.Model, data: Data):
    # Inicial Data
    cvd_type = data[0]['CVD_Type']
    n_clumps = data[0]['N_clumps']

    if cvd_type == 'CVD2a':
        CVD2 = True
    elif cvd_type == 'CVD1a':
        CVD2 = False  # type: ignore
    else:
        raise ValueError('CVD Type not recognized')

    N_clumps = int(n_clumps)

    'Setting vcm links parameters...'

    n = -3 - N_clumps

    if CVD2 is True:
        k = n - 7
    elif CVD2 is False:
        k = n - 4
    else:
        raise ValueError('CVD Type not recognized')

    while k < n:
        links_handle = model.CreateObject(OrcFxAPI.ObjectType.Link)

        links_handle.Name = data[k]['Name_link']

        print('Now creating...', data[k]['Name_link'])

        links_handle.LinkType = 'Tether'

        links_handle.EndAConnection = data[k]['Connection_Name_EndA']
        if not (CVD2 is True and (n - k == 3 or n - k == 4)):
            links_handle.EndAX = data[k]['Connection_X_EndA']
            links_handle.EndAY = data[k]['Connection_Y_EndA']
        links_handle.EndAZ = data[k]['Connection_Z_EndA']
        links_handle.EndBConnection = data[k]['Connection_Name_EndB']
        links_handle.EndBX = data[k]['Connection_X_EndB']
        links_handle.EndBY = data[k]['Connection_Y_EndB']
        links_handle.EndBZ = data[k]['Connection_Z_EndB']

        'Setting vcm links release...'

        links_handle.ReleaseStage = OrcFxAPI.OrcinaDefaultWord

        'Setting vcm links properties...'

        links_handle.UnstretchedLength = data[k]['UnstretchedLength']
        links_handle.Stiffness = data[k]['Stiffness']

        'Setting vcm links drawing...'

        links_handle.PenWidth = 2
        links_handle.PenStyle = 'Solid'
        links_handle.PenColour = 65280  # hexa for lime
        k = k + 1


def _add_additional_features(model: OrcFxAPI.Model, workbook_path: str):
    # We don't want to compromise model creation if something here fails
    # However, we do want to log the error

    error_message = ''
    try:
        print('##### Trying to create Tags..... #####')
        create_tags(model=model, workbook_path=workbook_path)
    except Exception as e:
        error_message += str(e)

    try:
        print('##### Trying to embed Post Calculation Actions..... #####')
        embed_post_calculation_actions(model=model)
    except Exception as e:
        error_message += str(e)

    if error_message != '':
        print('##### Errors were found. Writing error file..... #####')
        _write_error_file(
            working_folder=os.path.dirname(workbook_path), content=error_message
        )


def get_json_data(working_folder: str) -> Tuple[Data, BSData]:
    data: Union[Data, None] = None
    for file_1 in glob.glob(working_folder + '\\' + '*.json'):
        if file_1.endswith('BSPP.json'):
            pass
        else:
            with open(file_1, 'r') as f:
                data = json.load(f)

    if data is None:
        raise Exception('Data JSON not found')

    bs_data: Union[BSData, None] = None
    for file_2 in glob.glob(working_folder + '\\' + '*BSPP.json'):
        with open(file_2, 'r') as d:
            bs_data = json.load(d)

    if bs_data is None:
        raise Exception('BS Data JSON not found')

    return data, bs_data


def _write_error_file(working_folder: str, content: str):
    error_filepath = working_folder + '\\' + 'error.txt'
    with open(error_filepath, 'w') as file:
        file.write(content)


def _LicenseNotFoundHandler(action: OrcFxAPI.LicenceReconnectionAction):
    global licenceRetryAttempts
    licenceRetryAttempts = 0
    if (
        action == OrcFxAPI.lrBegin
    ):  # first call from the API, set initial retry count.
        print('licence fail, first retry attempt')
        time.sleep(10)  # wait a bit
        licenceRetryAttempts = 1
        return True  # Signal we want to keep retrying
    elif (
        action == OrcFxAPI.lrContinue
    ):  # subsequent retry calls land here. Choose to continue retrying or give up
        if licenceRetryAttempts > 500:
            print('Given up trying to get the licence.')
            # Stop retrying, an error will now be raised by the API.
            return False
        else:
            print('licence fail, retry attempt %s' % licenceRetryAttempts)
            time.sleep(10)  # wait a bit
            licenceRetryAttempts += 1
            return True
    # this action occurs after retry attempts are stopped (successfully or not). Opportunity to reset any relevant data
    elif action == OrcFxAPI.lrEnd:
        return False


def _create_base_model_from_workbook_VBA():
    workbook_path = sys.argv[1]

    working_folder = os.path.dirname(workbook_path)

    try:
        print('##### Creating CVD model.... #####')

        print('##### Located your working folder..... #####', working_folder)

        print('##### Registering Orcaflex license not found handler..... #####')
        OrcFxAPI.RegisterLicenceNotFoundHandler(
            _LicenseNotFoundHandler  # type: ignore
        )

        print('##### Getting data from JSONs..... #####')
        json_data = get_json_data(working_folder)
        data, bs_data = json_data[0], json_data[1]

        print('##### Creating model..... #####')
        model = create_base_model(data, bs_data, workbook_path)

        print('##### Saving model..... #####')
        OrcaFlex_Filename = data[-1]['CVD_Orcaflex_Filename']
        model.SaveData(  # type: ignore
            filename=working_folder + '\\' + OrcaFlex_Filename + '.dat'
        )

        print('Model', OrcaFlex_Filename, 'saved')
        print('Process Finished')

    except Exception:
        # This is an unexpected error.
        # Traceback has more information
        # See: https://stackoverflow.com/questions/3702675/catch-and-print-full-python-exception-traceback-without-halting-exiting-the-prog
        _write_error_file(
            working_folder=working_folder, content=traceback.format_exc()
        )
        print('An error occurred. Check error.txt file for more information')


if __name__ == '__main__':
    _create_base_model_from_workbook_VBA()
