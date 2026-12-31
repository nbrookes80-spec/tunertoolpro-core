"""Check-engine lamp state and readiness monitors (SAE J1979 Mode 01 PID 01). No Kivy, no I/O.

A monitor is a self-test the engine computer runs while driving. Clearing codes sets them all back to "not
ready", which is why an inspection can fail straight after a clear.
"""

from collections import namedtuple

# lamp_on: the check-engine light is commanded on. code_count: confirmed emissions codes.
# monitors: {name: True when complete} for the monitors this car has.
Readiness = namedtuple('Readiness', 'lamp_on code_count monitors')

COMMON = ('Misfire', 'Fuel system', 'Components')
SPARK = ('Catalyst', 'Heated catalyst', 'Evaporative system', 'Secondary air', 'A/C refrigerant',
         'Oxygen sensor', 'Oxygen sensor heater', 'EGR or VVT system')
DIESEL = ('NMHC catalyst', 'NOx aftertreatment', None, 'Boost pressure', None,
          'Exhaust gas sensor', 'Particulate filter', 'EGR or VVT system')


def decode(data):
    """The four data bytes A, B, C, D of PID 0101 -> Readiness."""
    a, b, c, d = data[:4]
    monitors = {}
    for bit, name in enumerate(COMMON):
        if b & (1 << bit):
            monitors[name] = not b & (0x10 << bit)
    for bit, name in enumerate(DIESEL if b & 0x08 else SPARK):
        if name and c & (1 << bit):
            monitors[name] = not d & (1 << bit)
    return Readiness(bool(a & 0x80), a & 0x7F, monitors)
