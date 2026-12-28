"""
experiment_rising_odor_concentrations.py
========================================

Top-level experiment script that delivers repeated rising and falling odor
concentration ramps using pre-built vial pulse routines.

Workflow:
    1. Instantiates hardware commanders (`OdorCommander` and a mock
       `ArenaCommander`).
    2. Generates 9 vial pulse subroutines via `odorRoutine_library` with a
       5 s pulse length and 10 s pre-odor pause.
    3. Schedules 6 alternating passes over `vial_sequence = [9, 4, 3, 2, 1]`
       (forward, then reversed each pass).
    4. Ends with a cleanup sequence (`Off2` and `Vial9prep`).
    5. Replaces hardware interfaces recursively across all sub-routines and
       executes the main routine.

-----------------
Written by Philippe Fischer, University of Sheffield, last checked 12/2026. MIT license
"""


from odorDelivery.odorLightScripts_python4ephys import odorRoutine_library as orl
from odorDelivery.odorLightScripts_python4ephys.odor_channel_config import *
from odorDelivery.odorLightScripts_python4ephys.RoutineProgrammer import Routine

oc = OdorCommander()
ac = ArenaCommander('mock')

pulseLength_s = 5.
interPulseInterval = 10.
vial_sequence = [9, 4, 3, 2, 1]
orl.create_vialPulses_routines(pulseLength_s, interPulseInterval, odorComm=oc, arenaComm=ac)

main = Routine(odoComm = oc, areComm = ac, subRoutines=subroutines)
for run in range(6):
    for vv in vial_sequence:
        main.add_subroutineCall(f'Vial{vv}pulse')
    vial_sequence = vial_sequence[::-1] # Up and Down of concentrations
# leave a clean state at the end
main.add_pause(2.)
main.add_subroutineCall('Off2')
main.add_pause(3.)
main.add_subroutineCall('Vial9prep')

main._replace_hardware_interface()


###########
### execute
main()