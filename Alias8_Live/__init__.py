# Alias8_Live - Ableton Live control surface script for the Livid Alias 8.
# Install: copy this folder to  ~/Music/Ableton/User Library/Remote Scripts/
# then choose "Alias8_Live" under Settings > Link, Tempo & MIDI > Control Surface.

from .Alias8Live import Alias8Live


def create_instance(c_instance):
    return Alias8Live(c_instance)
