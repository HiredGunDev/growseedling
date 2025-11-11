from bleak import BleakScanner
from decoder import decode_gvh5100_manufacturer_data
from logger import setup_logger
import config

logger = setup_logger(__name__)


def handle_advertisement(device, advertisement_data):
    """Process BLE advertisement data to extract and display manufacturer data."""
    if not advertisement_data.manufacturer_data:
        return None
    manufacturer_data = advertisement_data.manufacturer_data.get(config.BLE_MANUFACTURER_ID)
    if not manufacturer_data:
        return None
    data = decode_gvh5100_manufacturer_data(manufacturer_data)
    if data:
        temperature_f = data['temperature'] * 1.8 + 32
        humidity = data['humidity']
        logger.debug(f"T: {temperature_f:.2f}°F, H:{humidity:.2f}%, B:{data['battery']}% ")
    else:
        logger.warning("Could not decode manufacturer data.")
    return data


async def start_scanning(callback):
    """Start BLE scanning with a given callback."""
    scanner = BleakScanner()
    scanner.register_detection_callback(callback)
    await scanner.start()
    logger.info("BLE scanning started.")
    return scanner
