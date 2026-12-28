"""
odorRoutine_library.py
======================

Library of reusable odor-delivery routines registered in the shared
`subroutines` dictionary.

On import, this module:
    1. Instantiates a default `OdorCommander` (falling back to mock mode on
       any exception).
    2. Defines fast-valve and shutdown routines: `'On'`, `'Off1'`, `'Off2'`,
       `'CleanFastValves'`, and `'CloseAll'`.
    3. Generates vial-preparation routines (`'Vial1prep'` through `'Vial9prep'`)
       that open the corresponding vial, block, and control valves.
    4. Provides `map_vial2voltage` and `create_vialPulses_routines` for
       building synchronized odor-pulse routines.

-----------------
Written by Philippe Fischer, University of Sheffield, last checked 12/2026. MIT license
"""

# from routineProgrammer import Routine
# from ..OdorCommander import OdorCommander
# from ..ArenaCommander import ArenaCommander
from odorDelivery.odorLightScripts_python4ephys.odor_channel_config import * # this includes OdorCommander and ArenaCommander
from odorDelivery.odorLightScripts_python4ephys.RoutineProgrammer import Routine

if 'subroutines' not in globals():
    subroutines = {}

try:
    odorComm = OdorCommander()
# except NotConnectedError:
except:
    odorComm = OdorCommander('mock')



def map_vial2voltage(vialNo: int):
    """Map a 1-based vial number to its analog synchronization voltage.
    Computes ``3.0 + ((vial_number - 1) * 0.25)`` volts.
    Args:
        vilaNo (int): 1-based vial index (1–9)
    Returns:
        float: Synchronization voltage corresponding to the vial.
    """
    return 3.+((vialNo-1)*0.25)


on_routine = Routine(odorComm, None)
on_routine.add_valveCommand(pinSets['Fastvalves'], (0,0,1,1,0,1))
subroutines['On'] = on_routine

off_routine_1 = Routine(odorComm, None)
off_routine_1.add_valveCommand(pinSets['Fastvalves'], (1,1,1,1,1,1))
subroutines['Off1'] = off_routine_1

off_routine_2 = Routine(odorComm, None)
off_routine_2.add_valveCommand(pinSets['Fastvalves'], (0,0,0,0,0,0))
subroutines['Off2'] = off_routine_2

cleanFastV_routine = Routine(odorComm, None)
cleanFastV_routine.add_valveCommand(pinSets['Fastvalves'], (1,1,0,0,1,0))
subroutines['CleanFastValves'] = cleanFastV_routine

closeAll_routine = Routine(odorComm, None)
closeAll_routine.add_valveCommand(pinSets['Vials'], (0,)*len(pinSets['Vials']))
closeAll_routine.add_valveCommand(pinSets['Block'], (0,)*len(pinSets['Block']))
closeAll_routine.add_valveCommand(pinSets['Fastvalves'], (0,)*len(pinSets['Fastvalves']))
subroutines['CloseAll'] = closeAll_routine

# create preparation routines for all vials
for vv in range(9):
    states = [0 for i in range(9)]
    states[vv] = [1]
    states = tuple(states)
    vialPrep = Routine(odorComm, None)
    vialPrep.add_valveCommand(pinSets['Vials'], states)
    vialPrep.add_valveCommand(pinSets['Block'], states)
    vialPrep.add_valveCommand(pinSets['Control'], (1,))
    subroutines[f'Vial{vv+1}prep'] = vialPrep


def create_vialPulses_routines(pulse_length_s: float, pause_before_odor_s: float = 0., odorComm: OdorCommander = None, arenaComm: ArenaCommander = None):
    """Create odor-pulse routines for administering odor pulses for (all) 9 vials in `subroutines`.
    Takes pulse_length and pause_length before odor in seconds, and if no OdorCommander and ArenaCommander is given, it will try a default instantiation.

    For each vial ``1..9``, builds a routine that calls ``Vial{i}prep``, waits ``pause_before_odor_s`` seconds, 
    sets the `'OdorSynch'` analog output to the vial's sync voltage, 
    calls `'On'`, waits ``pulse_length_s`` seconds,
    calls `'Off1'`, and resets `'OdorSynch'` to ``0.0``.

    Args:
        pulse_length_s (float): Duration of the odor pulse in seconds.
        pause_before_odor_s (float, optional): Delay between vial preparation and pulse onset in seconds. Defaults to 0.0.
        odorComm (OdorCommander, optional): Odor hardware interface. If ``odorComm`` is None, default instance is created.
        arenaComm (ArenaCommander, optional): Arena hardware interface. If
            None, default instances of `ArenaCommander` is instantiated.
    """
    if arenaComm is None:
        arenaComm = ArenaCommander()
    if odorComm is None:
        odorComm = OdorCommander()
    # create routines to give an odor pulse for each vial
    for vv in range(9):
        vialPulse = Routine(odorComm, arenaComm())
        vialPulse.add_subroutineCall(f'Vial{vv+1}prep')
        vialPulse.add_pause(pause_before_odor_s)
        vialPulse.add_analogOut(pinSets['OdorSynch'], map_vial2voltage(vv+1))
        vialPulse.add_subroutineCall('On')
        vialPulse.add_pause(pulse_length_s)
        vialPulse.add_subroutineCall('Off1')
        vialPulse.add_analogOut(pinSets['OdorSynch'], 0.)
        subroutines[f'Vial{vv+1}pulse'] = vialPulse



"""
# THE CODE ABOVE IS THE EQUIVALENT OF THE CODE BELOW, WHICH IS SIMPLY MORE EXPLICIT
##########

vial1_routine = Routine(OdorCommander(), None)
vial1_routine.add_valveCommand(pinSets['Vials'], (1,0,0,0,0,0,0,0,0))
vial1_routine.add_valveCommand(pinSets['Block'], (1,0,0,0,0,0,0,0,0))
vial1_routine.add_valveCommand(pinSets['Control'], (1,))
# vial1_routine.add_pause(pause_before_odor_s)
# vial1_routine.add_analogOut(pinSets['OdorSynch'], 3.)
subroutines['Vial1prep'] = vial1_routine

vial2_routine = Routine(OdorCommander(), None)
vial2_routine.add_valveCommand(pinSets['Vials'], (0,1,0,0,0,0,0,0,0))
vial2_routine.add_valveCommand(pinSets['Block'], (0,1,0,0,0,0,0,0,0))
vial2_routine.add_valveCommand(pinSets['Control'], (1,))
subroutines['Vial2prep'] = vial2_routine

vial3_routine = Routine(OdorCommander(), None)
vial3_routine.add_valveCommand(pinSets['Vials'], (0,0,1,0,0,0,0,0,0))
vial3_routine.add_valveCommand(pinSets['Block'], (0,0,1,0,0,0,0,0,0))
vial3_routine.add_valveCommand(pinSets['Control'], (1,))
subroutines['Vial3prep'] = vial3_routine

vial4_routine = Routine(OdorCommander(), None)
vial4_routine.add_valveCommand(pinSets['Vials'], (0,0,0,1,0,0,0,0,0))
vial4_routine.add_valveCommand(pinSets['Block'], (0,0,0,1,0,0,0,0,0))
vial4_routine.add_valveCommand(pinSets['Control'], (1,))
subroutines['Vial4prep'] = vial4_routine

vial5_routine = Routine(OdorCommander(), None)
vial5_routine.add_valveCommand(pinSets['Vials'], (0,0,0,0,1,0,0,0,0))
vial5_routine.add_valveCommand(pinSets['Block'], (0,0,0,0,1,0,0,0,0))
vial5_routine.add_valveCommand(pinSets['Control'], (1,))
subroutines['Vial5prep'] = vial5_routine

vial6_routine = Routine(OdorCommander(), None)
vial6_routine.add_valveCommand(pinSets['Vials'], (0,0,0,0,0,1,0,0,0))
vial6_routine.add_valveCommand(pinSets['Block'], (0,0,0,0,0,1,0,0,0))
vial6_routine.add_valveCommand(pinSets['Control'], (1,))
subroutines['Vial6prep'] = vial6_routine

vial7_routine = Routine(OdorCommander(), None)
vial7_routine.add_valveCommand(pinSets['Vials'], (0,0,0,0,0,0,1,0,0))
vial7_routine.add_valveCommand(pinSets['Block'], (0,0,0,0,0,0,1,0,0))
vial7_routine.add_valveCommand(pinSets['Control'], (1,))
subroutines['Vial7prep'] = vial7_routine

vial8_routine = Routine(OdorCommander(), None)
vial8_routine.add_valveCommand(pinSets['Vials'], (0,0,0,0,0,0,0,1,0))
vial8_routine.add_valveCommand(pinSets['Block'], (0,0,0,0,0,0,0,1,0))
vial8_routine.add_valveCommand(pinSets['Control'], (1,))
subroutines['Vial8prep'] = vial8_routine

vial9_routine = Routine(OdorCommander(), None)
vial9_routine.add_valveCommand(pinSets['Vials'], (0,0,0,0,0,0,0,0,1))
vial9_routine.add_valveCommand(pinSets['Block'], (0,0,0,0,0,0,0,0,1))
vial9_routine.add_valveCommand(pinSets['Control'], (1,))
subroutines['Vial9prep'] = vial9_routine
"""