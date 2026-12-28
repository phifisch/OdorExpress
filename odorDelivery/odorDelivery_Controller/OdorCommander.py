"""
OdorCommander.py
================

Hardware abstraction layer for odor-delivery control, supporting mass flow
controllers (MFCs), solenoid valves, and analog synchronization outputs across
multiple backends:

- `ADAC_MccBackend`: Measurement Computing USB DAQ devices (`mcculw`) for
  analog I/O (`USB-3103` DAC, `USB-1208FS` ADC).
- `ADAC_Valves_ArduinoBackend`: Singleton Arduino serial backend supporting
  valves, MFCs, analog outputs, and a `'mock'` mode returning `DummyCommander`.
- `Valves_NIDaqBackend`: Placeholder stub for NI-DAQ valve control.
- `DummyCommander`: No-op mock backend for testing without hardware.
- `OdorCommander`: Facade combining separate MFC-write, MFC-read, and valve
  backends behind a unified interface.
-----------------
Written by Philippe Fischer, University of Sheffield, last checked 12/2026. MIT license
"""

import serial
import serial.tools.list_ports
import time
from collections.abc import Iterable



class NotConnectedError(Exception):
    """Raised when a required DAQ or Arduino hardware device cannot be found or opened."""
    pass

class InvalidCommandException(Exception):
    pass

class OdorCommander():
    _instance = None
    _initialized = False

    def __new__(cls, *args):
        """Return a `DummyCommander` if `'mock'` is passed, else the singleton."""
        # allow to create a dummy when "mock" is passed
        if 'mock' in args:
            return DummyCommander()
        # otherwise, go forward with checking singletong and returning that
        if cls._instance is None:
            print('Creating OdorCommander singleton object')
            cls._instance = super(OdorCommander, cls).__new__(cls)
        return cls._instance

    def __init__(self, address=None, timeout_s=1.5, baud=38400, **consume_kwargs):
        """Configure the serial connection to the Arduino controller.
        Args:
            address (str, optional): Serial port path. If None, auto-detects an Arduino port.
            timeout_s (float, optional): Serial read timeout in seconds.
                Defaults to 1.5.
            baud (int, optional): Serial baud rate. Defaults to 38400.
        Raises:
            NotConnectedError: If no Arduino is detected or the port cannot be opened.
        """

        if self._initialized:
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
        """Return the device path of the first detected Arduino serial port.
        Raises:
            NotConnectedError: If no port reports `'Arduino'` in its manufacturer.
        """
        po = serial.tools.list_ports.comports()
        arduport = tuple(filter(lambda p: 'Arduino' in p.manufacturer , po))
        if len(arduport) == 0:
            raise NotConnectedError('no Arduino detected')
        return arduport[0].device

    
    def defineSet(self, name: str, valves: Iterable ):
        """Register a named tuple of valve pin numbers.
        Args:
            name (str): Logical name for the valve set.
            valves (Iterable[int]): Pin numbers belonging to the set.
        """
        self.defined_sets[name] = tuple(valves)


    def valveCommand(self, states: Iterable, *_, pins: Iterable = None, valveSet: str = None):
        """Send a `setValves` command over serial to switch one or more valves.

        Args:
            states (Iterable[int]): Binary valve states (0/1).
            pins (Iterable[int], optional): Explicit pin numbers.
            valveSet (str, optional): Name of a previously defined valve set.
        Returns:
            int: Number of bytes written to the serial port.
        Raises:
            ValueError: If `valveSet` is undefined or state/pin counts differ.
        """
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
        """Query an MFC reading from the Arduino over serial.

        Args:
            MFCno (int): MFC channel index.
        Returns:
            float: Parsed MFC value from the last response line.
        """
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
        """Set modulation voltage (0–5 V) on an MFC channel via serial.
        Args:
            MFCno (int): MFC channel index.
            val (float): Target voltage value.
        """
        """Write one or more analog output voltages over serial.

        Args:
            pinNo (int | Iterable[int]): Pin number(s) to update.
            volt (float | Iterable[float]): Corresponding voltage value(s).
        Raises:
            InvalidCommandException: If pin and voltage counts do not match.
        """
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
        """Open the serial port for a command transaction and return `self.serob`."""
        if not self.serob.is_open:
            self.serob.open()
            time.sleep(0.002)
            # time.sleep(0.05)
            # print(self.serob.read_all()) # there could be pending "unknown command" responses or the like
        return self.serob
    
    def __exit__(self,*args):
        """Flush any buffered debug output and close the serial port."""
        time.sleep(0.05)
        if self.serob.in_waiting:
            print(b'in __exit__: '+ self.serob.read_all())
        self.serob.close()
    
    """def __del__(self): # destructor is not necessarily called when I want it to
        self.serob.close()"""

    def defineSet(self, pins, setName): #probably not a meaningful option
        self.defined_sets[setName] = tuple(pins)
        


class DummyCommander():
    """No-operation mock commander implementing the odor-delivery backend interface."""
    def __init__(self):
        """Initialize the dummy commander."""
        pass
    def valveCommand(self,*args,**kwargs):
        """Ignore valve commands in mock mode."""
        pass
    def getMFC(self,MFCno):
        """Return a synthetic MFC reading (``float(MFCno) + 0.1``)."""
        return float(MFCno)+0.1
    def setMFC(self,*args):
        """Ignore MFC setpoint commands in mock mode."""
        pass
    def setAnalogOut(self, *args):
        """Ignore analog output commands in mock mode."""
        pass
