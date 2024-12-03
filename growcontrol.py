import asyncio
from bleak import BleakScanner

def decode_gvh5100_manufacturer_data(manufacturer_data):
    """Decode manufacturer data for GVH5100 devices."""
    if len(manufacturer_data) >= 7:
        # Extract the 3-byte raw value from indices 2 to 4
        temp_bytes = manufacturer_data[2:5]
        temp_raw = int.from_bytes(temp_bytes, byteorder='big', signed=False)

        # Convert temp_raw to a 6-digit string with leading zeros
        temp_raw_str = f"{temp_raw:06d}"

        # Extract temperature and humidity
        temperature = int(temp_raw_str[:3]) / 10.0  # First 3 digits
        humidity = int(temp_raw_str[3:]) / 10.0     # Last 3 digits

        # Extract battery level from index 6
        battery = manufacturer_data[6]  # Battery level as percentage

        return {
            "temperature": temperature,
            "humidity": humidity,
            "battery": battery,
        }
    elif len(manufacturer_data) >= 6:
        # For shorter manufacturer data, extract temperature and humidity only
        temp_bytes = manufacturer_data[2:5]
        temp_raw = int.from_bytes(temp_bytes, byteorder='big', signed=False)

        # Convert temp_raw to a 6-digit string with leading zeros
        temp_raw_str = f"{temp_raw:06d}"

        # Extract temperature and humidity
        temperature = int(temp_raw_str[:3]) / 10.0  # First 3 digits
        humidity = int(temp_raw_str[3:]) / 10.0     # Last 3 digits

        return {
            "temperature": temperature,
            "humidity": humidity,
            "battery": None,
        }
    else:
        return None

def handle_advertisement(device, advertisement_data):
    """Process BLE advertisement data to extract and display manufacturer data."""
    if not advertisement_data.manufacturer_data:
        return

    manufacturer_data = advertisement_data.manufacturer_data.get(1)
    if not manufacturer_data:
        return

    data = decode_gvh5100_manufacturer_data(manufacturer_data)

    print(f"\nDevice {device.name} ({device.address}) - RSSI: {advertisement_data.rssi}")
    print(f"Manufacturer Data: {manufacturer_data.hex()}")

    if data:
        print(f"Temperature: {data['temperature'] * 1.8 + 32:.2f}°F")
        print(f"Humidity: {data['humidity']:.2f}%")
        if data['battery'] is not None:
            print(f"Battery Level: {data['battery']}%")
        else:
            print("Battery Level: Not available")
    else:
        print("Could not decode manufacturer data.")

async def monitor_devices():
    """Monitor BLE advertisements."""
    print("Scanning for devices...")
    scanner = BleakScanner()

    def callback(device, advertisement_data):
        if "GVH5100" in (device.name or ""):
            handle_advertisement(device, advertisement_data)

    scanner.register_detection_callback(callback)
    await scanner.start()

    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("Stopping scan...")
        await scanner.stop()

if __name__ == "__main__":
    asyncio.run(monitor_devices())
