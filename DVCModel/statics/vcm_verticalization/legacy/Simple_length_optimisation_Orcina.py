# -*- coding: utf-8 -*-
"""
Created on Wed Jan  8 08:56:54 2025

@author: jamie
"""

import OrcFxAPI
import time

start_time = time.time()

# Import baseline model as sent to Orcina 08/01/2025
model = OrcFxAPI.Model('(important) config_3.sim')
buoy = model['VCM']
Sec2Length = model['UEH'].Length[1]  # Find length of section 2 of UEH line

# Increase Whole system statics tolerance for early iterations
model.general.StaticsTolerance = 1.0

# Run statics and update User specified starting shape
model.CalculateStatics()
BuoyRot2 = buoy.StaticResult('Rotation 2')
model.UseCalculatedPositions(SetLinesToUserSpecifiedStartingShape=True)

# Loop to optimise line length (assuming it is too long to start with)
while BuoyRot2 <= -0.5:
    if (
        BuoyRot2 < -5
    ):  # Larger length increments initially to quickly approach target
        Sec2Length = Sec2Length - 1.0
    else:  # Reduced length increment and tighter tolerance when near the target
        Sec2Length = Sec2Length - 0.1
        model.general.StaticsTolerance = 0.001
    model['UEH'].Length[1] = Sec2Length

    # Nudge 3D Buoys up a bit to improve statics convergence
    model['0114kgf_Buoy1'].InitialZ = model['0114kgf_Buoy1'].InitialZ + 1.0
    model['0114kgf_Buoy2'].InitialZ = model['0114kgf_Buoy2'].InitialZ + 1.0

    # Run statics and update User specified starting shape
    model.CalculateStatics()
    BuoyRot2 = buoy.StaticResult('Rotation 2')
    model.UseCalculatedPositions(SetLinesToUserSpecifiedStartingShape=True)
    print(
        'Buoy Rotation 2 (deg) = ',
        BuoyRot2,
        'Line section 2 length (m) = ',
        Sec2Length,
    )

# Final statics solve to full tolerance
model.general.StaticsTolerance = 1e-6
model.CalculateStatics()
model.SaveSimulation('Optimised.sim')

elapsed_time = time.time() - start_time
print('Length optimisation run time (s) = ', elapsed_time)
