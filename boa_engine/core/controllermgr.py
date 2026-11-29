from .eventbus import publish
from pathlib import Path
import pygame
import re


class ControllerManager:
    def __init__(self, assets_path="assets/controllers"):
        pygame.joystick.init()

        self.assets_path = Path(assets_path)
        self.controllers = {}
        self.image_cache = {}

        # SDL standard button -> PlayStation asset name
        self.playstation_buttons = {
            "A": "cross",
            "B": "circle",
            "X": "square",
            "Y": "triangle",
            "LEFTSHOULDER": "l1",
            "RIGHTSHOULDER": "r1",
            "TRIGGERLEFT": "l2",
            "TRIGGERRIGHT": "r2",
            "START": "start",
            "BACK": "select",
            "DPAD_UP": "dpad_up",
            "DPAD_DOWN": "dpad_down",
            "DPAD_LEFT": "dpad_left",
            "DPAD_RIGHT": "dpad_right",
        }

        for index in range(pygame.joystick.get_count()):
            self.add_controller(index)

    def detect_controller(self, name: str) -> tuple[str, str]:
        # Normalize name
        name = name.lower().strip()

        # Remove trademark symbols and annotations
        name = re.sub(r"\((?:r|tm|c)\)", "", name)
        name = re.sub(r"[®™©]", "", name)
        name = re.sub(r"[^a-z0-9]+", " ", name)
        name = " ".join(name.split())

        # Compact version for matching:
        # "PLAYSTATION(R)3 Controller" -> "playstation3controller"
        compact = name.replace(" ", "")

        def has(*patterns: str) -> bool:
            return any(pattern.replace(" ", "") in compact for pattern in patterns)

        # ==================== PLAYSTATION ====================

        # DualSense Edge (must be before DualSense)
        if has("dualsense edge", "ps5 edge"):
            return "playstation", "ps5edge"

        # PlayStation 5
        if has(
            "dualsense",
            "playstation 5",
            "playstation5",
            "ps5",
        ):
            return "playstation", "ps5"

        # PlayStation 4
        if has(
            "dualshock 4",
            "dualshock4",
            "playstation 4",
            "playstation4",
            "ps4",
        ):
            return "playstation", "ps4"

        # PlayStation 3
        if has(
            "dualshock 3",
            "dualshock3",
            "playstation 3",
            "playstation3",
            "ps3",
            "sixaxis",
        ):
            return "playstation", "ps3"

        # Unknown PlayStation
        if has("playstation", "dualshock", "dualsense"):
            return "playstation", "fallback"

        # ======================= XBOX =======================

        # Elite Series 2
        if has(
            "elite series 2",
            "elite wireless controller series 2",
            "elite 2",
            "elite core",
        ):
            return "xbox", "elite2"

        # Elite Series 1
        if has(
            "elite series 1",
            "elite wireless controller",
            "elite controller",
        ):
            return "xbox", "elite1"

        # Xbox 360
        if has("xbox 360", "xbox360"):
            return "xbox", "xbox360"

        # Original Xbox
        if has(
            "xbox duke",
            "xbox controller s",
            "original xbox",
            "xbox original",
        ):
            return "xbox", "original"

        # Xbox Series X|S
        if has(
            "xbox series",
            "xboxseries",
            "series x controller",
            "series s controller",
        ):
            return "xbox", "xboxseries"

        # Xbox One S
        if has("xbox one s", "xboxones"):
            return "xbox", "xboxones"

        # Xbox One
        if has("xbox one", "xboxone"):
            return "xbox", "xboxone"

        # Unknown Xbox
        if has("xbox", "xinput"):
            return "xbox", "fallback"

        # ===================== NINTENDO =====================

        # Switch 2 Pro Controller
        if has(
            "switch 2 pro controller",
            "switch2 pro controller",
            "switch2pro",
        ):
            return "nintendo", "switchpro2"

        # Joy-Con 2
        if has(
            "joy con 2",
            "joycon2",
        ):
            return "nintendo", "joycon2"

        # Wii U Pro Controller
        # Must be checked before generic "Pro Controller"
        if has(
            "wii u pro controller",
            "wiiuprocontroller",
        ):
            return "nintendo", "wiiupro"

        # Wii Remote
        if has(
            "wii remote",
            "wiimote",
            "rvl cnt",
        ):
            return "nintendo", "wiimote"

        # GameCube
        if has(
            "gamecube",
            "game cube",
        ):
            return "nintendo", "gamecube"

        # Switch Pro Controller
        if has(
            "switch pro controller",
            "switchprocontroller",
            "pro controller",
        ):
            return "nintendo", "switchpro"

        # Switch Joy-Con
        if has(
            "joy con",
            "joycon",
        ):
            return "nintendo", "joycon"

        # Unknown Nintendo
        if has("nintendo", "switch", "wii"):
            return "nintendo", "fallback"

        # ====================== GENERIC ======================

        return "generic", "generic"

    def add_controller(self, device_index: int):
        joystick = pygame.joystick.Joystick(device_index)
        joystick.init()

        instance_id = joystick.get_instance_id()
        name = joystick.get_name()
        brand, model = self.detect_controller(name)

        self.controllers[instance_id] = {
            "joystick": joystick,
            "name": name,
            "guid": joystick.get_guid(),
            "brand": brand,
            "model": model,
        }

        publish(
            self,
            "controller.connected",
            instance_id=instance_id,
            name=name,
            brand=brand,
            model=model,
        )
        print(f"Connected: {name} ({brand}/{model})")

    def remove_controller(self, instance_id):
        info = self.controllers.pop(instance_id, None)

        if info is None:
            return False

        info["joystick"].quit()
        publish(
            self, "controller.disconnected", instance_id=instance_id, name=info["name"]
        )
        print(f"> Controller disconnected: {info['name']}")
        return True

    def handle_event(self, event):
        if event.type == pygame.JOYDEVICEADDED:
            self.add_controller(event.device_index)

        elif event.type == pygame.JOYDEVICEREMOVED:
            self.remove_controller(event.instance_id)

    def get_controller(self, instance_id):
        return self.controllers.get(instance_id)

    def get_controller_type(self, instance_id):
        info = self.get_controller(instance_id)

        if info is None:
            return None

        return info["type"]

    def get_button_image(self, instance_id: int, button: str, size=(48, 48)):
        info = self.controllers.get(instance_id)

        if info is None:
            return None

        brand = info.get("brand", "generic")
        model = info.get("model")

        filename = f"{button.lower()}.png"

        candidates = []

        if model and model != "unknown":
            candidates.append(self.assets_path / brand / model / filename)

        candidates.extend(
            [
                self.assets_path / brand / "fallback" / filename,
                self.assets_path / "generic" / filename,
            ]
        )

        for path in candidates:
            if path.is_file():
                from .ui.cache import load_image

                image = load_image(path)
                return pygame.transform.smoothscale(image, size)

        return None

    def get_all_controllers(self):
        return {
            instance_id: {
                "name": info["name"],
                "guid": info["guid"],
                "brand": info["brand"],
                "model": info["model"],
            }
            for instance_id, info in self.controllers.items()
        }

    def shutdown(self):
        for instance_id in list(self.controllers):
            self.remove_controller(instance_id)

        self.image_cache.clear()
