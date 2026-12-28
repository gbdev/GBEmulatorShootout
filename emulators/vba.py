from util import *
from emulator import Emulator
from test import *
import shutil
from pathlib import Path
import PIL.Image


def _is_vbam_windows_x86_64_asset(name):
    name = name.lower()
    return (
        name.endswith(".zip")
        and "win" in name
        and "x86_64" in name
        and "arm64" not in name
        and "debug" not in name
        and "symbols" not in name
        and "pdb" not in name
    )


class VBA(Emulator):
    def __init__(self):
        super().__init__("VisualBoyAdvance", "https://sourceforge.net/projects/vba", startup_time=0.6)

    def _running_in_ci(self):
        return os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS")

    def setup(self):
        download("https://sourceforge.net/projects/vba/files/latest/download", "downloads/vba.zip")
        extract("downloads/vba.zip", "emu/vba")
        if self._running_in_ci():
            setAppCompatLayers("emu/vba/VisualBoyAdvance-SDL.exe", "DisableNXShowUI", "HIGHDPIAWARE")
        else:
            setDPIScaling("emu/vba/VisualBoyAdvance-SDL.exe")
        self.config = Path(__file__).with_name("VisualBoyAdvance.cfg").read_text(encoding="ascii")
        download("https://gbdev.gg8.se/files/roms/bootroms/sgb_boot.bin", "emu/vba/sgb_boot.bin")
        download("https://gbdev.gg8.se/files/roms/bootroms/cgb_boot.bin", "emu/vba/cgb_boot.bin")
        download("https://gbdev.gg8.se/files/roms/bootroms/dmg_boot.bin", "emu/vba/dmg_boot.bin")

    def startProcess(self, rom, *, model, required_features):
        # VBA's automatic mode runs dual-mode ROMs in color even for DMG tests.
        emulator_type = {DMG: 3, CGB: 1, SGB: 2}.get(model)
        if emulator_type is None:
            return None
        config = self.config.replace("emulatorType=0", f"emulatorType={emulator_type}")
        Path("emu/vba/VisualBoyAdvance.cfg").write_text(config, encoding="ascii")

        env = os.environ.copy()
        # VBA only clocks the GB sound channels after SDL initializes audio.
        # Keep the APU running without requiring a playback device.
        env["SDL_AUDIODRIVER"] = "dummy"
        return subprocess.Popen(["emu/vba/VisualBoyAdvance-SDL.exe", os.path.abspath(rom)], cwd="emu/vba", env=env)

    def getScreenshot(self):
        screenshot = getScreenshot(self.title_check)
        # The SDL window can appear before it has a drawable client area.
        if screenshot is None or not screenshot.width or not screenshot.height:
            return None

        if screenshot.size == (320, 288):
            background = screenshot.getpixel((screenshot.size[0] - 1, screenshot.size[1] - 1))
            normalized = PIL.Image.new(screenshot.mode, screenshot.size, background)
            normalized.paste(screenshot.crop((0, 2, screenshot.size[0], screenshot.size[1])), (0, 0))
            screenshot = normalized.resize((160, 144), resample=PIL.Image.Resampling.NEAREST)

        return screenshot


class VBAM(Emulator):
    def __init__(self):
        super().__init__("VisualBoyAdvance-M", "https://github.com/visualboyadvance-m/visualboyadvance-m", startup_time=1.0)
        self.title_check = lambda title: "VisualBoyAdvance-M" in title

    def setup(self):
        downloadGithubRelease(
            "visualboyadvance-m/visualboyadvance-m",
            "downloads/vba-m.zip",
            filter=_is_vbam_windows_x86_64_asset,
            require_asset=True,
        )
        extract("downloads/vba-m.zip", "emu/vba-m")
        setDPIScaling("emu/vba-m/visualboyadvance-m.exe")
        download("https://gbdev.gg8.se/files/roms/bootroms/dmg_boot.bin", "emu/vba-m/dmg_boot.bin")
        download("https://gbdev.gg8.se/files/roms/bootroms/cgb_boot.bin", "emu/vba-m/cgb_boot.bin")
        download("https://gbdev.gg8.se/files/roms/bootroms/sgb_boot.bin", "emu/vba-m/sgb_boot.bin")

        # disables "check for updates" modal window
        subprocess.run([
            "REG",
            "ADD",
            r"HKCU\SOFTWARE\visualboyadvance-m\VisualBoyAdvance-M\WinSparkle",
            "/V",
            "CheckForUpdates",
            "/T",
            "REG_SZ",
            "/D",
            "0",
            "/F",
        ])
        subprocess.run([
            "REG",
            "ADD",
            r"HKCU\SOFTWARE\visualboyadvance-m\VisualBoyAdvance-M\WinSparkle",
            "/V",
            "DidRunOnce",
            "/T",
            "REG_SZ",
            "/D",
            "1",
            "/F",
        ])


    def startProcess(self, rom, *, model, required_features):
        if model == DMG:
            shutil.copyfile(os.path.join(os.path.dirname(__file__), "vbam.dmg.ini"), "emu/vba-m/vbam.ini")
        elif model == CGB:
            shutil.copyfile(os.path.join(os.path.dirname(__file__), "vbam.gbc.ini"), "emu/vba-m/vbam.ini")
        elif model == SGB:
            shutil.copyfile(os.path.join(os.path.dirname(__file__), "vbam.sgb.ini"), "emu/vba-m/vbam.ini")
        else:
            return None
        return subprocess.Popen(["emu/vba-m/visualboyadvance-m.exe", os.path.abspath(rom)], cwd="emu/vba-m")

    def getScreenshot(self):
        screenshot = getScreenshot(self.title_check)
        if screenshot is None:
            return None
        x = (screenshot.size[0] - 160) // 2
        y = (screenshot.size[1] - 144) // 2
        return screenshot.crop((x, y, x + 160, y + 144))
