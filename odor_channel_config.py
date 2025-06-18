from .routineProgrammer import Routine
from .OdorCommander import OdorCommander
from .ArenaCommander import ArenaCommander

pinSets = { 'Vials': [23, 25, 27, 29, 31, 33, 40, 38, 36],
            'Block': [22, 24, 26, 28, 30, 32, 39, 37, 36],
            'Fastvalves': list(range(52,46,-1)),
            'OdorSynch': [2],
            'Control': [41] 
         }

subroutines = {}


pause_before_odor_s = 10
pulse_length_s = 5


on_routine = Routine(OdorCommander(), None)
on_routine.add_valveCommand(pinSets['Fastvalves'], (0,0,1,1,0,1))
subroutines['On'] = on_routine

off_routine_1 = Routine(OdorCommander(), None)
off_routine_1.add_valveCommand(pinSets['Fastvalves'], (1,1,1,1,1,1))
subroutines['Off1'] = off_routine_1

off_routine_2 = Routine(OdorCommander(), None)
off_routine_2.add_valveCommand(pinSets['Fastvalves'], (0,0,0,0,0,0))
subroutines['Off2'] = off_routine_2

cleanFastV_routine = Routine(OdorCommander(), None)
cleanFastV_routine.add_valveCommand(pinSets['Fastvalves'], (1,1,0,0,1,0))
subroutines['CleanFastValves'] = cleanFastV_routine

closeAll_routine = Routine(OdorCommander(), None)
closeAll_routine.add_valveCommand(pinSets['Vials'], (0,)*len(pinSets['Vials']))
closeAll_routine.add_valveCommand(pinSets['Block'], (0,)*len(pinSets['Block']))
closeAll_routine.add_valveCommand(pinSets['Fastvalves'], (0,)*len(pinSets['Fastvalves']))
subroutines['CloseAll'] = closeAll_routine


# create preparation routines for all vials
for vv in range(9):
    states = [0 for i in range(9)]
    states[vv] = [1]
    states = tuple(states)
    vialPrep = Routine(OdorCommander, None)
    vialPrep.add_valveCommand(pinSets['Vials'], states)
    vialPrep.add_valveCommand(pinSets['Block'], states)
    vialPrep.add_valveCommand(pinSets['Control'], (1,))
    subroutines[f'Vial{vv}prep'] = vialPrep


# create routines to give an odor pulse for each vial
for vv in range(9):
    vialPulse = Routine(OdorCommander, ArenaCommander())
    vialPulse.add_subroutineCall(f'Vial{vv}prep')
    vialPulse.add_pause(pause_before_odor_s)
    vialPulse.add_analogOut(pinSets['OdorSynch'], 3.+(vv*0.25))
    vialPulse.add_subroutineCall('On')
    vialPulse.add_pause(pulse_length_s)
    vialPulse.add_subroutineCall('Off1')
    vialPulse.add_analogOut(pinSets['OdorSynch'], 0.)
    subroutines[f'Vial{vv}pulse']



"""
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