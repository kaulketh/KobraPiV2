"""
This module provides functionality to manage a printer and enclosure light system using
an MQTT-based communication protocol and GPIO interactions on a Raspberry Pi. It allows
users to control printer and light power states with a physical button and visualize
printer status through an LED.

Classes and Functions:
- on_connect: Handles MQTT connection event.
- on_disconnect: Logs MQTT disconnections.
- on_message: Handles MQTT message reception and updates states.
- update_led: Updates LED state based on printer state.
- waiting_animation: Provides a flashing animation while printer state is unknown.
- toggle_light_only: Toggles only the light state.
- set_all: Toggles both printer and light states based on a desired state.
"""
import os
import signal
import sys
import threading
import time

import RPi.GPIO as GPIO
import paho.mqtt.client as mqtt

# add a parent directory (..) to sys.path to avoid possible import problems
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import bot
import auth

# Main setup
chat_id = auth.CHAT_ID
printer_state = False
light_state = False
printer_known = False
light_known = False
stop_event = threading.Event()
LONG_PRESS = 2

# GPIO Setup
BUTTON_PIN = 17
LED_PIN = 22

# MQTT Setup
broker = auth.broker
printer_topic = auth.printer_topic
light_topic = auth.light_topic
power_suffix = auth.power_suffix
mqtt_port = auth.mqtt_port
KEEP_ALIVE = 60


# ---------------- MQTT ----------------
def on_connect(client, userdata, flags, reason_code, props):
    _ = userdata, flags, props  # unused
    sys.stdout.write(f"MQTT connected: {reason_code}\n")

    client.subscribe(f"stat/{printer_topic}/{power_suffix}")
    client.subscribe(f"stat/{light_topic}/{power_suffix}")

    # Initial State (fallback if no retained)
    client.publish(f"cmnd/{printer_topic}/{power_suffix}", "")
    client.publish(f"cmnd/{light_topic}/{power_suffix}", "")


def on_disconnect(client, userdata, flags, reason_code, props):
    _ = client, userdata, flags, props  # unused
    sys.stdout.write(f"MQTT disconnected: {reason_code}\n")


def on_message(client, userdata, msg):
    _ = client, userdata  # unused
    global printer_state, light_state, printer_known, light_known

    payload = msg.payload.decode()

    if msg.topic == f"stat/{printer_topic}/{power_suffix}":
        printer_state = (payload == "ON")
        printer_known = True
        update_led()

    elif msg.topic == f"stat/{light_topic}/{power_suffix}":
        light_state = (payload == "ON")
        light_known = True

    sys.stdout.write(f"{msg.topic} = {payload}\n")


# ---------------- LED ----------------
def update_led():
    if not printer_known:
        return
    GPIO.output(LED_PIN, GPIO.HIGH if printer_state else GPIO.LOW)


def waiting_animation():
    """Flashes until a status is known"""
    while not printer_known and not stop_event.is_set():
        GPIO.output(LED_PIN, GPIO.HIGH)
        if stop_event.wait(0.2) or printer_known:
            break
        GPIO.output(LED_PIN, GPIO.LOW)
        stop_event.wait(0.2)
    if not stop_event.is_set():
        update_led()


# ---------------- ACTIONS ----------------
def toggle_light_only(client):
    client.publish(f"cmnd/{light_topic}/{power_suffix}", "TOGGLE")
    threading.Thread(target=delayed_bot_update, daemon=True).start()


def set_all(client, on: bool):
    cmd = "ON" if on else "OFF"
    client.publish(f"cmnd/{printer_topic}/{power_suffix}", cmd)
    client.publish(f"cmnd/{light_topic}/{power_suffix}", cmd)
    threading.Thread(target=delayed_bot_update, daemon=True).start()


def delayed_bot_update():
    sys.stdout.write(f"Consider changes - bot update required\n")
    time.sleep(1.5 * LONG_PRESS)
    bot.state_update(chat_id, bot.EXT_TXT)


def poll_button(client):
    while True:
        if GPIO.input(BUTTON_PIN) != GPIO.LOW:
            time.sleep(0.05)
            continue

        press_started = time.monotonic()
        long_press_triggered = False
        while GPIO.input(BUTTON_PIN) == GPIO.LOW:
            duration = time.monotonic() - press_started
            if duration >= LONG_PRESS and not long_press_triggered:
                long_press_triggered = True
                if printer_known:
                    sys.stdout.write("Long press \u2192 All (state based)\n")
                    set_all(client, not printer_state)
                else:
                    sys.stdout.write("Printer state unknown \u2192 ignore long press\n")
            time.sleep(0.01)

        if not long_press_triggered:
            sys.stdout.write("Short press \u2192 Light\n")
            toggle_light_only(client)
        time.sleep(0.3)  # debounce


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect

    def request_shutdown(signum, frame):
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, request_shutdown)
    blink_thread = threading.Thread(target=waiting_animation, daemon=True)

    try:
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(BUTTON_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        GPIO.setup(LED_PIN, GPIO.OUT, initial=GPIO.LOW)
        client.connect(broker, mqtt_port, KEEP_ALIVE)
        client.loop_start()
        blink_thread.start()
        poll_button(client)
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()
        if blink_thread.ident is not None:
            blink_thread.join()
        client.disconnect()
        client.loop_stop()
        GPIO.cleanup()


if __name__ == "__main__":
    main()
