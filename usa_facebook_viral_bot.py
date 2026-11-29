#!/usr/bin/env python3
"""
USA Viral Facebook Photo Auto-Publisher Bot (100% Free Stack)
-------------------------------------------------------------
- Idea, Image Prompts & USA Engagement Captions:
    1) Google Gemini API (GEMINI_API_KEY — auto-tries gemini-3.8-flash / 3.6-flash / 3.5-flash-lite
       + automatic model discovery & comma-separated key rotation)
    2) Groq API fallback (GROQ_API_KEY — auto-tries openai/gpt-oss-120b / openai/gpt-oss-20b
       + automatic model discovery)
    3) Built-in Dynamic USA Viral Combinatorial Generator (zero-failure fallback)
- Image Generation:
    Cloudflare Workers AI (@cf/black-forest-labs/flux-1-schnell, 10,000 free neurons/day)
    + Pillow Studio Compositor for crisp 1080x1350 (4:5) "This or That (1 vs 2)"
    split-screen or single-photo USA viral posts (zero garbled AI text!).
- Image Hosting:
    GitHub Raw URL (free for public repos) OR ImgBB (free API for private repos)
- Publishing:
    Buffer GraphQL API (https://api.buffer.com) — STRICTLY filtered to Facebook ONLY
    (Connected Pinterest, Instagram, or other channels are always ignored.)
"""

from __future__ import annotations

import argparse
import base64
import datetime
import io
import json
import os
import random
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote

import requests
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

BUFFER_GRAPHQL_URL = "https://api.buffer.com"
CLOUDFLARE_FLUX_MODEL = "@cf/black-forest-labs/flux-1-schnell"
DEFAULT_GEMINI_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
]
DEFAULT_GROQ_MODELS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
]
GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODELS_URL = "https://api.groq.com/openai/v1/models"

# ---------------------------------------------------------------------------
# High-Engagement USA Facebook Niche Pools (Adults 30+ USA Lifestyle Focus)
# ---------------------------------------------------------------------------
USA_SPLIT_NICHES: list[dict[str, Any]] = [
    {
        "niche": "Mountain Cabin vs Lakefront",
        "banner": "WHICH ONE ARE YOU PICKING?",
        "scene_1": (
            "cozy rustic wooden cabin porch in the Great Smoky Mountains during autumn golden hour, "
            "warm glowing string lights, two wooden rocking chairs with plaid blankets, steaming coffee mugs, "
            "pumpkins on wooden steps, vibrant red and orange fall foliage"
        ),
        "scene_2": (
            "peaceful American lakefront wooden deck at sunset, two classic Adirondack chairs with cozy cushions, "
            "glowing round stone fire pit, warm lanterns, glassy calm lake reflecting pink and amber sunset sky framed by pine trees"
        ),
        "caption_hook": "Your weekend just opened up—no phone service, just peace and quiet. Are you picking the mountain cabin porch (1) or the lakefront fire pit (2)? Drop your number below!",
        "first_comment": "Honest question—are you bringing coffee or s'mores to your pick? ☕🔥",
    },
    {
        "niche": "Backyard Patio vs Garden Oasis",
        "banner": "DREAM BACKYARD: 1 OR 2?",
        "scene_1": (
            "inviting American suburban backyard stone patio at twilight, wooden pergola draped in warm fairy lights, "
            "cozy outdoor sectional sofa around a crackling stone fire pit, potted hydrangeas, lush green lawn"
        ),
        "scene_2": (
            "charming sun-drenched American backyard vegetable garden with cedar raised garden beds bursting with ripe red tomatoes, "
            "marigolds, gravel pathways, wooden garden arch covered in climbing roses, warm morning sunlight"
        ),
        "caption_hook": "If you could wake up to one of these backyards tomorrow morning, which one wins—1 or 2? Let us know in the comments!",
        "first_comment": "Number 2 with fresh tomatoes right off the vine is hard to beat—what about you?",
    },
    {
        "niche": "Classic American Muscle Cars",
        "banner": "WHICH CLASSIC ARE YOU DRIVING?",
        "scene_1": (
            "restored 1969 cherry red Ford Mustang Fastback parked on a scenic American country highway at sunset, "
            "gleaming chrome bumpers, warm golden hour reflections on glossy paint, classic Americana vibe"
        ),
        "scene_2": (
            "restored 1970 midnight blue Chevrolet Chevelle SS with white racing stripes parked outside a vintage "
            "American roadside diner at dusk, glowing neon lights reflected on polished hood, crisp automotive photography"
        ),
        "caption_hook": "You get the keys to one for a Sunday cross-country drive—no traffic, full tank of gas. Are you taking 1 or 2?",
        "first_comment": "Tell us the year and model of the very first car you ever owned! 🚗",
    },
    {
        "niche": "Cozy Farmhouse Kitchens",
        "banner": "WHICH KITCHEN WOULD YOU COOK IN?",
        "scene_1": (
            "warm sunlit American country farmhouse kitchen with rustic reclaimed wood island, white apron-front sink, "
            "hanging copper pots, freshly baked sourdough loaf on cutting board, soft morning light through window"
        ),
        "scene_2": (
            "cozy sage green cottage kitchen with butcher block countertops, vintage brass hardware, open wooden shelves "
            "with ceramic mugs, cast iron Dutch oven on stove, potted herbs on windowsill, golden afternoon sunlight"
        ),
        "caption_hook": "Sunday morning breakfast is calling! Which kitchen feels more like home to you—1 or 2?",
        "first_comment": "What's the very first meal you're cooking in your dream kitchen? 🍳",
    },
    {
        "niche": "RV Camping Adventures",
        "banner": "PICK YOUR CAMPING SPOT!",
        "scene_1": (
            "classic silver Airstream travel trailer parked in a peaceful pine forest clearing in Montana at sunrise, "
            "warm camp chairs by a small campfire, glowing string lights under awning, misty mountains behind"
        ),
        "scene_2": (
            "cozy American RV camper parked overlooking a dramatic red rock canyon in Utah at golden sunset, "
            "folding table with dinner set up outside, warm glowing lanterns, endless desert horizon"
        ),
        "caption_hook": "Pack the cooler and hit the open road! Are you parking in the Montana pines (1) or the Utah red rocks (2)?",
        "first_comment": "Drop the best state you've ever camped or road-tripped through! 🚐🌲",
    },
    {
        "niche": "Sunday Comfort Food",
        "banner": "SUNDAY DINNER: 1 OR 2?",
        "scene_1": (
            "overhead rustic wooden table shot of a bubbling cast iron skillet of golden-brown southern fried chicken, "
            "fluffy buttermilk biscuits, creamy mashed potatoes with gravy, and green beans, warm homey lighting"
        ),
        "scene_2": (
            "cozy rustic dinner table with a rich slow-cooked American beef pot roast with tender carrots, baby potatoes, "
            "fresh rosemary, and warm crusty sourdough bread on a stoneware platter, steam rising, golden lighting"
        ),
        "caption_hook": "It's Sunday evening and dinner is hot on the table. Are you grabbing a plate of 1 or 2?",
        "first_comment": "And don't forget—what's for dessert? Apple pie or peach cobbler? 🥧",
    },
    {
        "niche": "Cozy Living Rooms",
        "banner": "RAINY DAY SPOT: 1 OR 2?",
        "scene_1": (
            "cozy American cabin living room with floor-to-ceiling stone fireplace glowing with a warm fire, "
            "plush leather sofa with knit throw blankets, large windows showing rain on pine trees outside"
        ),
        "scene_2": (
            "bright coastal New England sunroom living room with wicker armchairs, soft blue and cream pillows, "
            "built-in bookshelves, steaming mug of tea on wooden coffee table, gentle rain on panoramic windows"
        ),
        "caption_hook": "It's pouring rain outside and you have nowhere to be all day. Are you curling up in 1 or 2?",
        "first_comment": "Book, movie marathon, or afternoon nap—how are you spending the day? 🌧️☕",
    },
    {
        "niche": "Golden Retrievers & Scenic Walks",
        "banner": "BEST MORNING WALK: 1 OR 2?",
        "scene_1": (
            "happy golden retriever sitting on a leaf-covered wooden trail in a sunlit New England autumn forest, "
            "warm golden rays filtering through maple trees, crisp candid pet photography"
        ),
        "scene_2": (
            "joyful golden retriever sitting on a peaceful sandy American beach at sunrise, gentle ocean waves, "
            "soft pastel pink and gold sky, natural candid photography"
        ),
        "caption_hook": "Grab the leash! Would your pup love the autumn forest trail (1) or the sunrise beach walk (2)?",
        "first_comment": "Drop a photo or the name of your furry best friend below! 🐾",
    },
    {
        "niche": "Tiny Homes & Off-Grid Retreats",
        "banner": "COULD YOU LIVE HERE? 1 OR 2?",
        "scene_1": (
            "charming cedar-sided A-frame tiny cabin nestled in a snowy Colorado pine forest at dusk, "
            "warm golden light glowing from large triangular front windows, chimney smoke rising into twilight sky"
        ),
        "scene_2": (
            "quaint stone and timber English-style tiny cottage surrounded by blooming wildflowers in a green Virginia valley, "
            "curved wooden front door, warm lantern by the entrance, golden sunset light"
        ),
        "caption_hook": "Debt-free, peaceful, and surrounded by nature. Which tiny home are you moving into—1 or 2?",
        "first_comment": "Could you really downsize to a tiny home, or do you need more closet space? 😄",
    },
    {
        "niche": "80s & 90s American Nostalgia",
        "banner": "WHICH ONE DO YOU MISS MORE?",
        "scene_1": (
            "nostalgic 1990s Friday night American living room scene, glowing CRT TV, stack of VHS movie tapes, "
            "open pepperoni pizza box and soda cans on a wood coffee table, warm cozy lamp lighting"
        ),
        "scene_2": (
            "nostalgic 1980s American summer evening neighborhood street at dusk, kids' BMX bicycles parked on a green front lawn, "
            "warm streetlights turning on, fireflies glowing, classic golden sunset nostalgia"
        ),
        "caption_hook": "Take a quick trip back in time—which memory hits closer to home for you, 1 or 2?",
        "first_comment": "Only legends remember rewinding the tape before returning it! 📼",
    },
]

USA_SINGLE_NICHES: list[dict[str, str]] = [
    {
        "niche": "Dream Autumn Porch",
        "banner": "WOULD YOU LIVE HERE?",
        "prompt": (
            "breathtaking wrap-around wooden porch of a classic American country house in Vermont during peak autumn, "
            "warm glowing string lights, rocking chairs with cozy plaid blankets, steaming coffee mug, pumpkins, "
            "misty colorful mountains in the background, editorial magazine photography, golden hour"
        ),
        "caption": "No alarm clocks, no traffic, just crisp morning air and hot coffee on this porch. Would you live here? Yes or no? 🍂☕",
        "first_comment": "Who are you inviting over for morning coffee first?",
    },
    {
        "niche": "Sourdough & Home Baking",
        "banner": "RATE THIS LOAF 1–10!",
        "prompt": (
            "freshly baked artisan golden-crust sourdough bread sliced open on a rustic wooden cutting board "
            "with melting salted butter and flaky sea salt, warm sunlit American farmhouse kitchen background, "
            "crisp food magazine photography, steam gently rising"
        ),
        "caption": "Nothing beats the smell of fresh homemade sourdough right out of the oven with real butter! Rate this crust 1 to 10! 🍞🧈",
        "first_comment": "Team butter, team honey, or team jam?",
    },
    {
        "niche": "Backyard Raised Garden",
        "banner": "DREAM GARDEN GOALS?",
        "prompt": (
            "lush American backyard garden with neatly built cedar raised garden beds overflowing with bright red heirloom tomatoes, "
            "basil, peppers, and marigolds, pea gravel paths, wooden arbor with climbing vines, warm golden morning sunlight"
        ),
        "caption": "Imagine stepping outside to pick your own dinner every evening. What's the #1 vegetable you'd plant first? 🍅🌿",
        "first_comment": "Nothing tastes like a homegrown summer tomato!",
    },
]


@dataclass
class FacebookPostContent:
    niche: str
    style: str  # "split" or "single"
    banner_text: str
    caption: str
    first_comment: str
    image_prompt_1: str
    image_prompt_2: str  # empty for "single"
    alt_text: str
    ai_source: str


@dataclass
class FacebookTarget:
    organization_id: str
    channel_id: str
    channel_name: str


# ---------------------------------------------------------------------------
# History & Deduplication
# ---------------------------------------------------------------------------
def _load_recent_niches(history_path: Path) -> list[str]:
    if not history_path.exists():
        return []
    try:
        data = json.loads(history_path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [str(x) for x in data[-25:]]
    except Exception:
        pass
    return []


def _save_recent_niche(history_path: Path, entry: str) -> None:
    try:
        recent = _load_recent_niches(history_path)
        recent.append(entry)
        history_path.parent.mkdir(parents=True, exist_ok=True)
        history_path.write_text(json.dumps(recent[-30:], indent=2), encoding="utf-8")
    except Exception:
        pass


def _extract_json_object(raw_text: str) -> dict[str, Any] | None:
    """Robustly extract a JSON object from LLM output even if wrapped in markdown fences."""
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    candidate = cleaned[start : end + 1]
    try:
        parsed = json.loads(candidate)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        fixed = re.sub(r"(?<!\\)\n", " ", candidate)
        try:
            parsed = json.loads(fixed)
            return parsed if isinstance(parsed, dict) else None
        except json.JSONDecodeError:
            return None


# ---------------------------------------------------------------------------
# AI Idea Generators: Gemini API + Groq API + Auto-Discovery + Pool Fallback
# ---------------------------------------------------------------------------
def _build_llm_prompts(style: str, seed_niche: str, recent_topics: list[str]) -> tuple[str, str]:
    avoid_str = ", ".join(recent_topics[-8:]) if recent_topics else "none"
    if style == "split":
        system_msg = (
            "You are a viral USA Facebook Page strategist specializing in high-reach photo posts "
            "for American adults (30+). Output ONLY a valid JSON object (no markdown, no prose) with keys: "
            "niche, banner_text, caption, first_comment, image_prompt_1, image_prompt_2, alt_text.\n"
            "Rules:\n"
            "- banner_text: short, punchy ALL-CAPS headline (<= 28 chars), e.g. 'WHICH ONE ARE YOU PICKING?'\n"
            "- caption: warm, natural American English 2-3 sentence question asking viewers to pick 1 or 2 "
            "(<= 280 chars). NO external links, NO spammy 'like and share' bait, max 2 tasteful emojis, 0-2 hashtags.\n"
            "- first_comment: friendly follow-up question to spark extra replies (<= 140 chars).\n"
            "- image_prompt_1 and image_prompt_2: two distinct, ultra-realistic horizontal editorial photography "
            "prompts of appealing American scenes (cozy homes, cabins, gardens, classic cars, comfort food, "
            "camping, pets, or 80s/90s nostalgia). Each MUST end with: "
            "'photorealistic editorial photography, natural golden lighting, sharp focus, no text, no watermark, no numbers'.\n"
            "- alt_text: concise accessible description (<= 150 chars)."
        )
        user_msg = (
            f"Create a fresh viral USA 'This or That (1 vs 2)' Facebook split-screen photo post inspired by "
            f"the topic '{seed_niche}' (or a fresh angle within it). Avoid repeating these recent topics: {avoid_str}."
        )
    else:
        system_msg = (
            "You are a viral USA Facebook Page strategist specializing in high-reach photo posts "
            "for American adults (30+). Output ONLY a valid JSON object (no markdown, no prose) with keys: "
            "niche, banner_text, caption, first_comment, image_prompt_1, alt_text.\n"
            "Rules:\n"
            "- banner_text: short punchy ALL-CAPS hook (<= 26 chars), e.g. 'WOULD YOU LIVE HERE?' "
            "(or empty string if pure photo).\n"
            "- caption: warm, conversational American English 2-3 sentence question inviting easy comments "
            "(<= 280 chars). NO external links, NO spammy engagement bait, max 2 emojis.\n"
            "- first_comment: short friendly follow-up question (<= 140 chars).\n"
            "- image_prompt_1: ultra-realistic vertical 4:5 editorial photography prompt of a breathtaking "
            "relatable American scene. MUST end with: "
            "'photorealistic editorial photography, rich natural lighting, sharp focus, no text, no watermark'.\n"
            "- alt_text: concise accessible description (<= 150 chars)."
        )
        user_msg = (
            f"Create a fresh viral USA single-photo Facebook post inspired by '{seed_niche}'. "
            f"Avoid repeating these recent topics: {avoid_str}."
        )
    return system_msg, user_msg


def _discover_gemini_flash_models(api_key: str) -> list[str]:
    """Query Google's /v1beta/models endpoint to find active generateContent flash models."""
    try:
        resp = requests.get(
            "https://generativelanguage.googleapis.com/v1beta/models",
            headers={"x-goog-api-key": api_key},
            timeout=20,
        )
        if not resp.ok:
            return []
        found: list[str] = []
        for m in resp.json().get("models", []):
            name = str(m.get("name", "")).replace("models/", "")
            methods = m.get("supportedGenerationMethods") or []
            if "generateContent" in methods and "flash" in name.lower() and "tts" not in name.lower():
                found.append(name)
        return sorted(found, reverse=True)[:4]
    except Exception:
        return []


def _call_gemini_api(
    api_keys_raw: str,
    preferred_model: str,
    system_msg: str,
    user_msg: str,
) -> tuple[dict[str, Any] | None, str]:
    """Call Google Gemini REST API with automatic model fallback + key rotation."""
    keys = [k.strip() for k in api_keys_raw.split(",") if k.strip()]
    if not keys:
        return None, ""
    random.shuffle(keys)

    candidate_models: list[str] = []
    if preferred_model:
        candidate_models.append(preferred_model)
    for m in DEFAULT_GEMINI_MODELS:
        if m not in candidate_models:
            candidate_models.append(m)

    payload = {
        "system_instruction": {"parts": [{"text": system_msg}]},
        "contents": [{"role": "user", "parts": [{"text": user_msg}]}],
        "generationConfig": {
            "temperature": 0.9,
            "maxOutputTokens": 700,
            "responseMimeType": "application/json",
        },
    }

    discovered = False
    for idx, key in enumerate(keys, start=1):
        i = 0
        while i < len(candidate_models):
            model = candidate_models[i]
            i += 1
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            try:
                resp = requests.post(
                    url,
                    headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                    json=payload,
                    timeout=45,
                )
                if resp.status_code == 404:
                    print(f"[WARN] Gemini model '{model}' returned 404, trying next model...")
                    if not discovered and i == len(candidate_models):
                        discovered = True
                        for dm in _discover_gemini_flash_models(key):
                            if dm not in candidate_models:
                                candidate_models.append(dm)
                    continue
                if resp.status_code in {429, 503}:
                    print(f"[WARN] Gemini key #{idx} ({model}) rate-limited (HTTP {resp.status_code}), rotating...")
                    break
                if not resp.ok:
                    print(f"[WARN] Gemini key #{idx} ({model}) HTTP {resp.status_code}: {resp.text[:200]}")
                    continue
                data = resp.json()
                parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                raw_text = "".join(str(p.get("text", "")) for p in parts)
                parsed = _extract_json_object(raw_text)
                if parsed:
                    return parsed, model
            except Exception as exc:
                print(f"[WARN] Gemini key #{idx} ({model}) failed: {exc}")

    print("[INFO] Gemini unavailable, will try Groq/fallback.")
    return None, ""


def _discover_groq_chat_models(api_key: str) -> list[str]:
    """Query Groq's /openai/v1/models endpoint to find active text-generation models."""
    try:
        resp = requests.get(
            GROQ_MODELS_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=20,
        )
        if not resp.ok:
            return []
        skip_words = ("whisper", "guard", "tts", "orpheus", "safeguard", "embed")
        found: list[str] = []
        for item in resp.json().get("data", []):
            mid = str(item.get("id", ""))
            if mid and not any(w in mid.lower() for w in skip_words):
                found.append(mid)
        return found[:5]
    except Exception:
        return []


def _call_groq_api(
    api_key: str,
    preferred_model: str,
    system_msg: str,
    user_msg: str,
) -> tuple[dict[str, Any] | None, str]:
    """Call Groq OpenAI-compatible Chat Completions API with automatic model discovery."""
    if not api_key:
        return None, ""

    candidate_models: list[str] = []
    if preferred_model:
        candidate_models.append(preferred_model)
    for m in DEFAULT_GROQ_MODELS:
        if m not in candidate_models:
            candidate_models.append(m)

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    discovered = False
    i = 0
    while i < len(candidate_models):
        model = candidate_models[i]
        i += 1
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg},
            ],
            "temperature": 0.9,
            "max_tokens": 700,
            "response_format": {"type": "json_object"},
        }
        try:
            resp = requests.post(GROQ_CHAT_URL, headers=headers, json=payload, timeout=45)
            if resp.status_code in {400, 404}:
                print(f"[WARN] Groq model '{model}' failed (HTTP {resp.status_code}): {resp.text[:200]}")
                if not discovered and i == len(candidate_models):
                    discovered = True
                    for dm in _discover_groq_chat_models(api_key):
                        if dm not in candidate_models:
                            candidate_models.append(dm)
                continue
            if not resp.ok:
                print(f"[WARN] Groq ({model}) HTTP {resp.status_code}: {resp.text[:200]}")
                continue
            raw_text = resp.json()["choices"][0]["message"]["content"]
            parsed = _extract_json_object(raw_text)
            if parsed:
                return parsed, model
        except Exception as exc:
            print(f"[WARN] Groq ({model}) failed: {exc}")

    return None, ""


def build_facebook_post_content(
    gemini_api_key: str = "",
    groq_api_key: str = "",
    ai_provider: str = "auto",
    post_style: str = "split",
    gemini_model: str = "",
    groq_model: str = "",
    history_path: Path = Path("generated_fb_posts/history.json"),
) -> FacebookPostContent:
    """
    Generate a fresh USA viral Facebook photo post concept using:
      Gemini API -> Groq API -> Dynamic USA Combinatorial Pool fallback.
    """
    style = post_style.lower().strip()
    if style == "random":
        style = random.choice(["split", "split", "single"])
    if style not in {"split", "single"}:
        style = "split"

    recent = _load_recent_niches(history_path)
    recent_set = set(recent)

    if style == "split":
        fresh_pool = [item for item in USA_SPLIT_NICHES if item["niche"] not in recent_set]
        seed = random.choice(fresh_pool or USA_SPLIT_NICHES)
    else:
        fresh_pool = [item for item in USA_SINGLE_NICHES if item["niche"] not in recent_set]
        seed = random.choice(fresh_pool or USA_SINGLE_NICHES)

    system_msg, user_msg = _build_llm_prompts(style, seed["niche"], recent)

    provider = ai_provider.lower().strip()
    order = ["groq", "gemini"] if provider == "groq" else ["gemini", "groq"]

    parsed: dict[str, Any] | None = None
    used_source = "built-in-pool"

    for eng in order:
        if eng == "gemini" and gemini_api_key:
            parsed, used_model = _call_gemini_api(gemini_api_key, gemini_model, system_msg, user_msg)
            if parsed:
                used_source = f"gemini:{used_model}"
                break
        elif eng == "groq" and groq_api_key:
            parsed, used_model = _call_groq_api(groq_api_key, groq_model, system_msg, user_msg)
            if parsed:
                used_source = f"groq:{used_model}"
                break

    if parsed:
        niche = str(parsed.get("niche") or seed["niche"]).strip()[:80]
        banner = str(parsed.get("banner_text") or seed["banner"]).strip().upper()[:32]
        caption = str(parsed.get("caption") or "").strip()[:500]
        first_comment = str(parsed.get("first_comment") or "").strip()[:240]
        p1 = str(parsed.get("image_prompt_1") or "").strip()
        p2 = str(parsed.get("image_prompt_2") or "").strip() if style == "split" else ""
        alt_text = str(parsed.get("alt_text") or niche).strip()[:200]

        valid_prompts = bool(p1 and (style == "single" or p2))
        if caption and valid_prompts:
            _save_recent_niche(history_path, niche)
            return FacebookPostContent(
                niche=niche,
                style=style,
                banner_text=banner,
                caption=caption,
                first_comment=first_comment,
                image_prompt_1=p1,
                image_prompt_2=p2,
                alt_text=alt_text,
                ai_source=used_source,
            )

    # Zero-failure built-in fallback
    quality_suffix = (
        ", photorealistic editorial photography, rich natural golden lighting, "
        "sharp focus, magazine quality, 8k, no text, no watermark, no numbers"
    )
    if style == "split":
        _save_recent_niche(history_path, seed["niche"])
        return FacebookPostContent(
            niche=seed["niche"],
            style="split",
            banner_text=seed["banner"],
            caption=seed["caption_hook"],
            first_comment=seed["first_comment"],
            image_prompt_1=seed["scene_1"] + quality_suffix,
            image_prompt_2=seed["scene_2"] + quality_suffix,
            alt_text=f"{seed['niche']} comparison photo: option 1 vs option 2",
            ai_source="built-in-pool",
        )

    _save_recent_niche(history_path, seed["niche"])
    return FacebookPostContent(
        niche=seed["niche"],
        style="single",
        banner_text=seed["banner"],
        caption=seed["caption"],
        first_comment=seed["first_comment"],
        image_prompt_1=seed["prompt"] + quality_suffix,
        image_prompt_2="",
        alt_text=seed["niche"],
        ai_source="built-in-pool",
    )


# ---------------------------------------------------------------------------
# Cloudflare Workers AI Image Generation + Pillow Studio Compositor
# ---------------------------------------------------------------------------
def generate_image_cloudflare(
    prompt: str,
    account_id: str,
    api_token: str,
    steps: int = 6,
) -> bytes:
    """
    Generate a high-resolution image via Cloudflare Workers AI FLUX.1-schnell
    (Free tier: 10,000 Neurons/day).
    """
    url = (
        f"https://api.cloudflare.com/client/v4/accounts/{account_id}"
        f"/ai/run/{CLOUDFLARE_FLUX_MODEL}"
    )
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "prompt": prompt,
        "steps": max(1, min(8, steps)),
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=120)
    if resp.status_code == 401:
        raise RuntimeError(
            "Cloudflare 401 Unauthorized! Check CLOUDFLARE_API_TOKEN in GitHub Secrets.\n"
            f"Server response: {resp.text}"
        )
    if not resp.ok:
        raise RuntimeError(f"Cloudflare API HTTP {resp.status_code}: {resp.text}")

    data = resp.json()
    if not data.get("success", True):
        raise RuntimeError(f"Cloudflare Workers AI error: {data.get('errors')}")

    image_b64 = data.get("result", {}).get("image")
    if not image_b64:
        raise RuntimeError(f"Cloudflare response missing result.image: {data}")
    return base64.b64decode(image_b64)


def _load_bold_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Find a clean bold sans-serif font on Linux/GitHub Actions/macOS/Windows."""
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _center_crop_resize(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Center-crop to match target aspect ratio and resize cleanly with LANCZOS."""
    img = img.convert("RGB")
    w, h = img.size
    target_ratio = target_w / target_h
    current_ratio = w / h
    if current_ratio > target_ratio:
        new_w = int(h * target_ratio)
        left = (w - new_w) // 2
        img = img.crop((left, 0, left + new_w, h))
    elif current_ratio < target_ratio:
        new_h = int(w / target_ratio)
        top = (h - new_h) // 2
        img = img.crop((0, top, w, top + new_h))
    img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
    img = ImageEnhance.Color(img).enhance(1.06)
    img = ImageEnhance.Contrast(img).enhance(1.05)
    img = ImageEnhance.Sharpness(img).enhance(1.08)
    return img


def _draw_top_banner(canvas: Image.Image, banner_text: str, banner_h: int) -> None:
    """Draw a sleek dark charcoal header banner with centered crisp white text."""
    draw = ImageDraw.Draw(canvas)
    w = canvas.width
    draw.rectangle([(0, 0), (w, banner_h)], fill=(31, 41, 51))

    font_size = 54
    font = _load_bold_font(font_size)
    while font_size > 26:
        bbox = draw.textbbox((0, 0), banner_text, font=font)
        text_w = bbox[2] - bbox[0]
        if text_w <= w - 64:
            break
        font_size -= 2
        font = _load_bold_font(font_size)

    bbox = draw.textbbox((0, 0), banner_text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    x = (w - text_w) // 2
    y = (banner_h - text_h) // 2 - bbox[1]
    draw.text((x, y), banner_text, fill=(255, 255, 255), font=font)


def _paste_number_badge(canvas: Image.Image, number_str: str, x: int, y: int, diameter: int = 112) -> None:
    """Draw a crisp anti-aliased white circle badge with a dark bold number."""
    scale = 3
    size = diameter * scale
    badge = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(badge)

    pad = 8 * scale
    d.ellipse([(pad, pad + 3 * scale), (size - pad, size - pad + 3 * scale)], fill=(0, 0, 0, 75))
    d.ellipse([(pad, pad), (size - pad, size - pad)], fill=(255, 255, 255, 250))

    font = _load_bold_font(int(diameter * 0.56 * scale))
    bbox = d.textbbox((0, 0), number_str, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = (size - tw) // 2 - bbox[0]
    ty = (size - th) // 2 - bbox[1]
    d.text((tx, ty), number_str, fill=(31, 41, 51, 255), font=font)

    badge_small = badge.resize((diameter, diameter), Image.Resampling.LANCZOS)
    canvas.paste(badge_small, (x, y), badge_small)


def compose_split_facebook_image(
    img1_bytes: bytes,
    img2_bytes: bytes,
    banner_text: str,
    output_path: Path,
) -> Path:
    """
    Build a razor-sharp 1080x1350 (4:5) vertical Facebook '1 vs 2' split-screen image.
    Zero AI text garbling — all typography and circular badges are rendered cleanly in Pillow.
    """
    canvas_w, canvas_h = 1080, 1350
    banner_h = 126
    divider_h = 10
    panel_h = (canvas_h - banner_h - divider_h) // 2

    canvas = Image.new("RGB", (canvas_w, canvas_h), (255, 255, 255))

    with Image.open(io.BytesIO(img1_bytes)) as im1:
        top_panel = _center_crop_resize(im1, canvas_w, panel_h)
    with Image.open(io.BytesIO(img2_bytes)) as im2:
        bottom_panel = _center_crop_resize(im2, canvas_w, canvas_h - banner_h - divider_h - panel_h)

    _draw_top_banner(canvas, banner_text, banner_h)
    canvas.paste(top_panel, (0, banner_h))
    canvas.paste(bottom_panel, (0, banner_h + panel_h + divider_h))

    _paste_number_badge(canvas, "1", x=28, y=banner_h + 24, diameter=116)
    _paste_number_badge(canvas, "2", x=28, y=banner_h + panel_h + divider_h + 24, diameter=116)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="JPEG", quality=93, optimize=True)
    return output_path


def compose_single_facebook_image(
    img_bytes: bytes,
    banner_text: str,
    output_path: Path,
) -> Path:
    """Build a crisp 1080x1350 (4:5) vertical single-photo Facebook post."""
    canvas_w, canvas_h = 1080, 1350
    banner_h = 122 if banner_text.strip() else 0

    canvas = Image.new("RGB", (canvas_w, canvas_h), (31, 41, 51))
    with Image.open(io.BytesIO(img_bytes)) as im:
        photo = _center_crop_resize(im, canvas_w, canvas_h - banner_h)

    if banner_h:
        _draw_top_banner(canvas, banner_text.strip(), banner_h)
    canvas.paste(photo, (0, banner_h))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="JPEG", quality=93, optimize=True)
    return output_path


# ---------------------------------------------------------------------------
# Image Hosting (ImgBB / GitHub Raw URL)
# ---------------------------------------------------------------------------
def upload_image_imgbb(image_path: Path, imgbb_api_key: str) -> str:
    """Upload JPEG to ImgBB (free permanent hosting, ideal for private GitHub repos)."""
    image_b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
    resp = requests.post(
        "https://api.imgbb.com/1/upload",
        data={"key": imgbb_api_key, "image": image_b64},
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    if not data.get("success"):
        raise RuntimeError(f"ImgBB upload failed: {data}")
    return str(data["data"]["url"])


def build_github_raw_url(repo: str, branch: str, relative_path: Path) -> str:
    """Build a permanent public raw.githubusercontent.com URL for a committed image."""
    rel_posix = quote(relative_path.as_posix())
    return f"https://raw.githubusercontent.com/{repo}/{branch}/{rel_posix}"


# ---------------------------------------------------------------------------
# Buffer GraphQL API — STRICTLY Facebook ONLY
# ---------------------------------------------------------------------------
def buffer_graphql(api_key: str, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
    """Execute a GraphQL query or mutation against https://api.buffer.com."""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload: dict[str, Any] = {"query": query}
    if variables:
        payload["variables"] = variables

    resp = requests.post(BUFFER_GRAPHQL_URL, headers=headers, json=payload, timeout=45)
    if not resp.ok:
        raise RuntimeError(f"Buffer API HTTP {resp.status_code}: {resp.text}")
    body = resp.json()
    if body.get("errors"):
        raise RuntimeError(f"Buffer GraphQL errors: {body['errors']}")
    return body.get("data", {})


def resolve_facebook_target(
    api_key: str,
    preferred_channel_id: str | None = None,
) -> FacebookTarget:
    """
    Fetch Buffer channels and STRICTLY select ONLY a Facebook channel.
    Pinterest, Instagram, and all other services are explicitly ignored.
    """
    org_query = """
    query GetOrganizations {
      account {
        organizations {
          id
          name
        }
      }
    }
    """
    org_data = buffer_graphql(api_key, org_query)
    orgs = org_data.get("account", {}).get("organizations", [])
    if not orgs:
        raise RuntimeError("No Buffer organizations found for this API key.")

    channels_query = """
    query GetChannels($organizationId: OrganizationId!) {
      channels(input: { organizationId: $organizationId, filter: { isLocked: false } }) {
        id
        name
        displayName
        service
        isDisconnected
      }
    }
    """

    facebook_candidates: list[tuple[str, dict[str, Any]]] = []

    for org in orgs:
        org_id = org["id"]
        ch_data = buffer_graphql(api_key, channels_query, {"organizationId": org_id})
        for ch in ch_data.get("channels", []):
            service = str(ch.get("service", "")).lower()
            ch_label = ch.get("displayName") or ch.get("name") or ch.get("id")
            if service != "facebook":
                print(f"[SKIP] Ignoring non-Facebook channel: {ch_label} (service={service})")
                continue
            if ch.get("isDisconnected"):
                print(f"[WARN] Skipping disconnected Facebook channel: {ch_label}")
                continue
            facebook_candidates.append((org_id, ch))

    if not facebook_candidates:
        raise RuntimeError(
            "No active Facebook Page channel found in Buffer. "
            "Connect your Facebook Page in Buffer first."
        )

    selected_org_id, selected_ch = facebook_candidates[0]
    if preferred_channel_id:
        matched = [item for item in facebook_candidates if item[1]["id"] == preferred_channel_id]
        if not matched:
            available = [
                f"{c['id']} ({c.get('displayName') or c.get('name')})"
                for _, c in facebook_candidates
            ]
            raise RuntimeError(
                f"BUFFER_FACEBOOK_CHANNEL_ID='{preferred_channel_id}' not found among Facebook channels: {available}"
            )
        selected_org_id, selected_ch = matched[0]

    if str(selected_ch.get("service", "")).lower() != "facebook":
        raise RuntimeError("Safety check failed: target channel is not Facebook!")

    return FacebookTarget(
        organization_id=selected_org_id,
        channel_id=str(selected_ch["id"]),
        channel_name=str(selected_ch.get("displayName") or selected_ch.get("name") or selected_ch["id"]),
    )


def publish_facebook_post_to_buffer(
    api_key: str,
    target: FacebookTarget,
    post_content: FacebookPostContent,
    image_url: str,
    mode: str = "shareNow",
    include_first_comment: bool = False,
) -> dict[str, Any]:
    """
    Publish or queue a Facebook photo post to ONLY the resolved Facebook channel
    via Buffer GraphQL createPost.
    """
    if mode not in {"shareNow", "addToQueue", "shareNext"}:
        raise ValueError(f"Unsupported BUFFER_POST_MODE '{mode}'. Use shareNow, addToQueue, or shareNext.")

    fb_meta: dict[str, Any] = {"type": "post"}
    if include_first_comment and post_content.first_comment:
        fb_meta["firstComment"] = post_content.first_comment

    mutation = """
    mutation CreateFacebookPost($input: CreatePostInput!) {
      createPost(input: $input) {
        __typename
        ... on PostActionSuccess {
          post {
            id
            status
            dueAt
            text
            channelId
            channelService
          }
        }
        ... on MutationError {
          message
        }
      }
    }
    """

    variables = {
        "input": {
            "channelId": target.channel_id,
            "text": post_content.caption,
            "schedulingType": "automatic",
            "mode": mode,
            "assets": [
                {
                    "image": {
                        "url": image_url,
                        "metadata": {
                            "altText": post_content.alt_text,
                        },
                    }
                }
            ],
            "metadata": {
                "facebook": fb_meta,
            },
        }
    }

    data = buffer_graphql(api_key, mutation, variables)
    result = data.get("createPost", {})
    typename = result.get("__typename")
    if typename != "PostActionSuccess":
        raise RuntimeError(f"Buffer createPost failed ({typename}): {result.get('message', result)}")
    return result["post"]


def list_channels_command(api_key: str) -> None:
    """Print all Buffer channels without posting anything."""
    org_data = buffer_graphql(
        api_key,
        "query { account { organizations { id name } } }",
    )
    for org in org_data.get("account", {}).get("organizations", []):
        print(f"\nOrganization: {org['name']} (id={org['id']})")
        ch_data = buffer_graphql(
            api_key,
            """
            query($organizationId: OrganizationId!) {
              channels(input: { organizationId: $organizationId }) {
                id name displayName service isDisconnected isLocked
              }
            }
            """,
            {"organizationId": org["id"]},
        )
        for ch in ch_data.get("channels", []):
            service = str(ch.get("service", "")).lower()
            tag = "TARGET (Facebook)" if service == "facebook" else "IGNORED"
            print(f"  - [{tag}] {ch.get('displayName') or ch.get('name')} | service={service} | channelId={ch['id']}")


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="USA Viral Facebook Photo Auto-Publisher Bot (Gemini/Groq + Cloudflare FLUX + Buffer)"
    )
    parser.add_argument("--list-channels", action="store_true", help="List Buffer channels and exit.")
    parser.add_argument("--generate-only", action="store_true", help="Generate and save the image + metadata JSON only.")
    parser.add_argument("--publish-image-url", type=str, help="Skip generation and publish an already-hosted image URL.")
    parser.add_argument("--metadata-file", type=str, default="generated_fb_posts/latest_post.json", help="Path for saved post metadata.")
    return parser.parse_args()


def _generate_and_save_post(
    cf_account_id: str,
    cf_api_token: str,
    gemini_api_key: str,
    groq_api_key: str,
    meta_path: Path,
) -> tuple[FacebookPostContent, Path]:
    ai_provider = os.getenv("AI_PROVIDER", "auto").strip()
    post_style = os.getenv("POST_STYLE", "split").strip()
    gemini_model = os.getenv("GEMINI_MODEL", "").strip()
    groq_model = os.getenv("GROQ_MODEL", "").strip()
    steps = int(os.getenv("FLUX_STEPS", "6"))

    post_content = build_facebook_post_content(
        gemini_api_key=gemini_api_key,
        groq_api_key=groq_api_key,
        ai_provider=ai_provider,
        post_style=post_style,
        gemini_model=gemini_model,
        groq_model=groq_model,
    )
    print(f"[1/3] Concept ({post_content.ai_source}) | Niche: {post_content.niche} | Style: {post_content.style}")
    print(f"      Banner:  {post_content.banner_text}")
    print(f"      Caption: {post_content.caption}")

    timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d_%H%M%S")
    img_rel_path = Path("generated_fb_posts") / f"fb_viral_{timestamp}.jpg"

    if post_content.style == "split":
        print("[2/3] Generating 2 photorealistic scenes via Cloudflare Workers AI (FLUX.1-schnell)...")
        img1_bytes = generate_image_cloudflare(post_content.image_prompt_1, cf_account_id, cf_api_token, steps=steps)
        img2_bytes = generate_image_cloudflare(post_content.image_prompt_2, cf_account_id, cf_api_token, steps=steps)
        compose_split_facebook_image(img1_bytes, img2_bytes, post_content.banner_text, img_rel_path)
    else:
        print("[2/3] Generating photorealistic 4:5 scene via Cloudflare Workers AI (FLUX.1-schnell)...")
        img_bytes = generate_image_cloudflare(post_content.image_prompt_1, cf_account_id, cf_api_token, steps=steps)
        compose_single_facebook_image(img_bytes, post_content.banner_text, img_rel_path)

    print(f"[3/3] Saved Facebook-ready 1080x1350 (4:5) image to: {img_rel_path}")

    meta_path.parent.mkdir(parents=True, exist_ok=True)
    meta_path.write_text(
        json.dumps(
            {
                "niche": post_content.niche,
                "style": post_content.style,
                "banner_text": post_content.banner_text,
                "caption": post_content.caption,
                "first_comment": post_content.first_comment,
                "image_prompt_1": post_content.image_prompt_1,
                "image_prompt_2": post_content.image_prompt_2,
                "alt_text": post_content.alt_text,
                "ai_source": post_content.ai_source,
                "image_path": img_rel_path.as_posix(),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return post_content, img_rel_path


def main() -> int:
    args = parse_args()

    buffer_api_key = os.getenv("BUFFER_API_KEY", "").strip()
    cf_account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
    cf_api_token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip()
    groq_api_key = os.getenv("GROQ_API_KEY", "").strip()
    imgbb_api_key = os.getenv("IMGBB_API_KEY", "").strip()

    if args.list_channels:
        if not buffer_api_key:
            print("ERROR: BUFFER_API_KEY secret is missing!", file=sys.stderr)
            return 1
        list_channels_command(buffer_api_key)
        return 0

    meta_path = Path(args.metadata_file)

    if args.generate_only:
        if not cf_account_id or not cf_api_token:
            print("ERROR: CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN secrets are missing!", file=sys.stderr)
            return 1
        _generate_and_save_post(cf_account_id, cf_api_token, gemini_api_key, groq_api_key, meta_path)
        return 0

    if not buffer_api_key:
        print("ERROR: BUFFER_API_KEY secret is missing!", file=sys.stderr)
        return 1

    if args.publish_image_url:
        if not meta_path.exists():
            print(f"ERROR: Metadata file not found: {meta_path}", file=sys.stderr)
            return 1
        saved = json.loads(meta_path.read_text(encoding="utf-8"))
        post_content = FacebookPostContent(
            niche=saved["niche"],
            style=saved.get("style", "split"),
            banner_text=saved.get("banner_text", ""),
            caption=saved["caption"],
            first_comment=saved.get("first_comment", ""),
            image_prompt_1=saved.get("image_prompt_1", ""),
            image_prompt_2=saved.get("image_prompt_2", ""),
            alt_text=saved.get("alt_text", saved["niche"]),
            ai_source=saved.get("ai_source", "saved"),
        )
        image_url = args.publish_image_url
    else:
        if not cf_account_id or not cf_api_token:
            print("ERROR: CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN secrets are missing!", file=sys.stderr)
            return 1
        if not imgbb_api_key:
            print("ERROR: IMGBB_API_KEY is required for one-shot mode without --publish-image-url.", file=sys.stderr)
            return 1

        post_content, img_path = _generate_and_save_post(
            cf_account_id, cf_api_token, gemini_api_key, groq_api_key, meta_path
        )
        image_url = upload_image_imgbb(img_path, imgbb_api_key)

    target = resolve_facebook_target(
        api_key=buffer_api_key,
        preferred_channel_id=os.getenv("BUFFER_FACEBOOK_CHANNEL_ID", "").strip() or None,
    )
    print(f"[BUFFER] Target locked to Facebook ONLY -> Page: {target.channel_name} ({target.channel_id})")

    post_mode = os.getenv("BUFFER_POST_MODE", "shareNow").strip() or "shareNow"
    include_first_comment = os.getenv("FB_FIRST_COMMENT", "false").lower() == "true"

    post = publish_facebook_post_to_buffer(
        api_key=buffer_api_key,
        target=target,
        post_content=post_content,
        image_url=image_url,
        mode=post_mode,
        include_first_comment=include_first_comment,
    )
    print(f"[SUCCESS] Published to Facebook via Buffer! Post ID: {post['id']} | Status: {post['status']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
