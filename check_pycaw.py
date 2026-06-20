"""Diagnose pycaw exports"""
import pycaw
print(f"pycaw version: {getattr(pycaw, '__version__', 'unknown')}")
print(f"pycaw file: {pycaw.__file__}")

import pycaw.constants
print(f"\npycaw.constants: {dir(pycaw.constants)}")

from pycaw.pycaw import AudioUtilities
print(f"\n=== AudioUtilities methods ===")
print([m for m in dir(AudioUtilities) if not m.startswith('_')])

# Try imports
for mod_name in ['pycaw.api.endpointvolume', 'pycaw.api.audioclient', 'pycaw.api.mmdeviceenumerator']:
    try:
        mod = __import__(mod_name, fromlist=[''])
        print(f"\n{mod_name}:")
        print([x for x in dir(mod) if 'Audio' in x or 'Volume' in x or 'Device' in x or 'Client' in x])
    except Exception as e:
        print(f"\n{mod_name}: ERROR - {e}")