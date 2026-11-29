import pygame
from .button import Button
from .container import Container


class FocusManager:
    def __init__(self, scene, mouse_threshold=15):
        self.scene = scene
        self.mode = "mouse"
        self.selected = None
        self.controller = None
        self.motion = 0
        self.mouse_threshold = mouse_threshold

    def buttons(self):
        result = []
        for _, obj in self.scene._ordered_objects():
            if not (obj.visible and obj.enabled):
                continue
            if isinstance(obj, Button):
                result.append(obj)
            elif isinstance(obj, Container):
                result.extend(
                    o
                    for o in sorted(obj.objects.values(), key=lambda o: o.z_index)
                    if isinstance(o, Button) and o.visible and o.enabled
                )
        return result

    def select(self, obj):
        if self.selected is not None:
            self.selected.focused = False
        self.selected = obj
        if obj is not None:
            obj.focused = True

    def refresh(self):
        controllers = self.scene.input.controller_manager.get_all_controllers()
        if self.controller not in controllers:
            old = self.controller
            self.controller = next(iter(controllers), None)
            if self.controller is not None:
                self.mode = "controller"
            elif old is not None:
                self.mode = "mouse"
                self.select(None)
        buttons = self.buttons()
        if self.selected not in buttons:
            self.select(buttons[0] if buttons and self.mode != "mouse" else None)

    def handle_event(self, event):
        self.refresh()
        buttons = self.buttons()
        inp = self.scene.input
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            if event.type == pygame.MOUSEMOTION and self.mode != "mouse":
                self.motion += sum(abs(v) for v in event.rel)
                if self.motion < self.mouse_threshold:
                    return False
            if event.type == pygame.MOUSEBUTTONDOWN and event.button != 1:
                return False
            self.mode = "mouse"
            self.motion = 0
            if not buttons:
                return False
            pos = self.scene._get_graphics().screen_to_virtual(event.pos)
            self.select(
                next(
                    (
                        b
                        for b in reversed(buttons)
                        if pos is not None and b.rect.collidepoint(pos)
                    ),
                    None,
                )
            )
            if event.type == pygame.MOUSEBUTTONDOWN and self.selected:
                self.selected.activate()
                return True
            return False
        delta = 0
        activate = False
        if event.type == pygame.KEYDOWN and not getattr(event, "repeat", False):
            if event.key in (pygame.K_UP, pygame.K_LEFT):
                delta = -1
            elif event.key in (pygame.K_DOWN, pygame.K_RIGHT, pygame.K_TAB):
                delta = (
                    -1
                    if event.key == pygame.K_TAB
                    and getattr(event, "mod", 0) & pygame.KMOD_SHIFT
                    else 1
                )
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                activate = True
            else:
                return False
            self.mode = "keyboard"
        elif event.type == pygame.CONTROLLERBUTTONDOWN:
            cid = getattr(event, "instance_id", getattr(event, "which", None))
            if cid not in inp.controller_manager.get_all_controllers():
                return False
            if any(
                inp.just_controller_pressed(k, event, cid)
                for k in ("DPAD_UP", "DPAD_LEFT")
            ):
                delta = -1
            elif any(
                inp.just_controller_pressed(k, event, cid)
                for k in ("DPAD_DOWN", "DPAD_RIGHT")
            ):
                delta = 1
            elif inp.just_controller_pressed("A", event, cid):
                activate = True
            else:
                self.mode = "controller"
                self.controller = cid
                return False
            self.mode = "controller"
            self.controller = cid
        else:
            return False
        self.motion = 0
        if not buttons:
            return False
        if self.selected not in buttons:
            self.select(buttons[0 if delta >= 0 else -1])
        elif delta:
            self.select(buttons[(buttons.index(self.selected) + delta) % len(buttons)])
        if activate:
            self.selected.activate()
        return True
