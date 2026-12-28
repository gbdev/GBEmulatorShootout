from util import *
from emulator import Emulator
import hashlib
from pathlib import Path
import requests
import shutil


# SHA-256 of the original No$gmb 2.5 Standard Windows archive.
NOCASH_SHA256 = "18bd77da6423b0a924a50c34c396d481136d104854a8e6bdbbeec8fdc94702f9"


class NoCash(Emulator):
    def __init__(self):
        super().__init__("No$gmb", "https://problemkaputt.de/gmb.htm", startup_time=1.6)
        self.speed = 1.0

    def setup(self):
        archive = "downloads/no$gmb.zip"
        try:
            download("https://problemkaputt.de/no$gmb.zip", archive, fake_headers=True)
        except requests.HTTPError as error:
            # Some hosted runners receive a 403 even after retrying the official site.
            if error.response is None or error.response.status_code != 403:
                raise
            download("https://www.zophar.net/download_file/34718", archive)
        if hashlib.sha256(Path(archive).read_bytes()).hexdigest() != NOCASH_SHA256:
            raise ValueError("Unexpected No$gmb 2.5 archive checksum")
        extract(archive, "emu/no$gmb")
        setDPIScaling("emu/no$gmb/no$gmb.exe")
        shutil.copyfile(os.path.join(os.path.dirname(__file__), "nocash.ini"), "emu/no$gmb/NO$GMB.INI")
    
    def startProcess(self, rom, *, model, required_features):
        return subprocess.Popen(["emu/no$gmb/no$gmb.exe", os.path.abspath(rom)], cwd="emu/no$gmb")

    def getScreenshot(self):
        screenshot = getScreenshot(self.title_check)
        if screenshot.size[0] == 256: # SGB
            return screenshot.crop((48, 40, 48 + 160, 40 + 144))
        return screenshot.crop((80, 34, 80 + 160, 34 + 144))
