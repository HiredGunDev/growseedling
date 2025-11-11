# growcontrol_demo.py

import asyncio
from datetime import datetime
import random
from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Static, TextLog, Input
from textual.containers import Container, Vertical, Horizontal, Grid
from textual.reactive import reactive
from textual import events

class EnvironmentWidget(Static):
    temperature = reactive(0.0)
    humidity = reactive(0.0)
    lights_on = reactive(False)
    humidifier_on = reactive(False)
    heater_on = reactive(False)
    fan_on = reactive(False)

    def __init__(self, name: str, **kwargs):
        super().__init__(**kwargs)
        self.name = name

    def on_mount(self):
        self.set_interval(5.0, self.update_environment)

    def render(self):
        lines = []
        lines.append(f"[bold]{self.name}[/bold]")
        lines.append(f"Temp: {self.temperature:.1f}°F")
        lines.append(f"Humidity: {self.humidity:.1f}%")
        lines.append(f"Lights: {'On' if self.lights_on else 'Off'}")
        lines.append(f"Humidifier: {'On' if self.humidifier_on else 'Off'}")
        lines.append(f"Heater: {'On' if self.heater_on else 'Off'}")
        lines.append(f"Fan: {'On' if self.fan_on else 'Off'}")
        return "\n".join(lines)

    def update_environment(self):
        self.temperature = random.uniform(70, 90)
        self.humidity = random.uniform(60, 90)
        self.lights_on = random.choice([True, False])
        self.humidifier_on = random.choice([True, False])
        self.heater_on = random.choice([True, False])
        self.fan_on = random.choice([True, False])

class CommandLineWidget(Input):
    def __init__(self, **kwargs):
        super().__init__(placeholder="Command>", **kwargs)

    async def on_key(self, event: events.Key):
        if event.key == "enter":
            command = self.value
            self.value = ""
            await self.app.handle_command(command)

class GrowControlApp(App):

    CSS = """
    Screen {
        layout: grid;
        grid-size: 4 4;
        grid-gutter: 1 1;
        grid-columns: 1fr 1fr;
        grid-rows: 1fr 1fr;
    }
    #env1 {
        grid-column-start: 1;
        grid-column-end: 3;
        grid-row-start: 1;
        grid-row-end: 2;
        border: heavy green;
    }
    #env2 {
        grid-column-start: 1;
        grid-row-start: 2;
        border: heavy blue;
    }
    #env3 {
        grid-column-start: 2;
        grid-row-start: 2;
        border: heavy yellow;
    }
    #env4 {
        grid-column-start: 2;
        grid-row-start: 2;
        border: heavy red;
    }
    #log {
        dock: right;
        width: 40%;
        border: heavy white;
    }
    #command_line {
        dock: bottom;
        height: 3;
        border: heavy magenta;
    }
    """

    def compose(self) -> ComposeResult:
        yield Header()
        yield Footer()
        yield EnvironmentWidget("Environment 1", id="env1")
        yield EnvironmentWidget("Environment 2", id="env2")
        yield EnvironmentWidget("Environment 3", id="env3")
        yield EnvironmentWidget("Plenum (Env 4)", id="env4")
        yield TextLog(id="log")
        yield CommandLineWidget(id="command_line")

    async def handle_command(self, command):
        log = self.query_one(TextLog)
        log.write(f"Executed command: {command}")

    def action_quit(self):
        self.exit()

if __name__ == "__main__":
    GrowControlApp().run()
