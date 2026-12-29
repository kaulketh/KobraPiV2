""" dummy secrets file, no public deployment ;-)"""
# page auth
page_user = "******"
page_pass = "******"

# telegram
telegram_token = "******"
telegram_chat_id = "******"

# ips
cam_ips = "******", "******", "******"
tsm_ips = "******", "******", "******", "******"

# service names
systemd = (  # "******web.service", , # currently disabled
    "******power.service",
    "******bot.service",
    "******fan_control.service",
    "******button_mqtt.service",
    "******fjell.service",
    "service-check.timer",
)

# MQTT Setup
broker = "******"
printer_topic = "******"
light_topic = "******"
power_suffix = "******"
mqtt_port = 0000
