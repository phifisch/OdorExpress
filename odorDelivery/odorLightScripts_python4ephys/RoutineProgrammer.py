from odorDelivery.odorDelivery_Controller.OdorCommander import OdorCommander
from odorDelivery.odorDelivery_Controller.ArenaCommander import ArenaCommander
from odorDelivery.odorLightScripts_python4ephys.odor_channel_config import pinSets
import time


class Routine():
    def __init__(self, odoComm, areComm, subRoutines={}):
        self.subroutines = subRoutines
        self.odoComm = odoComm
        self.areComm = areComm
        self._steps = []
        self._str = []

    def add_step(self, func: callable, description: str = ''):
        self._steps.append(func)
        self._str.append(description)

    def add_pause(self, timeout_s: float, description: str = ''):
        if not description:
            description = f'waiting for {timeout_s} s'
        self._steps.append(lambda: time.sleep(timeout_s))
        self._str.append(description)
    
    def add_lightCommand(self, color: str, intensity: float, pattern: str = '', description: str = ''):
        """lightOut <color abbrev> <intensity> <pattern|None>"""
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
        if isinstance(pins, str):
            self._steps.append(lambda: self.odoComm.valveCommand(states, valveSet=pins))
        else:
            self._steps.append(lambda: self.odoComm.valveCommand(states, pins=pins))
        if description:
            self._str.append(description)
        else:
            self._str.append(f"valveCommand {pins} {states}")


    def sequence_command(self, commandStr: str):
        """reuses the basic command syntax of the previous sequence files, 
        with some changes:
            leading numbers to indicate timing are not accepted 
                -> use add_pause explicitly instead
            exact number and nature f whitespace character delimiters don't matter"""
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
                        feedback("invalid answer, use (y/n): ")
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
                                  pattern=cmdlets[3] if len(cmdlets>2) else '', description=commandStr() )
        else:
            raise NotImplementedError('unknown command given')
        
    def _check_pin_validity(self, pins: str):
        if pins not in pinSets:
            raise KeyError("unknown set of valves/pins. Declare new sets in pinSets dict or via DEFINESET")

    def add_analogOut(self, pins: str, voltage: float, description: str = ''):
        self._check_pin_validity(pins)
        if not description:
            description = f"analogOut {pins} {voltage:.2f}"
        self._steps.append(lambda: self.odoComm.setAnalogOut(pins, voltage))
        self._str.append(description)
    
    def add_subroutineCall(self, subRoutName: str, description: str = ''):
        if subRoutName not in self.subroutines:
            raise KeyError("unknown subroutine: declare that routine first")
        self._steps.append(self.subroutines[subRoutName])
        if description:
            self._str.append(description)
        else:
            self._str.append(f'call {subRoutName}')

    def __call__(self):
        for step, name in zip(self._steps, self._str):
            step()

    def __iter__(self):
        self._cmdCounter = 0
        self._strCounter = 0
        for self._counter in range(len(self.steps)):
            yield self._str[self._strCounter]
            self._strCounter += 1
            self._steps[self._counter]()

    def _replace_hardware_interface(self):
        """replaces the OdorCommander and ArenaCommander interfaces in all subSteps by the one used in this instance"""
        for stp in self._steps:
            if isinstance(stp, Routine):
                stp.areComm = self.areComm
                stp.odoComm = self.odoComm
                stp._replace_hardware_interface()

        
            



# subroutines = {}

# if __name__=='__import__':
    
