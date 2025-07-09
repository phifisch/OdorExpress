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