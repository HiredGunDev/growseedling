import datetime

from kasa import Discover, SmartPlug
import config
from config import HUMIDITY_THRESHOLD
from logger import setup_logger
from pyvesync import VeSync


logger = setup_logger(__name__)


class GrowController:
    def __init__(self, alias):
        self.alias = alias
        self.strip = None
        self.last_state = {"temperature": None, "humidity": None}
        self.last_ble_update = datetime.datetime.now()
        self.alarm_triggered = False

        self.vesync_manager = None
        self.humidifier = None

        # Track the last time a device changed state.
        # Prepopulate using the known aliases from config.
        self.device_last_timestamps = {
            config.HEATER_ALIAS: {"on": None, "off": None},
            config.FAN_ALIAS: {"on": None, "off": None},
            config.HUMIDIFIER_ALIAS: {"on": None, "off": None},
            config.LIGHTS_ALIAS: {"on": None, "off": None},
        }

    async def initialize(self):
        """Discover Kasa devices and find the one with the specified alias."""
        logger.info("Discovering Kasa devices...")
        try:
            devices = await Discover.discover()
        except Exception as e:
            logger.error(f"Error during device discovery: {e}")
            devices = {}

        if not devices:
            logger.warning("No Kasa devices found during discovery.")
            return

        for dev in devices.values():
            try:
                await dev.update()
                if dev.alias and dev.alias.lower() == self.alias.lower():
                    self.strip = dev
                    logger.info(f"Found device: {dev.alias} at {dev.host}")
                    break
            except Exception as e:
                logger.error(f"Error updating device {dev.alias}: {e}")

        if not self.strip:
            logger.warning(f"Device with alias '{self.alias}' not found.")

        logger.info("Initializing VeSync connection...")
        try:
            from pyvesync import VeSync
            self.vesync_manager = VeSync("bill@hiredgun.dev", "Levoit5522t", "EDT", debug=False, redact=False)
            self.vesync_manager.login()
            self.vesync_manager.get_devices()
        
            if self.vesync_manager.fans:
                self.humidifier = self.vesync_manager.fans[0]
                logger.info(f"Found VeSync humidifier: {self.humidifier.device_name}")
            else:
                logger.warning("No VeSync humidifier devices found.")
        except Exception as e:
            logger.error(f"Error initializing VeSync: {e}")
            self.vesync_manager = None
            self.humidifier = None

    async def _get_plug_by_alias(self, plug_alias: str) -> SmartPlug:
        """Retrieve a plug by its alias."""
        if self.strip is None:
            logger.warning("No Kasa device found to retrieve plugs.")
            return None

        try:
            await self.strip.update()
            for plug in self.strip.children:
                if plug.alias.lower() == plug_alias.lower():
                    await plug.update()
                    return plug
            logger.warning(f"No plug with alias '{plug_alias}' found.")
        except Exception as e:
            logger.error(f"Error updating plugs: {e}")
        return None

    def log_device_transition(self, device_alias: str, new_state: str):
        """
        Logs a uniform message for device state transitions.
        new_state should be "on" or "off".
        The log message will be:
          "<device_alias> <new_state>, after <hh:mm:ss> <opposite>."
        """
        now = datetime.datetime.now()
        # Determine the opposite state key.
        opposite = "off" if new_state == "on" else "on"
        last_opposite = self.device_last_timestamps.get(device_alias, {}).get(opposite)
        if last_opposite is None:
            delta_str = "00:00:00"
        else:
            delta = now - last_opposite
            delta_str = self.format_timedelta(delta)
        # Update the timestamp for the new state.
        if device_alias not in self.device_last_timestamps:
            self.device_last_timestamps[device_alias] = {}
        self.device_last_timestamps[device_alias][new_state] = now

        message = f"{device_alias} {new_state}, after {delta_str} {opposite}."
        logger.info(message)

    @staticmethod
    def format_timedelta(td: datetime.timedelta) -> str:
        """
        Formats a timedelta as hh:mm:ss.
        """
        total_seconds = int(td.total_seconds())
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours:02}:{minutes:02}:{seconds:02}"

    async def control_action(self):
        """Perform actions based on the latest state at fixed intervals."""
        try:
            temperature = self.last_state["temperature"]
            humidity = self.last_state["humidity"]
            if temperature is not None:
                await self.control_heater(temperature)
            if humidity is not None:
                await self.control_humidifier(humidity)
            if temperature is not None and humidity is not None:
                await self.control_fan(temperature, humidity)
        except Exception as e:
            logger.error(f"Error in control action: {e}")

    async def control_lights(self):
        plug = await self._get_plug_by_alias(config.LIGHTS_ALIAS)
        if plug is None:
            return

        now = datetime.datetime.now()
        on_time = datetime.datetime.strptime(config.LIGHTS_ON_TIME, "%H:%M").time()
        duration = datetime.timedelta(hours=config.LIGHTS_ON_DURATION)

        # Construct today's on and off times
        today_on = datetime.datetime.combine(now.date(), on_time)
        today_off = today_on + duration

        # If it's before today's on_time, check if we are still within yesterday's lighting window
        if now < today_on:
            yesterday_on = today_on - datetime.timedelta(days=1)
            yesterday_off = yesterday_on + duration
            should_be_on = yesterday_on <= now < yesterday_off
        else:
            should_be_on = today_on <= now < today_off

        try:
            if should_be_on and not plug.is_on:
                await plug.turn_on()
                self.log_device_transition(config.LIGHTS_ALIAS, "on")
            elif not should_be_on and plug.is_on:
                await plug.turn_off()
                self.log_device_transition(config.LIGHTS_ALIAS, "off")
        except Exception as e:
            logger.error(f"Error controlling lights: {e}")

    async def control_fan(self, temperature_f, humidity):
        """Control the fan based on the temperature and humidity."""
        plug = await self._get_plug_by_alias(config.FAN_ALIAS)
        if plug is None:
            logger.warning(f"Cannot control fan: plug with alias '{config.FAN_ALIAS}' not found.")
            return

        try:
            if (temperature_f > config.TEMPERATURE_THRESHOLD_F or humidity > (HUMIDITY_THRESHOLD + 10)) and not plug.is_on:
                await plug.turn_on()
                self.log_device_transition(config.FAN_ALIAS, "on")
            elif (temperature_f <= config.TEMPERATURE_THRESHOLD_F and humidity <= (HUMIDITY_THRESHOLD + 2)) and plug.is_on:
                await plug.turn_off()
                self.log_device_transition(config.FAN_ALIAS, "off")
        except Exception as e:
            logger.error(f"Error controlling fan: {e}")

    async def control_humidifier(self, humidity):
        """Control the humidifier based on humidity with state reconciliation (just like KASA devices)."""
        if not self.humidifier:
            logger.warning("No humidifier available for control.")
            return

        try:
            # Always get fresh state from the device (just like KASA plugs)
            self.humidifier.get_details()
            actual_is_on = self.humidifier.is_on
        
            # Control logic identical to KASA devices - check actual state, then act if needed
            if humidity < config.HUMIDITY_THRESHOLD and not actual_is_on:
                self.humidifier.turn_on()
                self.log_device_transition(config.HUMIDIFIER_ALIAS, "on")
            elif humidity >= config.HUMIDITY_THRESHOLD and actual_is_on:
                self.humidifier.turn_off()
                self.log_device_transition(config.HUMIDIFIER_ALIAS, "off")
            
        except Exception as e:
            logger.error(f"Error controlling humidifier: {e}")

    async def control_heater(self, temperature_f):
        """Control the heater based on the temperature."""
        plug = await self._get_plug_by_alias(config.HEATER_ALIAS)
        if plug is None:
            logger.warning(f"Cannot control heater: plug with alias '{config.HEATER_ALIAS}' not found.")
            return

        try:
            if temperature_f > config.HEATER_THRESHOLD_F and plug.is_on:
                await plug.turn_off()
                self.log_device_transition(config.HEATER_ALIAS, "off")
            elif temperature_f <= config.HEATER_THRESHOLD_F and not plug.is_on:
                await plug.turn_on()
                self.log_device_transition(config.HEATER_ALIAS, "on")
        except Exception as e:
            logger.error(f"Error controlling heater: {e}")

    async def check_ble_timeout(self):
        """Check for BLE timeout and take emergency actions if needed."""
        elapsed = (datetime.datetime.now() - self.last_ble_update).total_seconds()
        if elapsed > config.EMERGENCY_TIMEOUT * 60:
            if not self.alarm_triggered:
                logger.error("BLE timeout: Triggering alarm.")
                self.alarm_triggered = True
                await self.emergency_shutdown()
        else:
            self.alarm_triggered = False

    async def emergency_shutdown(self):
        """Turn off all devices in case of emergency."""
        logger.warning("Performing emergency shutdown...")
        try:
            for alias in [config.FAN_ALIAS, config.HUMIDIFIER_ALIAS, config.HEATER_ALIAS]:
                plug = await self._get_plug_by_alias(alias)
                if plug and plug.is_on:
                    await plug.turn_off()
                    self.log_device_transition(alias, "off")
        except Exception as e:
            logger.error(f"Error during emergency shutdown: {e}")
