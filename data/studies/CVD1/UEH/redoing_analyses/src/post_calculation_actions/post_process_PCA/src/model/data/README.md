# Overview

The `model` package groups information about the properties and characteristics of various components within a CVD Orcaflex model. It includes details about elements such as buoys, deadweight, bending restrictors, and more. Additionally, it encapsulates information about the Orcaflex object instances like lines, VCM, VCMLink, etc.

### Important Note

The `model_data` is designed to be stable (meaning it does not change) over simulation runs. It should be independent of the changes made during a simulation (such as collecting or paying out the line) and does not rely on the results obtained from those simulations.
