MINIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH = 0.85
"""We assume that the length corresponding to the minimum allowed distance 
to seabed is at least this percentage of the water depth.
26/08/2024: A study with a sample of 250 CVDs showed that the minimum length
was 89% of the water depth.
"""

BEST_INITIAL_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH = 0.96
"""This is our best initial guess.
26/08/2024: A study with a sample of 250 CVDs showed that the average length
was 96% of the water depth. 

We give a little margin because starting with a bigger length 
will make it faster to identify CVDs that need dredging.
"""

MAXIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH = 1.0
"""We assume that the length corresponding to the minimum allowed distance
to seabed is at most this percentage of the water depth.
26/08/2024: A study with a sample of 250 CVDs showed that the maximum length
was 98% of the water depth.
"""

DEFAULT_VERTICALIZATION_TIMEOUT = 10 * 60
"""Maximum number of seconds to run the verticalization algorithm before giving up"""

DEFAULT_VERTICALIZATION_STUDY_LENGTH_STEP = 1  # meters
"""Step to use in the verticalization study"""
