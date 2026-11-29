from pathlib import Path
from core.scene import Scene

ASSETS = Path("assets/images/menu")


class MenuScene(Scene):
    def __init__(self, manager, input_manager, graphics=None):
        super().__init__(manager, input_manager, graphics)
        self.set_background(ASSETS / "background.png")
        self.add_image("logo", ASSETS / "kalimera.png", anchor="midtop", margin=(0, 55))
        menu = self.add_container(
            "menu", direction="vertical", spacing=18, margin=(0, 100)
        )
        for name in ("play", "options", "about"):
            menu.add_button(
                name,
                idle=ASSETS / f"{name}_idle.png",
                chosen=ASSETS / f"{name}_choosen.png",
                on_click=lambda name=name: self.switch(name),
            )
        self.set_guide_bar(
            [("dpad_vertical", "Navigate"), ("a", "Select"), ("b", "Back")]
        )

    def handle_event(self, event):
        if self.input.just_pressed(
            "ESCAPE", event
        ) or self.input.just_controller_pressed("B", event):
            self.switch("splash")
