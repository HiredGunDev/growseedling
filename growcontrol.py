import asyncio
import datetime
from bleak import BleakScanner
from kasa import Discover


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


def handle_advertisement(device, advertisement_data):
    """Process BLE advertisement data to extract and display manufacturer data."""
    if not advertisement_data.manufacturer_data:
        return None
    manufacturer_data = advertisement_data.manufacturer_data.get(1)
    if not manufacturer_data:
        return None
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
    return data


class GrowController:
    def __init__(self, alias):
        self.alias = alias
        self.strip = None
        self.fan_is_on = False
        self.lights_are_on = False

    async def initialize(self):
        """Discover Kasa devices and find the one with the specified alias."""
        print("Discovering Kasa devices...")
        devices = await Discover.discover()
        for dev in devices.values():
            await dev.update()
            if dev.alias == self.alias:
                self.strip = dev
                print(f"Found device: {dev.alias} at {dev.host}")
                break
        else:
            print(f"Device with alias '{self.alias}' not found.")
            self.strip = None

    async def control_fan(self, temperature):
        """Control the fan based on the temperature."""
        if self.strip is None:
            print("No Kasa device found to control.")
            return
        try:
            if temperature > 80 and not self.fan_is_on:
                print("Temperature exceeds 80°F. Turning fan on.")
                await self.strip.update()
                for plug in self.strip.children:
                    if plug.alias == 'Fan':
                        await plug.turn_on()
                        self.fan_is_on = True
                        print("Fan turned on.")
                        break
                else:
                    print("No plug with alias 'Fan' found.")
            elif temperature <= 80 and self.fan_is_on:
                print("Temperature is below or equal to 80°F. Turning fan off.")
                await self.strip.update()
                for plug in self.strip.children:
                    if plug.alias == 'Fan':
                        await plug.turn_off()
                        self.fan_is_on = False
                        print("Fan turned off.")
                        break
                else:
                    print("No plug with alias 'Fan' found.")
        except Exception as e:
            print(f"Error controlling fan: {e}")

    async def control_lights(self):
        """Control the lights based on the time of day."""
        if self.strip is None:
            print("No Kasa device found to control.")
            return
        now = datetime.datetime.now().time()
        on_time = datetime.time(5, 0)  # Lights on at 05:00
        off_time = datetime.time(23, 0)  # Lights off at 23:00
        try:
            if on_time <= now < off_time and not self.lights_are_on:
                print("Time is within light on cycle. Turning lights on.")
                await self.strip.update()
                for plug in self.strip.children:
                    if plug.alias == 'Lights':
                        await plug.turn_on()
                        self.lights_are_on = True
                        print("Lights turned on.")
                        break
                else:
                    print("No plug with alias 'Lights' found.")
            elif (now >= off_time or now < on_time) and self.lights_are_on:
                print("Time is outside light on cycle. Turning lights off.")
                await self.strip.update()
                for plug in self.strip.children:
                    if plug.alias == 'Lights':
                        await plug.turn_off()
                        self.lights_are_on = False
                        print("Lights turned off.")
                        break
                else:
                    print("No plug with alias 'Lights' found.")
        except Exception as e:
            print(f"Error controlling lights: {e}")


async def monitor_devices():
    """Monitor BLE advertisements and control the Kasa device."""
    print("Initializing Grow Controller...")
    controller = GrowController(alias='3bar')
    await controller.initialize()
    print("Starting BLE device scan...")
    scanner = BleakScanner()

    def callback(device, advertisement_data):
        if "GVH5100_627A" in (device.name or ""):
            data = handle_advertisement(device, advertisement_data)
            if data:
                temperature = data['temperature'] * 1.8 + 32
                asyncio.create_task(controller.control_fan(temperature))

    scanner.register_detection_callback(callback)
    await scanner.start()

    try:
        while True:
            await controller.control_lights()  # Periodically check lights
            await asyncio.sleep(30)
    except KeyboardInterrupt:
        print("Stopping scan...")
        await scanner.stop()


if __name__ == "__main__":
    asyncio.run(monitor_devices())
