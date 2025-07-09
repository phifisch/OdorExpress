from odorDelivery.odorLightScripts_python4ephys import lightPulses_library as lp
from odorDelivery.odorLightScripts_python4ephys.odor_channel_config import *
from odorDelivery.odorLightScripts_python4ephys.RoutineProgrammer import Routine

oc = OdorCommander('mock')
ac = ArenaCommander('COM5')

# test_intensities = (1., 2., 4., 8., 16., 32., 64., 100.)
test_intensities = (1., 4.)
pulseLength_s = 30
intervals = (30.,)
longPause = 60. # pause between runs

# create the necessary routines: light Pulses
for intens in test_intensities:
    lp.create_lightPulse_routine(intens, pulseLength_s, oc, ac)


main = Routine(odoComm=oc, areComm=ac, subRoutines=subroutines)
# main.add_step(lambda: primeArena(main.areComm), 'priming arena')
for run in range(5):
    for iv in intervals:
        for intens in test_intensities:
            main.add_subroutineCall(f'red_{intens}pct_{pulseLength_s}s')
            main.add_pause(iv)
        main.add_pause(longPause-iv)
    test_intensities = test_intensities[::-1]
    
with ac:
    ac.reset()
    ac.on()
    main()
