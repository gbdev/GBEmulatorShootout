from util import *
from emulator import Emulator
from test import *
import sys


class Pocketwright(Emulator):
    # Runs Pocketwright's core directly, without its browser player. pocketwright.ts
    # runs it at normal Game Boy speed and sends back the current frame on request.
    COMMIT = "096c9d2fd6e07424c3ca738ef7e818f0336e08ae"
    BUN_VERSION = "1.4.5"

    def __init__(self):
        super().__init__("Pocketwright", "https://github.com/jeremychan/pocketwright", startup_time=1, features=(PCM,))
        self.process = None
        self.ready = False

    def setup(self):
        platform = "windows" if sys.platform == "win32" else "linux"
        bun = f"bun-{platform}-x64"
        download(f"https://github.com/oven-sh/bun/releases/download/bun-v{self.BUN_VERSION}/{bun}.zip", f"downloads/{bun}-{self.BUN_VERSION}.zip")
        extract(f"downloads/{bun}-{self.BUN_VERSION}.zip", f"emu/bun-{self.BUN_VERSION}")
        self.bun = os.path.abspath(f"emu/bun-{self.BUN_VERSION}/{bun}/bun" + (".exe" if platform == "windows" else ""))
        os.chmod(self.bun, 0o755)

        download(f"{self.url}/archive/{self.COMMIT}.zip", f"downloads/pocketwright-{self.COMMIT}.zip")
        extract(f"downloads/pocketwright-{self.COMMIT}.zip", "emu/pocketwright-" + self.COMMIT)
        self.core = os.path.abspath(f"emu/pocketwright-{self.COMMIT}/pocketwright-{self.COMMIT}/packages/core/src/index.ts")

    def startProcess(self, rom, *, model, required_features):
        host = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pocketwright.ts")
        self.ready = False
        self.process = subprocess.Popen([self.bun, host, self.core, os.path.abspath(rom), model],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        return self.process

    def isWindowOpen(self):
        # The host writes one byte when the ROM is loaded.
        if not self.ready:
            self.ready = self.process.stdout.read(1) == b"R"
        return self.ready

    def getScreenshot(self):
        self.process.stdin.write(b"s")
        self.process.stdin.flush()
        return PIL.Image.frombytes("RGB", (160, 144), self.process.stdout.read(160 * 144 * 3))

    def endProcess(self, p):
        p.terminate()
        p.wait()
        p.stdin.close()
        p.stdout.close()
