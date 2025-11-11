# config.py

# Emergency Timeout / Shutdown
EMERGENCY_TIMEOUT = 10  # Minutes without a BLE Update

# BLE Configuration
BLE_DEVICE_NAME_PREFIX = "GVH5100_627A"
BLE_MANUFACTURER_ID = 1

# Kasa Configuration
KASA_DEVICE_ALIAS = "seedlings"
FAN_ALIAS = "Fan"
LIGHTS_ALIAS = "Lights"
HUMIDIFIER_ALIAS = "Humidifier"
HEATER_ALIAS = "Heater"

# Temperature Control
TEMPERATURE_THRESHOLD_F = 75.0  # Fahrenheit Fan On / Off
HEATER_THRESHOLD_F = 70.00  # Heater On / Off

# Humidity Control
HUMIDITY_THRESHOLD = 40.0  # Percent

# Lighting Schedule (24-hour format)
LIGHTS_ON_TIME = "06:00"   # 6 AM
LIGHTS_OFF_TIME = "18:00"  # 6 PM

# Scan and Control Intervals
BLE_SCAN_INTERVAL_SECONDS = 30
LIGHT_CONTROL_INTERVAL_SECONDS = 30

# Logging Configuration
LOG_LEVEL = "INFO"  # Options: DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_FORMAT = "{time:YYYY-MM-DD HH:mm:ss} - {name} - {level} - {message}"
