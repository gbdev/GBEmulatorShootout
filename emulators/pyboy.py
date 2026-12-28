from util import *
from emulator import Emulator
from test import *
import shutil
import os
import sys


class PyBoy(Emulator):
    def __init__(self):
        super().__init__("PyBoy", "https://github.com/Baekalfen/PyBoy", startup_time=5.0, features=(PCM,))
        self.sgb_border = False
        self.title_check = lambda title: "PyBoy" in title

    def setup(self):
        download("https://gbdev.gg8.se/files/roms/bootroms/cgb_boot.bin", "emu/pyboy/cgb_boot.bin")
        download("https://gbdev.gg8.se/files/roms/bootroms/dmg_boot.bin", "emu/pyboy/dmg_boot.bin")
        setDPIScaling(sys.executable)

        subprocess.run(
            [sys.executable, "-m", "pip", "install", "pysdl2-dll", "pyboy>=2.9.1"],
            cwd="emu/pyboy", check=True,
        )

    def startProcess(self, rom, *, model, required_features):
        if model not in (DMG, CGB, SGB):
            return None
        self.sgb_border = model == SGB
        mode, bootrom = ("--cgb", "cgb_boot.bin") if model == CGB else ("--dmg", "dmg_boot.bin")
        args = [sys.executable, "-m", "pyboy", mode, "-b", bootrom, "-s", "1"]
        if self.sgb_border:
            # PyBoy enables SGB packet processing on the DMG core for SGB cartridges.
            # An ordinary DMG launch cannot stand in for a missing SGB header.
            with open(rom, "rb") as source:
                header = source.read(0x14C)
            if len(header) < 0x14C or header[0x146] != 0x03 or header[0x14B] != 0x33:
                return None
            args.append("--sgb-border")
        return subprocess.Popen([*args, os.path.abspath(rom)], cwd="emu/pyboy")

    def getScreenshot(self):
        screenshot = super().getScreenshot()
        if self.sgb_border and screenshot is not None and screenshot.size == (256, 224):
            # PyBoy places the unscaled 160x144 Game Boy display at (48, 40).
            return screenshot.crop((48, 40, 208, 184))
        return screenshot
