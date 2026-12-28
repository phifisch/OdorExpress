"""
ArenaCommander.py
=================

Singleton serial controller for a Teensyduino-based LED visual arena.

Supports infrared (IR) and RGB LED illumination globally or per quadrant,
pulsed stimulation patterns, reset/power commands, and context-manager usage
that automatically turns lights off and closes the serial connection on exit.
-----------------
Written by Philippe Fischer, University of Sheffield, last checked 12/2026. MIT license
"""

import serial
import serial.tools.list_ports #needs separate, full import


class NotConnectedException(Exception):
    """Raised when the Teensyduino serial port cannot be found, opened, or is closed."""
    pass

class ArenaCommander():
    """Singleton serial interface for controlling the LED arena."""
    # make this behave as a singleton
    _instance = None
    def __new__(cls, *args, **kwargs):
        """Return the single `ArenaCommander` instance, creating it on first call."""
        if cls._instance is None:
            print('Creating the object')
            cls._instance = super(ArenaCommander, cls).__new__(cls)
            cls._instance.__init__(*args, **kwargs)
            # Put any initialization here.
        return cls._instance

    def __init__(self, address=None):
        """Initialize the serial connection handle for the arena controller.
        Args:
            address (str, optional): Serial port path. If None, auto-detects a connected Teensyduino device.
        Raises:
            NotConnectedException: If no valid Teensyduino port is found or the supplied address cannot be opened.
        """
        if address is None:
            try:
                address = self._detect_Teensyduino_port()
                self.serob = serial.Serial(address)
                self.serob.close()
            except serial.serialutil.SerialException:
                raise NotConnectedException('No valid address found for Teensyduino')
        else:
            try:
                self.serob = serial.Serial(address)
                self.serob.close()
            except serial.serialutil.SerialException:
                raise NotConnectedException('Invalid address given')
        self.address = address
        # self.serob = None
        #self.serob = serial.Serial(address)
    
    def _detect_Teensyduino_port(self):
        """Detect and return the serial device path of the first Teensyduino port.

        Returns:
            str: Device port path (e.g., `'COM3'` or `'/dev/ttyACM0'`).
        """
        po = serial.tools.list_ports.comports()
        teensyP = [p for p in po if p.manufacturer=='Teensyduino']
        return teensyP[0].device


    def ir(self, val):
        """Set infrared LED intensity.
        Args:
            val (int | float): Target IR intensity.
        """
        self._validateSerOb()
        self.serob.write(f'ir {val}\r'.encode())
    
    def red_all(self, val):
        """Set red LED intensity across all quadrants.
        Args:
            val (int | float): Target red intensity.
        """
        self._validateSerOb()
        self.serob.write(f'red {val}\r'.encode())
    
    def red_target(self,val,quadrants):
        """Set red LED intensity for specific arena quadrants.
        Args:
            val (int | float): Target red intensity.
            quadrants (str): Quadrant bitmask string (e.g., `'1111'`).
        """
        self._validateSerOb()
        self.serob.write(f'red {val} 0 {quadrants}\r'.encode())
    
    def blue_all(self, val):
        """Set blue LED intensity across all quadrants.
        Args:
            val (int | float): Target blue intensity.
        """
        self._validateSerOb()
        self.serob.write(f'blu {val}\r'.encode())

    def blue_target(self,val,quadrants):
        """Set blue LED intensity for specific arena quadrants.
        Args:
            val (int | float): Target blue intensity.
            quadrants (str): Quadrant bitmask string (e.g., `'1111'`).
        """
        self._validateSerOb()
        self.serob.write(f'blu {val} 0 {quadrants}\r'.encode())
    
    def green_all(self, val):
        """Set green LED intensity across all quadrants.
        Args:
            val (int | float): Target green intensity.
        """
        self._validateSerOb()
        self.serob.write(f'grn {val}\r'.encode())
    
    def green_target(self,val,quadrants):
        """Set green LED intensity for specific arena quadrants.
        Args:
            val (int | float): Target green intensity.
            quadrants (str): Quadrant bitmask string (e.g., `'1111'`).
        """
        self._validateSerOb()
        self.serob.write(f'grn {val} 0 {quadrants}\r'.encode())
    
    def pulse(self, *args):
        """Send a pulsed LED command: ``PULSE width, period, number, off, wait, iterations, color``.
        Args:
            *args: Positional arguments forwarded space-separated to the
                firmware `pulse` command.
        """
        # self.serob.write(b'pulse '+b' '.join(args)+b'\r')
        self._validateSerOb()
        self.serob.write(('pulse '+' '.join([str(a) for a in args])+'\r').encode())

    def on(self):
        """Turn arena LEDs on."""
        self._validateSerOb()
        self.serob.write(b'on\r')

    def off(self):
        """Turn arena LEDs off."""
        self._validateSerOb()
        self.serob.write(b'off\r')

    def reset(self):
        """Reset the arena controller."""
        self._validateSerOb()
        self.serob.write(b'reset\r')

    def open(self):
        """Open the underlying serial connection."""
        self.serob.open()

    def _validateSerOb(self):
        """Raise `NotConnectedException` if the serial port is not open."""
        if not self.serob.is_open:
            raise NotConnectedException('connection has not been opened. Call .open() or use with()')

    def __enter__(self):
        """Open the serial port on context-manager entry and return self."""
        if not self.serob.is_open:
            self.serob.open()

        return self
    
    def __exit__(self, type, value, traceback):
        """Turn off LEDs and IR, then close the serial port on exit."""
        self.off()
        self.ir(0)
        self.close()
    
    def close(self):
        """Close the serial port and clear the `serob` reference."""
        self.serob.close()
        self.serob = None

    def write(self, cmd):
        """Write a raw byte command to the serial port, appending `\\r` if missing.
        Args:
            cmd (bytes): Command bytes to send.
        Returns:
            int: Number of bytes written.
        """
        if not cmd[-1]==b'\r':
            cmd = cmd+b'\r'
        return self.serob.write(cmd)

