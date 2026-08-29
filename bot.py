import asyncio
import logging
import os
import sys
import subprocess
from pathlib import Path
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

load_dotenv()

API_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

if not API_TOKEN:
    raise ValueError("Не найден BOT_TOKEN в .env!")

logging.basicConfig(level=logging.INFO)
bot = Bot(token=API_TOKEN)
dp = Dispatcher()

class YouTubeUploadFSM(StatesGroup):
    video_path = State()
    title = State()
    description = State()
    privacy = State()
    accounts = State()
    upload_mode = State()

class AntidetectProfileFSM(StatesGroup):
    name = State()
    is_editing = State()
    step_os = State()
    step_arch = State()
    step_gpu = State()
    step_cpu = State()
    step_ram = State()
    step_screen = State()

def get_main_kb():
    keyboard = [
        [KeyboardButton(text="🚀 Массовый залив YouTube"), KeyboardButton(text="📂 Управление аккаунтами")],
        [KeyboardButton(text="➕ Создать профиль (Антидетект)")]
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def is_admin(user_id):
    return user_id == ADMIN_ID

@dp.message(Command("start"), StateFilter('*'))
async def start(message: types.Message, state: FSMContext):
    if is_admin(message.from_user.id):
        await state.clear()
        await message.answer("Бот управления YouTube готов к работе.", reply_markup=get_main_kb())

@dp.message(F.text == "🚀 Массовый залив YouTube", StateFilter('*'))
async def cb_yt_mass_upload(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    await message.answer(
        "🎬 **Массовый залив YouTube:**\n\n"
        "🔸 Отправь видеофайлом прямо сюда (до 20 МБ).\n"
        "🔸 Либо отправь путь к файлу на ПК текстом.",
        parse_mode="Markdown"
    )
    await state.set_state(YouTubeUploadFSM.video_path)

@dp.message(F.text == "📂 Управление аккаунтами", StateFilter('*'))
async def show_accounts_list(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    await state.clear()
    from youtube_uploader import YOUTUBE_SESSIONS_DIR
    from profile_manager import get_profile_config
    try:
        profiles = [d.name for d in YOUTUBE_SESSIONS_DIR.iterdir() if d.is_dir()]
    except Exception:
        profiles = []
    if not profiles:
        await message.answer("📂 Список аккаунтов YouTube пуст.")
        return
    kb = InlineKeyboardBuilder()
    for p in profiles:
        cfg = get_profile_config(p)
        auto_mark = "⚡ [Авто]" if cfg.get("is_auto_selected") else ""
        kb.button(text=f"👤 {p} {auto_mark}", callback_data=f"manage_yt_{p}")
    kb.adjust(1)
    await message.answer("📂 **Аккаунты YouTube:**", reply_markup=kb.as_markup(), parse_mode="Markdown")

@dp.callback_query(F.data.startswith("manage_yt_"))
async def manage_single_account(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id): return
    acc_name = callback.data.split("manage_yt_")[1]
    from profile_manager import get_profile_config
    cfg = get_profile_config(acc_name)
    auto_status = "ВКЛ 🟢" if cfg.get("is_auto_selected", False) else "ВЫКЛ 🔴"
    text = (
        f"👤 **Профиль:** `{acc_name}`\n\n"
        f"🖥 ОС: `{cfg.get('os_title')}` | Видеокарта: `{cfg.get('gpu_title')}`\n"
        f"⚙️ CPU: `{cfg.get('cpu_cores')}` ядер | RAM: `{cfg.get('ram_gb')}` GB\n\n"
        f"⚡ **Авто-залив:** {auto_status}"
    )
    kb = InlineKeyboardBuilder()
    kb.button(text=f"⚡ Авто-залив: {auto_status}", callback_data=f"toggleauto_yt_{acc_name}")
    kb.button(text="⚙️ Изменить железо", callback_data=f"edithw_yt_{acc_name}")
    kb.button(text="🎲 Перегенерировать", callback_data=f"rerand_yt_{acc_name}")
    kb.button(text="🌐 Открыть браузер", callback_data=f"openbr_yt_{acc_name}")
    kb.button(text="🗑 Удалить профиль", callback_data=f"delacc_yt_{acc_name}")
    kb.adjust(1)
    await callback.message.edit_text(text, reply_markup=kb.as_markup(), parse_mode="Markdown")

@dp.callback_query(F.data.startswith("toggleauto_yt_"))
async def toggle_auto_handler(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id): return
    acc_name = callback.data.split("toggleauto_yt_")[1]
    from profile_manager import toggle_profile_auto_select
    toggle_profile_auto_select(acc_name)
    await callback.answer("Изменено!", show_alert=False)
    await manage_single_account(callback)

@dp.callback_query(F.data.startswith("rerand_yt_"))
async def rerandomize_account(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id): return
    acc_name = callback.data.split("rerand_yt_")[1]
    from profile_manager import generate_random_profile, get_profile_config
    cur = get_profile_config(acc_name)
    generate_random_profile(acc_name, "youtube", is_auto=cur.get("is_auto_selected", False))
    await callback.answer("🎲 Железо перегенерировано!", show_alert=True)
    await manage_single_account(callback)

@dp.callback_query(F.data.startswith("openbr_yt_"))
async def open_account_browser(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id): return
    acc_name = callback.data.split("openbr_yt_")[1]
    await callback.answer("Запуск...", show_alert=False)
    subprocess.Popen([sys.executable, "add_youtube_profile.py", acc_name])

@dp.callback_query(F.data.startswith("delacc_yt_"))
async def delete_account_handler(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id): return
    acc_name = callback.data.split("delacc_yt_")[1]
    from profile_manager import delete_profile_data
    delete_profile_data(acc_name, "youtube")
    await callback.answer("Удалено!", show_alert=True)
    await show_accounts_list(callback.message, FSMContext())

@dp.message(F.text == "➕ Создать профиль (Антидетект)", StateFilter('*'))
async def start_antidetect_wizard(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    await state.update_data(service="youtube", is_editing=False)
    await message.answer("🛠 Введи **название аккаунта YouTube**:", parse_mode="Markdown")
    await state.set_state(AntidetectProfileFSM.name)

@dp.message(StateFilter(AntidetectProfileFSM.name))
async def step_profile_name(message: types.Message, state: FSMContext):
    p_name = message.text.strip()
    if not p_name:
        await message.answer("⚠️ Введите корректное имя:")
        return
    await state.update_data(p_name=p_name)
    kb = InlineKeyboardBuilder()
    kb.button(text="🎲 Случайный антик (в 1 клик)", callback_data="wiz_random")
    kb.button(text="⚙️ Настроить всё вручную", callback_data="wiz_manual")
    kb.adjust(1)
    await message.answer("Выбери способ создания профиля:", reply_markup=kb.as_markup())

@dp.callback_query(StateFilter(AntidetectProfileFSM.name), F.data == "wiz_random")
async def step_create_random(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    p_name = data["p_name"]
    from profile_manager import generate_random_profile
    generate_random_profile(p_name, "youtube")
    await callback.message.edit_text(f"✅ Профиль `{p_name}` создан! Запускаю браузер...", parse_mode="Markdown")
    subprocess.Popen([sys.executable, "add_youtube_profile.py", p_name])
    await state.clear()

@dp.callback_query(F.data.startswith("edithw_yt_"))
async def start_manual_edit(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id): return
    acc_name = callback.data.split("edithw_yt_")[1]
    await state.update_data(service="youtube", p_name=acc_name, is_editing=True)
    await show_os_step(callback.message, state)

@dp.callback_query(StateFilter(AntidetectProfileFSM.name), F.data == "wiz_manual")
async def start_manual_wizard(callback: types.CallbackQuery, state: FSMContext):
    await show_os_step(callback.message, state)

async def show_os_step(message, state):
    from profile_manager import OS_PRESETS
    kb = InlineKeyboardBuilder()
    for os_k, os_v in OS_PRESETS.items():
        kb.button(text=f"💻 {os_v['title']}", callback_data=f"setos_{os_k}")
    kb.adjust(2)
    await message.edit_text("Выбери **операционную систему**:", reply_markup=kb.as_markup(), parse_mode="Markdown")
    await state.set_state(AntidetectProfileFSM.step_os)

@dp.callback_query(StateFilter(AntidetectProfileFSM.step_os), F.data.startswith("setos_"))
async def step_os_choice(callback: types.CallbackQuery, state: FSMContext):
    await state.update_data(os_key=callback.data.split("setos_")[1])
    kb = InlineKeyboardBuilder()
    kb.button(text="⚡ 64-bit (x64)", callback_data="setarch_x64")
    kb.button(text="💾 32-bit (x86)", callback_data="setarch_x86")
    kb.adjust(2)
    await callback.message.edit_text("Выбери **разрядность системы**:", reply_markup=kb.as_markup(), parse_mode="Markdown")
    await state.set_state(AntidetectProfileFSM.step_arch)

@dp.callback_query(StateFilter(AntidetectProfileFSM.step_arch), F.data.startswith("setarch_"))
async def step_arch_choice(callback: types.CallbackQuery, state: FSMContext):
    await state.update_data(arch=callback.data.split("setarch_")[1])
    from profile_manager import GPU_PRESETS
    kb = InlineKeyboardBuilder()
    for g_k, g_v in GPU_PRESETS.items():
        kb.button(text=f"🎮 {g_v['title']}", callback_data=f"setgpu_{g_k}")
    kb.adjust(2)
    await callback.message.edit_text("Выбери **видеокарту (WebGL)**:", reply_markup=kb.as_markup(), parse_mode="Markdown")
    await state.set_state(AntidetectProfileFSM.step_gpu)

@dp.callback_query(StateFilter(AntidetectProfileFSM.step_gpu), F.data.startswith("setgpu_"))
async def step_gpu_choice(callback: types.CallbackQuery, state: FSMContext):
    await state.update_data(gpu_key=callback.data.split("setgpu_")[1])
    from profile_manager import CPU_OPTIONS
    kb = InlineKeyboardBuilder()
    for cores in CPU_OPTIONS:
        kb.button(text=f"🔲 {cores} ядер", callback_data=f"setcpu_{cores}")
    kb.adjust(3)
    await callback.message.edit_text("Выбери **ядра процессора (CPU)**:", reply_markup=kb.as_markup(), parse_mode="Markdown")
    await state.set_state(AntidetectProfileFSM.step_cpu)

@dp.callback_query(StateFilter(AntidetectProfileFSM.step_cpu), F.data.startswith("setcpu_"))
async def step_cpu_choice(callback: types.CallbackQuery, state: FSMContext):
    await state.update_data(cores=int(callback.data.split("setcpu_")[1]))
    from profile_manager import RAM_OPTIONS
    kb = InlineKeyboardBuilder()
    for ram in RAM_OPTIONS:
        kb.button(text=f"📼 {ram} GB", callback_data=f"setram_{ram}")
    kb.adjust(3)
    await callback.message.edit_text("Выбери **объем оперативной памяти (RAM)**:", reply_markup=kb.as_markup(), parse_mode="Markdown")
    await state.set_state(AntidetectProfileFSM.step_ram)

@dp.callback_query(StateFilter(AntidetectProfileFSM.step_ram), F.data.startswith("setram_"))
async def step_ram_choice(callback: types.CallbackQuery, state: FSMContext):
    await state.update_data(ram=int(callback.data.split("setram_")[1]))
    from profile_manager import SCREEN_OPTIONS
    kb = InlineKeyboardBuilder()
    for scr in SCREEN_OPTIONS:
        kb.button(text=f"🖥 {scr}", callback_data=f"setscr_{scr}")
    kb.adjust(2)
    await callback.message.edit_text("Выбери **разрешение экрана**:", reply_markup=kb.as_markup(), parse_mode="Markdown")
    await state.set_state(AntidetectProfileFSM.step_screen)

@dp.callback_query(StateFilter(AntidetectProfileFSM.step_screen), F.data.startswith("setscr_"))
async def step_screen_choice(callback: types.CallbackQuery, state: FSMContext):
    screen = callback.data.split("setscr_")[1]
    data = await state.get_data()
    p_name = data["p_name"]
    service = data["service"]
    is_editing = data.get("is_editing", False)

    from profile_manager import create_custom_profile, get_profile_config
    cur = get_profile_config(p_name)
    is_auto = cur.get("is_auto_selected", False) if is_editing else False

    create_custom_profile(
        name=p_name,
        platform_type=service,
        os_key=data["os_key"],
        arch=data["arch"],
        gpu_key=data["gpu_key"],
        cores=data["cores"],
        ram=data["ram"],
        screen=screen,
        is_auto=is_auto
    )

    if is_editing:
        await callback.message.edit_text(f"✅ Профиль `{p_name}` обновлен!", parse_mode="Markdown")
        await state.clear()
        return

    await callback.message.edit_text(f"✅ Профиль `{p_name}` создан! Запускаю браузер...", parse_mode="Markdown")
    subprocess.Popen([sys.executable, "add_youtube_profile.py", p_name])
    await state.clear()

@dp.message(StateFilter(YouTubeUploadFSM.video_path))
async def yt_video_receive(message: types.Message, state: FSMContext, bot: Bot):
    downloads_dir = Path("downloads")
    downloads_dir.mkdir(exist_ok=True)
    if message.video or message.document:
        file = message.video if message.video else message.document
        msg = await message.answer("⏳ Скачиваю видео...")
        file_name = file.file_name if hasattr(file, 'file_name') and file.file_name else f"{file.file_id}.mp4"
        local_path = downloads_dir / file_name
        await bot.download(file=file.file_id, destination=local_path)
        await state.update_data(video_path=str(local_path))
        await msg.edit_text("✅ Скачано! Введи **название видео (Title)**:")
        await state.set_state(YouTubeUploadFSM.title)
    elif message.text:
        file_path = message.text.strip('"').strip("'")
        await state.update_data(video_path=file_path)
        await message.answer("✅ Введи **название видео (Title)**:")
        await state.set_state(YouTubeUploadFSM.title)

@dp.message(StateFilter(YouTubeUploadFSM.title))
async def yt_title_receive(message: types.Message, state: FSMContext):
    await state.update_data(title=message.text.strip())
    await message.answer("✅ Введи **описание и теги (Description)** (или отправь `-` чтобы пропустить):")
    await state.set_state(YouTubeUploadFSM.description)

@dp.message(StateFilter(YouTubeUploadFSM.description))
async def yt_description_receive(message: types.Message, state: FSMContext):
    desc = "" if message.text.strip() == "-" else message.text.strip()
    await state.update_data(description=desc)
    kb = InlineKeyboardBuilder()
    kb.button(text="🌍 Открытый доступ (Public)", callback_data="ytpriv_PUBLIC")
    kb.button(text="🔗 Доступ по ссылке (Unlisted)", callback_data="ytpriv_UNLISTED")
    kb.button(text="🔒 Ограниченный доступ (Private)", callback_data="ytpriv_PRIVATE")
    kb.adjust(1)
    await message.answer("Выбери параметры видимости видео:", reply_markup=kb.as_markup())
    await state.set_state(YouTubeUploadFSM.privacy)

@dp.callback_query(StateFilter(YouTubeUploadFSM.privacy), F.data.startswith("ytpriv_"))
async def yt_privacy_choice(callback: types.CallbackQuery, state: FSMContext):
    privacy = callback.data.split("_")[1]
    await state.update_data(privacy=privacy)
    from youtube_uploader import YOUTUBE_SESSIONS_DIR
    from profile_manager import get_profile_config
    profiles = [d.name for d in YOUTUBE_SESSIONS_DIR.iterdir() if d.is_dir()]
    auto_selected = [p for p in profiles if get_profile_config(p).get("is_auto_selected", False)]
    await state.update_data(available_accs=profiles, selected_accs=auto_selected)
    await yt_render_accounts(callback, state)
    await state.set_state(YouTubeUploadFSM.accounts)

async def yt_render_accounts(target, state):
    data = await state.get_data()
    kb = InlineKeyboardBuilder()
    for acc in data.get('available_accs', []):
        marker = "✅" if acc in data.get('selected_accs', []) else "❌"
        kb.button(text=f"{marker} {acc}", callback_data=f"ytacc_{acc}")
    kb.button(text="🚀 ПРОДОЛЖИТЬ", callback_data="yt_start_upload")
    kb.adjust(2)
    await target.message.edit_text("Выбери аккаунты для залива:", reply_markup=kb.as_markup())

@dp.callback_query(StateFilter(YouTubeUploadFSM.accounts))
async def yt_accounts_toggle(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    data = await state.get_data()
    if callback.data == "yt_start_upload":
        kb = InlineKeyboardBuilder()
        kb.button(text="🔄 Однопоточный", callback_data="ytmode_single")
        kb.button(text="⚡ Многопоточный", callback_data="ytmode_multi")
        kb.adjust(1)
        await callback.message.edit_text("Выбери режим работы:", reply_markup=kb.as_markup())
        await state.set_state(YouTubeUploadFSM.upload_mode)
        return
    acc_name = callback.data.split("ytacc_")[1]
    selected = data.get('selected_accs', [])
    if acc_name in selected: selected.remove(acc_name)
    else: selected.append(acc_name)
    await state.update_data(selected_accs=selected)
    await yt_render_accounts(callback, state)

@dp.callback_query(StateFilter(YouTubeUploadFSM.upload_mode), F.data.startswith("ytmode_"))
async def yt_execute_upload(callback: types.CallbackQuery, state: FSMContext):
    mode = callback.data.split("_")[1]
    data = await state.get_data()
    await callback.message.edit_text(f"🚀 Запуск залива YouTube ({mode})...")
    from youtube_uploader import run_youtube_mass_upload
    async def log_cb(msg): await bot.send_message(callback.from_user.id, f"📝 {msg}")
    asyncio.create_task(run_youtube_mass_upload(data['selected_accs'], data, log_cb, mode=mode))
    await state.clear()

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())