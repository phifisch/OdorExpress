import odorDelivery.odorLightScripts_python4ephys.lightPulses_library as lp
from odorDelivery.odorLightScripts_python4ephys.odor_channel_config import *
from odorDelivery.odorLightScripts_python4ephys.RoutineProgrammer import Routine

oc = OdorCommander('mock')
ac = ArenaCommander('COM5')

test_intensities = (1.,4., 16., 64.)
pulseLength_s = 0.4
intervals = (10., 5., 2.5, 1.25, 0.6625, 0.3312)
longPause = 20. # pause between runs

# create the necessary routines: light Pulses
for intens in test_intensities:
    lp.create_lightPulse_routine(intens, pulseLength_s, oc, ac)


# give light pulses at low light, reducing intervals
# long pause, then another run at same settings
# then 2 runs at higher intensity

# def primeArena(arenaComm):
#     arenaComm.open()
#     arenaComm.reset()
#     arenaComm.on()
main = Routine(odoComm=oc, areComm=ac, subRoutines=subroutines)
#main.add_step(lambda: primeArena(main.areComm), 'priming arena')
for intens in test_intensities:
    for run in range(2):
        for iv in intervals:
            main.add_subroutineCall(f'red_{intens}pct_{pulseLength_s}s')
            main.add_pause(iv)
        main.add_pause(longPause)


with ac:
    ac.reset()
    ac.on()
    main()


