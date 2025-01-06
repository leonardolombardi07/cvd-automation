# Overview

The `orcaflex` package provides general utilities, type hints, and abstractions that extend the functionality of the OrcFxAPI package.

## Motivation

Beyond extending the OrcFxAPI package, the `orcaflex` package aims to **pass Orcaflex Types without importing OrcFxAPI**.
This approach allows the entire or parts of the codebase to be used as a Post Calculation Action (PCA), which can be invoked interactively from the calculation menu in Orcaflex, enabling users to see the code's effects within the Orcaflex environment.

### Detailed Explanation

As documented in the [Orcaflex Docs](https://www.orcina.com/webhelp/OrcaFlex/Content/html/Generaldata,Postcalculationactions.htm):

> "You must not explicitly import the OrcFxAPI module in post calculation action code. This import is performed automatically by the host OrcaFlex process. This import must be performed by the host OrcaFlex process to ensure that the imported OrcFxAPI module correctly references the host OrcaFlex process. The post calculation action code can access the implicitly imported OrcFxAPI module in the usual way, as is demonstrated in this example."

To comply with this requirement, any code that uses the OrcFxAPI must NOT explictly import the OrcFxAPI.
This means that, to keep developing with strict typeCheckingMode and knowing OrcFxAPI types, we need to have have a "stub" module (which is the aim of this package) that provides the types without any mention to OrcFxAPI.
