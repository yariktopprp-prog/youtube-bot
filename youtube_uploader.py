import asyncio
import math
import random
from pathlib import Path
from playwright.async_api import async_playwright
from playwright_stealth import stealth_async
from profile_manager import get_profile_config
from fingerprint_injector import apply_antidetect_fingerprint

YOUTUBE_SESSIONS_DIR = Path(__file__).resolve().parent / "youtube_sessions"
YOUTUBE_SESSIONS_DIR.mkdir(exist_ok=True)

async def human_delay(min_sec=0.8, max_sec=2.0):
    await asyncio.sleep(random.uniform(min_sec, max_sec))

def get_bezier_point(p0, p1, p2, p3, t):
    x = (1-t)**3 * p0[0] + 3*(1-t)**2 * t * p1[0] + 3*(1-t) * t**2 * p2[0] + t**3 * p3[0]
    y = (1-t)**3 * p0[1] + 3*(1-t)**2 * t * p1[1] + 3*(1-t) * t**2 * p2[1] + t**3 * p3[1]
    return x, y

async def human_scroll_into_center(page, locator):
    await locator.wait_for(state="attached", timeout=30000)
    await locator.evaluate("el => el.scrollIntoView({ behavior: 'smooth', block: 'center' })")
    for _ in range(random.randint(2, 3)):
        await page.mouse.wheel(0, random.choice([-25, 25, 35]))
        await asyncio.sleep(random.uniform(0.08, 0.14))
    await asyncio.sleep(random.uniform(0.3, 0.6))

async def human_move_and_click(page, locator, steps=25):
    await human_scroll_into_center(page, locator)
    await locator.wait_for(state="visible", timeout=30000)
    box = await locator.bounding_box()
    if not box:
        await locator.click(force=True)
        return
    target_x = box["x"] + random.uniform(box["width"] * 0.25, box["width"] * 0.75)
    target_y = box["y"] + random.uniform(box["height"] * 0.25, box["height"] * 0.75)
    start_x, start_y = random.uniform(200, 500), random.uniform(200, 500)
    p1 = (start_x + random.uniform(-80, 80), start_y + random.uniform(-60, 60))
    p2 = (target_x + random.uniform(-60, 60), target_y + random.uniform(-60, 60))
    for i in range(1, steps + 1):
        t = math.sin((i / steps) * (math.pi / 2))
        x, y = get_bezier_point((start_x, start_y), p1, p2, (target_x, target_y), t)
        await page.mouse.move(x + random.uniform(-0.8, 0.8), y + random.uniform(-0.8, 0.8))
        await asyncio.sleep(random.uniform(0.008, 0.022))
    await human_delay(0.15, 0.35)
    await page.mouse.click(target_x, target_y)

async def human_clear_and_type(page, locator, text):
    await human_scroll_into_center(page, locator)
    await locator.click(force=True)
    await asyncio.sleep(0.3)
    await page.keyboard.press("Control+A")
    await asyncio.sleep(0.1)
    await page.keyboard.press("Backspace")
    await asyncio.sleep(0.15)
    for char in text:
        await page.keyboard.type(char)
        await asyncio.sleep(random.uniform(0.02, 0.07))

async def run_youtube_mass_upload(selected_accs, data, log_callback, mode="single"):
    video_path = data['video_path']
    title = data['title']
    description = data.get('description', '')
    privacy = data.get('privacy', 'PUBLIC')

    if mode == "single":
        await log_callback("🔄 Однопоточный режим YouTube.")
        for acc in selected_accs:
            await log_callback(f"▶️ Аккаунт: {acc}")
            try:
                await upload_youtube_single_account(acc, video_path, title, description, privacy, log_callback)
            except Exception as e:
                await log_callback(f"❌ Ошибка на {acc}: {e}")
            await asyncio.sleep(random.uniform(10, 20))
        await log_callback("🎉 Залив YouTube завершен!")
    else:
        await log_callback(f"🚀 Многопоточный режим для {len(selected_accs)} аккаунтов.")
        tasks = [upload_youtube_single_account(acc, video_path, title, description, privacy, log_callback) for acc in selected_accs]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for acc, result in zip(selected_accs, results):
            if isinstance(result, Exception):
                await log_callback(f"❌ Ошибка на {acc}: {result}")
        await log_callback("🎉 Залив YouTube завершен!")

async def upload_youtube_single_account(acc_name, video_path, title, description, privacy, log_callback):
    profile_dir = YOUTUBE_SESSIONS_DIR / acc_name
    config = get_profile_config(acc_name)

    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
            channel="chrome",
            user_agent=config.get("user_agent"),
            viewport={"width": config.get("screen_width", 1920), "height": config.get("screen_height", 1080)},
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
            await log_callback(f"[{acc_name}] Открываю YouTube Studio...")
            await page.goto("https://studio.youtube.com", timeout=60000)
            await human_delay(3.0, 5.0)

            if "accounts.google.com" in page.url:
                await log_callback(f"[{acc_name}] ⚠️ Требуется авторизация в Google!")
                return

            create_btn = page.locator("#create-icon, ytcp-button#create-icon, button:has-text('Создать'), button:has-text('Create')").first
            if await create_btn.is_visible(timeout=10000):
                await human_move_and_click(page, create_btn)
                await asyncio.sleep(1)
                upload_menu_item = page.locator("tp-yt-paper-item:has-text('Добавить видео'), tp-yt-paper-item:has-text('Upload videos')").first
                await human_move_and_click(page, upload_menu_item)
            else:
                upload_direct_btn = page.locator("#upload-button, ytcp-button#upload-button").first
                await human_move_and_click(page, upload_direct_btn)

            await log_callback(f"[{acc_name}] Передаю видеофайл...")
            file_input = page.locator("input[type='file']").first
            await file_input.wait_for(state="attached", timeout=40000)
            await file_input.set_input_files(video_path)
            await human_delay(4.0, 6.0)

            await log_callback(f"[{acc_name}] Заполняю название...")
            title_input = page.locator("#textbox[aria-label*='название'], #textbox[aria-label*='title'], #textbox").first
            await title_input.wait_for(state="visible", timeout=30000)
            await human_clear_and_type(page, title_input, title)
            await human_delay(1.0, 2.0)

            if description:
                await log_callback(f"[{acc_name}] Заполняю описание...")
                desc_input = page.locator("#description-textarea #textbox, #textbox[aria-label*='описание'], #textbox[aria-label*='description']").first
                if await desc_input.is_visible(timeout=5000):
                    await human_clear_and_type(page, desc_input, description)
                    await human_delay(1.0, 2.0)

            await log_callback(f"[{acc_name}] Установка возрастных ограничений...")
            not_for_kids_radio = page.locator("tp-yt-paper-radio-button[name='VIDEO_MADE_FOR_KIDS_NOT_MFK'], tp-yt-paper-radio-button:has-text('Нет, это видео не для детей'), tp-yt-paper-radio-button:has-text('No, it\\'s not made for kids')").first
            await human_move_and_click(page, not_for_kids_radio)
            await human_delay(1.0, 2.0)

            for _ in range(3):
                next_btn = page.locator("#next-button, ytcp-button#next-button, button:has-text('Далее'), button:has-text('Next')").first
                await human_move_and_click(page, next_btn)
                await human_delay(1.5, 2.5)

            await log_callback(f"[{acc_name}] Установка приватности ({privacy})...")
            if privacy == "PUBLIC":
                priv_radio = page.locator("tp-yt-paper-radio-button[name='PUBLIC'], tp-yt-paper-radio-button:has-text('Открытый доступ'), tp-yt-paper-radio-button:has-text('Public')").first
            elif privacy == "UNLISTED":
                priv_radio = page.locator("tp-yt-paper-radio-button[name='UNLISTED'], tp-yt-paper-radio-button:has-text('Доступ по ссылке'), tp-yt-paper-radio-button:has-text('Unlisted')").first
            else:
                priv_radio = page.locator("tp-yt-paper-radio-button[name='PRIVATE'], tp-yt-paper-radio-button:has-text('Ограниченный доступ'), tp-yt-paper-radio-button:has-text('Private')").first
            
            await human_move_and_click(page, priv_radio)
            await human_delay(1.5, 2.5)

            await log_callback(f"[{acc_name}] Публикую...")
            done_btn = page.locator("#done-button, ytcp-button#done-button, button:has-text('Опубликовать'), button:has-text('Сохранить'), button:has-text('Publish'), button:has-text('Save')").first
            await human_move_and_click(page, done_btn)
            await asyncio.sleep(5)
            await log_callback(f"[{acc_name}] ✅ Видео успешно опубликовано!")
        except Exception as e:
            await page.screenshot(path=f"debug_yt_{acc_name}.png")
            await log_callback(f"[{acc_name}] ❌ Ошибка!")
            raise e
        finally:
            await context.close()