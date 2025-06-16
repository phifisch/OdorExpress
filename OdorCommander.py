import serial
import serial.tools.list_ports
import time
from collections.abc import Iterable



class NotConnectedError(Exception):
    pass

class InvalidCommandException(Exception):
    pass

class OdorCommander():
    _instance = None
    _initialized = False

    def __new__(cls, *args):
        # allow to create a dummy when "mock" is passed
        if 'mock' in args:
            return DummyCommander()
        # otherwise, go forward with checking singletong and returning that
        if cls._instance is None:
            print('Creating OdorCommander singleton object')
            cls._instance = super(OdorCommander, cls).__new__(cls)
        return cls._instance

    def __init__(self, address=None, timeout_s=1.5, baud=38400):
        if self._initialized: #
            self.serob.close()
            # return # allow user to modify object instead of refusing quietly
        if address is None:
            address = self._guess_Arduino_port()
        try:
            self.serob = serial.Serial(address, baudrate=baud, timeout=timeout_s, dsrdtr=True)
            # self.serob.close() # keep open when not using context manager
            time.sleep(0.4)
            self.serob.read_all()
            self.serob.close()
        except serial.SerialException:
            raise NotConnectedError('incorrect or occupied port provided')
        self._initialized = True
        self.defined_sets = {}

    def _guess_Arduino_port(self):
        po = serial.tools.list_ports.comports()
        arduport = tuple(filter(lambda p: 'Arduino' in p.manufacturer , po))
        if len(arduport) == 0:
            raise NotConnectedError('no Arduino detected')
        return arduport[0].device
    
    def defineSet(self, name: str, valves: Iterable ):
        self.defined_sets[name] = tuple(valves)

    def valveCommand(self, states: Iterable, *_, pins: Iterable = None, valveSet: Iterable = None):
        with self:
            stateString = ''.join([str(int(s)) for s in states])
            if pins is not None:
                if len(states) != len(pins):
                    raise ValueError(f'mismatch between number of states and pins. #states {len(states)}, #pins {len(pins)}')
                # r = self.serob.write(b'setPins ', stateString, 
                #                 ','.join(pins).encode('ascii'),b'\n' )
                valveStr = ','.join([str(p) for p in pins])
                # r  = self.serob.write(f'setValves {valveStr} {stateString}\n'.encode('ascii') )
            elif valveSet is not None:
                if valveSet not in self.defined_sets:
                    raise ValueError('Set not defined beforehand')
                if len(self.defined_sets[valveSet]) != len(states):
                    raise ValueError(f'mismatch between number of states and pins. #states {len(states)}, #pins {len(self.def4[valveSet])}')
                valveStr = ','.join([str(p) for p in self.defined_sets[valveSet]])
            # print(f'setValves {valveStr} {stateString}')
            r = self.serob.write(f'setValves {valveStr} {stateString}\n'.encode('ascii'))
        return r
    
    def getMFC(self, MFCno: int) -> float :
        with self:
            # leftoverBuffer = self.serob.read_all()
            # print('leftover: ', leftoverBuffer)
            self.serob.write(f'getMFC {int(MFCno)}\n'.encode())
            while True: # the last line will be the response
                MFCvalStr = self.serob.read_until(b'\n')
                time.sleep(0.002) # need to give Arduino a chance
                if not self.serob.in_waiting:
                    break                
            # MFCvalStr = self.serob.read_until(b'\n')
            # print('in getMFC: ', MFCvalStr)
            MFCval = MFCvalStr.decode('utf8').strip()
        return float(MFCval)
    
    def setMFC(self, MFCno: int, val: float):
        with self:
            self.serob.write(f'setMFC {int(MFCno)} {float(val):.3f}\n'.encode())
    
    #def setAnalogOut(self, pinNo: (int,Iterable), volt: (float,Iterable)):
    def setAnalogOut(self, pinNo, volt):
        if not isinstance(pinNo, Iterable):
            pinNo = (int(pinNo), )
        if not isinstance(volt, Iterable):
            volt = (float(volt), )
        if not len(pinNo)==len(volt):
            raise InvalidCommandException("number of pins and volts don't match")
        with self:
            for i in range(len(pinNo)):
                self.serob.write(f'analogOut {int(pinNo[i])} {float(volt[i]):.3f}\n'.encode())

    # context manager causes problems because opening connection sends 0xfe,0xfe bytes that Arduino doesn't handle
    def __enter__(self):
        if not self.serob.is_open:
            self.serob.open()
            time.sleep(0.002)
            # time.sleep(0.05)
            # print(self.serob.read_all()) # there could be pending "unknown command" responses or the like
        return self.serob
    
    def __exit__(self,*args):
        time.sleep(0.05)
        if self.serob.in_waiting:
            print(b'in __exit__: '+ self.serob.read_all())
        self.serob.close()
    
    """def __del__(self): # destructor is not necessarily called when I want it to
        self.serob.close()"""

    def defineSet(self, pins, setName): #probably not a meaningful option
        self.defined_sets[setName] = tuple(pins)
        


class DummyCommander():
    def __init__(self):
        pass
    def valveCommand(self,*args,**kwargs):
        pass
    def getMFC(self,MFCno):
        return float(MFCno)+0.1
    def setMFC(self,*args):
        pass
    def setAnalogOut(self, *args):
        pass
