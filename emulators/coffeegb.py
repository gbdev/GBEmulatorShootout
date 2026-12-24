import os

from emulator import Emulator
from test import *
from util import *


COFFEE_GB_JAR = os.path.join("downloads", "coffee-gb.jar")


class CoffeeGB(Emulator):
    def __init__(self):
        super().__init__(
            "Coffee GB",
            "https://github.com/trekawek/coffee-gb",
            startup_time=15.0,
            features=(PCM,),
        )
        # Coffee GB starts a fresh JVM and Swing UI for every ROM. On slower Windows
        # hosts it may run well below real time while the JVM is still warming up.
        # This only extends the deadline; matching screenshots still exit early.
        self.speed = 0.2
        self.title_check = lambda title: title == "Coffee GB" or title.endswith(" — Coffee GB")

    def setup(self):
        downloadGithubRelease(
            "trekawek/coffee-gb",
            COFFEE_GB_JAR,
            filter=lambda name: name.startswith("coffee-gb-") and name.endswith(".jar"),
            require_asset=True,
        )

    def startProcess(self, rom, *, model, required_features):
        model = {DMG: "DMG", CGB: "CGB", SGB: "SGB"}.get(model)
        if model is None:
            return None

        home = os.path.abspath(os.path.join("emu", "coffee-gb", model.lower()))
        os.makedirs(home, exist_ok=True)
        with open(os.path.join(home, ".coffeegb.properties"), "wt") as f:
            f.write(
                "\n".join([
                    "system.dmgGames=%s" % model,
                    "system.cgbGames=%s" % model,
                    "display.scale=1",
                    "display.grayscale=false",
                    "display.blending=false",
                    "display.colorCorrection=false",
                    "display.rotation=0",
                    "display.showSgbBorder=false",
                    "sound.enabled=false",
                    "system.bootstrapMode=FAST_FORWARD",
                ])
            )

        return subprocess.Popen([
            "java",
            "-Dsun.java2d.uiScale=1",
            "-Duser.home=%s" % home,
            "-jar",
            os.path.abspath(COFFEE_GB_JAR),
            "--profile=" + model.lower(),
            "--disable-battery-saves",
            os.path.abspath(rom),
        ], cwd=home, env={**os.environ, "LOCALAPPDATA": home})

    def getScreenshot(self):
        img = getScreenshot(self.title_check)
        if img is None:
            return None
        w, h = img.size
        menu, status = 23, 27
        scale = min(w / 160, (h - menu - status) / 144)
        if scale < 1:
            return None
        width, height = round(scale * 160), round(scale * 144)
        left, top = (w - width) // 2, (h + menu - status - height) // 2
        return img.crop((left, top, left + width, top + height)).resize(
            (160, 144), PIL.Image.Resampling.NEAREST
        )
