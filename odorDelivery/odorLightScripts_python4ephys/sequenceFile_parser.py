from OdorDelivery.odorDelivery_Controller.OdorCommander import OdorCommander
import time

import pdb

# mapping the descriptions like d0.0, d0.1 etc to Arduino pins
# -> it's better to set the pins correctly in DEFINESET, but this helps with quick compatibility
PIN_MAP = dict(zip( (0.+float(ch%8)/10 for ch in range(6)), range(23,34,2) )) # odor channels 1-6
# PIN_MAP = dict(**PIN_MAP, **dict(zip( (1.+float(ch%8)/10 for ch in range(6)), range(22,34,2) )) ) # block valves channels 1'-6'
# PIN_MAP = dict(**PIN_MAP, **dict(zip( (0.+float(ch%8)/10 for ch in range(6,8)), range(40,36,-2) )) ) # odor channels 7-8
# PIN_MAP = dict(**PIN_MAP, **dict(zip( (0.+float(ch%8)/10 for ch in range(6,8)), range(39,36,-2) )) ) # block valves channels 7'-8'
# PIN_MAP = dict(**PIN_MAP, **dict( zip( (2.+float(ch%8)/10 for ch in range(6)), range(53,46,-1) )) ) # fast valves 1-6 (yes, count down)
# PIN_MAP |= dict(zip( (1.+float(ch%8)/10 for ch in range(6)), range(22,34,2) )) # block valves channels 1'-6'
# PIN_MAP |= dict(zip( (0.+float(ch%8)/10 for ch in range(6,8)), range(40,36,-2) )) # odor channels 7-8
# PIN_MAP |= dict(zip( (0.+float(ch%8)/10 for ch in range(6,8)), range(39,36,-2) )) # block valves channels 7'-8'
# PIN_MAP |= dict( zip( (2.+float(ch%8)/10 for ch in range(6)), range(53,46,-1) )) # fast valves 1-6 (yes, count down)


pinSets = {}

class Routine():
    """clunky, non-pythonic way of doing things, but this class has two ways of 
    delivering its functional content:
    - call it like a function or call the .run() method
    - use it as an iterator, where it will also tell you what it is currently doing
    The iterator is meant to provide a way of running the functions AND returning the 
    next command in line for execution, whereas calling the object/run() only executes all commands
    """
    def __init__(self, name):
        self.name = name
        self.steps = []
        self.str = []
    def add_step(self, fun):
        self.steps.append(fun)
    def run(self):
        for fn in self.steps:
            fn()
    
    # def __iter__(self):
        # self._counter = 0
        # return self
    
    def __iter__(self):
        """returns a generator instead of using custom __next__ 
        (which ideally should be in its own class to follow good practice)
        This is a bit convoluted code: on the first run the generator yields only the string, 
        and only exceutes a co0mmand from the second call onward"""
        self._cmdCounter = 0
        self._strCounter = 0
        for self._counter in range(len(self.steps)):
            # yield next command string first, then execute
            # s = str(self.steps[self._counter])
            # if s.startswith('<function'): # meaning it doesn't have special __repr__ of the Routine class, i.e is lambda: sleep()
            #     yield None
            # else:
            # while not self.str[self._strCounter]: #skip the empty strings, i.e. sleep commands
            #     self._strCounter += 1
            yield self.str[self._strCounter] # return str of next command
            self._strCounter += 1
            # executes on next call
            self.steps[self._counter]()
            # self._counter += 1

    # def __next__(self):
    #     if self._counter >= len(self.steps):
    #         raise StopIteration
    #     s = str(self.steps[self._counter])
    #     if s.startswith('<function'): # meaning it doesn't have special __repr__ of the Routine class
    #         return None
    #     else:
    #         return s # return str of next command
    #     self.steps[self._counter]()
    #     self._counter +=1
        
    def __call__(self):
        self.run()
    def __repr__(self):
        return str(self.str)


class Reader():
    def __init__(self, filepath):
        self.filepath = filepath
    def __enter__(self):
        self._fileobj = open(self.filepath, 'r')
        return self
    def seek(self,pos):
        self._fileobj.seek(pos)

    def __iter__(self):
        return self

    def __next__(self):
        ln = self._fileobj.readline()
        # print(len(ln), ln)
        if not ln:
            # return self.__next__() #empty lines could happen
            raise StopIteration
        if ln[0]!='#':
            return ln.rstrip()
        else:
            return self.__next__()
    def __exit__(self, exc_type, exc_val, exc_tb):
        self._fileobj.close()

def parse_sequence_file(sequenceFile, odoComm=None ):
    if odoComm is None: 
        # create a mock controller that is useful for parsing file as a standalone function without hardware
        odoComm = OdorCommander('mock') 
    with Reader(sequenceFile) as sf:
        
        allRoutines = {}
        
        # a first pass to fetch names of all subroutines
        for line in sf:
            if line.startswith('\tSUB'):
                newSub = Routine(line.lstrip().split('\t')[1])
                allRoutines[newSub.name] = newSub # initialise with empty Routine object that we can modify later
                # allRoutines[line.lstrip().split('\t')[1]] = None # wrong old way, the Nones got captured in closures
        # reset to start of file for a  second run
        sf.seek(0)

        # now actually parse the action in the routines
        for line in sf:
            
            line = line.strip()
            if 'DEFINESET' in line:
                args = line.strip().split('\t') #args[0] is DEFINESET
                if args[2][0]=='d': #old-style pin numbering inherited from NI USB-6509 device
                    pinNums = [PIN_MAP[float(a[1:])] for a in args[2:]]
                else:
                    pinNums = [int(p) for p in args[2:]]
                pinSets[args[1]] = pinNums

            elif line.startswith('SUB'):

                newSub = allRoutines[line.split('\t')[1]] # get the Routine, so we can append to it (don't replace a None like before)
                # keep reading and append functions to routine
                line = next(sf)
                # timing_required = line.split('\t')[0].isnumeric() # require lines to start with number iff the first line has a number
                prevTime = 0. # only used when timing required
                while not 'ENDSUB' in line:
                    newSub.str.append(line.replace('\t','  '))
                    args = line.rstrip().split('\t') #don't lstrip
                    if args[0]:
                        t = float(args[0])
                        if t - prevTime >0.:
                            newSub.add_step(lambda sleepTime=(t-prevTime): time.sleep(sleepTime)) # a way to capture value
                            newSub.str.append('') # add an extra empty string to keep lengths of steps and str consistent
                        prevTime = t
                    
                    # parse functions
                    """note: alternatively could use '.defineSet(pins, name)' earlier with '.valveCommand(args[3:], valveSet=args[2])'"""
                    if args[1]=='call': # calls another subroutine
                        newSub.add_step(allRoutines[args[2]])
                    elif args[1] == 'out': # is a direct pin out command
                        states = tuple([int(val) for val in args[3:]])
                        pins = pinSets[args[2]]
                        # cmd = lambda : odoComm.valveCommand(tuple([int(val) for val in args[3:]]), pins=tuple(pinSets[args[2]])) 
                        cmd = lambda states=states, pins=pins : odoComm.valveCommand(states, pins=pins) # a way to capture value
                        newSub.add_step(cmd)
                    elif args[1] == 'analog':
                        cmd = lambda pins=pinSets[args[2]], voltage=args[3:] : odoComm.setAnalogOut(pins, voltage) # capture value
                        newSub.add_step(cmd)
                    # get next non-commented line
                    line = next(sf) # Reader object deals with comments
                    # while line[0]=='#':
                    #     line = next(sf)
        
        # make sure all subroutines have a proper definition
        if any((val is None for val in allRoutines.values())):
            raise Exception('undefined subroutines!')
    return pinSets, allRoutines




