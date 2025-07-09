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




