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

# import UniversalLibrary as UL

from mcculw import ul
from mcculw.device_info import DaqDeviceInfo
from mcculw.daq import DaqDevice, SingleChannelDa
from mcculw.enums import InterfaceType
# from mcculw.structs import 

from typing import List, Tuple, Union




class NotConnectedError(Exception):
    """Raised when a required DAQ or Arduino hardware device cannot be found or opened."""
    pass

class InvalidCommandException(Exception):
    """Raised when an invalid hardware command or mismatched pin/value length is provided."""
    pass

class MccHardwareError(Exception):
    """Raised when Measurement Computing DAQ discovery or capability validation fails."""
    pass



class ADAC_MccBackend:
    """Backend for Measurement Computing USB DAC/ADC boards via `mcculw`."""
    # numbers arbitrary but necessary
    ADC_BOARD_NUMBER = 0 
    DAC_BOARD_NUMBER = 1
    initialized_devices: List[str] = []
    device_types = {'USB-3103': 'DAC', 'USB-1208FS': 'ADC'}
    BOARD_NUMBERS = {'DAC': DAC_BOARD_NUMBER, "ADC": ADC_BOARD_NUMBER, 'unknown': 3}

    @classmethod
    def discover_devices(cls) -> List[str]:
        """Query and print all connected USB Measurement Computing DAQ devices.
        Returns:
            list: Inventory descriptors returned by `ul.get_daq_device_inventory`.
        """
        ul.ignore_instacal()
        devices = ul.get_daq_device_inventory(InterfaceType.USB)
        print('Found', len(devices), 'DAQ device(s):')
        for device in devices:
            print('found ', device.product_name, ' (', device.unique_id, ') - ','Device ID = ', device.product_id, sep='')
        return devices


    def __init__(self, device_name: str, device_type: str = ""):
        """Initialize and validate an MCC USB DAQ device by product name.
        Args:
            device_name (str): Exact product name reported by `mcculw`
                (e.g., `'USB-3103'` or `'USB-1208FS'`).
            device_type (str, optional): Explicit `'DAC'` or `'ADC'` override.
                Defaults to `""` (inferred from `device_types`).
        Raises:
            MccHardwareError: If no DAQ devices are found or the device lacks the expected analog I/O capability.
            NotConnectedError: If ``device_name`` is not present in the USB inventory.
        """
        # when problems occur such as device not found, check (and use) InstaCal, which will write a "\cb.cfg" file  that saves a list of installed MCC devices 
        # manual configureation
        self.board_number = None
        if device_name in self.initialized_devices:
            print('Device already initialized:', device_name)
            return
        if not device_name in self.device_types and not device_type in ('DAC','ADC'):
            print("unknown if ADC or DAC type, setting to 'unknown' type")
            new_board_number = self.BOARD_NUMBERS['unknown']
        elif device_type == 'DAC':
            new_board_number = self.DAC_BOARD_NUMBER
        elif device_type == 'ADC':
            new_board_number = self.ADC_BOARD_NUMBER
        else:
            new_board_number = self.BOARD_NUMBERS[self.device_types[device_name]]
        
        
        ul.ignore_instacal()
        devices = ul.get_daq_device_inventory(InterfaceType.USB)
        if len(devices) == 0:
            raise MccHardwareError('Error: No DAQ devices found')
        print('Found', len(devices), 'DAQ device(s):')
        # if len(devices) == 1:
        #     raise MccHardwareError('Error: Only one DAQ device found, expected 2 (1 for output, 1 for input)')
        # elif len(devices) > 2:
        #     raise MccHardwareError("Error: More than 2 DAQ devices found, not sure which are needed. Please check.")

        for device in devices:
            print('found ', device.product_name, ' (', device.unique_id, ') - ','Device ID = ', device.product_id, sep='')
            if device.product_name == device_name:
                ul.create_daq_device(new_board_number, device)
                self.board_number = new_board_number
                break
            # if device.product_name == 'USB-3103':
            #     ul.create_daq_device(self.ADC_BOARD_NUMBER, device)
                # daq_dev_info = DaqDeviceInfo(self.ADC_BOARD_NUMBER)
                # if not daq_dev_info.supports_analog_output:
                #     raise MccHardwareError(f"device {daq_dev_info.product_name} doesn't support analog output")
                # ao_info = daq_dev_info.get_ao_info()
                # self.analog_out_range = ao_info.supported_ranges[0]

            # if device.product_name == 'USB-1208FS':
            #     ul.create_daq_device(self.DAC_BOARD_NUMBER, device)
            #     daq_dev_info = DaqDeviceInfo(self.DAC_BOARD_NUMBER)
            #     if not daq_dev_info.supports_analog_input:
            #         raise MccHardwareError(f"device {daq_dev_info.product_name} doesn't support analog input")
            #     ai_info = daq_dev_info.get_ai_info()
            #     self.analog_in_range = ai_info.supported_ranges[0]
        else:
            raise NotConnectedError(f"couldn't find device {device_name}")
        
        # post-initialisation sanity checks
        if new_board_number == self.BOARD_NUMBERS['DAC']:
            daq_dev_info = DaqDeviceInfo(self.BOARD_NUMBERS['DAC'])
            self.board_info = daq_dev_info
            if not daq_dev_info.supports_analog_output:
                raise MccHardwareError(f"device {daq_dev_info.product_name} doesn't support analog output")
            self.ao_info = daq_dev_info.get_ao_info()
            self.analog_out_range = self.ao_info.supported_ranges[0]
        
        elif new_board_number == self.BOARD_NUMBERS['ADC'] :
            daq_dev_info = DaqDeviceInfo(self.BOARD_NUMBERS['ADC'])
            self.board_info = daq_dev_info
            if not daq_dev_info.supports_analog_input :
                raise MccHardwareError(f"device {daq_dev_info.product_name} doesn't support analog input")
            self.ai_info = daq_dev_info.get_ai_info()
            self.analog_in_range = self.ai_info.supported_ranges[0]


    def setMFC(self, MFCno: int, voltage: float):
        """Set the DAC output voltage for a single MFC channel.

        In the future, this could be improved to accept a sequence of channels and voltages via ``ul.a_out_scan``.

        Args:
            MFCno (int): Analog output channel number.
            voltage (float): Target output voltage in engineering units.
        """
        value_int = ul.from_eng_units(self.board_number, self.analog_out_range, voltage) #need to test if this is necessary: function reference and example for v_out contradicting
        ul.v_out(self.BOARD_NUMBERS['DAC'], MFCno, self.analog_out_range, value_int)
        # ul.a_out_scan(self.DAC_BOARD_NUMBER, low_chan, high_chan, total_count, rate,
        #               ao_range, memhandle, ScanOptions.BACKGROUND)
        return

    def getMFC(self, channelNo: int) -> float :
        """Read the voltage from an ADC MFC input channel.
        Args:
            channelNo (int): Analog input channel number.
        Returns:
            float: Sampled input voltage.
        """
        read = ul.v_in(self.BOARD_NUMBERS['ADC'], channelNo, self.analog_in_range)
        # Get a value from the device
        if self.ai_info.resolution <= 16:
            # Use the v_in method for devices with a resolution <= 16
            read = ul.v_in(self.board_number, channelNo, self.analog_in_range) # docs say this return a sample as float
        else:
            # Use the v_in_32 method for devices with a resolution > 16
            read = ul.v_in_32(self.board_number, channelNo, self.analog_in_range)
        return read

        # Configure the USB-3103 ADC for single-ended mode on channel 0
        # self.adc = UL.ADC()
        # self.adc.configure(mode=universalLibrary.SINGLE_ENDED, channel=0)
        # # Configure the USB-1209 DAC for 8-bit output at a frequency of 44.1 kHz

        # self.dac = UL.DAC()
        # self.dac.configure(output_bits=8, frequency=44100)
    
    def release(self):
        """Release the underlying `mcculw` DAQ device handle."""
        ul.release_daq_device(self.board_number)
        self.board_number = None

    def __del__(self):
        """Release the DAQ device on garbage collection if still allocated."""  
        if self.board_number:
            self.release()



class ADAC_Valves_ArduinoBackend():
    """Singleton Arduino serial backend for valves, MFCs, and analog outputs."""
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
        
        if not self._initialized:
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
                    raise ValueError(f'mismatch between number of states and pins. #states {len(states)}, #pins {len(self.defined_sets[valveSet])}')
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
        with self:
            self.serob.write(f'setMFC {int(MFCno)} {float(val):.3f}\n'.encode())
    
    #def setAnalogOut(self, pinNo: (int,Iterable), volt: (float,Iterable)):
    def setAnalogOut(self, pinNo, volt):
        """Write one or more analog output voltages over serial.
        Args:
            pinNo (int | Iterable[int]): Pin number(s) to update.
            volt (float | Iterable[float]): Corresponding voltage value(s).
        Raises:
            InvalidCommandException: If pin and voltage counts do not match.
        """
        if not isinstance(pinNo, Iterable):
            pinNo = (int(pinNo), )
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
        




class OdorCommander:
    """Facade combining MFC output, MFC input, and valve control backends."""

    def __init__(self, voltOut_kwargs={}, voltIn_kwargs={}, valve_kwargs={}):
        """Initialize MFC and valve backends from configuration dictionaries.

        Accepted kwargs for ``voltIn``, ``voltOut``, and ``valve`` are those
        defined in `MCU_interface` (currently ``MCU_type`` and ``address``).
        Args:
            voltOut_kwargs (dict, optional): Backend selector/args for MFC writes.
            voltIn_kwargs (dict, optional): Backend selector/args for MFC reads.
            valve_kwargs (dict, optional): Backend selector/args for valve control.
        Raises:
            NotImplementedError: If `'MCC'` is requested for valve control.
        """
        if "MCC" in voltOut_kwargs.values():
            self.MFCcmd_backend = ADAC_MccBackend(device_name='USB-3103')
        elif "DUMMY" in voltOut_kwargs.values():
            self.MFCcmd_backend = DummyCommander()
        else:
            self.MFCcmd_backend = ADAC_Valves_ArduinoBackend(voltOut_kwargs)
        
        if "MCC" in voltIn_kwargs.values():
            self.MFCread_backend = ADAC_MccBackend(device_name='USB-1208FS')
        elif "DUMMY" in voltIn_kwargs.values():
            self.MFCread_backend = DummyCommander()
        else:
            self.MFCread_backend = ADAC_Valves_ArduinoBackend(voltIn_kwargs)
        
        if "MCC" in valve_kwargs.values():
            raise NotImplementedError("setting valve commands using MCC devices is not implemented")
        elif "NI" in valve_kwargs.values():
            self.valve_backend = Valves_NIDaqBackend(valve_kwargs)
        elif "DUMMY" in valve_kwargs.values():
            self.valve_backend = DummyCommander()
        else:
            self.valve_backend = ADAC_Valves_ArduinoBackend(**valve_kwargs)
        
        self.defined_sets = {}


    def setMFC(self, *args, **kwargs):
        """Forward an MFC setpoint command to `self.MFCcmd_backend`."""
        self.MFCcmd_backend.setMFC(*args, **kwargs)


    def getMFC(self, *args, **kwargs):
        """Forward an MFC read query to `self.MFCread_backend`."""
        return self.MFCread_backend.getMFC(*args, **kwargs)

    
    # def valveCommand(*args, **kwargs):
    def valveCommand(self, states: Iterable, *_, pins: Iterable = None, valveSet: str = None):
        """Validate pin/state counts and forward a valve command to `self.valve_backend`.

        Args:
            states (Iterable[int]): Binary valve states.
            pins (Iterable[int], optional): Explicit pin numbers.
            valveSet (str, optional): Name of a previously defined valve set.
        Returns:
            Result returned by `self.valve_backend.valveCommand`.
        Raises:
            ValueError: If `valveSet` is undefined or state/pin counts differ.
        """
        if pins is not None:
            if len(states) != len(pins):
                raise ValueError(f'mismatch between number of states and pins. #states {len(states)}, #pins {len(pins)}')
        elif valveSet is not None:
            if valveSet not in self.defined_sets:
                raise ValueError('Set not defined beforehand')
            if len(self.defined_sets[valveSet]) != len(states):
                raise ValueError(f'mismatch between number of states and pins. #states {len(states)}, #pins {len(self.def4[valveSet])}')
            pins = self.defined_sets[valveSet]
        r = self.valve_backend.valveCommand(states, pins=pins)
        return r


    def defineSet(self, name: str, valves: Iterable ):
        """Register a named tuple of valve pin numbers on this commander.
        Args:
            name (str): Logical name for the valve set.
            valves (Iterable[int]): Pin numbers belonging to the set.
        """
        self.defined_sets[name] = tuple(valves)


    def setAnalogOut(self, *args, **kwargs):
        self.MFCcmd_backend.setAnalogOut(*args, **kwargs)
    
    

class Valves_NIDaqBackend:
    """Placeholder backend for National Instruments DAQ valve control."""
    def __init__(self):
        """Initialize the NI-DAQ valve backend (not yet implemented)."""
        ...
        
    def setAnalogOut(self, *args, **kwargs):
        """make it clear that this isn't possible"""
        raise InvalidCommandException("NI DAQ 6509 does NOT support analog or PWM out")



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
