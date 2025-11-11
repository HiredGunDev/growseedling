
import asyncio
import argparse
from sensors import handle_advertisement, start_scanning
from controller import GrowController
from logger import setup_logger
import config
import datetime

logger = setup_logger(__name__)


def parse_arguments():
    """Parse command-line arguments for sensor ID and powerstrip alias."""
    parser = argparse.ArgumentParser(description="Grow Controller Application")
    parser.add_argument(
        "--sensor-id",
        type=str,
        required=True,
        help="Sensor ID prefix (e.g., Govee_AAAA)"
    )
    parser.add_argument(
        "--powerstrip-alias",
        type=str,
        required=True,
        help="Alias of the Kasa powerstrip (e.g., seedlings)"
    )
    args = parser.parse_args()

    # Basic validation (e.g., format)
    if not args.sensor_id.startswith("GVH5100_"):
        parser.error("Sensor ID must start with 'GVH5100_'")

    if not args.powerstrip_alias:
        parser.error("Powerstrip alias cannot be empty")

    return args


async def monitor_devices(sensor_id, powerstrip_alias):
    """Monitor BLE advertisements and control the Kasa device."""
    logger.info("Initializing Grow Controller...")
    controller = GrowController(alias=powerstrip_alias)
    await controller.initialize()

    if not controller.strip:
        logger.error(f"Cannot proceed without the Kasa device '{powerstrip_alias}'. Exiting.")
        return

    logger.info("Starting BLE device scan...")
    action_interval = config.LIGHT_CONTROL_INTERVAL_SECONDS
    lighting_interval = config.LIGHT_CONTROL_INTERVAL_SECONDS
    log_interval = action_interval * 2  # Twice the control interval
    last_action_time = datetime.datetime.now()
    last_log_time = datetime.datetime.now()
    last_lighting_time = datetime.datetime.now()
    ble_update_counter = 0

    def callback(device, advertisement_data):
        nonlocal ble_update_counter
        # Filter devices based on the provided sensor_id
        if device.name and device.name.startswith(sensor_id):
            data = handle_advertisement(device, advertisement_data)
            if data:
                controller.last_state = {
                    "temperature": data["temperature"] * 1.8 + 32,  # Convert to Fahrenheit
                    "humidity": data["humidity"],
                    "battery": data["battery"],
                }
                controller.last_ble_update = datetime.datetime.now()
                ble_update_counter += 1

    scanner = await start_scanning(callback)

    try:
        while True:
            now = datetime.datetime.now()
            await controller.check_ble_timeout()

            # Log sensor state periodically
            if (now - last_log_time).total_seconds() >= log_interval:
                if controller.last_state["temperature"] is not None and controller.last_state["humidity"] is not None:
                    if ble_update_counter > 0:
                        logger.info(
                            f"U:{ble_update_counter} "
                            f"T: {controller.last_state['temperature']:.2f}°F, "
                            f"H: {controller.last_state['humidity']:.2f}%, "
                            f"B: {controller.last_state.get('battery', 'N/A')}%"
                        )
                    else:
                        logger.warning(
                            f"U:{ble_update_counter} "
                            f"T: {controller.last_state['temperature']:.2f}°F, "
                            f"H: {controller.last_state['humidity']:.2f}%, "
                            f"B: {controller.last_state.get('battery', 'N/A')}%"
                        )
                ble_update_counter = 0
                last_log_time = now

            # Perform actions periodically
            if (now - last_action_time).total_seconds() >= action_interval:
                await controller.control_action()
                last_action_time = now

            # Control lighting periodically
            if (now - last_lighting_time).total_seconds() >= lighting_interval:
                await controller.control_lights()
                last_lighting_time = now

            await asyncio.sleep(1)  # Avoid busy-looping
    except KeyboardInterrupt:
        logger.info("Stopping scan...")
        await scanner.stop()
    except Exception as e:
        logger.error(f"Unexpected error in monitoring loop: {e}")


if __name__ == "__main__":
    args = parse_arguments()
    asyncio.run(monitor_devices(args.sensor_id, args.powerstrip_alias))
