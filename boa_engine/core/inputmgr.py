import pygame
from pygame._sdl2 import controller


class InputManager:
    def __init__(self, controller_manager):
        self.controller_manager = controller_manager

        pygame.init()
        pygame.joystick.init()
        controller.init()

        print("Joystick initialized:", pygame.joystick.get_init())
        print("Controller initialized:", controller.get_init())

        self.controllers = {}

        for i in range(pygame.joystick.get_count()):
            self.add_controller(i)

        # Keyboard
        self.keys = {
            name[2:].upper(): getattr(pygame, name)
            for name in dir(pygame)
            if name.startswith("K_")
        }

        # Mouse
        self.mouse = {"LEFT": 1, "MIDDLE": 2, "RIGHT": 3, "X1": 4, "X2": 5}

        # Controller buttons
        self.buttons = {
            name.removeprefix("CONTROLLER_BUTTON_"): getattr(pygame, name)
            for name in dir(pygame)
            if name.startswith("CONTROLLER_BUTTON_")
        }

        # Controller axis
        self.axes = {
            name.removeprefix("CONTROLLER_AXIS_"): getattr(controller, name)
            for name in dir(controller)
            if name.startswith("CONTROLLER_AXIS_")
            and isinstance(getattr(controller, name), int)
        }

    def bind_action(self, settings, action, *, keyboard=None, gamepad=None):
        """Register configurable bindings; empty string disables a device."""
        self._action_settings = settings
        for device, value, names in (
            ("keyboard", keyboard, self.keys),
            ("controller", gamepad, self.buttons),
        ):
            key = f"input.{action}.{device}"
            settings.register(
                key,
                (value or "").upper(),
                validator=lambda v, names=names: not v or v.upper() in names,
            )

    def just_action_pressed(self, action, event, instance_id=None):
        settings = self._action_settings
        key = settings.get(f"input.{action}.keyboard")
        button = settings.get(f"input.{action}.controller")
        return bool(
            (key and self.just_pressed(key, event))
            or (button and self.just_controller_pressed(button, event, instance_id))
        )

    # Pressed and on hold actions
    def is_pressed(self, key):
        key_code = self.keys.get(key.upper())

        if key_code is None:
            return False

        return pygame.key.get_pressed()[key_code]

    # Only pressed once
    def just_pressed(self, key, event):
        key_code = self.keys.get(key.upper())

        if key_code is None:
            return False

        return (
            event.type == pygame.KEYDOWN
            and event.key == key_code
            and not getattr(event, "repeat", False)
        )

    # Mouse button actions
    def is_mouse_pressed(self, button):
        button_code = self.mouse.get(button.upper())

        if button_code is None:
            return False

        pressed = pygame.mouse.get_pressed(5)
        return pressed[button_code - 1]

    # Controller buttons
    def is_button_pressed(self, gamepad, button):
        button_code = self.buttons.get(button.upper())

        if button_code is None:
            return False

        return bool(gamepad.get_button(button_code))

    # Controller axis buttons
    def get_axis(self, gamepad, axis):
        axis_code = self.axes.get(axis.upper())

        if axis_code is None:
            return 0.0

        value = gamepad.get_axis(axis_code)

        if axis.upper().startswith("TRIGGER"):
            return max(0.0, value / 32767.0)

        return max(-1.0, min(1.0, value / 32767.0))

    # Add controller to list for hotplug
    def add_controller(self, device_index):
        if not controller.is_controller(device_index):
            print(f"> Device {device_index} is not a supported controller")
            return False

        gamepad = controller.Controller(device_index)

        instance_id = gamepad.as_joystick().get_instance_id()

        self.controllers[instance_id] = gamepad

        print(f"> Controller connected: {instance_id}")
        return True

    # Remove controllers from list for hotplug
    def remove_controller(self, instance_id):
        gamepad = self.controllers.pop(instance_id, None)

        if gamepad is None:
            return False

        gamepad.quit()

        print(f"> Controller disconnected: {instance_id}")
        return True

    def just_controller_pressed(
        self,
        button: str,
        event: pygame.event.Event,
        instance_id: int | None = None,
    ) -> bool:
        """Returns True when a controller button is pressed."""

        if event.type != pygame.CONTROLLERBUTTONDOWN:
            return False

        button_id = self.buttons.get(button.upper())

        if button_id is None:
            return False

        if instance_id is not None:
            if (
                getattr(event, "instance_id", getattr(event, "which", None))
                != instance_id
            ):
                return False

        return event.button == button_id

    def is_controller_pressed(
        self,
        button: str,
        instance_id: int,
    ) -> bool:
        """Returns True while a controller button is held."""

        gamepad = self.controllers.get(instance_id)

        if gamepad is None:
            return False

        button_id = self.buttons.get(button.upper())

        if button_id is None:
            return False

        return bool(gamepad.get_button(button_id))

    def get_controller_axis(self, axis: str, instance_id: int) -> float:
        info = self.controller_manager.controllers.get(instance_id)

        if info is None:
            print("DEBUG: Controller not found!", instance_id)
            return 0.0

        joystick = info.get("joystick")

        if joystick is None:
            print("DEBUG: Joystick object missing!")
            return 0.0

        axis_map = {
            "LEFTX": 1,
            "LEFTY": 0,
            "RIGHTX": 4,
            "RIGHTY": 3,
            "TRIGGERLEFT": 2,
            "TRIGGERRIGHT": 5,
        }

        axis_id = axis_map.get(axis.upper())

        if axis_id is None:
            print("DEBUG: Unknown axis:", axis)
            return 0.0

        if axis_id >= joystick.get_numaxes():
            print("DEBUG: Axis out of range:", axis_id)
            return 0.0

        value = joystick.get_axis(axis_id)

        if abs(value) > 0.1:
            print(f"DEBUG: {axis} = {value:.3f}")

        return value

    # Controller manager (kinda)
    def handle_event(self, event):
        if event.type == pygame.JOYDEVICEADDED:
            self.add_controller(event.device_index)

        elif event.type == pygame.JOYDEVICEREMOVED:
            self.remove_controller(event.instance_id)
