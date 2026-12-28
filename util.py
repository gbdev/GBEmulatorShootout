import pyautogui
import requests
import os
import zipfile
import subprocess
import time
import PIL.Image
import PIL.ImageChops
import io
import base64
from tqdm import tqdm

def setupMesa(path):
    download("https://github.com/pal1000/mesa-dist-win/releases/download/20.3.2/mesa3d-20.3.2-release-msvc.7z", "downloads/mesa.7z")
    extract("downloads/mesa.7z", "downloads/mesa")
    dest = os.path.join(os.path.dirname(__file__), r'downloads\mesa\x64')

    os.system(fr'del "{os.path.join(path, "opengl32.dll")}"')
    os.system(fr'del "{os.path.join(path, "libglapi.dll")}"')
    os.system(fr'mklink "{os.path.join(path, "opengl32.dll")}" "{os.path.join(dest, "opengl32.dll")}"')
    os.system(fr'mklink "{os.path.join(path, "libglapi.dll")}" "{os.path.join(dest, "libglapi.dll")}"')

def _has_download(filename):
    if filename.endswith(".zip"):
        return zipfile.is_zipfile(filename)
    return os.path.exists(filename)

def download(url, filename, fake_headers=False, max_retries=5):
    if _has_download(filename):
        return

    os.makedirs(os.path.dirname(filename), exist_ok=True)
    print("Downloading %s" % (url))
    headers = {}
    if fake_headers:
        headers['User-Agent'] = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/88.0.4324.146 Safari/537.36'

    if max_retries <= 0:
        raise ValueError("max_retries must be greater than 0")

    tempname = filename + '.downloading'
    for attempt in range(max_retries):
        try:
            with requests.get(url, headers=headers, stream=True, timeout=30) as r:
                r.raise_for_status()
                total_size = int(r.headers.get("Content-Length", 0))
                with open(tempname, 'wb') as f, tqdm(total=total_size, unit='iB', unit_scale=True) as bar:
                    for chunk in r.iter_content(chunk_size=1024):
                        f.write(chunk)
                        bar.update(len(chunk))

            # Some hosts return an error page even for a successful HTTP request.
            if filename.endswith(".zip") and not zipfile.is_zipfile(tempname):
                raise zipfile.BadZipFile(f"Invalid ZIP downloaded from {url}")
            os.replace(tempname, filename)
            return
        except (requests.RequestException, OSError, zipfile.BadZipFile) as e:
            if attempt + 1 == max_retries:
                raise
            print(f"Download failed: {e}. Retrying...")
            time.sleep(2 ** attempt)
        finally:
            if os.path.exists(tempname):
                os.remove(tempname)

def downloadGithubRelease(repo, filename, *, filter=lambda n: "win" in n, allow_prerelease=False, require_asset=False):
    if not _has_download(filename):
        if allow_prerelease:
            r = requests.get("https://api.github.com/repos/%s/releases" % (repo))
            data = r.json()[0]
        else:
            r = requests.get("https://api.github.com/repos/%s/releases/latest" % (repo))
            data = r.json()
        url = data["zipball_url"]
        matched_asset = None
        for asset in data["assets"]:
            if filter(asset["name"]):
                matched_asset = asset
                url = asset["browser_download_url"]
                break
        if matched_asset is None and require_asset:
            raise RuntimeError("No release asset matched for %s" % (repo))
        download(url, filename)

def _getz7():
    if os.path.exists("c:/Program Files/7-Zip/7z.exe"):
        return "c:/Program Files/7-Zip/7z.exe"
    return "7z"

def extract(filename, path):
    if os.path.exists(path):
        return False
    if filename.endswith(".zip"):
        zipfile.ZipFile(filename).extractall(path)
    elif filename.endswith(".7z") or filename.endswith(".tar.gz"):
        os.makedirs(path, exist_ok=True)
        subprocess.run([_getz7(), "x", os.path.abspath(filename)], cwd=path)
        subprocess.run([_getz7(), "x", os.path.basename(filename)[:-3]], cwd=path)
    elif filename.endswith(".7z"):
        os.makedirs(path, exist_ok=True)
        subprocess.run([_getz7(), "x", os.path.abspath(filename)], cwd=path)
    return True

def findWindow(title_check):
    import win32gui
    def f(hwnd, results):
        title = win32gui.GetWindowText(hwnd)
        if title_check(title):
            results.append(hwnd)
    results = []
    win32gui.EnumWindows(f, results)
    if results:
        return results[0]
    return None

def disableRoundCorners(hwnd):
    # DWM API call to disable rounded corners on Windows 11
    # Avoids modifying system DLLs globally (see issue https://github.com/gbdev/GBEmulatorShootout/issues/49)
    import ctypes
    DWMWA_WINDOW_CORNER_PREFERENCE = 33
    DWMWCP_DONOTROUND = 1

    pref = ctypes.c_int(DWMWCP_DONOTROUND)
    ctypes.windll.dwmapi.DwmSetWindowAttribute(
        hwnd,
        DWMWA_WINDOW_CORNER_PREFERENCE,
        ctypes.byref(pref),
        ctypes.sizeof(pref)
    )

def getScreenshot(title_check):
    import win32gui
    hwnd = findWindow(title_check)
    if not hwnd:
        print("Window not found....")
        def f(hwnd, _):
            title = win32gui.GetWindowText(hwnd)
            if title:
                print(hwnd, title)
        win32gui.EnumWindows(f, None)
        return None
    
    disableRoundCorners(hwnd)
    rect = win32gui.GetClientRect(hwnd)
    position = win32gui.ClientToScreen(hwnd, (rect[0], rect[1]))
    return pyautogui.screenshot(region=(position[0], position[1], rect[2], rect[3]))

def fullscreenScreenshot():
    return pyautogui.screenshot()

def setAppCompatLayers(executable, *layers):
    value = "~"
    if layers:
        value += " " + " ".join(layers)
    subprocess.run([
        "REG",
        "ADD",
        r"HKCU\Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers",
        "/V",
        os.path.abspath(executable),
        "/T",
        "REG_SZ",
        "/D",
        value,
        "/F",
    ])

def setDPIScaling(executable):
    setAppCompatLayers(executable, "HIGHDPIAWARE")

def compareImage(a, b):
    a = a.convert(mode="L", dither=PIL.Image.NONE)
    b = b.convert(mode="L", dither=PIL.Image.NONE)
    result = PIL.ImageChops.difference(a, b)
    for count, color in result.getcolors():
        if color > 50:
            return False
    return True

def imageToBase64(img):
    tmp = io.BytesIO()
    img.save(tmp, "png")
    return base64.b64encode(tmp.getvalue()).decode('ascii')
