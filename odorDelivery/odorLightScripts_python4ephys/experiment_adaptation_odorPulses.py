from odorDelivery.odorLightScripts_python4ephys import odorRoutine_library as orl
from odorDelivery.odorLightScripts_python4ephys.odor_channel_config import *
from odorDelivery.odorLightScripts_python4ephys.RoutineProgrammer import Routine

oc = OdorCommander()
ac = ArenaCommander('mock')

pulse_length_s = 5.
inter_pulse_intervals = (40., 20., 10., 5., 2.5, 1.25, 0.6)
vial_sequence = [3,1]
long_pause = 60.
n_pulses = 4


main = Routine(odoComm = oc, areComm = ac, subRoutines=subroutines)

for vv in vial_sequence:
    main = Routine(OdorCommander, ArenaCommander())
    main.add_subroutineCall(f'Vial{vv+1}prep')
    for ipi in inter_pulse_intervals:
        for i in range(n_pulses):
            main.add_pause(ipi)
            main.add_analogOut( pinSets['OdorSynch'], orl.map_vial2voltage(vv) )
            main.add_subroutineCall('On')
            main.add_pause(pulse_length_s)
            main.add_subroutineCall('Off1')
            main.add_analogOut(pinSets['OdorSynch'], 0.)
main._replace_hardware_interface()

###########
### execute
main()
