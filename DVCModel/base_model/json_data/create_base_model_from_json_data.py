# type: ignore
# -*- coding: utf-8 -*-

"""
Version
=======
1.0.0, September, 2022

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

"""

# External imports
import OrcFxAPI  # type: ignore
import pandas as pd
import logging

# Internal imports
from .JSONData import JSONData, Data, BSData
from ...utils import register_license_not_found_handler


logger = logging.getLogger(__name__)


def _is_CVD2(data: Data):
    return len(data) > 24


def create_base_model_from_json_data(json_data: JSONData) -> OrcFxAPI.Model:
    logger.info('Registering license not found handler...')
    register_license_not_found_handler(
        max_retries=50,
        seconds_between_retries=10,
    )

    data, bs_data = json_data['data'], json_data['bs_data']

    model = OrcFxAPI.Model()

    general_cvd(model, bs_data)
    environment_cvd(model, data)
    variable_data_cvd(model, bs_data)
    vcm_cvd(model, data)
    line_handle_cvd(model, data)
    line_cvd(model, data)
    vcm_3d_buoys(model, data)
    winch_cvd(model, data)
    links_cvd(model, data)
    clumps_cvd(model)

    CVD2 = _is_CVD2(data)
    if CVD2:
        # connection buoys fix
        for obj in model.objects:
            if obj.name == 'HumpbackWinchBuoy':
                obj.CharacteristicForce = 0.5
                obj.CharacteristicLength = 0.5
            elif obj.name == 'HumpbackSlingBuoy':
                obj.CharacteristicForce = 0.5
                obj.CharacteristicLength = 0.5
            else:
                pass

    return model


def general_cvd(model: OrcFxAPI.Model, bs_data: BSData):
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


def environment_cvd(model: OrcFxAPI.Model, data: Data):
    "Setting environment..."

    CVD2 = _is_CVD2(data)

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

    if CVD2:
        seabedprofile = data[26:]

        df_seabed = pd.DataFrame(seabedprofile)

        df_helper_1 = df_seabed[df_seabed.columns[1:7]]

        df_helper_1 = df_helper_1.values.tolist()  # type: ignore

        df_helper_1 = df_helper_1[0]

        # user input
        model.environment.SeabedProfileDistanceFromSeabedOrigin = df_helper_1

        df_helper_2 = df_seabed[df_seabed.columns[7:13]]

        df_helper_2 = df_helper_2.values.tolist()  # type: ignore

        df_helper_2 = df_helper_2[0]

        model.environment.SeabedProfileZ = df_helper_2

    if not CVD2:
        seabedprofile = data[21:]

        df_seabed = pd.DataFrame(seabedprofile)

        df_helper_1 = df_seabed[df_seabed.columns[1:7]]

        df_helper_1 = df_helper_1.values.tolist()  # type: ignore

        df_helper_X = df_helper_1[0]

        # user input
        model.environment.SeabedProfileDistanceFromSeabedOrigin = df_helper_X

        df_helper_2 = df_seabed[df_seabed.columns[7:13]]

        df_helper_2 = df_helper_2.values.tolist()  # type: ignore

        df_helper_Z = df_helper_2[0]

        model.environment.SeabedProfileZ = df_helper_Z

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


def variable_data_cvd(model: OrcFxAPI.Model, bs_data: BSData):
    # create variable data

    line_type = bs_data['Line Type']

    if line_type == 'Umbilical (UEH)':
        variable_data = model.CreateObject(OrcFxAPI.otBendingStiffness)

        variable_data.Name = 'UEH_Datasheet&BR'

        variable_data.IndependentValue = bs_data['Curvature [rad/m]']
        variable_data.DependentValue = bs_data['Bending Moment [kN.m]']

    if line_type == 'Annulus Line (AN)':
        variable_data1 = model.CreateObject(OrcFxAPI.otBendingStiffness)

        variable_data1.Name = 'AN_BS_DryBore'

        variable_data1.IndependentValue = bs_data[
            'AN_BS_Dry_Bore_Curvature [rad/m]'
        ]
        variable_data1.DependentValue = bs_data[
            'AN_BS_Dry_Bore_Bend Moment [kN.m]'
        ]

        variable_data2 = model.CreateObject(OrcFxAPI.otBendingStiffness)

        variable_data2.Name = 'AN_BS_DryBore&BR'

        variable_data2.IndependentValue = bs_data[
            'AN_BS_Dry_Bore&BR_Curvature [rad/m]'
        ]
        variable_data2.DependentValue = bs_data[
            'AN_BS_Dry_Bore&BR_Bend Moment [kN.m]'
        ]

        variable_data3 = model.CreateObject(OrcFxAPI.otBendingStiffness)

        variable_data3.Name = 'AN_BS_FloBore'

        variable_data3.IndependentValue = bs_data[
            'AN_BS_Flo_Bore_Curvature [rad/m]'
        ]
        variable_data3.DependentValue = bs_data[
            'AN_BS_Flo_Bore_Bend Moment [kN.m]'
        ]

        variable_data4 = model.CreateObject(OrcFxAPI.otBendingStiffness)

        variable_data4.Name = 'AN_BS_FloBore&BR'

        variable_data4.IndependentValue = bs_data[
            'AN_BS_Flo_Bore&BR_Curvature [rad/m]'
        ]
        variable_data4.DependentValue = bs_data[
            'AN_BS_Flo_Bore&BR_Bend Moment [kN.m]'
        ]

    if line_type == 'Production Line (PO)':
        variable_data1 = model.CreateObject(OrcFxAPI.otBendingStiffness)

        variable_data1.Name = 'PO_BS_DryBore'

        variable_data1.IndependentValue = bs_data[
            'PO_BS_Dry_Bore_Curvature [rad/m]'
        ]
        variable_data1.DependentValue = bs_data[
            'PO_BS_Dry_Bore_Bend Moment [kN.m]'
        ]

        variable_data2 = model.CreateObject(OrcFxAPI.otBendingStiffness)

        variable_data2.Name = 'PO_BS_DryBore&BR'

        variable_data2.IndependentValue = bs_data[
            'PO_BS_Dry_Bore&BR_Curvature [rad/m]'
        ]
        variable_data2.DependentValue = bs_data[
            'PO_BS_Dry_Bore&BR_Bend Moment [kN.m]'
        ]

        variable_data3 = model.CreateObject(OrcFxAPI.otBendingStiffness)

        variable_data3.Name = 'PO_BS_FloBore'

        variable_data3.IndependentValue = bs_data[
            'PO_BS_Flo_Bore_Curvature [rad/m]'
        ]
        variable_data3.DependentValue = bs_data[
            'PO_BS_Flo_Bore_Bend Moment [kN.m]'
        ]

        variable_data4 = model.CreateObject(OrcFxAPI.otBendingStiffness)

        variable_data4.Name = 'PO_BS_FloBore&BR'

        variable_data4.IndependentValue = bs_data[
            'PO_BS_Flo_Bore&BR_Curvature [rad/m]'
        ]
        variable_data4.DependentValue = bs_data[
            'PO_BS_Flo_Bore&BR_Bend Moment [kN.m]'
        ]

    damping = model.CreateObject(OrcFxAPI.otRayleighDampingCoefficients)
    damping.Name = 'Damping1'
    damping.Mode = 'Stiffness Proportional'
    damping.DampingRatio = 5
    damping.Period1 = 8.6


def line_handle_cvd(model: OrcFxAPI.Model, data: Data):
    # create line handle
    i = 0
    while i < 3:
        line_type_handle = model.CreateObject(OrcFxAPI.otLineType)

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
        line_type_handle.NormalDragLiftDiameter = data[i][
            'Drag Lift Normal Diameter [m]'
        ]
        line_type_handle.AxialDragLiftDiameter = data[i][
            'Drag Lift Normal Diameter [m]'
        ]
        line_type_handle.Cax = 1
        line_type_handle.Cay = OrcFxAPI.OrcinaDefaultReal()
        line_type_handle.Caz = 0
        line_type_handle.Cmx = OrcFxAPI.OrcinaDefaultReal()
        line_type_handle.Cmy = OrcFxAPI.OrcinaDefaultReal()
        line_type_handle.Cmz = OrcFxAPI.OrcinaDefaultReal()

        'Setting Contacts...'

        line_type_handle.OuterContactDiameter = OrcFxAPI.OrcinaDefaultReal()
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

        if i == 0:
            line_type_handle.PenWidth = 3
            line_type_handle.PenStyle = 'Solid'
            line_type_handle.PenColour = 16711680  # hexa for blue

        elif i == 1:
            line_type_handle.PenWidth = 3
            line_type_handle.PenStyle = 'Solid'
            line_type_handle.PenColour = 65535  # hexa for yellow

        elif i == 2:
            line_type_handle.PenWidth = 3
            line_type_handle.PenStyle = 'Solid'
            line_type_handle.PenColour = 12632256  # hexa for silver

        i = i + 1


def vcm_cvd(model: OrcFxAPI.Model, data: Data):
    "Setting VCM parameters..."

    vcm_6d_buoy = model.CreateObject(OrcFxAPI.ot6DBuoy)

    vcm_6d_buoy.Name = 'VCM'
    vcm_6d_buoy.BuoyType = 'Lumped Buoy'
    vcm_6d_buoy.Connection = 'Free'
    vcm_6d_buoy.DegreesOfFreedomInStatics = 'All'
    vcm_6d_buoy.DampingRelativeTo = 'Earth'
    # vcm_6d_buoy.DisturbanceVessel = 'none'
    vcm_6d_buoy.LumpedBuoyAddedMassMethod = 'Diagonal values'

    vcm_6d_buoy.InitialX = data[3]['Initial Position X']
    vcm_6d_buoy.InitialY = data[3]['Initial Position Y']
    vcm_6d_buoy.InitialZ = data[3]['Initial Position Z']

    vcm_6d_buoy.InitialRotation1 = data[3]['Initial Attitude X']
    vcm_6d_buoy.InitialRotation2 = data[3]['Initial Attitude Y']
    vcm_6d_buoy.InitialRotation3 = data[3]['Initial Attitude Z']

    'Setting VCM Inertia...'

    vcm_6d_buoy.Mass = data[3]['Mass']
    vcm_6d_buoy.MassMomentOfInertiaX = data[3]['Moments of Inertia X']
    vcm_6d_buoy.MassMomentOfInertiaY = data[3]['Moments of Inertia Y']
    vcm_6d_buoy.MassMomentOfInertiaZ = data[3]['Moments of Inertia Z']
    vcm_6d_buoy.CentreOfMassX = data[3]['Centre of Mass X']
    vcm_6d_buoy.CentreOfMassY = data[3]['Centre of Mass Y']
    vcm_6d_buoy.CentreOfMassZ = data[3]['Centre of Mass Z']

    'Setting vcm geometry properties...'

    vcm_6d_buoy.Volume = data[3]['Volume']
    vcm_6d_buoy.BulkModulus = OrcFxAPI.OrcinaInfinity()
    vcm_6d_buoy.Height = data[3]['Height']
    vcm_6d_buoy.MassMomentOfInertiaZ = data[3]['Moments of Inertia Z']
    vcm_6d_buoy.CentreOfVolumeX = data[3]['Centre Of Volume X']
    vcm_6d_buoy.CentreOfVolumeY = data[3]['Centre Of Volume Y']
    vcm_6d_buoy.CentreOfVolumeZ = data[3]['Centre Of Volume Z']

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

    vcm_6d_buoy.VertexX = data[3]['Vertex_X']
    vcm_6d_buoy.VertexY = data[3]['Vertex_Y']
    vcm_6d_buoy.VertexZ = data[3]['Vertex_Z']

    vcm_6d_buoy.EdgeFrom = data[3]['EdgeFrom']
    vcm_6d_buoy.EdgeTo = data[3]['EdgeTo']

    # workaround
    edgeto_len = len(data[3]['EdgeTo'])
    # workaround
    vcm_6d_buoy.EdgeDiameter = [OrcFxAPI.OrcinaDefaultReal()] * edgeto_len

    'Setting  shapes parameteres'

    shape_vcm = model.CreateObject(OrcFxAPI.otShape)

    shape_vcm.name = 'CG'
    shape_vcm.ShapeType = 'Elastic Solid'
    shape_vcm.Shape = 'Cylinder'
    shape_vcm.Connection = 'VCM'

    'Setting shape geometry...'

    shape_vcm.name = 'CG'
    shape_vcm.ShapeType = 'Elastic Solid'
    shape_vcm.Shape = 'Cylinder'
    shape_vcm.Connection = 'VCM'

    shape_vcm.OriginX = data[3]['Origin_SHAPES_X']
    shape_vcm.OriginY = data[3]['Origin_SHAPES_Y']
    shape_vcm.OriginZ = data[3]['Origin_SHAPES_Z']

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

    lift_vcm = model.CreateObject(OrcFxAPI.otShape)

    lift_vcm.name = 'LiftPoint'
    lift_vcm.ShapeType = 'Elastic Solid'
    lift_vcm.Shape = 'Cylinder'
    lift_vcm.Connection = 'VCM'

    'Setting shape geometry...'

    lift_vcm.OriginX = data[3]['Origin_LIFT_X']
    lift_vcm.OriginY = data[3]['Origin_LIFT_Y']
    lift_vcm.OriginZ = data[3]['Origin_LIFT_Z']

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


def line_cvd(model: OrcFxAPI.Model, data: Data):
    "Setting Lines parameters..."

    CVD2 = _is_CVD2(data)

    line_handle = model.CreateObject(OrcFxAPI.otLine)

    line_handle.name = data[4]['Name_line']
    logger.debug('Now creating...', data[4]['Name_line'])
    line_handle.IncludeTorsion = 'No'
    line_handle.TopEnd = 'End A'
    line_handle.PyModel = '(none)'

    'Setting fluid loads parameters...'

    line_handle.DragFormulation = 'Standard'

    'Setting VIV parameters... No VIV'

    line_handle.StaticsVIV = 'None'
    line_handle.DynamicsVIV = 'None'

    'Setting Connections...'

    line_handle.EndAConnection = data[4]['Connection_A']
    line_handle.EndBConnection = data[4]['Connection_B']

    line_handle.EndAX = data[4]['Connection_A_X']
    line_handle.EndAY = data[4]['Connection_A_Y']
    line_handle.EndAZ = data[4]['Connection_A_Z']
    line_handle.EndAAzimuth = data[4]['Connection_A_Azm']
    line_handle.EndADeclination = data[4]['Connection_A_Dec']
    line_handle.EndAGamma = data[4]['Connection_A_Gamma']
    line_handle.EndAReleaseStage = OrcFxAPI.OrcinaDefaultWord

    line_handle.EndBX = data[4]['Connection_B_X']
    line_handle.EndBY = data[4]['Connection_B_Y']
    line_handle.EndBZ = data[4]['Connection_B_Z']
    line_handle.EndBAzimuth = data[4]['Connection_B_Azm']
    line_handle.EndBDeclination = data[4]['Connection_B_Dec']
    line_handle.EndBGamma = data[4]['Connection_B_Gamma']
    line_handle.EndBReleaseStage = OrcFxAPI.OrcinaDefaultWord

    'Setting connection stiffness...'

    if CVD2:
        line_handle.EndAxBendingStiffness = OrcFxAPI.OrcinaInfinity()
        line_handle.EndAyBendingStiffness = OrcFxAPI.OrcinaDefaultReal()

    if not CVD2:
        line_handle.EndBxBendingStiffness = OrcFxAPI.OrcinaInfinity()
        line_handle.EndByBendingStiffness = OrcFxAPI.OrcinaDefaultReal()

    'Setting Structure Sections...'

    s = 0
    j = 5

    line_handle.NumberOfSections = 7
    while s < 7:
        while j < 12:
            logger.debug(data[j]['Line_Type'])
            line_handle.LineType[s] = data[j]['Line_Type']
            line_handle.Length[s] = data[j]['Length']
            line_handle.TargetSegmentLength[s] = data[j]['TargetSegmentLength']
            j = j + 1
            break
        s = s + 1

    'Setting content parameters ...'

    line_handle.ContentsMethod = 'Uniform'
    line_handle.IncludeAxialContentsInertia = 'Yes'
    line_handle.ContentsDensity = data[12]['Contents_Density']
    line_handle.ContentsPressureRefZ = OrcFxAPI.OrcinaDefaultReal()
    line_handle.ContentsPressure = 0
    line_handle.ContentsFlowRate = 0

    'Setting statics parameters...'

    line_handle.IncludedInStatics = 'Yes'
    line_handle.StaticsStep1 = (
        'Quick'  # LLO: No need to be 'Analytic Catenary' here
    )
    line_handle.StaticsStep2 = 'None'
    line_handle.StaticsSeabedFrictionPolicy = 'None'

    'Setting drawing parameters...'

    line_handle.DrawNodesAsDiscs = 'Yes'


def vcm_3d_buoys(model: OrcFxAPI.Model, data: Data):
    "Setting vcm 3d buoy parameter...."

    CVD2 = _is_CVD2(data)

    if CVD2:
        k = 13
        while k < 18:
            vcm_3d_buoy = model.CreateObject(OrcFxAPI.ot3DBuoy)

            vcm_3d_buoy.Name = data[k]['Name_buoy']

            logger.debug('Now creating...', data[k]['Name_buoy'])
            vcm_3d_buoy.IncludedInStatics = 'Yes'
            vcm_3d_buoy.InitialX = data[k]['InitialPositionX']
            vcm_3d_buoy.InitialY = data[k]['InitialPositionY']
            vcm_3d_buoy.InitialZ = data[k]['InitialPositionZ']

            'Setting vcm 3d properties....'

            if data[k]['Name_buoy'] == 'HumpbackSlingBuoy':
                vcm_3d_buoy.Mass = 0.01
                vcm_3d_buoy.Volume = 0.01

            elif data[k]['Name_buoy'] == 'HumpbackWinchBuoy':
                vcm_3d_buoy.Mass = 0.01
                vcm_3d_buoy.Volume = 0.01

            else:
                vcm_3d_buoy.Mass = data[k]['Mass']
                vcm_3d_buoy.Volume = data[k]['Volume']

            vcm_3d_buoy.BulkModulus = OrcFxAPI.OrcinaInfinity()
            vcm_3d_buoy.Height = data[k]['Height']
            vcm_3d_buoy.SeabedFrictionCoefficient = 0
            vcm_3d_buoy.ContactArea = OrcFxAPI.OrcinaDefaultReal()

            vcm_3d_buoy.DragAreaX = data[k]['Drag_Area_X']
            vcm_3d_buoy.DragAreaY = data[k]['Drag_Area_Y']
            vcm_3d_buoy.DragAreaZ = data[k]['Drag_Area_Z']
            vcm_3d_buoy.CdX = data[k]['Cd_X']
            vcm_3d_buoy.CdY = data[k]['Cd_Y']
            vcm_3d_buoy.CdZ = data[k]['Cd_Z']
            vcm_3d_buoy.CaX = data[k]['Ca_X']
            vcm_3d_buoy.CaY = data[k]['Ca_Y']
            vcm_3d_buoy.CaZ = data[k]['Ca_Z']

            'Setting vcm drawing properties...'

            vcm_3d_buoy.PenWidth = 4
            vcm_3d_buoy.PenStyle = 'Solid'
            vcm_3d_buoy.PenColour = 16711680  # hexa for blue
            k = k + 1

    if not CVD2:
        k = 13
        while k < 16:
            vcm_3d_buoy = model.CreateObject(OrcFxAPI.ot3DBuoy)

            vcm_3d_buoy.Name = data[k]['Name_buoy']

            logger.debug('Now creating...', data[k]['Name_buoy'])
            vcm_3d_buoy.IncludedInStatics = 'Yes'
            vcm_3d_buoy.InitialX = data[k]['InitialPositionX']
            vcm_3d_buoy.InitialY = data[k]['InitialPositionY']
            vcm_3d_buoy.InitialZ = data[k]['InitialPositionZ']

            'Setting vcm 3d properties....'

            vcm_3d_buoy.Mass = data[k]['Mass']
            vcm_3d_buoy.Volume = data[k]['Volume']

            vcm_3d_buoy.BulkModulus = OrcFxAPI.OrcinaInfinity()
            vcm_3d_buoy.Height = data[k]['Height']
            vcm_3d_buoy.SeabedFrictionCoefficient = 0
            vcm_3d_buoy.ContactArea = OrcFxAPI.OrcinaDefaultReal()

            vcm_3d_buoy.DragAreaX = data[k]['Drag_Area_X']
            vcm_3d_buoy.DragAreaY = data[k]['Drag_Area_Y']
            vcm_3d_buoy.DragAreaZ = data[k]['Drag_Area_Z']
            vcm_3d_buoy.CdX = data[k]['Cd_X']
            vcm_3d_buoy.CdY = data[k]['Cd_Y']
            vcm_3d_buoy.CdZ = data[k]['Cd_Z']
            vcm_3d_buoy.CaX = data[k]['Ca_X']
            vcm_3d_buoy.CaY = data[k]['Ca_Y']
            vcm_3d_buoy.CaZ = data[k]['Ca_Z']

            'Setting vcm drawing properties...'

            vcm_3d_buoy.PenWidth = 4
            vcm_3d_buoy.PenStyle = 'Solid'
            vcm_3d_buoy.PenColour = 16711680  # hexa for blue
            k = k + 1


def winch_cvd(model: OrcFxAPI.Model, data: Data):
    CVD2 = _is_CVD2(data)

    if CVD2:
        winch_handle = model.CreateObject(OrcFxAPI.otWinch)

        winch_handle.Name = data[25]['Name_winch']

        logger.debug('Now creating...', data[25]['Name_winch'])

        winch_handle.WinchType = 'Simple'
        winch_handle.Connection[0] = data[25]['WinchType_Connection1']
        winch_handle.ConnectionX[0] = data[25]['Connection_X_Fixed']
        winch_handle.ConnectionY[0] = data[25]['Connection_Y_Fixed']
        winch_handle.ConnectionZ[0] = data[25]['Connection_Z_Fixed']

        winch_handle.Connection[1] = data[25]['WinchType_Connection2']
        winch_handle.ConnectionX[1] = data[25]['Connection_X']
        winch_handle.ConnectionY[1] = data[25]['Connection_Y']
        winch_handle.ConnectionZ[1] = data[25]['Connection_Z']

        winch_handle.Stiffness = data[25]['Stiffness']
        winch_handle.Damping = data[25]['Damping']

        winch_handle.ReleaseStage = OrcFxAPI.OrcinaDefaultWord
        winch_handle.WinchControlType = 'By stage'

        winch_handle.StageMode[0] = 'Specified Length'
        winch_handle.StageMode[1] = 'Specified Payout'
        winch_handle.StageMode[2] = 'Specified Payout'
        winch_handle.StageMode[3] = 'Specified Payout'

        winch_handle.StageValue[0] = 50
        winch_handle.StageValue[1] = 0
        winch_handle.StageValue[2] = -0.5
        winch_handle.StageValue[3] = 0

    if not CVD2:
        winch_handle = model.CreateObject(OrcFxAPI.otWinch)

        winch_handle.Name = data[20]['Name_winch']

        logger.debug('Now creating...', data[20]['Name_winch'])

        winch_handle.WinchType = 'Simple'
        winch_handle.Connection[0] = data[20]['WinchType_Connection1']
        winch_handle.ConnectionX[0] = data[20]['Connection_X_Fixed']
        winch_handle.ConnectionY[0] = data[20]['Connection_Y_Fixed']
        winch_handle.ConnectionZ[0] = data[20]['Connection_Z_Fixed']

        winch_handle.Connection[1] = data[20]['WinchType_Connection2']
        # winch_handle.ConnectionX[1] = data[20]['Connection_X']
        # winch_handle.ConnectionY[1] = data[20]['Connection_Y']
        winch_handle.ConnectionZ[1] = data[20]['Connection_Z']

        winch_handle.Stiffness = data[20]['Stiffness']
        winch_handle.Damping = data[20]['Damping']

        winch_handle.ReleaseStage = OrcFxAPI.OrcinaDefaultWord
        winch_handle.WinchControlType = 'By stage'

        winch_handle.StageMode[0] = 'Specified Length'
        winch_handle.StageMode[1] = 'Specified Payout'
        winch_handle.StageMode[2] = 'Specified Payout'
        winch_handle.StageMode[3] = 'Specified Payout'

        winch_handle.StageValue[0] = 50
        winch_handle.StageValue[1] = 0
        winch_handle.StageValue[2] = data[20]['StageMode_Specified_Payout3']
        winch_handle.StageValue[3] = 0


def links_cvd(model: OrcFxAPI.Model, data: Data):
    "Setting vcm links parameters..."

    CVD2 = _is_CVD2(data)
    if CVD2:
        n = 18
        while n < 25:
            links_handle = model.CreateObject(OrcFxAPI.otLink)

            links_handle.Name = data[n]['Name_link']

            logger.debug('Now creating...', data[n]['Name_link'])

            links_handle.LinkType = 'Tether'

            if n == 21 or n == 22:
                links_handle.EndAConnection = data[n]['Connection_Name_EndA']
                links_handle.EndAZ = data[n]['Connection_Z_EndA']
                links_handle.EndBConnection = data[n]['Connection_Name_EndB']
                links_handle.EndBX = data[n]['Connection_X_EndB']
                links_handle.EndBY = data[n]['Connection_Y_EndB']
                links_handle.EndBZ = data[n]['Connection_Z_EndB']

            else:
                links_handle.EndAConnection = data[n]['Connection_Name_EndA']
                links_handle.EndAX = data[n]['Connection_X_EndA']
                links_handle.EndAY = data[n]['Connection_Y_EndA']
                links_handle.EndAZ = data[n]['Connection_Z_EndA']
                links_handle.EndBConnection = data[n]['Connection_Name_EndB']
                links_handle.EndBX = data[n]['Connection_X_EndB']
                links_handle.EndBY = data[n]['Connection_Y_EndB']
                links_handle.EndBZ = data[n]['Connection_Z_EndB']

            'Setting vcm links release...'

            links_handle.ReleaseStage = OrcFxAPI.OrcinaDefaultWord

            'Setting vcm links properties...'

            links_handle.UnstretchedLength = data[n]['UnstretchedLength']
            links_handle.Stiffness = data[n]['Stiffness']

            'Setting vcm links drawing...'

            links_handle.PenWidth = 2
            links_handle.PenStyle = 'Solid'
            links_handle.PenColour = 65280  # hexa for lime
            n = n + 1

    if not CVD2:
        n = 16
        while n < 20:
            links_handle = model.CreateObject(OrcFxAPI.otLink)

            links_handle.Name = data[n]['Name_link']

            logger.debug('Now creating...', data[n]['Name_link'])

            links_handle.LinkType = 'Tether'

            if n == 21 or n == 22:
                links_handle.EndAConnection = data[n]['Connection_Name_EndA']
                links_handle.EndAZ = data[n]['Connection_Z_EndA']
                links_handle.EndBConnection = data[n]['Connection_Name_EndB']
                links_handle.EndBX = data[n]['Connection_X_EndB']
                links_handle.EndBY = data[n]['Connection_Y_EndB']
                links_handle.EndBZ = data[n]['Connection_Z_EndB']

            else:
                links_handle.EndAConnection = data[n]['Connection_Name_EndA']
                links_handle.EndAX = data[n]['Connection_X_EndA']
                links_handle.EndAY = data[n]['Connection_Y_EndA']
                links_handle.EndAZ = data[n]['Connection_Z_EndA']
                links_handle.EndBConnection = data[n]['Connection_Name_EndB']
                links_handle.EndBX = data[n]['Connection_X_EndB']
                links_handle.EndBY = data[n]['Connection_Y_EndB']
                links_handle.EndBZ = data[n]['Connection_Z_EndB']

            'Setting vcm links release...'

            links_handle.ReleaseStage = OrcFxAPI.OrcinaDefaultWord

            'Setting vcm links properties...'

            links_handle.UnstretchedLength = data[n]['UnstretchedLength']
            links_handle.Stiffness = data[n]['Stiffness']

            'Setting vcm links drawing...'

            links_handle.PenWidth = 2
            links_handle.PenStyle = 'Solid'
            links_handle.PenColour = 65280  # hexa for lime
            n = n + 1


def clumps_cvd(model: OrcFxAPI.Model):
    clump_types_handle = model.CreateObject(OrcFxAPI.otClumpType)
    clump_types_handle.Name = 'DeadWeight'
    clump_types_handle.Mass = 0.12
    clump_types_handle.Volume = 0.0152195121951219
    clump_types_handle.Height = 1
    clump_types_handle.Offset = 0
    clump_types_handle.AlignWith = 'Global Axes'
    clump_types_handle.DragAreaX = 0.6
    clump_types_handle.DragAreaY = OrcFxAPI.OrcinaDefaultReal()
    clump_types_handle.DragAreaZ = 0.6
    clump_types_handle.CdX = 0.9
    clump_types_handle.CdY = OrcFxAPI.OrcinaDefaultReal()
    clump_types_handle.CdZ = 0.9
    clump_types_handle.CaX = 1
    clump_types_handle.CaY = OrcFxAPI.OrcinaDefaultReal()
    clump_types_handle.CaZ = 1
