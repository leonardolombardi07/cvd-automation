from scipy.interpolate import make_interp_spline  # type: ignore
from scipy.optimize import root_scalar  # type: ignore
import matplotlib.pyplot as plt
import numpy as np
from typing import TypedDict, List, Union
import json
from scipy.optimize import differential_evolution, minimize_scalar
import time


class LengthIteration(TypedDict):
    converged: bool
    length: Union[float, None]
    angle: Union[float, None]
    clearance: Union[float, None]
    seconds_to_run: float


with open(
    r'C:\software\cvd_automation\studies\CVD1\UEH\verticalization\study_result.json',
    'r',
) as f:
    DATA: List[LengthIteration] = json.load(f)


def _main():
    converged_its = [it for it in DATA if it['converged']]

    # Sort by increasing length
    converged_its.sort(key=lambda it: it['length'])

    # Remove duplicate lengths
    converged_its = [converged_its[0]] + [
        it
        for it in converged_its[1:]
        if it['length'] != converged_its[-1]['length']
    ]

    # Remove duplicates
    x = [it['length'] for it in converged_its]
    y = [it['angle'] for it in converged_its]

    plt.plot(  # type: ignore
        x,
        y,
        label='Data',
        zorder=2,
    )

    bspl = make_interp_spline(x, y, k=1)  # type: ignore
    xx = np.linspace(min(x) - 20, max(x) + 20, 300)  # type: ignore
    yy = bspl(xx)  # type: ignore
    plt.plot(  # type: ignore
        xx,  # type: ignore
        yy,  # type: ignore
        label='Interpolated',
        zorder=1,
    )
    plt.legend()  # type: ignore

    # result = root_scalar(  # type: ignore
    #     f=lambda x: bspl(x) - 0,  # type: ignore
    #     x0=(min(x) + max(x)) / 2,
    #     bracket=[
    #         min(x),
    #         max(x),
    #     ],
    #     # x1=780 + 0.1,
    #     xtol=0.1,
    # )
    # print(result.root)
    # print(bspl(result.root))
    # print(bspl(873))
    # print(bspl(-2000))

    start = time.time()
    result = differential_evolution(
        func=lambda x: abs(bspl(x) - 0),
        bounds=[
            (min(x), max(x)),
        ],
    )
    elapsed = time.time() - start
    print('Diff evolution:')
    print(f'Minimum value: {result.fun} at x = {result.x[0]}')
    print(f'Elapsed time: {elapsed}')
    print(f'Number of iterations: {result.nit}')
    print('\n')

    start = time.time()
    result = minimize_scalar(
        fun=lambda x: abs(bspl(x) - 0),
        bracket=(min(x), max(x)),
    )
    elapsed = time.time() - start

    print('Minimize scalar:')
    print(f'Minimum value: {result.fun} at x = {result.x}')
    print(f'Elapsed time: {elapsed}')
    print(f'Number of iterations: {result.nit}')
    print('\n')

    # Download plot
    # plt.savefig('interpolation.png')  # type: ignore
    plt.show()  # type: ignore


if __name__ == '__main__':
    _main()
