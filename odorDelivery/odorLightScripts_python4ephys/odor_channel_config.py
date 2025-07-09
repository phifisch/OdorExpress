# from OdorDelivery.odorLightScripts_python4ephys.RoutineProgrammer import Routine
from odorDelivery.odorDelivery_Controller.OdorCommander import OdorCommander, NotConnectedError
from odorDelivery.odorDelivery_Controller.ArenaCommander import ArenaCommander


pinSets = { 'Vials': [23, 25, 27, 29, 31, 33, 40, 38, 36],
            'Block': [22, 24, 26, 28, 30, 32, 39, 37, 36],
            'Fastvalves': list(range(52,46,-1)),
            'OdorSynch': [2],
            'LightSynch': [3],
            'Control': [41] 
         }

subroutines = {}


__all__ = ['pinSets', 'OdorCommander', 'ArenaCommander', 'subroutines', 'NotConnectedError']