"""
odor_channel_config.py
======================

Shared hardware pin configuration and global subroutine registry for the odor
and light delivery scripts.

Exports:
    pinSets (dict[str, list[int]]): Mapping of logical channel names
        (`'Vials'`, `'Block'`, `'Fastvalves'`, `'OdorSynch'`, `'LightSynch'`,
        `'Control'`) to hardware pin numbers.
    subroutines (dict): Global dictionary used by routine libraries to store
        named `Routine` instances.
    OdorCommander, ArenaCommander, NotConnectedError: Re-exported controller
        classes and exception for convenient wildcard imports.

-----------------
Written by Philippe Fischer, University of Sheffield, last checked 12/2026. MIT license
"""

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