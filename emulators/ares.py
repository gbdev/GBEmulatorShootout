from util import *
from emulator import Emulator
from test import *
import glob
import shutil
import os
import PIL.Image


# Luminance of the four shades in ares' PPU::colorGameBoy "Game Boy"
# palette (#aed927, #58a028, #206229, #1a452a), mapped to its RGB palette.
DMG_SHADES = {184: 255, 125: 170, 72: 85, 53: 0}

class Ares(Emulator):
    def __init__(self):
        super().__init__("ares", "https://ares-emu.net/", startup_time=2.2, features=(PCM,))
        self.title_check = lambda title: "ares" in title

    def setup(self):
        archive_filename = "downloads/ares-windows.zip"
        downloadGithubRelease("ares-emulator/ares", archive_filename, filter=lambda n: "x64" in n.lower() and "windows" in n.lower() and n.endswith(".zip") and "pdb" not in n.lower(), allow_prerelease=True)
        extracted = extract(archive_filename, "emu/ares")

        if not os.path.exists("emu/ares/ares.exe"):
            if not extracted and os.path.exists("emu/ares"):
                shutil.rmtree("emu/ares")
                extract(archive_filename, "emu/ares")
            for entry in sorted(os.listdir("emu/ares")):
                directory = os.path.join("emu/ares", entry)
                if not os.path.isdir(directory):
                    continue
                if os.path.exists(os.path.join(directory, "ares.exe")):
                    shutil.copytree(directory, "emu/ares", dirs_exist_ok=True)
                    break
            if not os.path.exists("emu/ares/ares.exe"):
                raise FileNotFoundError("Could not locate ares executable after setup")

        setDPIScaling("emu/ares/ares.exe")
        settings_source = os.path.join(os.path.dirname(__file__), "ares-settings.bml")
        shutil.copyfile(settings_source, "emu/ares/settings.bml")

    def startProcess(self, rom, *, model, required_features):
        if model == SGB:
            return None
        target = "emu/ares/ares-rom.gb"
        self.cgb = model == CGB
        if self.cgb:
            target += "c"
        shutil.copy(rom, target)
        # Both systems accept .gb files. Avoid ares's interactive system picker.
        system = "Game Boy Color" if self.cgb else "Game Boy"
        return subprocess.Popen([
            os.path.abspath("emu/ares/ares.exe"), "--system", system, os.path.abspath(target)
        ], cwd="emu/ares")

    def getScreenshot(self):
        screenshot = getScreenshot(self.title_check)
        if screenshot is None:
            return None
        screenshot = screenshot.resize((160, 144), PIL.Image.NEAREST)
        if not self.cgb:
            # Use the same mapping even on screens with fewer than four shades.
            # Per-frame autocontrast leaves a blank DMG screen at 184.
            screenshot = screenshot.convert("L").point(lambda v: DMG_SHADES.get(v, v))
        return screenshot
