import asyncio
import sys
from pathlib import Path
from playwright.async_api import async_playwright
from playwright_stealth import stealth_async
from profile_manager import get_profile_config
from fingerprint_injector import apply_antidetect_fingerprint

YOUTUBE_SESSIONS_DIR = Path(__file__).resolve().parent / "youtube_sessions"

async def main(profile_name):
    profile_dir = YOUTUBE_SESSIONS_DIR / profile_name
    profile_dir.mkdir(parents=True, exist_ok=True)
    
    config = get_profile_config(profile_name)

    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
            channel="chrome",
            user_agent=config.get("user_agent"),
            no_viewport=True,
            args=[
                "--test-type",
                "--disable-blink-features=AutomationControlled",
                "--start-maximized"
            ],
            ignore_default_args=["--enable-automation"]
        )

        await stealth_async(context)
        await apply_antidetect_fingerprint(context, config)

        page = context.pages[0] if context.pages else await context.new_page()
        
        try:
            await page.evaluate("window.moveTo(0, 0); window.resizeTo(window.screen.availWidth, window.screen.availHeight);")
        except Exception:
            pass

        try:
            await page.goto("https://accounts.google.com/ServiceLogin?service=youtube", timeout=60000)
        except Exception:
            pass

        try:
            while context.pages:
                await asyncio.sleep(1)
        except Exception:
            pass

        await context.close()

if __name__ == "__main__":
    if len(sys.argv) > 1:
        asyncio.run(main(sys.argv[1]))