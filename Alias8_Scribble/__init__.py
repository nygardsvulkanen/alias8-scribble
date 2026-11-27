# Alias8_Scribble - Ableton Live control surface script for the Livid Alias 8.
# Install: copy this folder to  ~/Music/Ableton/User Library/Remote Scripts/
# then choose "Alias8_Scribble" under Settings > Link, Tempo & MIDI > Control Surface.

from .Alias8Scribble import Alias8Scribble


def create_instance(c_instance):
    return Alias8Scribble(c_instance)
