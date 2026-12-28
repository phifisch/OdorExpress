"""
RoutineProgrammer.py
====================

Provides the `Routine` class for building, composing, inspecting, and executing
sequences of hardware commands (pauses, LED light commands, valve switching,
analog outputs, and nested subroutines).

-----------------
Written by Philippe Fischer, University of Sheffield, last checked 12/2026. MIT license
"""

from odorDelivery.odorDelivery_Controller.OdorCommander import OdorCommander
from odorDelivery.odorDelivery_Controller.ArenaCommander import ArenaCommander
from odorDelivery.odorLightScripts_python4ephys.odor_channel_config import pinSets
import time


class Routine():
    """Composable sequence of deferred hardware commands and subroutines."""
    
    def __init__(self, odoComm: OdorCommander,
                    areComm: ArenaCommander, 
                    subRoutines: dict|None =None):
        """Initialize a new Routine.
        Args:
            odoComm: `OdorCommander`-compatible interface for valve and analog output commands.
            areComm: `ArenaCommander`-compatible interface for LED commands.
            subRoutines (dict, optional): Mapping of subroutine names to callable `Routine` objects. Defaults to `{}`.
        """

        if subRoutines:
            self.subroutines = subRoutines
        else:
            self.subroutines = {}
        self.odoComm = odoComm
        self.areComm = areComm
        self._steps = []
        self._str = []


    def add_step(self, func: callable, description: str = ''):
        """Append an arbitrary callable step to the routine.
        Args:
            func (callable): Zero-argument callable to execute.
            description (str, optional): Human-readable label for the step. Defaults to `''`.
        """
        self._steps.append(func)
        self._str.append(description)


    def add_pause(self, timeout_s: float, description: str = ''):
        """Append a blocking sleep step.
        Args:
            timeout_s (float): Pause duration in seconds.
            description (str, optional): Human-readable label for the step.
                 Defaults to ``f'waiting for {timeout_s} s'``.
        """
        if not description:
            description = f'waiting for {timeout_s} s'
        self._steps.append(lambda: time.sleep(timeout_s))
        self._str.append(description)
    

    def add_lightCommand(self, color: str, intensity: float, pattern: str = '', description: str = ''):
        """Append an LED light command to the routine.

        Syntax : ``lightOut <color abbrev> <intensity> <pattern|None>``.

        Args:
            color (str): LED channel abbreviation (`'RED'`, `'GRN'`, or `'BLU'`,
                case-insensitive).
            intensity (float): Target light intensity.
            pattern (str, optional): 4-character string of `'0'` and `'1'`
                specifying active quadrants. Defaults to `'1111'`.
            description (str, optional): Human-readable label for the step.
        Raises:
            SyntaxError: If ``pattern`` is not a 4-character binary string or
                ``color`` is not one of `'RED'`, `'GRN'`, `'BLU'`.
        """
        color = color.upper()
        if not pattern:
            pattern = '1111'
        else:
            if len(pattern) != 4 or (pattern.count('0')+pattern.count('1') != 4):
                raise SyntaxError("Invalid command: pattern string should be length 4 with only '1s/0s'")
        if not description:
            description = f"lightOut {color} {intensity:.2f} {pattern}"
        if  color == 'RED':
            self._steps.append(lambda: self.areComm.red_target(intensity, pattern))
        elif color == 'GRN':
            self._steps.append(lambda: self.areComm.green_target(intensity, pattern))
        elif color == 'BLU':
            self._steps.append(lambda: self.areComm.blue_target(intensity, pattern))
        else:
            raise SyntaxError("invalid command: only 'RED/GRN/BLU' as color argument")
        self._str.append(description)


    def add_valveCommand(self, pins, states, description: str = ''):
        """Append a valve-switching command.
        Args:
            pins (str | Iterable[int]): Logical valve-set name or sequence of pin numbers.
            states (Iterable[int]): Desired binary states corresponding to ``pins``.
            description (str, optional): Human-readable label for the step.
        """
        if isinstance(pins, str):
            self._steps.append(lambda: self.odoComm.valveCommand(states, valveSet=pins))
        else:
            self._steps.append(lambda: self.odoComm.valveCommand(states, pins=pins))
        if description:
            self._str.append(description)
        else:
            self._str.append(f"valveCommand {pins} {states}")


    def sequence_command(self, commandStr: str):
        """Parse and append a legacy text-based sequence command.

        Reuses the basic syntax of legacy sequence files with two changes:
            - leading numbers indicating timing are rejected (use `add_pause` explicitly instead)
            - whitespace delimiter count/type is ignored.

        Supported directives: ``DEFINESET``, ``out``, ``analog``, ``call``, and ``lightCmd``.

        Args:
            commandStr (str): Command line to parse.

        Raises:
            SyntaxError: If the command starts with a timing number or uses
                the deprecated ``SUB`` directive.
            NotImplementedError: If the command verb is unrecognized.
        """
        commandStr = commandStr.strip()
        cmdlets = commandStr.split()
        cmdlets = [cmd for cmd in cmdlets if cmd] # remove empty elements
        #parse syntax: no timing numbers
        if cmdlets[0].isnumeric():
            raise SyntaxError("invalid command: don't put timing numbers in front, use add_pause() instead")
        if cmdlets[0] == 'DEFINESET':
            if cmdlets[1] in pinSets:
                feedback = input(f"this set is already defined and set to {pinSets[cmdlets[1]]}. Want to overwrite? (y/n): ").strip()
                while True:
                    if feedback=='n':
                        return
                    elif feedback=='y':
                        break
                    else:
                        feedback = input("invalid answer, use (y/n): ")
            pinSets[cmdlets[1]] = [int(pinNo) for pinNo in cmdlets[2:]]
        elif cmdlets[0] == 'SUB':
            raise SyntaxError('invalid command: create subroutines via Routine()')
        elif cmdlets[0] == 'out':
            self._check_pin_validity(cmdlets[1])
            pins = pinSets[cmdlets[1]][:]
            states = tuple([int(val) for val in cmdlets[2:]])
            self.add_valveCommand(pins, states, description=commandStr)
        elif cmdlets[0] == 'analog':
            self.add_analogOut(cmdlets[1], float(cmdlets[2]), description=commandStr)
        elif cmdlets[0] == 'call':
            self.add_subroutineCall(cmdlets[1], description=commandStr)
        elif cmdlets[0] == 'lightCmd':
            self.add_lightCommand(cmdlets[1], float(cmdlets[2]), 
                                  pattern=cmdlets[3] if len(cmdlets)>3 else '', description=commandStr() )
        else:
            raise NotImplementedError('unknown command given')


    def _check_pin_validity(self, pins: str):
        """Verify that a pin-set name exists in `pinSets`.
        Args:
            pins (str): Key to validate in `pinSets`.
        Raises:
            KeyError: If ``pins`` is not defined in `pinSets`.
        """
        if pins not in pinSets:
            raise KeyError("unknown set of valves/pins. Declare new sets in pinSets dict or via DEFINESET")

    
    def add_analogOut(self, pins: str, voltage: float, description: str = ''):
        """Append an analog output command.
        Args:
            pins (str): Logical pin-set name registered in `pinSets`.
            voltage (float): Target output voltage.
            description (str, optional): Human-readable label for the step.
        """
        self._check_pin_validity(pins)
        if not description:
            description = f"analogOut {pins} {voltage:.2f}"
        self._steps.append(lambda: self.odoComm.setAnalogOut(pins, voltage))
        self._str.append(description)

    
    def add_subroutineCall(self, subRoutName: str, description: str = ''):
        """Append a call to a named subroutine in `self.subroutines`.

        Args:
            subRoutName (str): Key identifying the subroutine.
            description (str, optional): Human-readable label for the step.

        Raises:
            KeyError: If ``subRoutName`` is not found in `self.subroutines`.
        """
        if subRoutName not in self.subroutines:
            raise KeyError("unknown subroutine: declare that routine first")
        self._steps.append(self.subroutines[subRoutName])
        if description:
            self._str.append(description)
        else:
            self._str.append(f'call {subRoutName}')


    def __call__(self):
        """Execute all queued steps sequentially.
        This is a so-called dunder function, which is executed by typing parentheses like variable()"""
        for step, name in zip(self._steps, self._str):
            step()

    def __iter__(self):
        """Iterate through step descriptions while executing each step.
        Yields:
            str: Description string of the step about to be executed.
        """
        self._cmdCounter = 0
        self._strCounter = 0
        for self._counter in range(len(self._steps)):
            yield self._str[self._strCounter]
            self._strCounter += 1
            self._steps[self._counter]()

    def _replace_hardware_interface(self):
        """Recursively replaces the OdorCommander and ArenaCommander hardware interfaces in 
        all subSteps by the one used in this instance"""
        for stp in self._steps:
            if isinstance(stp, Routine):
                stp.areComm = self.areComm
                stp.odoComm = self.odoComm
                stp._replace_hardware_interface()

        
            



# subroutines = {}

# if __name__=='__import__':
    
