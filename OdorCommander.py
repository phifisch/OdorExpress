import serial
import serial.tools.list_ports
import time


class NotConnectedError(Exception):
    pass


class OdorCommander():
    _instance = None
    def __new__(cls, *args):
        # allow to create a dummy when "mock" is passed
        if 'mock' in args:
            return DummyCommander()
        # otherwise, go forward with checking singletong and returning that
        if cls._instance is None:
            print('Creating the object')
            cls._instance = super(OdorCommander, cls).__new__(cls)
        return cls._instance

    def __init__(self, adress=None):
        if address is None:
            address = self._guess_Arduino_port()
            try:
                self.serob = serial.Serial(address)
            except serial.SerialException:
                raise NotConnectedError('no Arduino detected')
        else:
            try:
                self.serob = serial.Serial(address)
            except serial.SerialException:
                raise NotConnectedError('incorrect address provided')
        self.defined_sets = {}

    def _guess_Arduino_port(self):
        po = serial.tools.list_ports.comports()
        arduport = filter(lambda p: p.manufacturer=='Arduino' , po)
        return arduport.device
    
    def valveCommand(self, states, *_, pins=None, valveSet=None):
        with self:
            stateString = ''.join([int(s) for s in states])
            if pins is not None:
                if len(states) != len(pins):
                    raise ValueError('mismatch between number of states and pins')
                # r = self.serob.write(b'setPins ', stateString, 
                #                 ','.join(pins).encode('ascii'),b'\n' )
                r  = self.serob.write(f'setPins {stateString} {','.join(pins)}\n'.encode('ascii') )
            elif valveSet is not None:
                if valveSet not in self.defined_sets:
                    raise ValueError('Set not defined beforehand')
                if len(self.defined_sets[valveSet]) != len(states):
                    raise ValueError('mismatch between number of states and pins')
                r = self.serob.write(f'setSet {valveSet} {stateString}\n'.encode('ascii'))
        return r
    
    def getMFC(self, MFCno: int) -> float :
        with self:
            leftoverBuffer = self.serob.read_all()
            self.serob.write(f'getMFC {int(MFCno)}\n'.encode())
            MFCvalStr = self.serob.read_until(b'\n')
            return float(MFCvalStr)
    
    def setMFC(self, MFCno: int, val: float):
        with self:
            self.serob.write(f'setMFC {int(MFCno)} {float(val):.3f}\n'.encode())
    
    def __enter__(self):
        if not self.serob.is_open:
            self.serob.open()
        return self.serob
    
    def __exit__(self,*args):
        self.serob.close()

    def defineSet(self, pins, setName): #probably not a meaningful option
        self.defined_sets[setName] = tuple(pins)
        

class DummyCommander():
    def __init__(self):
        pass
    def valveCommand(self,*args,**kwargs):
        pass
    def getMFC(self,*args):
        pass
    def setMFC(self,*args):
        pass