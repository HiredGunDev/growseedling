# decoder.py

# TODO: Battery is NOT correctly decoded here.

def decode_gvh5100_manufacturer_data(manufacturer_data):
    """Decode manufacturer data for GVH5100 devices."""
    if len(manufacturer_data) >= 7:
        temp_bytes = manufacturer_data[2:5]
        temp_raw = int.from_bytes(temp_bytes, byteorder='big', signed=False)
        temp_raw_str = f"{temp_raw:06d}"
        temperature = int(temp_raw_str[:3]) / 10.0
        humidity = int(temp_raw_str[3:]) / 10.0
        battery = manufacturer_data[6]
        return {
            "temperature": temperature,
            "humidity": humidity,
            "battery": battery,
        }
    elif len(manufacturer_data) >= 6:
        temp_bytes = manufacturer_data[2:5]
        temp_raw = int.from_bytes(temp_bytes, byteorder='big', signed=False)
        temp_raw_str = f"{temp_raw:06d}"
        temperature = int(temp_raw_str[:3]) / 10.0
        humidity = int(temp_raw_str[3:]) / 10.0
        return {
            "temperature": temperature,
            "humidity": humidity,
            "battery": None,
        }
    else:
        return None
