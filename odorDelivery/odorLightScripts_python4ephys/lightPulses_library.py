"""
lightPulses_library.py
======================

Library for constructing reusable red-light pulse subroutines and registering
them in the shared `subroutines` dictionary.

Each generated routine outputs an analog synchronization voltage on the
`'LightSynch'` channel scaled logarithmically with light intensity, activates
all four arena quadrants (`'1111'`) with red illumination for the specified
duration, and then resets both light and sync outputs to zero.

-----------------
Written by Philippe Fischer, University of Sheffield, last checked 12/2026. MIT license
"""

# from typing import Iterable
from math import log2

from odorDelivery.odorLightScripts_python4ephys.odor_channel_config import *
from odorDelivery.odorLightScripts_python4ephys.RoutineProgrammer import Routine


if 'subroutines' not in globals():
    subroutines = {}


# pulseLength_s = 10.
# pauseLength_s = 10.


# intensities = [2.**e for e in range(0,7,2)]
# intensities.append(100.)

def create_lightPulse_routine(intensity: float, pulseLength_s: float, odorComm = None,  arenaComm = None):
    """Create and register a red-light pulse routine in `subroutines`.

    The routine is stored under the key ``f'red_{intensity}pct_{pulseLength_s}s'``.
    It sets the `'LightSynch'` analog output to ``1.0 + log2(intensity)``,
    turns on red LEDs across all quadrants (`'1111'`), waits for
    ``pulseLength_s`` seconds, and turns both the LEDs and sync output off.

    Args:
        intensity (float): Red light intensity percentage (must be > 0 due to
            ``log2(intensity)``).
        pulseLength_s (float): Duration of the light pulse in seconds.
        odorComm (OdorCommander, optional): Interface used for analog sync
            output. Defaults to None.
        arenaComm (ArenaCommander, optional): Interface used to control arena
            LEDs. If None, default instances of `ArenaCommander` and
            `OdorCommander` are created.
    """
    
    if arenaComm is None:
        arenaComm = ArenaCommander()
        odoComm = OdorCommander()
    light_routine = Routine(odorComm, arenaComm)
    light_routine.add_analogOut('LightSynch', 1.+log2(intensity))
    light_routine.add_lightCommand('red', intensity, '1111')
    light_routine.add_pause(pulseLength_s)
    light_routine.add_lightCommand('red', 0, '1111')
    light_routine.add_analogOut('LightSynch', 0.)
    subroutines[f'red_{intensity}pct_{pulseLength_s}s'] = light_routine


create_lightPulse_routine(4., 30.)

