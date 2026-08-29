import json
import random
import shutil
from pathlib import Path

PROFILES_FILE = Path(__file__).resolve().parent / "profiles_config.json"

GPU_PRESETS = {
    "RTX_4090": {"title": "NVIDIA RTX 4090", "vendor": "Google Inc. (NVIDIA)", "renderer": "ANGLE (NVIDIA, NVIDIA GeForce RTX 4090 Direct3D11 vs_5_0 ps_5_0, D3D11)"},
    "RTX_4070": {"title": "NVIDIA RTX 4070", "vendor": "Google Inc. (NVIDIA)", "renderer": "ANGLE (NVIDIA, NVIDIA GeForce RTX 4070 Direct3D11 vs_5_0 ps_5_0, D3D11)"},
    "RTX_3060": {"title": "NVIDIA RTX 3060", "vendor": "Google Inc. (NVIDIA)", "renderer": "ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0, D3D11)"},
    "GTX_1660": {"title": "NVIDIA GTX 1660 Super", "vendor": "Google Inc. (NVIDIA)", "renderer": "ANGLE (NVIDIA, NVIDIA GeForce GTX 1660 SUPER Direct3D11 vs_5_0 ps_5_0, D3D11)"},
    "RX_6700": {"title": "AMD Radeon RX 6700 XT", "vendor": "Google Inc. (AMD)", "renderer": "ANGLE (AMD, AMD Radeon RX 6700 XT Direct3D11 vs_5_0 ps_5_0, D3D11)"},
    "APPLE_M2": {"title": "Apple M2 Pro", "vendor": "Apple Inc.", "renderer": "Apple M2 Pro"}
}

OS_PRESETS = {
    "WIN_11": {"title": "Windows 11", "os_type": "windows"},
    "WIN_10": {"title": "Windows 10", "os_type": "windows"},
    "MACOS_SONOMA": {"title": "macOS Sonoma", "os_type": "macos"},
    "LINUX_UBUNTU": {"title": "Linux (Ubuntu)", "os_type": "linux"}
}

CPU_OPTIONS = [4, 6, 8, 12, 16]
RAM_OPTIONS = [8, 16, 32]
SCREEN_OPTIONS = ["1920x1080", "2560x1440"]

def load_profiles() -> dict:
    if not PROFILES_FILE.exists():
        return {}
    try:
        with open(PROFILES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def save_profiles(data: dict):
    with open(PROFILES_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def generate_user_agent(os_key: str, arch: str) -> tuple[str, str]:
    chrome_ver = f"{random.randint(126, 128)}.0.{random.randint(6478, 6613)}.{random.randint(110, 180)}"
    if os_key.startswith("WIN"):
        ua = f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{chrome_ver} Safari/537.36"
        return ua, "Win32"
    elif os_key.startswith("MACOS"):
        ua = f"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{chrome_ver} Safari/537.36"
        return ua, "MacIntel"
    else:
        ua = f"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{chrome_ver} Safari/537.36"
        return ua, "Linux x86_64"

def create_custom_profile(name: str, platform_type: str, os_key="WIN_11", arch="x64", gpu_key="RTX_3060", cores=8, ram=16, screen="1920x1080", is_auto=False):
    profiles = load_profiles()
    gpu_info = GPU_PRESETS.get(gpu_key, GPU_PRESETS["RTX_3060"])
    os_info = OS_PRESETS.get(os_key, OS_PRESETS["WIN_11"])
    ua, platform_str = generate_user_agent(os_key, arch)
    w, h = map(int, screen.split("x"))
    profiles[name] = {
        "service": platform_type,
        "os_key": os_key,
        "os_title": os_info["title"],
        "arch": arch,
        "gpu_key": gpu_key,
        "gpu_title": gpu_info["title"],
        "platform_str": platform_str,
        "user_agent": ua,
        "screen_width": w,
        "screen_height": h,
        "gpu_vendor": gpu_info["vendor"],
        "gpu_renderer": gpu_info["renderer"],
        "cpu_cores": int(cores),
        "ram_gb": int(ram),
        "is_auto_selected": is_auto
    }
    save_profiles(profiles)
    return profiles[name]

def generate_random_profile(name: str, platform_type: str, is_auto=False):
    os_key = random.choice(list(OS_PRESETS.keys()))
    arch = "x64"
    gpu_key = random.choice(list(GPU_PRESETS.keys()))
    cores = random.choice(CPU_OPTIONS)
    ram = random.choice(RAM_OPTIONS)
    screen = random.choice(SCREEN_OPTIONS)
    return create_custom_profile(name, platform_type, os_key, arch, gpu_key, cores, ram, screen, is_auto)

def get_profile_config(name: str) -> dict:
    profiles = load_profiles()
    return profiles.get(name, {
        "os_title": "Windows 11",
        "arch": "x64",
        "platform_str": "Win32",
        "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
        "screen_width": 1920,
        "screen_height": 1080,
        "gpu_vendor": GPU_PRESETS["RTX_3060"]["vendor"],
        "gpu_renderer": GPU_PRESETS["RTX_3060"]["renderer"],
        "cpu_cores": 8,
        "ram_gb": 16,
        "is_auto_selected": False
    })

def toggle_profile_auto_select(name: str) -> bool:
    profiles = load_profiles()
    if name in profiles:
        cur = profiles[name].get("is_auto_selected", False)
        profiles[name]["is_auto_selected"] = not cur
        save_profiles(profiles)
        return profiles[name]["is_auto_selected"]
    return False

def delete_profile_data(name: str, service: str):
    profiles = load_profiles()
    if name in profiles:
        del profiles[name]
        save_profiles(profiles)
    folder = Path(__file__).resolve().parent / "youtube_sessions" / name
    if folder.exists() and folder.is_dir():
        try:
            shutil.rmtree(folder)
        except Exception:
            pass