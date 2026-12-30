"""
This module imports functionality for interfacing with ESP32-CAM and Tasmota devices.
The physical MQTT button runs in its own service.

The module integrates external modules to provide a unified interface for working with connected IoT devices like
smart buttons, cameras, and generic Tasmota-enabled devices, facilitating seamless communication and operation.
"""
from .esp32cam import *
from .tasmota import *
