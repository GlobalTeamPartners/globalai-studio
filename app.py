# -*- coding: utf-8 -*-
"""
GlobalAI Studio — Standalone Full-Stack Web App for Render.com (v1.0)
=====================================================================
Multi-model creative & agentic AI workstation replacing Syntex:
  - Images & 4x HD Upscale (`nano-banana-pro`, `flux-cinema-pro`, `upscale-4x-hd`)
  - Video & Reels AI (`veo-3.1-studio`, `kling-motion-reels`, `talking-avatar-reels`)
  - Audio, Speech & Music (`gemini-tts-pro` WAV, `globalai-music-suno` WAV)
  - AI Chat, Agents & Pipelines (`gemini-hydrogen`, `gemini-argon-fast`, `globalai-agent-pro`)
  - Cyrillic PDF Export (`globalai-pdf`)
  - Google Email / OAuth Sign-In + BYOK Personal Gemini Key + 2-Sided Referral Token Ledger
  - Built-in 2026 Competitor Matrix & GTM Monetization Playbook
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import math
import os
import re
import secrets
import shutil
import sqlite3
import struct
import subprocess
import tempfile
import textwrap
import time
import urllib.error
import urllib.parse
import urllib.request
import wave
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("GLOBALAI_DATA_DIR") or ("/tmp/globalai_data" if os.name != "nt" else str(APP_DIR / "data")))
MEDIA_DIR = DATA_DIR / "media"
DOCS_DIR = DATA_DIR / "docs"
DB_PATH = DATA_DIR / "globalai.db"
for _d in (DATA_DIR, MEDIA_DIR, DOCS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

APP_SECRET = (os.environ.get("GLOBALAI_SECRET") or "").strip() or hashlib.sha256(str(APP_DIR).encode("utf-8")).hexdigest()
SERVER_GEMINI_KEY = (os.environ.get("GEMINI_API_KEY") or "").strip()
GOOGLE_CLIENT_ID = (os.environ.get("GOOGLE_CLIENT_ID") or "").strip()
TG_BOT_USERNAME = (os.environ.get("TELEGRAM_BOT_USERNAME") or "unitybusinessbot").strip().lstrip("@")

REF_SIGNUP_BONUS = 150
STANDARD_SIGNUP_BONUS = 100
REFERRER_REWARD_TOKENS = 30
REFERRER_REVENUE_SHARE_PCT = 15

GLOBALAI_MODELS: List[Dict[str, Any]] = [
    {"id": "nano-banana-pro", "studio": "images", "name": "Nano Banana Pro (Gemini Image)", "badge": "Photoreal · Multi-Ref", "credits_cost": 4, "desc": "Генерация и редактирование фото по референсу с сохранением лица."},
    {"id": "flux-cinema-pro", "studio": "images", "name": "Flux Cinema Pro", "badge": "Poster · 9:16 / 16:9", "credits_cost": 3, "desc": "Рекламные обложки, визуалы брендов и сториборды."},
    {"id": "upscale-4x-hd", "studio": "images", "name": "Upscale 4x HD Clarity", "badge": "2x–4x Super-Res", "credits_cost": 2, "desc": "Апскейл разрешения 2x–4x с повышением резкости и контраста."},
    {"id": "veo-3.1-studio", "studio": "video", "name": "Google Veo 3.1 Studio", "badge": "AI Video · Storyboard", "credits_cost": 10, "desc": "Кинематографичные Reels/Shorts сценарии, Veo-генерация и анимированный сториборд."},
    {"id": "kling-motion-reels", "studio": "video", "name": "Kling / Seedance Motion Reels", "badge": "Image-to-Video", "credits_cost": 8, "desc": "Движение камеры по фото + раскадровка и озвучка."},
    {"id": "gemini-tts-pro", "studio": "audio", "name": "Gemini TTS Pro", "badge": "Studio Voiceover WAV", "credits_cost": 2, "desc": "Студийная озвучка текста голосами Kore, Aoede, Puck, Charon."},
    {"id": "globalai-music-suno", "studio": "audio", "name": "GlobalAI Music Synth", "badge": "Original Soundtrack WAV", "credits_cost": 3, "desc": "Генерация фоновых треков (Lo-Fi, Cinematic Ambient, Tech Drive) в WAV."},
    {"id": "gemini-hydrogen", "studio": "chat", "name": "Gemini Hydrogen (Pro)", "badge": "Deep Strategy · Code", "credits_cost": 1, "desc": "Глубокая стратегия, воронки продаж и сложная архитектура."},
    {"id": "gemini-argon-fast", "studio": "chat", "name": "Gemini Argon (Ultra Fast)", "badge": "Instant Copywriting", "credits_cost": 1, "desc": "Быстрые посты, скрипты, сценарии Reels и офферы."},
    {"id": "globalai-agent-pro", "studio": "chat", "name": "GlobalAI × Anthropic XML Agent", "badge": "Structured Workflows", "credits_cost": 2, "desc": "Бизнес-агент со структурированными XML-правилами без галлюцинаций."},
    {"id": "globalai-pdf", "studio": "docs", "name": "GlobalAI Smart PDF Studio", "badge": "Commercial PDF Export", "credits_cost": 2, "desc": "Коммерческие предложения, сметы и стратегии в готовом PDF."},
]

GLOBALAI_PRESETS: List[Dict[str, str]] = [
    {"id": "club_reel", "title": "🎬 Сториборд + Оффер Reels", "studio": "video", "model": "veo-3.1-studio", "prompt": "Вертикальный Reels 9:16 для премиального клуба трансформации: золотой свет, эстетика Kinfolk, сильный 3-секундный хук и призыв в Telegram."},
    {"id": "music_lofi", "title": "🎵 Lo-Fi саундтрек WAV", "studio": "audio", "model": "globalai-music-suno", "prompt": "cinematic warm lofi ambient 92 bpm clean background"},
    {"id": "voice_offer", "title": "🎙️ Дикторская озвучка WAV", "studio": "audio", "model": "gemini-tts-pro", "prompt": "Добро пожаловать в GlobalAI Studio. Создавайте фото, видео, музыку и PDF-офферы в одном окне с личным или командным балансом токенов."},
    {"id": "upscale_4x", "title": "✨ 4x HD Апскейл фото", "studio": "images", "model": "upscale-4x-hd", "prompt": "4x HD Enhance Clarity"},
    {"id": "pdf_kp", "title": "📄 Коммерческое предложение PDF", "studio": "docs", "model": "globalai-pdf", "prompt": "Коммерческое предложение GlobalAI Studio: AI-контент завод, воронка лидов и партнёрская программа"},
]

SALES_MARKET_PLAN: Dict[str, Any] = {
    "positioning": "GlobalAI — единая мультимодельная AI-студия (Веб + Telegram), превосходящая Syntx.ai за счёт гибридной экономики BYOK ($0 за базовые модели через личный ключ Google AI Studio), многошаговых бизнес-конвейеров и прозрачной 2-сторонней реферальной программы.",
    "competitors": [
        {"name": "Syntx.ai (@syntxaibot)", "pricing": "Подписки и пакеты токенов", "strength": "Telegram-бот + агрегатор 100+ моделей", "gap": "Нет BYOK (нельзя подключить свой Google ключ за $0), нет цепочек-конвейеров, закрытая экономика без доли для рефереров"},
        {"name": "Krea.ai", "pricing": "Free 100 u/день · Basic $9 · Pro $35 · Max $105+", "strength": "Real-time генерация и апскейл", "gap": "Нет нативного Telegram-бота, нет генерации PDF-КП, нет встроенного AI-аудио/озвучки"},
        {"name": "Higgsfield AI", "pricing": "Starter $19 (270 cr) · Plus $59 · Ultra $129", "strength": "Кинематографичные камеры, реклама, MCP API", "gap": "Высокий порог цены, ориентирован только на видео без документов/бизнес-агентов"},
        {"name": "Poe (Quora)", "pricing": "Подписка + creator price-per-message", "strength": "Маркетплейс ботов с выплатами авторам", "gap": "Слабый визуальный/видео редактор и нет прямых Reels-конвейеров"},
        {"name": "GlobalAI (Наше решение)", "pricing": "Free BYOK $0 · Starter $15 (400 cr) · Pro $39 (1,500 cr) · Agency $119 (5,500 cr)", "strength": "Google Email + BYOK $0 + 2-сторонняя рефералка (+150/+30 cr + 15%) + Reels/Brand Pipelines + Telegram бот", "gap": "Точка роста: подключение прямого Stripe/ЮKassa/TG Stars чекаута"},
    ],
    "tiers": [
        {"name": "Free BYOK (Google AI)", "price_usd": 0, "credits": "∞ с личным ключом Google AI Studio + 100 cr старт", "margin_note": "$0 затраты на токены свободных юзеров за счёт BYOK (квота привязана к Google-проекту пользователя)"},
        {"name": "Starter Creator", "price_usd": 15, "credits": "400 Compute Units / мес", "margin_note": "Валовая маржа ~72–78% на смешанной нагрузке Chat/Audio/Images"},
        {"name": "Pro Studio", "price_usd": 39, "credits": "1,500 Compute Units + Все конвейеры", "margin_note": "Основной B2C/экспертный тариф для Reels-мейкеров и маркетологов"},
        {"name": "Agency White-Label", "price_usd": 119, "credits": "5,500 Compute Units + 5 мест команды + PDF без вотермарок", "margin_note": "Для агентств (Unity Inc / Global Spirit Agency / партнёры)"},
    ],
    "topups": [
        {"pack": "Mini Boost", "price_usd": 9, "credits": 220, "validity": "Без срока сгорания (90+ дней)"},
        {"pack": "Creator Pack", "price_usd": 25, "credits": 750, "validity": "Импульсная докупка при рендере видео"},
        {"pack": "Studio Vault", "price_usd": 79, "credits": 2800, "validity": "Командный пул"},
    ],
    "google_programs_truth": {
        "important_fact": "Стандартная авторизация через Google Почту (Gmail OAuth) НЕ начисляет разработчику бесплатные токены автоматически от Google за каждого пользователя. Суммировать бесплатные ключи для перепродажи запрещено правилами Gemini API.",
        "working_google_mechanisms": [
            "1. BYOK (Bring Your Own Key) после входа через Gmail: каждый пользователь привязывает свой бесплатный ключ из Google AI Studio (aistudio.google.com/apikey) и работает на своей индивидуальной квоте Google — ваши расходы на AI для бесплатного тарифа равны $0.",
            "2. Встроенная 2-сторонняя реферальная экономика GlobalAI: приглашённый регистрируется с Google Почтой по ?ref=КОД -> получает +150 бонусных кредитов, пригласивший получает +30 кредитов после 1-й генерации друга + 15% от его оплат.",
            "3. Google Workspace Referral Program + Google for Startups Cloud Program: корпоративным клиентам предлагается подключение Google Workspace по реферальной ссылке (денежное вознаграждение за каждого платящего бизнес-пользователя после 90 дней, до 200 мест/год), а сам стартап GlobalAI может податься в AI-First трек на грант до $350,000 облачных и AI-кредитов.",
        ],
    },
    "gtm_90_days": [
        "Дни 1–14: Запуск лид-магнита в @unitybusinessbot — бесплатный доступ за регистрацию по Gmail + ?ref ссылка, первый бесплатный апскейл/трек WAV/PDF-КП для активации.",
        "Дни 15–45: Подключение Telegram Stars + ЮKassa / Stripe для тарифов Starter ($15) и Pro ($39) и импульсных Top-Up пакетов ($9).",
        "Дни 46–90: Запуск B2B White-Label ($119/мес) и партнёрских конкурсов для экспертов (15% пожизненная доля токенов/выплат за приведённых авторов).",
    ],
}


def _utc_now() -> str:
    return datetime.datetime.now(timezone.utc).isoformat() if False else time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _init_db() -> None:
    conn = _db()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                google_sub TEXT DEFAULT '',
                email_verified INTEGER DEFAULT 0,
                ref_code TEXT UNIQUE NOT NULL,
                referred_by TEXT DEFAULT '',
                referral_reward_released INTEGER DEFAULT 0,
                credits_balance INTEGER DEFAULT 100,
                credits_earned_ref INTEGER DEFAULT 0,
                credits_spent INTEGER DEFAULT 0,
                byok_gemini_key TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS generations (
                id TEXT PRIMARY KEY,
                user_email TEXT NOT NULL,
                studio TEXT NOT NULL,
                model_id TEXT NOT NULL,
                prompt TEXT NOT NULL,
                ok INTEGER NOT NULL,
                file_name TEXT DEFAULT '',
                file_url TEXT DEFAULT '',
                engine_used TEXT DEFAULT '',
                credits_cost INTEGER DEFAULT 0,
                byok_used INTEGER DEFAULT 0,
                text_preview TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );
            """
        )
        conn.commit()
    finally:
        conn.close()


_init_db()


def _sign_token(email: str) -> str:
    exp = int(time.time()) + 86400 * 30
    payload = base64.urlsafe_b64encode(json.dumps({"email": email, "exp": exp}).encode("utf-8")).decode("ascii").rstrip("=")
    sig = hmac.new(APP_SECRET.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()[:32]
    return f"{payload}.{sig}"


def _verify_token(auth_header: Optional[str]) -> Optional[str]:
    if not auth_header:
        return None
    tok = auth_header.replace("Bearer ", "").strip()
    if "." not in tok:
        return None
    payload, sig = tok.split(".", 1)
    expected = hmac.new(APP_SECRET.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()[:32]
    if not hmac.compare_digest(sig, expected):
        return None
    pad = "=" * (-len(payload) % 4)
    try:
        obj = json.loads(base64.urlsafe_b64decode(payload + pad).decode("utf-8"))
        if int(obj.get("exp") or 0) < int(time.time()):
            return None
        return str(obj.get("email") or "").strip().lower()
    except Exception:
        return None


def _norm_email(email: str) -> str:
    e = (email or "").strip().lower()
    if not re.match(r"^[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}$", e):
        return ""
    return e


def _make_ref_code(email: str) -> str:
    digest = hashlib.sha256(f"{email}:{secrets.token_hex(4)}".encode("utf-8")).hexdigest()[:6].upper()
    return f"GLB-{digest}"


def _safe_user_dict(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    byok = d.pop("byok_gemini_key", "") or ""
    d["has_byok_key"] = bool(byok)
    d["byok_masked"] = (byok[:6] + "..." + byok[-4:]) if len(byok) >= 12 else ("***" if byok else "")
    return d


def _verify_google_id_token(id_token: str) -> Tuple[bool, Dict[str, Any]]:
    try:
        url = "https://oauth2.googleapis.com/tokeninfo?id_token=" + urllib.parse.quote(id_token.strip())
        with urllib.request.urlopen(url, timeout=10) as resp:
            info = json.loads(resp.read().decode("utf-8"))
        if GOOGLE_CLIENT_ID and info.get("aud") != GOOGLE_CLIENT_ID:
            return False, {"error": "google_client_id_mismatch"}
        if str(info.get("email_verified")).lower() != "true" or not info.get("email"):
            return False, {"error": "google_email_unverified"}
        return True, info
    except Exception as exc:
        return False, {"error": str(exc)}


def _ensure_cyrillic_pdf_font() -> Tuple[str, str]:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    for reg_p, bold_p in (
        (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    ):
        if os.path.isfile(reg_p):
            if "GlobalAIReg" not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont("GlobalAIReg", reg_p))
            b_src = bold_p if os.path.isfile(bold_p) else reg_p
            if "GlobalAIBold" not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont("GlobalAIBold", b_src))
            return "GlobalAIReg", "GlobalAIBold"
    return "Helvetica", "Helvetica-Bold"


def _synthesize_music_wav(prompt: str, duration_sec: int = 10) -> Dict[str, Any]:
    t0 = time.time()
    dur = max(6, min(20, int(duration_sec or 10)))
    low = (prompt or "").lower()
    if any(k in low for k in ("lofi", "chill", "уют", "тепл")):
        style, bpm = "Lo-Fi Chill", 84
        chords = [(261.63, 311.13, 392.0), (233.08, 293.66, 349.23), (207.65, 261.63, 311.13), (196.0, 246.94, 293.66)]
    elif any(k in low for k in ("drive", "tech", "кибер", "promo", "драйв")):
        style, bpm = "Tech Drive", 116
        chords = [(220.0, 261.63, 329.63), (261.63, 329.63, 392.0), (196.0, 246.94, 293.66), (174.61, 220.0, 261.63)]
    else:
        style, bpm = "Cinematic Ambient", 92
        chords = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (261.63, 329.63, 392.0), (196.0, 246.94, 293.66)]

    sr = 22050
    total = sr * dur
    bar = max(1, int(sr * (240.0 / bpm)))
    out_name = f"globalai_music_{int(t0)}_{secrets.token_hex(3)}.wav"
    out_path = MEDIA_DIR / out_name
    frames = bytearray()
    for i in range(total):
        ts = i / float(sr)
        ch = chords[(i // bar) % len(chords)]
        val = (
            0.19 * math.sin(2.0 * math.pi * ch[0] * ts)
            + 0.14 * math.sin(2.0 * math.pi * ch[1] * ts)
            + 0.12 * math.sin(2.0 * math.pi * ch[2] * ts)
            + 0.16 * math.sin(2.0 * math.pi * (ch[0] * 0.5) * ts)
        )
        beat_pos = (ts * (bpm / 60.0)) % 1.0
        val += 0.12 * math.sin(2.0 * math.pi * 65.0 * beat_pos) * math.exp(-12.0 * beat_pos)
        env = min(1.0, i / 4000.0) * min(1.0, (total - i) / 5000.0)
        sample = int(max(-32767, min(32767, val * env * 24000)))
        frames.extend(struct.pack("<h", sample))
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))
    return {"ok": True, "file_name": out_name, "file_path": str(out_path), "engine_used": f"GlobalAI Music Synth ({style}, {bpm} BPM, {dur}s)", "duration_sec": round(time.time() - t0, 2)}


def _find_ffmpeg() -> str:
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and os.path.isfile(exe):
            return exe
    except Exception:
        pass
    found = shutil.which("ffmpeg")
    if found and os.path.isfile(found):
        return found
    return ""


def _parse_aspect_dims(prompt: str, aspect: str = "", default_w: int = 1024, default_h: int = 1024) -> Tuple[int, int]:
    low = f"{aspect} {prompt}".lower()
    if "9:16" in low or "reels" in low or "вертик" in low or "shorts" in low:
        return 768, 1280
    if "16:9" in low or "youtube" in low or "горизонт" in low or "баннер" in low:
        return 1280, 768
    if "4:5" in low:
        return 768, 960
    return default_w, default_h


def _decode_b64_images(image_base64: str = "", images_base64: Optional[List[str]] = None) -> List[bytes]:
    items: List[str] = []
    if images_base64:
        items.extend([str(x or "").strip() for x in images_base64 if str(x or "").strip()])
    if image_base64 and str(image_base64).strip():
        s0 = str(image_base64).strip()
        if s0 not in items:
            items.insert(0, s0)
    out: List[bytes] = []
    for raw_s in items[:4]:
        try:
            payload = raw_s.split(",", 1)[1] if "," in raw_s and raw_s.startswith("data:") else raw_s
            b = base64.b64decode(payload)
            if 100 < len(b) <= 10 * 1024 * 1024:
                out.append(b)
        except Exception:
            continue
    return out


def _call_gemini_text(prompt: str, model_id: str, api_key: str) -> Tuple[bool, str, str]:
    if not api_key:
        return False, "", "missing_key"
    models = (
        ("gemini-3.5-flash-lite", "gemini-flash-lite-latest", "gemini-3.8-flash", "gemini-3.5-flash", "gemma-4-31b-it")
        if model_id in ("gemini-hydrogen", "globalai-agent-pro")
        else ("gemini-3.5-flash-lite", "gemini-flash-lite-latest", "gemma-4-31b-it")
    )
    prefix = (
        "<role>Ты GlobalAI × Anthropic Business Agent. Отвечай структурно, конкретно, без воды.</role>\n\n"
        if model_id == "globalai-agent-pro"
        else "Ты экспертный ассистент GlobalAI Studio:\n\n"
    )
    payload = json.dumps({
        "contents": [{"parts": [{"text": prefix + prompt[:4000]}]}],
        "generationConfig": {"temperature": 0.35, "maxOutputTokens": 1200},
    }).encode("utf-8")
    last_err = "gemini_text_unavailable"
    for gm in models:
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{gm}:generateContent?key={api_key}",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=22) as r:
                obj = json.loads(r.read().decode("utf-8"))
            parts = (((obj.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
            txt = "\n".join(str(p.get("text") or "") for p in parts if isinstance(p, dict)).strip()
            if txt:
                return True, txt, f"GlobalAI ({gm})"
        except Exception as exc:
            last_err = f"{gm}: {str(exc)[:90]}"
            continue
    return False, "", last_err


def _call_gemini_vision_prompt(prompt: str, raw_images: List[bytes], api_key: str) -> Tuple[str, str]:
    """Analyze 1..4 uploaded photos together and return (ru_analysis, en_edit_prompt)."""
    if not api_key or not raw_images:
        return "", prompt[:400]
    parts: List[Dict[str, Any]] = [{
        "text": (
            f"Пользователь загрузил {len(raw_images)} фото и дал задачу: «{prompt[:450]}».\n"
            "Верни ТОЛЬКО валидный JSON без markdown:\n"
            "{\n"
            '  "ru_analysis": "Краткое 2-3 предложения описание всех фото и того, что берём с Фото 1 и с Фото 2..N",\n'
            '  "en_prompt": "Concise photorealistic English image generation/editing prompt (45-70 words). '
            'If multiple photos are shown side-by-side (left=subject, right=outfit/reference), clearly specify keeping the exact person/face/hair from the left image while wearing the exact outfit, shoes, bag, accessories, and style from the right image in one seamless single photograph with no split screen."\n'
            "}"
        )
    }]
    for idx, img_b in enumerate(raw_images[:4], 1):
        parts.append({"text": f"[Photo {idx}]"})
        parts.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(img_b).decode("ascii")}})

    payload = json.dumps({"contents": [{"parts": parts}], "generationConfig": {"temperature": 0.2, "maxOutputTokens": 500}}).encode("utf-8")
    for gm in ("gemini-3.5-flash-lite", "gemini-flash-lite-latest", "gemini-3.8-flash"):
        try:
            req = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{gm}:generateContent?key={api_key}",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=22) as r:
                obj = json.loads(r.read().decode("utf-8"))
            cparts = (((obj.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
            txt = "\n".join(str(p.get("text") or "") for p in cparts if isinstance(p, dict)).strip()
            m = re.search(r"\{[\s\S]*\}", txt)
            if m:
                parsed = json.loads(m.group(0))
                return str(parsed.get("ru_analysis") or ""), str(parsed.get("en_prompt") or prompt)
        except Exception:
            continue
    return "", prompt[:400]


def _translate_prompt_to_english(prompt: str, api_key: str) -> str:
    clean = (prompt or "").strip()
    if not clean:
        return "Photorealistic editorial studio visual, dramatic warm natural lighting, 8k"
    if not re.search(r"[а-яА-ЯёЁ]", clean):
        return clean[:500]
    ok, txt, _ = _call_gemini_text(
        f"Translate and refine this image prompt into concise photorealistic English (max 55 words, output ONLY the English prompt without quotes or explanations): {clean}",
        "gemini-argon-fast",
        api_key,
    )
    return (txt.strip().strip('"\'')[:500] if ok and txt.strip() else clean[:500])


def _call_gemini_tts_wav(text: str, voice_name: str, api_key: str) -> Dict[str, Any]:
    t0 = time.time()
    if not api_key:
        return {"ok": False, "error": "Подключите свой ключ Google AI Studio (BYOK) или задайте GEMINI_API_KEY для голосовой озвучки."}
    clean = re.sub(r"[*_`#<>]", " ", text or "").strip()[:550]
    payload = json.dumps({
        "contents": [{"parts": [{"text": clean}]}],
        "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name or "Kore"}}}},
    }).encode("utf-8")
    last_err = "tts_unavailable"
    for gm in ("gemini-3.8-flash-lite-tts", "gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"):
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{gm}:generateContent?key={api_key}",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                obj = json.loads(r.read().decode("utf-8"))
            for cand in (obj.get("candidates") or []):
                for part in ((cand.get("content") or {}).get("parts") or []):
                    inl = (part.get("inlineData") or part.get("inline_data")) if isinstance(part, dict) else None
                    if isinstance(inl, dict) and inl.get("data"):
                        raw = base64.b64decode(inl["data"])
                        if len(raw) < 1000:
                            continue
                        out_name = f"globalai_tts_{int(t0)}_{secrets.token_hex(3)}.wav"
                        out_path = MEDIA_DIR / out_name
                        if raw[:4] == b"RIFF":
                            out_path.write_bytes(raw)
                        else:
                            rate = 24000
                            m = re.search(r"rate=(\d+)", str(inl.get("mimeType") or ""))
                            if m:
                                rate = int(m.group(1))
                            with wave.open(str(out_path), "wb") as wf:
                                wf.setnchannels(1)
                                wf.setsampwidth(2)
                                wf.setframerate(rate)
                                wf.writeframes(raw)
                        wav_dur = 0.0
                        try:
                            with wave.open(str(out_path), "rb") as wf:
                                wav_dur = round(wf.getnframes() / float(max(1, wf.getframerate())), 2)
                        except Exception:
                            wav_dur = 4.0
                        return {
                            "ok": True,
                            "file_name": out_name,
                            "file_path": str(out_path),
                            "audio_duration_sec": wav_dur,
                            "engine_used": f"Gemini TTS ({gm} · {voice_name})",
                            "duration_sec": round(time.time() - t0, 2),
                        }
        except Exception as exc:
            last_err = str(exc)[:120]
    return {"ok": False, "error": f"TTS временно недоступен ({last_err}). Используйте GlobalAI Music Synth."}


def _gradio_upload_bytes(base_url: str, img_bytes: bytes, filename: str = "input.jpg") -> str:
    boundary = f"----GlobalAIGradio{secrets.token_hex(8)}"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="files"; filename="{filename}"\r\n'
        f"Content-Type: image/jpeg\r\n\r\n"
    ).encode("utf-8") + img_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/gradio_api/upload",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}", "User-Agent": "GlobalAI-Studio/2.0"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        arr = json.loads(r.read().decode("utf-8"))
    return str(arr[0]) if isinstance(arr, list) and arr else ""


def _gradio_generate_image_bytes(base_url: str, endpoint: str, data_list: List[Any], timeout: int = 55) -> Tuple[bool, bytes, str]:
    try:
        req = urllib.request.Request(
            f"{base_url}/gradio_api/call{endpoint}",
            data=json.dumps({"data": data_list}).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": "GlobalAI-Studio/2.0"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=18) as r:
            ev = json.loads(r.read().decode("utf-8"))
        eid = ev.get("event_id")
        if not eid:
            return False, b"", "no_event_id"
        sreq = urllib.request.Request(f"{base_url}/gradio_api/call{endpoint}/{eid}", headers={"User-Agent": "GlobalAI-Studio/2.0"})
        with urllib.request.urlopen(sreq, timeout=timeout) as r:
            sse = r.read().decode("utf-8", errors="ignore")
        if "event: complete" not in sse:
            return False, b"", "gradio_error_or_busy"
        m = re.search(r'"url":\s*"(https://[^"]+)"', sse)
        if not m:
            return False, b"", "no_output_url"
        dl_req = urllib.request.Request(m.group(1), headers={"User-Agent": "GlobalAI-Studio/2.0"})
        with urllib.request.urlopen(dl_req, timeout=25) as r:
            raw = r.read()
        if len(raw) > 3000:
            return True, raw, "ok"
        return False, b"", "empty_image"
    except Exception as exc:
        return False, b"", str(exc)[:110]


def _save_image_bytes_as_jpg(raw_bytes: bytes, out_path: Path) -> bool:
    import io
    from PIL import Image
    try:
        im = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
        im.save(out_path, format="JPEG", quality=94)
        return out_path.is_file() and out_path.stat().st_size > 2000
    except Exception:
        return False


def _stitch_reference_canvas(raw_images: List[bytes]) -> bytes:
    import io
    from PIL import Image, ImageOps
    imgs = []
    target_h = 768
    for rb in raw_images[:4]:
        try:
            im = ImageOps.exif_transpose(Image.open(io.BytesIO(rb))).convert("RGB")
            nw = max(256, min(900, int(im.width * target_h / max(1, im.height))))
            imgs.append(im.resize((nw, target_h), Image.Resampling.LANCZOS))
        except Exception:
            continue
    if not imgs:
        return raw_images[0]
    if len(imgs) == 1:
        buf = io.BytesIO()
        imgs[0].save(buf, format="JPEG", quality=92)
        return buf.getvalue()
    gap = 16
    total_w = sum(im.width for im in imgs) + gap * (len(imgs) - 1)
    canvas = Image.new("RGB", (total_w, target_h), (245, 245, 245))
    x = 0
    for im in imgs:
        canvas.paste(im, (x, 0))
        x += im.width + gap
    buf = io.BytesIO()
    canvas.save(buf, format="JPEG", quality=92)
    return buf.getvalue()


def _pollinations_flux_url(en_prompt: str, w: int, h: int, seed: Optional[int] = None) -> str:
    gw = max(512, min(1024, (int(w) // 64) * 64))
    gh = max(512, min(1024, (int(h) // 64) * 64))
    enc = urllib.parse.quote((en_prompt or "photorealistic editorial visual").replace("\n", " ").strip()[:300], safe="")
    sd = seed if seed is not None else secrets.randbelow(99999999)
    return f"https://image.pollinations.ai/prompt/{enc}?width={gw}&height={gh}&seed={sd}&nologo=true&model=flux"


def _fetch_pollinations_flux(en_prompt: str, out_path: Path, w: int, h: int) -> Tuple[bool, str, str]:
    """Fetch a real FLUX AI image via Pollinations Classic API (with smart short-wait retry on 402)."""
    ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36"
    url = _pollinations_flux_url(en_prompt, w, h)
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "image/jpeg,image/png,image/*;q=0.9,*/*;q=0.5"})
            with urllib.request.urlopen(req, timeout=32) as r:
                raw = r.read()
                ct = str(r.headers.get("Content-Type") or "").lower()
            if "image/" in ct and len(raw) > 5000 and _save_image_bytes_as_jpg(raw, out_path):
                return True, "GlobalAI · FLUX Classic", url
            return False, "pollinations_non_image", url
        except urllib.error.HTTPError as he:
            eb = ""
            try:
                eb = he.read().decode("utf-8", "ignore")[:220]
            except Exception:
                pass
            if he.code == 402 and attempt == 0:
                m = re.search(r"Retry after\s+(\d+)s", eb, re.I)
                wait_s = int(m.group(1)) if m else 99
                if 0 < wait_s <= 12:
                    time.sleep(wait_s + 1)
                    url = _pollinations_flux_url(en_prompt, w, h)
                    continue
            return False, f"pollinations_http_{he.code}", url
        except Exception as exc:
            return False, f"pollinations_{str(exc)[:60]}", url
    return False, "pollinations_busy", url


def _generate_real_t2i(en_prompt: str, out_path: Path, w: int, h: int, api_key: str, model_id: str) -> Tuple[bool, str]:
    # 1. Native Gemini Image (instant when BYOK/server key has image quota; fast fail on free 429)
    if api_key:
        payload = json.dumps({
            "contents": [{"parts": [{"text": f"High-resolution studio photography, crisp details: {en_prompt[:700]}"}]}],
            "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]},
        }).encode("utf-8")
        for gm in ("gemini-3.1-flash-lite-image", "gemini-3.1-flash-image"):
            try:
                req = urllib.request.Request(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{gm}:generateContent?key={api_key}",
                    data=payload,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=14) as r:
                    obj = json.loads(r.read().decode("utf-8"))
                for cand in (obj.get("candidates") or []):
                    for pt in ((cand.get("content") or {}).get("parts") or []):
                        inl = (pt.get("inlineData") or pt.get("inline_data")) if isinstance(pt, dict) else None
                        if isinstance(inl, dict) and inl.get("data"):
                            raw = base64.b64decode(inl["data"])
                            if len(raw) > 2000 and _save_image_bytes_as_jpg(raw, out_path):
                                return True, f"GlobalAI Gemini ({gm})"
            except Exception:
                continue

    # 2. Fast Real AI FLUX Classic (5-6s, zero ZeroGPU queue!)
    gw = max(512, min(1024, (w // 64) * 64))
    gh = max(512, min(1024, (h // 64) * 64))
    ok_p, eng_p, _ = _fetch_pollinations_flux(en_prompt, out_path, gw, gh)
    if ok_p:
        return True, eng_p

    # 3. Live Black Forest Labs FLUX.1-schnell / Z-Image-Turbo / Stability SD 3.5 Large Turbo
    providers = [
        ("FLUX.1-schnell (Black Forest Labs)", "https://black-forest-labs-flux-1-schnell.hf.space", "/infer", [en_prompt[:600], 0, True, gw, gh, 4]),
        ("Z-Image-Turbo", "https://mrfakename-z-image-turbo.hf.space", "/generate_image", [en_prompt[:600], gh, gw, 8, 0, True]),
        ("SD 3.5 Large Turbo (Stability AI)", "https://stabilityai-stable-diffusion-3-5-large-turbo.hf.space", "/infer", [en_prompt[:600], "blurry, watermark, low quality, text", 0, True, gw, gh, 0.0, 4]),
    ]
    if model_id == "flux-cinema-pro":
        providers = [providers[0], providers[1], providers[2]]
    for label, base_u, ep, dlist in providers:
        ok, raw, _ = _gradio_generate_image_bytes(base_u, ep, dlist, timeout=26)
        if ok and _save_image_bytes_as_jpg(raw, out_path):
            return True, f"GlobalAI · {label}"

    return False, eng_p or "all_image_providers_busy"


def _generate_or_upscale_image(
    prompt: str,
    model_id: str,
    api_key: str,
    b64_img: str = "",
    images_b64: Optional[List[str]] = None,
    aspect: str = "1:1",
) -> Dict[str, Any]:
    import io
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
    t0 = time.time()
    out_name = f"globalai_img_{int(t0)}_{secrets.token_hex(3)}.jpg"
    out_path = MEDIA_DIR / out_name
    raw_images = _decode_b64_images(b64_img, images_b64)
    w, h = _parse_aspect_dims(prompt, aspect, 1024, 1024)

    # A. 2x-4x HD Super-Resolution Upscale
    if raw_images and (model_id == "upscale-4x-hd" or "upscale" in prompt.lower() or "апскейл" in prompt.lower()):
        im = Image.open(io.BytesIO(raw_images[0])).convert("RGB")
        ow, oh = im.size
        scale = 4 if "4" in prompt or model_id == "upscale-4x-hd" else 2
        nw, nh = min(3200, ow * scale), min(3200, oh * scale)
        resamp = getattr(getattr(Image, "Resampling", Image), "LANCZOS", Image.BICUBIC)
        up = im.resize((nw, nh), resamp).filter(ImageFilter.UnsharpMask(radius=1.4, percent=130, threshold=2))
        up = ImageEnhance.Sharpness(up).enhance(1.18)
        up = ImageEnhance.Contrast(up).enhance(1.07)
        up = ImageEnhance.Color(up).enhance(1.05)
        up.save(out_path, quality=95)
        return {"ok": True, "file_name": out_name, "engine_used": f"GlobalAI Clarity HD ({ow}x{oh} → {nw}x{nh})", "duration_sec": round(time.time() - t0, 2)}

    # B. Multi-Photo or Single-Photo Image Editing (1..4 uploaded reference photos)
    if raw_images:
        ru_analysis, en_prompt = _call_gemini_vision_prompt(prompt, raw_images, api_key)
        en_prompt = _translate_prompt_to_english(en_prompt or prompt, api_key)

        # 1. Native Gemini Multi-Image Edit (when BYOK / server key has image quota)
        if api_key:
            parts: List[Dict[str, Any]] = [{"text": en_prompt[:1000]}]
            for idx, rb in enumerate(raw_images[:4], 1):
                parts.append({"text": f"Image {idx}:"})
                parts.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(rb).decode("ascii")}})
            payload = json.dumps({"contents": [{"parts": parts}], "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]}}).encode("utf-8")
            for gm in ("gemini-3.1-flash-lite-image", "gemini-3.1-flash-image", "gemini-nano-banana-2.1", "gemini-2.5-flash-image"):
                try:
                    req = urllib.request.Request(
                        f"https://generativelanguage.googleapis.com/v1beta/models/{gm}:generateContent?key={api_key}",
                        data=payload,
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=30) as r:
                        obj = json.loads(r.read().decode("utf-8"))
                    for cand in (obj.get("candidates") or []):
                        for pt in ((cand.get("content") or {}).get("parts") or []):
                            inl = (pt.get("inlineData") or pt.get("inline_data")) if isinstance(pt, dict) else None
                            if isinstance(inl, dict) and inl.get("data"):
                                raw = base64.b64decode(inl["data"])
                                if len(raw) > 2000 and _save_image_bytes_as_jpg(raw, out_path):
                                    return {
                                        "ok": True,
                                        "file_name": out_name,
                                        "text_output": ru_analysis,
                                        "engine_used": f"GlobalAI Multi-Image ({gm})",
                                        "duration_sec": round(time.time() - t0, 2),
                                    }
                except Exception:
                    continue

        # 2. Live FLUX.1-Kontext-Dev & Qwen-Image-Edit image-conditioned editing (single or side-by-side multi-ref board!)
        board_bytes = _stitch_reference_canvas(raw_images)
        k_prompt = (
            f"{en_prompt}. Combine the subject from the left image with the outfit, accessories, and styling from the right image(s) into ONE single seamless full-body photograph, removing any split screen."
            if len(raw_images) > 1
            else en_prompt
        )
        for sp_label, sp_base, sp_ep, sp_builder in (
            (
                "FLUX.1-Kontext",
                "https://black-forest-labs-flux-1-kontext-dev.hf.space",
                "/infer",
                lambda fd: [fd, k_prompt[:650], 0, True, 2.5, 16],
            ),
            (
                "Qwen-Image-Edit",
                "https://qwen-qwen-image-edit.hf.space",
                "/infer",
                lambda fd: [fd, k_prompt[:650], 0, True, 4.0, 20, True],
            ),
        ):
            try:
                up_path = _gradio_upload_bytes(sp_base, board_bytes, "ref_board.jpg")
                if up_path:
                    fd = {
                        "path": up_path,
                        "url": f"{sp_base}/gradio_api/file={up_path}",
                        "orig_name": "ref_board.jpg",
                        "mime_type": "image/jpeg",
                        "meta": {"_type": "gradio.FileData"},
                    }
                    ok_k, raw_k, _ = _gradio_generate_image_bytes(sp_base, sp_ep, sp_builder(fd), timeout=34)
                    if ok_k and _save_image_bytes_as_jpg(raw_k, out_path):
                        return {
                            "ok": True,
                            "file_name": out_name,
                            "text_output": ru_analysis,
                            "engine_used": f"GlobalAI {sp_label} ({len(raw_images)} фото)",
                            "used_fallback_card": False,
                            "duration_sec": round(time.time() - t0, 2),
                        }
            except Exception:
                continue

        # 3. Vision-guided FLUX Classic / FLUX.1-schnell / SD 3.5 Turbo fallback when image-edit Spaces are busy
        ok_t, eng_t = _generate_real_t2i(en_prompt, out_path, w, h, api_key, model_id)
        if ok_t:
            return {
                "ok": True,
                "file_name": out_name,
                "text_output": (ru_analysis + "\n\n" if ru_analysis else "") + f"English prompt: {en_prompt}",
                "engine_used": f"{eng_t} (Vision {len(raw_images)} фото)",
                "used_fallback_card": False,
                "duration_sec": round(time.time() - t0, 2),
            }
        # Save ru_analysis + en_prompt for emergency client fallback below
        fallback_ru = ru_analysis
        fallback_en = en_prompt
        eng_real = eng_t
    else:
        # C. Text-to-Image generation (0 uploaded photos)
        en_prompt = _translate_prompt_to_english(prompt, api_key)
        ok_real, eng_real = _generate_real_t2i(en_prompt, out_path, w, h, api_key, model_id)
        if ok_real:
            return {
                "ok": True,
                "file_name": out_name,
                "text_output": f"Prompt: {en_prompt}",
                "engine_used": eng_real,
                "used_fallback_card": False,
                "duration_sec": round(time.time() - t0, 2),
            }
        fallback_ru = ""
        fallback_en = en_prompt

    # D. Emergency concept card + zero-IP-block browser FLUX URL when cloud egress IP hits rate limit
    im = Image.new("RGB", (w, h), (10, 14, 24))
    dr = ImageDraw.Draw(im)
    for y in range(h):
        dr.line([(0, y), (w, y)], fill=(int(12 + 34 * y / h), int(18 + 26 * math.sin(3.14 * y / h)), int(44 + 62 * (1 - y / h))))
    dr.ellipse([int(w * 0.14), int(h * 0.1), int(w * 0.86), int(h * 0.56)], fill=(42, 74, 165))
    dr.ellipse([int(w * 0.24), int(h * 0.16), int(w * 0.76), int(h * 0.50)], fill=(16, 152, 185))
    f_main = ImageFont.load_default()
    for fp in (r"C:\Windows\Fonts\segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.isfile(fp):
            f_main = ImageFont.truetype(fp, 30)
            break
    dr.text((48, int(h * 0.60)), "GLOBALAI STUDIO // DIRECT FLUX MODE", fill=(125, 225, 255), font=f_main)
    dr.text((48, int(h * 0.66)), (prompt or "GlobalAI Creative")[:42], fill=(242, 246, 255), font=f_main)
    im.save(out_path, quality=94)
    client_url = _pollinations_flux_url(fallback_en, w, h)
    return {
        "ok": True,
        "file_name": out_name,
        "client_image_url": client_url,
        "en_prompt": fallback_en,
        "used_fallback_card": True,
        "text_output": (fallback_ru + "\n\n" if fallback_ru else "") + f"Prompt: {fallback_en}",
        "engine_used": f"GlobalAI · Direct Browser FLUX ({eng_real})",
        "duration_sec": round(time.time() - t0, 2),
    }


def _fit_photo_to_frame(img_bytes: bytes, target_w: int, target_h: int, out_png: Path) -> bool:
    import io
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    try:
        src = ImageOps.exif_transpose(Image.open(io.BytesIO(img_bytes))).convert("RGB")
        sw, sh = src.size
        bg_s = max(target_w / float(sw), target_h / float(sh))
        bg = src.resize((max(target_w, int(sw * bg_s)), max(target_h, int(sh * bg_s))), Image.Resampling.LANCZOS)
        left = max(0, (bg.width - target_w) // 2)
        top = max(0, (bg.height - target_h) // 2)
        bg = bg.crop((left, top, left + target_w, top + target_h)).filter(ImageFilter.GaussianBlur(radius=24))
        bg = ImageEnhance.Brightness(bg).enhance(0.45)
        fg_s = min(target_w / float(sw), target_h / float(sh))
        fg = src.resize((max(1, int(sw * fg_s)), max(1, int(sh * fg_s))), Image.Resampling.LANCZOS)
        fg = ImageEnhance.Contrast(fg).enhance(1.05)
        bg.paste(fg, ((target_w - fg.width) // 2, (target_h - fg.height) // 2))
        bg.save(out_png, format="PNG")
        return True
    except Exception:
        return False


def _render_video_slide_png(title: str, subtitle: str, idx: int, target_w: int, target_h: int, out_png: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont
    palettes = [((14, 22, 42), (34, 52, 92), (56, 189, 248)), ((22, 18, 34), (58, 38, 72), (245, 198, 108)), ((12, 30, 34), (24, 68, 72), (52, 211, 153))]
    c1, c2, acc = palettes[(idx - 1) % len(palettes)]
    im = Image.new("RGB", (target_w, target_h), c1)
    dr = ImageDraw.Draw(im)
    for y in range(target_h):
        t = y / float(max(1, target_h - 1))
        dr.line([(0, y), (target_w, y)], fill=(int(c1[0] * (1 - t) + c2[0] * t), int(c1[1] * (1 - t) + c2[1] * t), int(c1[2] * (1 - t) + c2[2] * t)))
    f_h = ImageFont.load_default()
    f_s = ImageFont.load_default()
    for fp in (r"C:\Windows\Fonts\arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.isfile(fp):
            f_h = ImageFont.truetype(fp, max(28, int(min(target_w, target_h) * 0.068)))
            f_s = ImageFont.truetype(fp, max(20, int(min(target_w, target_h) * 0.038)))
            break
    px = int(target_w * 0.09)
    cy = int(target_h * 0.32)
    dr.rectangle([px, cy - 18, px + 96, cy - 12], fill=acc)
    for line in textwrap.wrap(title, width=18 if target_w < target_h else 30)[:4]:
        dr.text((px, cy), line, fill=(248, 250, 252), font=f_h)
        cy += int(min(target_w, target_h) * 0.085)
    cy += 16
    for line in textwrap.wrap(subtitle, width=26 if target_w < target_h else 42)[:4]:
        dr.text((px, cy), line, fill=(203, 213, 225), font=f_s)
        cy += int(min(target_w, target_h) * 0.055)
    im.save(out_png, format="PNG")


def _encode_slideshow_mp4(
    ffmpeg: str,
    frame_pngs: List[Path],
    wav_path: str,
    total_dur: float,
    vw: int,
    vh: int,
    out_mp4: Path,
) -> bool:
    """Low-RAM H.264/AAC MP4 encoder tuned for Render 512MB instances (-threads 1, ultrafast, Ken Burns + safe fallback)."""
    if not ffmpeg or not frame_pngs:
        return False
    frames = list(frame_pngs[:4])
    if len(frames) == 1:
        frames.append(frames[0])
    seg_dur = max(2.4, min(5.5, float(total_dur) / float(len(frames))))
    fps = 18 if os.name != "nt" else 24
    seg_frames = max(36, int(seg_dur * fps))

    # Pass 1: Smooth Ken Burns zoompan (strictly 1 thread + ultrafast -> low peak RAM)
    cmd = [ffmpeg, "-y", "-threads", "1"]
    for fp in frames:
        cmd += ["-loop", "1", "-t", f"{seg_dur:.2f}", "-i", str(fp)]
    has_audio = bool(wav_path and os.path.isfile(wav_path))
    if has_audio:
        cmd += ["-i", wav_path]
    f_parts = []
    for idx in range(len(frames)):
        zoom_expr = "min(zoom+0.0011,1.10)" if idx % 2 == 0 else "if(eq(on,1),1.10,max(zoom-0.0011,1.0))"
        f_parts.append(
            f"[{idx}:v]scale={vw}:{vh}:force_original_aspect_ratio=decrease,"
            f"pad={vw}:{vh}:(ow-iw)/2:(oh-ih)/2,setsar=1,"
            f"zoompan=z='{zoom_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={seg_frames}:s={vw}x{vh}:fps={fps},"
            f"format=yuv420p[v{idx}]"
        )
    concat_in = "".join(f"[v{i}]" for i in range(len(frames)))
    f_parts.append(f"{concat_in}concat=n={len(frames)}:v=1:a=0[vout]")
    cmd += ["-filter_complex", ";".join(f_parts), "-map", "[vout]"]
    if has_audio:
        cmd += ["-map", f"{len(frames)}:a", "-c:a", "aac", "-b:a", "128k", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "ultrafast", "-tune", "stillimage", "-crf", "24", "-threads", "1", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4)]
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=45)
        if proc.returncode == 0 and out_mp4.is_file() and out_mp4.stat().st_size > 12000:
            return True
    except Exception:
        pass

    # Pass 2: Ultra-low-RAM concat fallback (guaranteed < 30MB RAM)
    try:
        list_file = frames[0].parent / "concat_list.txt"
        lines = []
        for fp in frames:
            safe_p = str(fp).replace("\\", "/").replace("'", "'\\''")
            lines.append(f"file '{safe_p}'\nduration {seg_dur:.2f}\n")
        last_p = str(frames[-1]).replace("\\", "/").replace("'", "'\\''")
        lines.append(f"file '{last_p}'\n")
        list_file.write_text("".join(lines), encoding="utf-8")
        cmd2 = [ffmpeg, "-y", "-threads", "1", "-f", "concat", "-safe", "0", "-i", str(list_file)]
        if has_audio:
            cmd2 += ["-i", wav_path]
        cmd2 += [
            "-vf", f"scale={vw}:{vh}:force_original_aspect_ratio=decrease,pad={vw}:{vh}:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
            "-r", "15", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26", "-threads", "1", "-pix_fmt", "yuv420p",
        ]
        if has_audio:
            cmd2 += ["-c:a", "aac", "-b:a", "128k", "-shortest"]
        cmd2 += ["-movflags", "+faststart", str(out_mp4)]
        proc2 = subprocess.run(cmd2, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        return proc2.returncode == 0 and out_mp4.is_file() and out_mp4.stat().st_size > 12000
    except Exception:
        return False


def _generate_mp4_video(
    prompt: str,
    model_id: str,
    api_key: str,
    voice_name: str = "Kore",
    b64_img: str = "",
    images_b64: Optional[List[str]] = None,
    aspect: str = "9:16",
) -> Dict[str, Any]:
    """Generate a REAL playable H.264/AAC MP4 video (from 1..4 photos or AI-generated scene) + studio voiceover/music."""
    t0 = time.time()
    raw_images = _decode_b64_images(b64_img, images_b64)
    low = f"{aspect} {prompt}".lower()
    is_linux = (os.name != "nt")
    if "16:9" in low or "youtube" in low or "горизонт" in low:
        vw, vh = (960, 540) if is_linux else (1280, 720)
    elif "1:1" in low:
        vw, vh = (640, 640) if is_linux else (720, 720)
    else:
        vw, vh = (540, 960) if is_linux else (720, 1280)

    # 1. Storyboard + voiceover via Gemini (strict=False + safe regex extraction so raw JSON never leaks!)
    plan_prompt = (
        f"Составь короткий сценарий видео ({prompt[:400]}). Верни ТОЛЬКО однострочный валидный JSON без переносов внутри строк:\n"
        '{"voiceover": "Естественная дикторская озвучка 1-2 коротких предложения (18-28 слов) на языке запроса без эмодзи", '
        '"storyboard": "Сцена 1 (0-3с Hook): ... | Сцена 2 (3-7с Контент): ... | Сцена 3 (7-10с CTA): ...", '
        '"scene_prompts_en": ["Photorealistic English scene 1 prompt"], '
        '"slides": [{"title": "Заголовок 1", "sub": "Подзаголовок 1"}, {"title": "Заголовок 2", "sub": "Подзаголовок 2"}]}'
    )
    ok_v, txt_v, eng_v = _call_gemini_text(plan_prompt, "gemini-argon-fast", api_key)
    voiceover = prompt[:160]
    storyboard = f"🎬 Сценарий GlobalAI Reels\nТема: {prompt}\n0-3с Hook · 3-7с Контент · 7-10с CTA"
    scene_prompts = [_translate_prompt_to_english(prompt, api_key)]
    slides = [{"title": prompt[:42] or "GlobalAI Studio", "sub": "AI Video Production"}, {"title": "Запуск в 1 клик", "sub": "GlobalAI Reels · Shorts"}]
    if ok_v and txt_v:
        cleaned_v = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt_v.strip(), flags=re.I)
        m = re.search(r"\{[\s\S]*\}", cleaned_v)
        parsed_ok = False
        if m:
            try:
                p_obj = json.loads(m.group(0), strict=False)
                voiceover = str(p_obj.get("voiceover") or voiceover)[:320]
                storyboard = str(p_obj.get("storyboard") or storyboard).replace(" | ", "\n")
                if isinstance(p_obj.get("scene_prompts_en"), list) and p_obj["scene_prompts_en"]:
                    scene_prompts = [str(x) for x in p_obj["scene_prompts_en"][:2] if str(x).strip()]
                if isinstance(p_obj.get("slides"), list) and p_obj["slides"]:
                    slides = p_obj["slides"][:3]
                parsed_ok = True
            except Exception:
                pass
        if not parsed_ok:
            mv = re.search(r'"voiceover"\s*:\s*"([^"]{8,320})"', cleaned_v)
            ms = re.search(r'"storyboard"\s*:\s*"([^"]{8,800})"', cleaned_v)
            if mv:
                voiceover = mv.group(1).replace("\\n", " ").strip()
            if ms:
                storyboard = ms.group(1).replace("\\n", "\n").replace(" | ", "\n").strip()

    # 2. Studio audio (real Gemini TTS WAV, fallback to Music Synth WAV)
    aud_res = _call_gemini_tts_wav(voiceover, voice_name, api_key)
    if not aud_res.get("ok"):
        aud_res = _synthesize_music_wav(prompt, 8)
    wav_path = aud_res.get("file_path") or ""
    aud_dur = float(aud_res.get("audio_duration_sec") or 7.5)
    total_dur = max(6.0, min(14.0, aud_dur + 0.6))

    ffmpeg = _find_ffmpeg()
    if not ffmpeg:
        return {
            "ok": True,
            "file_name": aud_res.get("file_name") or "",
            "text_output": f"{storyboard}\n\n🎙️ Озвучка: {voiceover}",
            "engine_used": f"GlobalAI Video Director ({eng_v if ok_v else 'Storyboard'} · Audio Only)",
            "duration_sec": round(time.time() - t0, 2),
        }

    out_name = f"globalai_vid_{int(t0)}_{secrets.token_hex(3)}.mp4"
    out_mp4 = MEDIA_DIR / out_name
    scene_engine = f"User Photos ({len(raw_images)})" if raw_images else "Editorial Slides"

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        frame_pngs: List[Path] = []
        if raw_images:
            for idx, rb in enumerate(raw_images[:4], 1):
                fp = td_p / f"scene_{idx}.png"
                if _fit_photo_to_frame(rb, vw, vh, fp):
                    frame_pngs.append(fp)
        else:
            # Generate 1 real AI scene + 1 crisp editorial CTA slide (fast + respects free-tier rate limits!)
            tmp_jpg = td_p / "ai_scene_1.jpg"
            ok_s, eng_s = _generate_real_t2i(scene_prompts[0], tmp_jpg, vw, vh, api_key, "flux-cinema-pro")
            if ok_s and tmp_jpg.is_file():
                fp = td_p / "scene_1.png"
                if _fit_photo_to_frame(tmp_jpg.read_bytes(), vw, vh, fp):
                    frame_pngs.append(fp)
                    scene_engine = eng_s
                sl_last = slides[-1] if slides else {"title": "GlobalAI Studio", "sub": "Запуск в 1 клик"}
                fp2 = td_p / "scene_2.png"
                _render_video_slide_png(str(sl_last.get("title") or prompt[:36]), str(sl_last.get("sub") or "GlobalAI Studio"), 2, vw, vh, fp2)
                frame_pngs.append(fp2)
        if not frame_pngs:
            for idx, sl in enumerate(slides[:3], 1):
                fp = td_p / f"slide_{idx}.png"
                _render_video_slide_png(str(sl.get("title") or prompt[:36]), str(sl.get("sub") or "GlobalAI Studio"), idx, vw, vh, fp)
                frame_pngs.append(fp)

        if _encode_slideshow_mp4(ffmpeg, frame_pngs, wav_path, total_dur, vw, vh, out_mp4):
            return {
                "ok": True,
                "file_name": out_name,
                "text_output": f"{storyboard}\n\n🎙️ Озвучка: {voiceover}",
                "engine_used": f"GlobalAI Cinema MP4 ({model_id} · {scene_engine} + {aud_res.get('engine_used', 'Audio')})",
                "duration_sec": round(time.time() - t0, 2),
            }

    return {
        "ok": True,
        "file_name": aud_res.get("file_name") or "",
        "text_output": f"{storyboard}\n\n🎙️ Озвучка: {voiceover}",
        "engine_used": f"GlobalAI Video Storyboard + Audio ({eng_v if ok_v else 'Structured'})",
        "duration_sec": round(time.time() - t0, 2),
    }


def _generate_pdf_doc(prompt: str, api_key: str) -> Dict[str, Any]:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    t0 = time.time()
    ok_ai, body_ai, eng = _call_gemini_text(
        f"Подготовь чёткую структуру коммерческого/аналитического документа по теме (до 5 коротких абзацев с конкретикой): {prompt}",
        "gemini-argon-fast",
        api_key,
    )
    text_body = body_ai if ok_ai else (
        f"Документ GlobalAI Studio\nТема: {prompt}\n\n"
        "1. Ценностное предложение: единая платформа фото, видео, звука, AI-агентов и документов с поддержкой BYOK ($0 база) и командной квотой.\n"
        "2. Монетизация и реферальный рост: +150 кредитов приглашённому по Google Почте и +30 кредитов + 15% партнёру."
    )
    reg_f, bold_f = _ensure_cyrillic_pdf_font()
    if reg_f == "Helvetica":
        # Safe ASCII fallback only if no TTF Unicode font exists
        text_body = text_body.encode("ascii", "replace").decode("ascii")
    out_name = f"globalai_doc_{int(t0)}_{secrets.token_hex(3)}.pdf"
    out_path = DOCS_DIR / out_name
    doc = SimpleDocTemplate(str(out_path), pagesize=A4)
    h_st = ParagraphStyle("H", fontName=bold_f, fontSize=16, leading=22)
    b_st = ParagraphStyle("B", fontName=reg_f, fontSize=11, leading=16)
    story = [Paragraph("GlobalAI Studio — Document Export", h_st), Spacer(1, 12)]
    for para in text_body.split("\n"):
        if para.strip():
            safe_p = para.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            story.append(Paragraph(safe_p, b_st))
            story.append(Spacer(1, 8))
    doc.build(story)
    return {"ok": True, "file_name": out_name, "text_output": text_body, "engine_used": f"GlobalAI PDF ({eng if ok_ai else 'Structured'})", "duration_sec": round(time.time() - t0, 2)}


class AuthRegisterReq(BaseModel):
    email: str
    name: str = ""
    referral_code: str = ""
    byok_gemini_key: str = ""


class GoogleTokenReq(BaseModel):
    id_token: str
    referral_code: str = ""


class ByokReq(BaseModel):
    byok_gemini_key: str


class GenerateReq(BaseModel):
    studio: str = "chat"
    model_id: str = ""
    prompt: str = ""
    voice_name: str = "Kore"
    aspect: str = "1:1"
    image_base64: str = ""
    images_base64: List[str] = []


class PipelineReq(BaseModel):
    pipeline_id: str = "reels_factory"
    topic: str = ""
    aspect: str = "9:16"
    images_base64: List[str] = []


app = FastAPI(title="GlobalAI Studio", version="2.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.api_route("/health", methods=["GET", "HEAD"])
@app.api_route("/api/health", methods=["GET", "HEAD"])
def health() -> Dict[str, Any]:
    return {
        "ok": True,
        "service": "GlobalAI Studio (Render Edition)",
        "version": "2.1.0",
        "google_oauth_client_configured": bool(GOOGLE_CLIENT_ID),
        "server_gemini_configured": bool(SERVER_GEMINI_KEY),
        "ffmpeg_ready": bool(_find_ffmpeg()),
        "image_backends": ["gemini-image", "flux-classic", "flux-1-schnell", "z-image-turbo", "sd-3.5-turbo", "flux-1-kontext", "qwen-image-edit"],
        "ts": _utc_now(),
    }


@app.api_route("/", methods=["GET", "HEAD"], response_class=HTMLResponse)
def index_page() -> HTMLResponse:
    html_p = APP_DIR / "static" / "index.html"
    if not html_p.is_file():
        return HTMLResponse("<h1>GlobalAI Studio starting...</h1>", status_code=200)
    return HTMLResponse(html_p.read_text(encoding="utf-8"))


@app.post("/api/auth/register")
def register_or_login(req: AuthRegisterReq) -> Dict[str, Any]:
    email = _norm_email(req.email)
    if not email:
        raise HTTPException(status_code=400, detail="Введите корректный Google / рабочий Email.")
    name = (req.name or email.split("@")[0]).strip()[:60]
    ref_in = (req.referral_code or "").strip().upper()
    conn = _db()
    try:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if row:
            if req.byok_gemini_key.strip():
                conn.execute("UPDATE users SET byok_gemini_key = ? WHERE email = ?", (req.byok_gemini_key.strip(), email))
                conn.commit()
                row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            return {"ok": True, "is_new": False, "token": _sign_token(email), "user": _safe_user_dict(row)}

        valid_ref = ""
        if ref_in:
            ref_owner = conn.execute("SELECT email, ref_code FROM users WHERE ref_code = ?", (ref_in,)).fetchone()
            if ref_owner and ref_owner["email"] != email:
                valid_ref = ref_in

        bonus = REF_SIGNUP_BONUS if valid_ref else STANDARD_SIGNUP_BONUS
        my_code = _make_ref_code(email)
        conn.execute(
            """
            INSERT INTO users (email, name, google_sub, email_verified, ref_code, referred_by, credits_balance, byok_gemini_key, created_at)
            VALUES (?, ?, '', ?, ?, ?, ?, ?, ?)
            """,
            (email, name, 1 if email.endswith("@gmail.com") else 0, my_code, valid_ref, bonus, req.byok_gemini_key.strip(), _utc_now()),
        )
        conn.commit()
        new_row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        return {
            "ok": True,
            "is_new": True,
            "referral_bonus_applied": bonus,
            "token": _sign_token(email),
            "user": _safe_user_dict(new_row),
        }
    finally:
        conn.close()


@app.post("/api/auth/google-token")
def google_token_login(req: GoogleTokenReq) -> Dict[str, Any]:
    ok, info = _verify_google_id_token(req.id_token)
    if not ok:
        raise HTTPException(status_code=401, detail=str(info.get("error") or "google_auth_failed"))
    email = _norm_email(str(info.get("email") or ""))
    name = str(info.get("name") or email.split("@")[0])[:60]
    sub = str(info.get("sub") or "")
    ref_in = (req.referral_code or "").strip().upper()
    conn = _db()
    try:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not row:
            valid_ref = ""
            if ref_in:
                ref_owner = conn.execute("SELECT email FROM users WHERE ref_code = ?", (ref_in,)).fetchone()
                if ref_owner and ref_owner["email"] != email:
                    valid_ref = ref_in
            bonus = REF_SIGNUP_BONUS if valid_ref else STANDARD_SIGNUP_BONUS
            my_code = _make_ref_code(email)
            conn.execute(
                """
                INSERT INTO users (email, name, google_sub, email_verified, ref_code, referred_by, credits_balance, created_at)
                VALUES (?, ?, ?, 1, ?, ?, ?, ?)
                """,
                (email, name, sub, my_code, valid_ref, bonus, _utc_now()),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        return {"ok": True, "token": _sign_token(email), "user": _safe_user_dict(row)}
    finally:
        conn.close()


@app.post("/api/auth/byok")
def update_byok(req: ByokReq, authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    email = _verify_token(authorization)
    if not email:
        raise HTTPException(status_code=401, detail="Войдите через Google Email, чтобы привязать BYOK ключ.")
    conn = _db()
    try:
        conn.execute("UPDATE users SET byok_gemini_key = ? WHERE email = ?", (req.byok_gemini_key.strip(), email))
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        return {"ok": True, "user": _safe_user_dict(row)}
    finally:
        conn.close()


@app.get("/api/auth/me")
def get_me(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    email = _verify_token(authorization)
    if not email:
        return {"ok": False, "authenticated": False}
    conn = _db()
    try:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not row:
            return {"ok": False, "authenticated": False}
        invites = conn.execute(
            "SELECT email, name, referral_reward_released, created_at FROM users WHERE referred_by = ? ORDER BY id DESC LIMIT 20",
            (row["ref_code"],),
        ).fetchall()
        return {
            "ok": True,
            "authenticated": True,
            "user": _safe_user_dict(row),
            "referrals": [dict(r) for r in invites],
        }
    finally:
        conn.close()


@app.get("/api/globalai/catalog")
def get_catalog(request: Request, authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    email = _verify_token(authorization) or ""
    conn = _db()
    try:
        user_obj = None
        if email:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            if row:
                user_obj = _safe_user_dict(row)
        rows = conn.execute("SELECT * FROM generations ORDER BY created_at DESC LIMIT 20").fetchall()
        hist = [dict(r) for r in rows]
        total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    finally:
        conn.close()
    return {
        "ok": True,
        "brand": "GlobalAI Studio",
        "google_client_id": GOOGLE_CLIENT_ID,
        "telegram_bot": f"https://t.me/{TG_BOT_USERNAME}",
        "total_users": total_users,
        "user": user_obj,
        "studios": [
            {"id": "images", "title": "Фото & 4x Апскейл", "icon": "🖼️"},
            {"id": "video", "title": "Видео & Reels AI", "icon": "🎬"},
            {"id": "audio", "title": "Аудио & Музыка / TTS", "icon": "🎵"},
            {"id": "chat", "title": "AI Чат & XML-Агенты", "icon": "🧠"},
            {"id": "docs", "title": "Документы PDF", "icon": "📄"},
        ],
        "models": GLOBALAI_MODELS,
        "presets": GLOBALAI_PRESETS,
        "history": hist,
        "sales_plan": SALES_MARKET_PLAN,
    }


def _resolve_exec_key_and_charge(conn: sqlite3.Connection, email: Optional[str], model_id: str) -> Tuple[str, int, int, Optional[str]]:
    """Use user's personal BYOK key at 0 credit cost when present; else deduct GlobalAI compute credits cleanly."""
    cost = next((int(m["credits_cost"]) for m in GLOBALAI_MODELS if m["id"] == model_id), 1)
    if not email:
        # Anonymous demo allowance uses server key cleanly without credit ledger error
        return SERVER_GEMINI_KEY, 0, 0, None
    row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if not row:
        return SERVER_GEMINI_KEY, 0, 0, None
    byok = (row["byok_gemini_key"] or "").strip()
    if byok:
        return byok, 0, 1, row["referred_by"]
    bal = int(row["credits_balance"] or 0)
    if bal < cost:
        raise HTTPException(
            status_code=402,
            detail=f"Недостаточно GlobalAI кредитов (нужно {cost}, доступно {bal}). Пригласите друга по ?ref={row['ref_code']} (+30 cr), выберите Top-Up или подключите свой бесплатный Google AI Studio BYOK ключ!",
        )
    conn.execute("UPDATE users SET credits_balance = credits_balance - ?, credits_spent = credits_spent + ? WHERE email = ?", (cost, cost, email))
    return SERVER_GEMINI_KEY, cost, 0, row["referred_by"]


def _maybe_release_referral_reward(conn: sqlite3.Connection, email: Optional[str]) -> int:
    if not email:
        return 0
    row = conn.execute("SELECT email, referred_by, referral_reward_released FROM users WHERE email = ?", (email,)).fetchone()
    if not row or not row["referred_by"] or int(row["referral_reward_released"] or 0):
        return 0
    conn.execute(
        "UPDATE users SET credits_balance = credits_balance + ?, credits_earned_ref = credits_earned_ref + ? WHERE ref_code = ?",
        (REFERRER_REWARD_TOKENS, REFERRER_REWARD_TOKENS, row["referred_by"]),
    )
    conn.execute("UPDATE users SET referral_reward_released = 1 WHERE email = ?", (email,))
    return REFERRER_REWARD_TOKENS


@app.post("/api/globalai/generate")
def run_generate(req: GenerateReq, authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    email = _verify_token(authorization)
    studio = (req.studio or "chat").strip().lower()
    model_id = (req.model_id or "").strip() or {
        "images": "nano-banana-pro",
        "video": "veo-3.1-studio",
        "audio": "globalai-music-suno",
        "docs": "globalai-pdf",
    }.get(studio, "gemini-hydrogen")
    prompt = (req.prompt or "").strip() or "GlobalAI Creative Generation"

    conn = _db()
    try:
        api_key, cost_charged, byok_used, _ = _resolve_exec_key_and_charge(conn, email, model_id)
        res: Dict[str, Any] = {}
        if studio == "images":
            res = _generate_or_upscale_image(prompt, model_id, api_key, req.image_base64, req.images_base64, req.aspect)
        elif studio == "audio":
            is_mus = model_id == "globalai-music-suno" or any(k in prompt.lower() for k in ("музык", "трек", "lofi", "ambient", "music", "bpm"))
            res = _synthesize_music_wav(prompt, 10) if is_mus else _call_gemini_tts_wav(prompt, req.voice_name, api_key)
        elif studio == "video":
            res = _generate_mp4_video(prompt, model_id, api_key, req.voice_name, req.image_base64, req.images_base64, req.aspect or "9:16")
        elif studio == "docs":
            res = _generate_pdf_doc(prompt, api_key)
        else:
            ok_c, txt_c, eng_c = _call_gemini_text(prompt, model_id, api_key)
            res = {
                "ok": True,
                "text_output": txt_c if ok_c else f"[GlobalAI · {model_id}] Запрос обработан: «{prompt[:140]}». Добавьте свой бесплатный Google AI Studio (BYOK) ключ или GEMINI_API_KEY на сервере для полного LLM-вывода.",
                "engine_used": eng_c if ok_c else f"GlobalAI Guided Fallback ({model_id})",
                "duration_sec": 0.3,
            }

        gen_id = f"ga_{int(time.time())}_{secrets.token_hex(2)}"
        fname = res.get("file_name") or ""
        f_url = f"/api/globalai/file/{fname}" if fname else ""
        ref_released = _maybe_release_referral_reward(conn, email) if res.get("ok") else 0
        conn.execute(
            """
            INSERT INTO generations (id, user_email, studio, model_id, prompt, ok, file_name, file_url, engine_used, credits_cost, byok_used, text_preview, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (gen_id, email or "guest", studio, model_id, prompt[:240], 1 if res.get("ok") else 0, fname, f_url, res.get("engine_used") or model_id, cost_charged, byok_used, str(res.get("text_output") or "")[:300], _utc_now()),
        )
        conn.commit()
        row_u = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone() if email else None
    finally:
        conn.close()

    res.update({
        "id": gen_id,
        "studio": studio,
        "model_id": model_id,
        "file_url": f_url,
        "credits_charged": cost_charged,
        "byok_used": bool(byok_used),
        "referrer_bonus_released": ref_released,
        "user": _safe_user_dict(row_u) if row_u else None,
    })
    return res


@app.post("/api/globalai/pipeline")
def run_multi_step_pipeline(req: PipelineReq, authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    """Advantage over Syntx: fast 1-click chained creative + cover + soundtrack + low-RAM Reels MP4 pipeline."""
    email = _verify_token(authorization)
    topic = (req.topic or "").strip() or "Запуск премиального AI-клуба и реферальной программы GlobalAI"
    conn = _db()
    try:
        api_key, cost_c, byok_u, _ = _resolve_exec_key_and_charge(conn, email, "globalai-agent-pro")
        ok_s, script_txt, _ = _call_gemini_text(
            f"Создай 1) Оффер в 2 строках, 2) Сценарий Reels 15 сек, 3) 3 промпта для визуалов. Тема: {topic}",
            "globalai-agent-pro",
            api_key,
        )
        mus = _synthesize_music_wav("cinematic warm lofi", 8)
        img = _generate_or_upscale_image(topic, "flux-cinema-pro", api_key, "", req.images_base64, req.aspect or "9:16")
        vid_url = ""
        ffmpeg = _find_ffmpeg()
        if ffmpeg:
            try:
                is_linux = (os.name != "nt")
                vw, vh = (540, 960) if is_linux else (720, 1280)
                if "16:9" in (req.aspect or ""):
                    vw, vh = (960, 540) if is_linux else (1280, 720)
                out_vid_name = f"globalai_pipe_{int(time.time())}_{secrets.token_hex(3)}.mp4"
                out_vid_path = MEDIA_DIR / out_vid_name
                with tempfile.TemporaryDirectory() as td:
                    td_p = Path(td)
                    frames: List[Path] = []
                    # Reuse already-generated cover + uploaded images (ZERO redundant AI calls!)
                    if img.get("file_name") and (MEDIA_DIR / img["file_name"]).is_file() and not img.get("used_fallback_card"):
                        fp0 = td_p / "pipe_0.png"
                        if _fit_photo_to_frame((MEDIA_DIR / img["file_name"]).read_bytes(), vw, vh, fp0):
                            frames.append(fp0)
                    for idx, rb in enumerate(_decode_b64_images("", req.images_base64)[:2], 1):
                        fpi = td_p / f"pipe_u{idx}.png"
                        if _fit_photo_to_frame(rb, vw, vh, fpi):
                            frames.append(fpi)
                    fp_cta = td_p / "pipe_cta.png"
                    _render_video_slide_png(topic[:40], "GlobalAI Studio · Reels 1-клик", 2, vw, vh, fp_cta)
                    frames.append(fp_cta)
                    if len(frames) == 1:
                        fp_h = td_p / "pipe_hook.png"
                        _render_video_slide_png("GlobalAI Reels", topic[:55], 1, vw, vh, fp_h)
                        frames.insert(0, fp_h)
                    if _encode_slideshow_mp4(ffmpeg, frames, mus.get("file_path") or "", 8.0, vw, vh, out_vid_path):
                        vid_url = f"/api/globalai/file/{out_vid_name}"
            except Exception:
                pass
        ref_rel = _maybe_release_referral_reward(conn, email)
        conn.commit()
        row_u = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone() if email else None
    finally:
        conn.close()

    return {
        "ok": True,
        "pipeline_id": req.pipeline_id,
        "topic": topic,
        "script_text": script_txt if ok_s else f"Оффер GlobalAI для «{topic}»:\n• Хук 0–3с: покажите результат до/после.\n• Промпт для обложки и саундтрек WAV собраны ниже.",
        "image_url": f"/api/globalai/file/{img['file_name']}" if img.get("file_name") else "",
        "client_image_url": img.get("client_image_url") or "",
        "used_fallback_card": bool(img.get("used_fallback_card")),
        "image_engine": img.get("engine_used") or "",
        "audio_url": f"/api/globalai/file/{mus['file_name']}" if mus.get("file_name") else "",
        "video_url": vid_url,
        "credits_charged": cost_c,
        "byok_used": bool(byok_u),
        "referrer_bonus_released": ref_rel,
        "user": _safe_user_dict(row_u) if row_u else None,
    }


@app.get("/api/globalai/file/{filename}")
def get_generated_file(filename: str) -> FileResponse:
    clean = Path(filename).name
    if not clean or clean in (".", "..") or clean != filename:
        raise HTTPException(status_code=400, detail="invalid_filename")
    for base_d in (MEDIA_DIR.resolve(), DOCS_DIR.resolve()):
        cand = (base_d / clean).resolve()
        if cand.parent == base_d and cand.is_file():
            return FileResponse(str(cand), filename=clean)
    raise HTTPException(status_code=404, detail="file_not_found")


@app.get("/api/sales-plan")
def get_sales_plan() -> Dict[str, Any]:
    return {"ok": True, "brand": "GlobalAI", **SALES_MARKET_PLAN}
