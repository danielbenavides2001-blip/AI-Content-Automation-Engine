import asyncio
import datetime
import json
import os
import random
import re
import shutil
import subprocess
import sys
import textwrap
import threading
import time
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Optional

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parents[3]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from dotenv import load_dotenv
load_dotenv(BASE_DIR / ".env")

from tools.common.messenger import Messenger
from tools.common.topic_validator import TopicValidator
from tools.social_media.facebook import FacebookTool
from tools.video_generation.ai_image_master import AIImageMaster
from tools.video_generation.nasa import NASATool

FONTS_DIR = BASE_DIR / "flows" / "curiosity_image_generator" / "resources" / "fonts"
FONT_PATH = FONTS_DIR / "Montserrat-Bold.ttf"
BG_MUSIC_DIR = BASE_DIR / "flows" / "image_content_generator" / "resources" / "bg_music"
CATALOG_FILE = BASE_DIR / "flows" / "image_content_generator" / "pipeline" / "micro_doc_catalog.json"
HISTORY_FILE = BASE_DIR / "flows" / "image_content_generator" / "out_short" / "automated_posts_history.csv"
QUEUE_FILE = BASE_DIR / "flows" / "image_content_generator" / "out_short" / "next_queued_action.json"
REPO_PRE_DIR = BASE_DIR / "flows" / "image_content_generator" / "out_short" / "pre_rendered"
REPO_PRE_DIR.mkdir(parents=True, exist_ok=True)
SCRATCH_DIR = BASE_DIR / "scratch" / "micro_doc_v2"
SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

if os.getenv("GITHUB_ACTIONS") == "true" or os.getenv("CI") == "true":
    OUT_DIR = REPO_PRE_DIR
else:
    OUT_DIR = Path(r"C:\Users\Vanes\Downloads\Videos_MicroDoc_V2")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

# Pilares orientados a audiencias adultas (25-54) en EE. UU. Hispano, México y España para maximizar RPM
PILLARS = [
    ("megaproyectos_millonarios", "Megaproyectos de infraestructura en EE. UU., México, España o globales con cifras reales en miles de millones de dólares, túneles, presas y energía"),
    ("tecnologia_critica_ia", "Industria de semiconductores, litografía EUV, centros de datos submarinos, cables de fibra transoceánicos y hardware de IA"),
    ("ingenieria_aeroespacial_energia", "Cohetes reutilizables, reactores nucleares modulares, aviación comercial extrema, escudos térmicos y turbinas de generación eléctrica"),
    ("geologia_economia_norteamerica", "Fenómenos geológicos o anomalías físicas verificables en Norteamérica, España o el océano profundo con impacto económico y tecnológico"),
]


def _clean_title(title: str) -> str:
    t = re.sub(r"\[[^\]]*\]", "", title or "")
    return re.sub(r"\s+", " ", t).strip()


def _norm_title(title: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]", "", _clean_title(title).lower())


def load_posted_history() -> tuple[dict[str, int], dict[str, int], list[str]]:
    counts: dict[str, int] = {}
    last_idx: dict[str, int] = {}
    raw_titles: list[str] = []
    if HISTORY_FILE.exists():
        try:
            lines = HISTORY_FILE.read_text(encoding="utf-8", errors="ignore").splitlines()[1:]
            for idx, line in enumerate(lines):
                parts = line.strip().split(",")
                if len(parts) >= 3:
                    t_clean = _clean_title(",".join(parts[2:]))
                    norm = _norm_title(t_clean)
                    if norm:
                        counts[norm] = counts.get(norm, 0) + 1
                        last_idx[norm] = idx
                        raw_titles.append(t_clean)
        except Exception:
            pass
    return counts, last_idx, raw_titles


def fetch_live_fb_guard(page_id: str, access_token: str, force: bool = False) -> tuple[bool, list[str]]:
    """
    Consults Meta Graph API in real time before generating/uploading:
    - Blocks spam runs if >=2 videos posted in last 18h or last video <4h old (unless --force).
    - Returns live Facebook video titles so duplicates are never re-uploaded even if git push failed.
    """
    if not page_id or not access_token:
        return True, []

    live_titles: list[str] = []
    try:
        r = requests.get(
            f"https://graph.facebook.com/v21.0/{page_id}/videos",
            params={"limit": 80, "fields": "id,title,created_time", "access_token": access_token},
            timeout=20,
        )
        if not r.ok:
            Messenger.warning(f"⚠️ Live FB guard HTTP {r.status_code}; continuando con historial local.")
            return True, []

        vids = r.json().get("data", [])
        now = datetime.datetime.now(datetime.timezone.utc)
        cutoff_18h = now - datetime.timedelta(hours=18)
        recent_18h = 0
        latest_age_hours: Optional[float] = None

        for v in vids:
            t = _clean_title(v.get("title", ""))
            if t:
                live_titles.append(t)
            ct_str = v.get("created_time", "")
            if ct_str:
                try:
                    ct = datetime.datetime.strptime(ct_str, "%Y-%m-%dT%H:%M:%S%z")
                    age_h = (now - ct).total_seconds() / 3600.0
                    if latest_age_hours is None or age_h < latest_age_hours:
                        latest_age_hours = age_h
                    if ct >= cutoff_18h:
                        recent_18h += 1
                except Exception:
                    pass

        Messenger.info(f"🛡️ [Live FB Guard] {len(live_titles)} títulos en vivo | últimos 18h: {recent_18h} | último hace {latest_age_hours:.1f}h" if latest_age_hours is not None else f"🛡️ [Live FB Guard] {len(live_titles)} títulos en vivo")

        if not force:
            if recent_18h >= 2:
                Messenger.warning("🛑 [Live FB Guard] Ya se publicaron 2+ videos en las últimas 18h. Abortando para proteger alcance y RPM.")
                return False, live_titles
            if latest_age_hours is not None and latest_age_hours < 4.0:
                Messenger.warning(f"🛑 [Live FB Guard] Último video publicado hace {latest_age_hours:.1f}h (<4h). Esperando ventana óptima.")
                return False, live_titles
    except Exception as e:
        Messenger.warning(f"⚠️ Live FB guard error ({e}); continuando con historial local.")

    return True, live_titles


def generate_micro_doc_episode(catalog: list, past_titles: list[str], pillar_hint: str = "") -> Optional[dict]:
    """Generates a single-topic 48-57.5s High-RPM viral science/engineering micro-documentary via Gemini."""
    api_keys = [k.strip() for k in (os.getenv("GEMINI_API_KEY", ""), os.getenv("GEMINI_API_KEY_2", ""), os.getenv("GEMINI_API_KEY_3", "")) if k.strip()]
    if not api_keys:
        return None
    try:
        from google import genai
        from google.genai import types
    except Exception as e:
        Messenger.warning(f"⚠️ google-genai no disponible: {e}")
        return None

    pillar_code, pillar_desc = random.choice(PILLARS)
    if pillar_hint:
        pillar_desc = pillar_hint

    clean_past = TopicValidator.clean_past_titles(past_titles + [v.get("title", "") for v in catalog])
    recent_titles = "\n".join(f"- {t}" for t in clean_past[-60:])
    next_idx = len(catalog) + 1
    ep_id = f"MD_V3_{next_idx:03d}_{pillar_code}"

    for key in api_keys:
        for model_name in ("gemini-3-flash-preview", "gemini-3.1-flash-lite-preview", "gemini-2.5-flash", "gemini-2.5-flash-lite"):
            rejection_note = ""
            for attempt in range(1, 4):
                prompt = f"""Eres el guionista principal de una página documental de ALTO RPM en Facebook orientada a audiencia adulta (25-54 años) en EE. UU. Hispano, México y España.
Debes crear UN (1) micro-documental de **UN SOLO TEMA VERIFICABLE** (NO listas de 5 cosas, NO saludos, NO "en este video", NO corchetes como [Hook B]).

Pilar temático de hoy: {pillar_desc}

PROHIBIDO repetir o parecerse a cualquiera de estos temas ya publicados:
{recent_titles}
{rejection_note}

Devuelve ÚNICAMENTE un JSON válido (sin markdown ni texto extra) con esta estructura exacta:
{{
  "id": "{ep_id}",
  "pillar": "{pillar_code}",
  "hook_banner": "TITULAR CORTO EN MAYÚSCULAS CON CIFRA O PARADOJA (4 A 6 PALABRAS)",
  "mid_callout": "DATO CLAVE DEL GIRO EN MAYÚSCULAS (3 A 5 PALABRAS)",
  "title": "Titular atrapante y directo al grano (máximo 72 caracteres, 2 emojis al final, sin corchetes)",
  "description": "Explicación fascinante de 2 líneas + pregunta orgánica que genere debate técnico/económico + 5 hashtags relevantes",
  "beats": [
    {{
      "narration": "Frase directa al grano (10-14 palabras)...",
      "q": "concrete visual English query for real stock video or scene (4-6 words)",
      "fb": "broader fallback English visual query (3-5 words)"
    }}
  ]
}}

REGLAS ESTRICTAS DE RETENCIÓN Y ALTO RPM:
1. Exactamente **11 a 13 beats** (total **130 a 155 palabras**, duración resultante **46 a 56 segundos**, NUNCA más de 58s).
2. Estructura en 4 actos obligatoria:
   - Beat 1 (0-3.5s): Paradoja o cifra económica/técnica brutal en frío describiendo lo que se ve en pantalla.
   - Beats 2-5: Cómo funciona la tecnología o fenómeno paso a paso.
   - Beats 6-10: Giro o problema crítico a mitad del video (Open Loop) que mantenga al espectador pasado el segundo 30.
   - Beats 11-13/14: Resolución impactante y consecuencia real + pregunta natural que invite a opinar (prohibido pedir likes, comentarios o suscripciones).
3. Regla **"lo que se narra se muestra"**: cada beat describe UN solo objeto o acción física concreta; `q` y `fb` deben ser términos visuales reales filmables en inglés.
4. Ortografía impecable en español neutro: PROHIBIDO inventar palabras técnicas ni traducciones literales erróneas. Escribe las cifras en texto claro para voz neural (ej. "trescientos ochenta millones de dólares").
"""
                try:
                    client = genai.Client(api_key=key)
                    resp = client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            temperature=0.82,
                        ),
                    )
                    raw = (resp.text or "").strip()
                    if raw.startswith("```"):
                        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.S)
                    ep = json.loads(raw)
                    ep["title"] = _clean_title(ep.get("title", ""))
                    ep["hook_banner"] = _clean_title(ep.get("hook_banner", "")).upper()
                    beats = ep.get("beats") or []
                    if not (
                        isinstance(ep, dict)
                        and ep.get("title")
                        and isinstance(beats, list)
                        and 10 <= len(beats) <= 15
                        and all(b.get("narration") and b.get("q") for b in beats)
                    ):
                        continue

                    is_dup, matched, reason = TopicValidator.is_duplicate(ep["title"], clean_past)
                    if is_dup:
                        Messenger.warning(f"⚠️ Tema rechazado por similitud con '{matched}': {reason}")
                        rejection_note = f"\nERROR CRÍTICO: '{ep['title']}' es demasiado similar a '{matched}' ({reason}). Elige una tecnología, obra o fenómeno completamente diferente."
                        continue

                    ep["id"] = ep_id
                    return ep
                except Exception as e:
                    Messenger.warning(f"⚠️ Gemini ({model_name} intento {attempt}) falló: {e}")
    return None


def _probe_duration(path: Path) -> float:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(res.stdout.strip())


async def _edge_tts_save_with_words(text: str, out_mp3: Path, voice: str = "es-US-AlonsoNeural", rate: str = "+10%", pitch: str = "-2Hz") -> list[dict]:
    import edge_tts
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    words: list[dict] = []
    with open(out_mp3, "wb") as f:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                tok = str(chunk.get("text", "")).strip(".,;:!?¿¡\"'()—-").upper()
                if tok:
                    ws = float(chunk["offset"]) / 1e7
                    wd = float(chunk["duration"]) / 1e7
                    words.append({"word": tok, "start": ws, "end": ws + max(0.06, wd)})
    return words


def synthesize_beats_voice(beats: list[dict], work_dir: Path) -> tuple[Path, list[float], float, list[dict]]:
    """Synthesizes each beat with Edge-TTS, extracts exact WordBoundary timestamps aligned to trimmed audio, and returns total duration."""
    clean_wavs: list[Path] = []
    beat_durs: list[float] = []
    all_words: list[dict] = []
    cursor = 0.0

    for idx, b in enumerate(beats):
        raw_mp3 = work_dir / f"beat_{idx+1:02d}_raw.mp3"
        clean_wav = work_dir / f"beat_{idx+1:02d}_clean.wav"
        text = b["narration"].strip()
        ok_tts = False
        raw_words: list[dict] = []
        for voice, rate, pitch in (
            ("es-US-AlonsoNeural", "+10%", "-2Hz"),
            ("es-MX-JorgeNeural", "+10%", "-2Hz"),
        ):
            for attempt in range(2):
                try:
                    raw_words = asyncio.run(_edge_tts_save_with_words(text, raw_mp3, voice=voice, rate=rate, pitch=pitch))
                    if raw_mp3.exists() and raw_mp3.stat().st_size > 1000:
                        ok_tts = True
                        break
                except Exception as e:
                    Messenger.warning(f"Edge-TTS ({voice}) reintento {attempt+1}: {e}")
                    time.sleep(1.0)
            if ok_tts:
                break

        pad = 0.14 if idx < len(beats) - 1 else 0.35
        trim_start = max(0.0, raw_words[0]["start"] - 0.02) if raw_words else 0.0
        trim_end = (raw_words[-1]["end"] + 0.04) if raw_words else None
        atrim = f"atrim=start={trim_start:.3f}:end={trim_end:.3f}," if trim_end else f"atrim=start={trim_start:.3f},"
        af_voice = (
            f"{atrim}asetpts=PTS-STARTPTS,"
            f"equalizer=f=130:width_type=o:width=2:g=2.0,"
            f"afade=t=in:st=0:d=0.01,apad=pad_dur={pad:.2f}"
        )
        try:
            subprocess.run([
                "ffmpeg", "-y", "-i", str(raw_mp3),
                "-af", af_voice,
                "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(clean_wav),
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            dur = _probe_duration(clean_wav)
            if dur < 0.4:
                raise ValueError("trimmed audio too short")
        except Exception:
            trim_start = 0.0
            subprocess.run([
                "ffmpeg", "-y", "-i", str(raw_mp3),
                "-af", f"apad=pad_dur={pad:.2f}",
                "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(clean_wav),
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            dur = _probe_duration(clean_wav)

        if raw_words:
            for rw in raw_words:
                ws = max(0.0, rw["start"] - trim_start)
                we = min(dur - 0.03, max(ws + 0.06, rw["end"] - trim_start))
                all_words.append({"word": rw["word"], "start": cursor + ws, "end": cursor + we})
        else:
            tokens = [t.strip(".,;:!?¿¡\"'()—-").upper() for t in text.split() if t.strip(".,;:!?¿¡\"'()—-")]
            all_words.extend(_align_script_to_whisper(tokens, [], cursor, dur))

        beat_durs.append(dur)
        clean_wavs.append(clean_wav)
        cursor += dur

    concat_txt = work_dir / "voice_concat.txt"
    concat_txt.write_text("\n".join(f"file '{w.resolve().as_posix()}'" for w in clean_wavs) + "\n", encoding="utf-8")

    raw_voice = work_dir / "voice_raw.wav"
    dry_voice = work_dir / "voice_dry.wav"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c:a", "pcm_s16le", str(raw_voice)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        subprocess.run(["ffmpeg", "-y", "-i", str(raw_voice), "-af", "loudnorm=I=-14:TP=-1.5:LRA=8", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(dry_voice)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        shutil.copy2(raw_voice, dry_voice)
    total_dur = _probe_duration(dry_voice)
    return dry_voice, beat_durs, total_dur, all_words


def build_doc_soundbed(total_dur: float, beat_durs: list[float], out_wav: Path):
    """Uses real copyright-free cinematic documentary MP3 music tracks if available, with NumPy fallback."""
    tracks = list(BG_MUSIC_DIR.glob("*.mp3")) if BG_MUSIC_DIR.exists() else []
    if tracks:
        chosen = random.choice(tracks)
        try:
            fo_start = max(0.0, total_dur - 0.8)
            subprocess.run([
                "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(chosen),
                "-t", f"{total_dur:.3f}",
                "-af", f"afade=t=in:st=0:d=0.4,afade=t=out:st={fo_start:.3f}:d=0.8",
                "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_wav),
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if out_wav.exists() and out_wav.stat().st_size > 10_000:
                Messenger.info(f"  🎵 Música documental real aplicada: {chosen.name}")
                return
        except Exception as e:
            Messenger.warning(f"  ⚠️ Fallback de cama sonora ({e})")

    # Fallback: subtle low documentary pad without high-frequency tick
    sr = 48000
    n = int(round(total_dur * sr))
    t = np.arange(n, dtype=np.float32) / sr
    bed = (0.035 * np.sin(2 * np.pi * 55.0 * t) + 0.02 * np.sin(2 * np.pi * 110.0 * t + 0.6))
    fi = min(int(0.3 * sr), n)
    fo = min(int(0.8 * sr), n)
    bed[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    bed[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
    pcm = np.clip(bed * 32767.0, -32767, 32767).astype(np.int16)
    stereo = np.column_stack([pcm, pcm]).ravel()
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(stereo.tobytes())


def _download_stream(url: str, dst: Path) -> bool:
    try:
        with requests.get(url, stream=True, timeout=30) as r:
            r.raise_for_status()
            with open(dst, "wb") as f:
                for chunk in r.iter_content(chunk_size=131072):
                    if chunk:
                        f.write(chunk)
        return dst.exists() and dst.stat().st_size > 25_000
    except Exception:
        return False


def _claim_id(vid: str, used_ids: set[str], used_lock: Optional[threading.Lock]) -> bool:
    if used_lock:
        with used_lock:
            if vid in used_ids:
                return False
            used_ids.add(vid)
            return True
    if vid in used_ids:
        return False
    used_ids.add(vid)
    return True


def _release_id(vid: str, used_ids: set[str], used_lock: Optional[threading.Lock]) -> None:
    if used_lock:
        with used_lock:
            used_ids.discard(vid)
    else:
        used_ids.discard(vid)


def _relevance_score(query: str, text_blob: str) -> int:
    q_tokens = {t for t in re.findall(r"[a-z]{3,}", query.lower()) if t not in {"the", "and", "with", "for", "from", "shot", "view", "real"}}
    blob = text_blob.lower()
    return sum(1 for tok in q_tokens if tok in blob)


def _transcode_video_safe(raw_mp4: Path, norm_mp4: Path, dur: float) -> bool:
    try:
        if not raw_mp4.exists() or raw_mp4.stat().st_size < 20_000:
            return False
        raw_dur = _probe_duration(raw_mp4)
        src_args = ["-i", str(raw_mp4)]
        if 0.35 < raw_dur < dur + 0.15:
            reps = max(2, int((dur + 0.5) // raw_dur) + 1)
            loop_txt = raw_mp4.with_suffix(".concat.txt")
            loop_txt.write_text("\n".join(f"file '{raw_mp4.resolve().as_posix()}'" for _ in range(reps)) + "\n", encoding="utf-8")
            src_args = ["-f", "concat", "-safe", "0", "-i", str(loop_txt)]
        vf = "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos+accurate_rnd,crop=1080:1920,setsar=1,cas=strength=0.70,eq=contrast=1.12:saturation=1.20:brightness=-0.01,vignette=angle=PI/7,fps=60"
        subprocess.run([
            "ffmpeg", "-y", *src_args,
            "-t", f"{dur:.3f}", "-vf", vf,
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
            str(norm_mp4),
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return norm_mp4.exists() and norm_mp4.stat().st_size > 20_000
    except Exception as e:
        Messenger.warning(f"  ⚠️ Clip descartado ({e}), probando siguiente fuente...")
        return False


def _search_pexels_unused(query: str, used_ids: set[str], out_raw: Path, norm_mp4: Path, dur: float, used_lock: Optional[threading.Lock] = None) -> bool:
    pkey = os.getenv("PEXELS_API_KEY", "").strip()
    if not pkey:
        return False
    stop = {"in", "the", "at", "of", "and", "a", "an", "on", "with", "for", "to", "from", "by"}
    words = [w for w in query.lower().split() if w not in stop]
    variants = [query.strip()]
    if len(words) >= 3:
        variants.append(" ".join(words[:3]))

    for qv in dict.fromkeys(variants):
        for orient in ("portrait", None):
            params = {"query": qv, "per_page": 15}
            if orient:
                params["orientation"] = orient
            try:
                r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": pkey}, params=params, timeout=12)
                if r.status_code != 200:
                    continue
                vids = r.json().get("videos", [])
                scored_all = [(v, _relevance_score(query, str(v.get("url", "")))) for v in vids]
                for min_score in (2, 1):
                    scored = [pair for pair in scored_all if pair[1] >= min_score]
                    scored.sort(key=lambda pair: pair[1], reverse=True)
                    for v, _ in scored:
                        vid = f"pexels_{v['id']}"
                        if not _claim_id(vid, used_ids, used_lock):
                            continue
                        files = [f for f in v.get("video_files", []) if (f.get("width") or 0) >= 720 or (f.get("height") or 0) >= 720]
                        if not files:
                            files = v.get("video_files", [])
                        if not files:
                            _release_id(vid, used_ids, used_lock)
                            continue
                        files.sort(key=lambda f: abs(min(f.get("width", 0), f.get("height", 0)) - 1080))
                        if _download_stream(files[0]["link"], out_raw) and _transcode_video_safe(out_raw, norm_mp4, dur):
                            Messenger.info(f"  📹 Pexels clip coherente [{vid}] para '{qv}'")
                            return True
                        _release_id(vid, used_ids, used_lock)
            except Exception:
                continue
    return False


def _search_pixabay_unused(query: str, used_ids: set[str], out_raw: Path, norm_mp4: Path, dur: float, used_lock: Optional[threading.Lock] = None) -> bool:
    pxkey = os.getenv("PIXABAY_API_KEY", "").strip()
    if not pxkey:
        return False
    words = query.strip().split()
    variants = [query.strip(), " ".join(words[:3])] if len(words) >= 3 else [query.strip()]
    for qv in dict.fromkeys(variants):
        try:
            r = requests.get("https://pixabay.com/api/videos/", params={"key": pxkey, "q": qv, "per_page": 15}, timeout=12)
            if r.status_code != 200:
                continue
            hits = r.json().get("hits", [])
            scored_all = [(h, _relevance_score(query, str(h.get("tags", "")))) for h in hits]
            for min_score in (2, 1):
                scored = [pair for pair in scored_all if pair[1] >= min_score]
                scored.sort(key=lambda pair: pair[1], reverse=True)
                for h, _ in scored:
                    vid = f"pixabay_{h['id']}"
                    if not _claim_id(vid, used_ids, used_lock):
                        continue
                    v_info = h.get("videos", {}).get("large") or h.get("videos", {}).get("medium") or {}
                    url = v_info.get("url")
                    if url and _download_stream(url, out_raw) and _transcode_video_safe(out_raw, norm_mp4, dur):
                        Messenger.info(f"  📹 Pixabay clip coherente [{vid}] para '{qv}'")
                        return True
                    _release_id(vid, used_ids, used_lock)
        except Exception:
            continue
    return False


def _create_emergency_motion_clip(norm_mp4: Path, dur: float, idx: int) -> Path:
    """Zero-network animated visual fallback so pipeline never produces static frames."""
    img_path = norm_mp4.with_suffix(".bg.jpg")
    palettes = [((18, 36, 68), (52, 118, 175)), ((42, 22, 62), (140, 62, 130)), ((16, 52, 54), (44, 148, 136))]
    c1, c2 = palettes[idx % len(palettes)]
    arr = np.zeros((1920, 1080, 3), dtype=np.uint8)
    y_grad = np.linspace(0.0, 1.0, 1920, dtype=np.float32)[:, None]
    for ch in range(3):
        arr[:, :, ch] = np.clip(c1[ch] * (1.0 - y_grad) + c2[ch] * y_grad, 0, 255).astype(np.uint8)
    Image.fromarray(arr).save(img_path, quality=92)
    subprocess.run([
        "ffmpeg", "-y", "-loop", "1", "-i", str(img_path),
        "-t", f"{dur:.3f}",
        "-vf", "scale=1200:2134,zoompan=z='min(zoom+0.0012,1.18)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=60,pix_fmt=yuv420p",
        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(norm_mp4),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return norm_mp4


def fetch_and_master_scene(idx: int, beat: dict, dur: float, work_dir: Path, used_ids: set[str], ai_master: AIImageMaster, nasa: NASATool, used_lock: Optional[threading.Lock] = None) -> Path:
    raw_mp4 = work_dir / f"raw_{idx+1:02d}.mp4"
    norm_mp4 = work_dir / f"scene_{idx+1:02d}.mp4"
    q = beat["q"].strip()
    fb = beat.get("fb", q).strip()

    if any(k in q.lower() for k in ("space", "planet", "orbit", "nasa", "rocket", "sun", "solar", "galaxy")):
        try:
            if nasa.fetch_video(q, raw_mp4) and _transcode_video_safe(raw_mp4, norm_mp4, dur):
                return norm_mp4
        except Exception:
            pass

    if _search_pexels_unused(q, used_ids, raw_mp4, norm_mp4, dur, used_lock):
        return norm_mp4
    if _search_pixabay_unused(q, used_ids, raw_mp4, norm_mp4, dur, used_lock):
        return norm_mp4

    # High-coherence AI visual + continuous Ken Burns motion when stock has <2 keyword matches
    try:
        vp = f"Cinematic vertical 9:16 documentary shot of {q}, photorealistic lighting, National Geographic aesthetic, ultra sharp 8k, no text"
        if ai_master.generate_ken_burns_scene(vp, norm_mp4, duration=dur, motion_style=idx, work_dir=work_dir, query=q, fallback_query=fb):
            if norm_mp4.exists() and norm_mp4.stat().st_size > 20_000:
                return norm_mp4
    except Exception:
        pass

    if fb != q:
        if _search_pexels_unused(fb, used_ids, raw_mp4, norm_mp4, dur, used_lock):
            return norm_mp4
        if _search_pixabay_unused(fb, used_ids, raw_mp4, norm_mp4, dur, used_lock):
            return norm_mp4

    Messenger.warning(f"  🛡️ Activando fondo animado de emergencia para escena {idx+1}")
    return _create_emergency_motion_clip(norm_mp4, dur, idx)


def _fmt_ass(sec: float) -> str:
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        s += 1
        cs = 0
    return f"{h:01d}:{m:02d}:{s:02d}.{cs:02d}"


def _align_script_to_whisper(tokens: list[str], w_words: list[tuple[float, float]], cursor: float, dur: float) -> list[dict]:
    if not tokens:
        return []
    if w_words and len(tokens) == len(w_words):
        return [
            {"word": tok, "start": cursor + max(0.0, ws), "end": cursor + min(dur - 0.03, max(ws + 0.08, we))}
            for tok, (ws, we) in zip(tokens, w_words)
        ]
    span_start = max(0.0, w_words[0][0]) if w_words else 0.0
    span_end = min(dur - 0.04, w_words[-1][1]) if w_words else max(0.25, dur - 0.14)
    if span_end <= span_start + 0.15:
        span_start, span_end = 0.0, max(0.25, dur - 0.14)
    weights = [max(2, len(t)) for t in tokens]
    total_w = sum(weights)
    t_cur = span_start
    out: list[dict] = []
    for tok, wt in zip(tokens, weights):
        seg = (span_end - span_start) * (wt / total_w)
        out.append({"word": tok, "start": cursor + t_cur, "end": cursor + t_cur + seg})
        t_cur += seg
    return out


def make_viral_pop_subtitles(audio_wav: Path, out_ass: Path, beats: Optional[list[dict]] = None, beat_durs: Optional[list[float]] = None, work_dir: Optional[Path] = None, precomputed_words: Optional[list[dict]] = None):
    """Generates 2-4 word karaoke subtitles in Master Style (White #FFFFFF + Pastel Pink #EA8DF0 active word, heavy black outline)."""
    words: list[dict] = list(precomputed_words) if precomputed_words else []
    if not words:
        try:
            import torch
            import whisper

            device = "cuda" if torch.cuda.is_available() else "cpu"
            model = whisper.load_model("base", device=device)

            if beats and beat_durs and work_dir:
                cursor = 0.0
                for idx, (b, d) in enumerate(zip(beats, beat_durs)):
                    tokens = [t.strip(".,;:!?¿¡").upper() for t in b.get("narration", "").split() if t.strip(".,;:!?¿¡")]
                    b_wav = work_dir / f"beat_{idx+1:02d}_clean.wav"
                    w_times: list[tuple[float, float]] = []
                    if b_wav.exists():
                        res = model.transcribe(str(b_wav), word_timestamps=True, language="es", condition_on_previous_text=False)
                        for seg in res.get("segments", []):
                            for w in seg.get("words", []):
                                ws, we = float(w["start"]), float(w["end"])
                                if w.get("word", "").strip() and ws < d - 0.05 and (we - ws) >= 0.02:
                                    w_times.append((ws, we))
                    words.extend(_align_script_to_whisper(tokens, w_times, cursor, d))
                    cursor += d
            else:
                res = model.transcribe(str(audio_wav), word_timestamps=True, language="es", condition_on_previous_text=False)
                for seg in res.get("segments", []):
                    for w in seg.get("words", []):
                        txt = w["word"].strip().strip(".,;:!?¿¡").upper()
                        if txt:
                            words.append({"word": txt, "start": float(w["start"]), "end": float(w["end"])})
        except Exception as e:
            Messenger.warning(f"  ⚠️ Fallback de subtítulos a tiempos proporcionados ({e})")

    if not words and beats and beat_durs:
        cursor = 0.0
        for b, d in zip(beats, beat_durs):
            tokens = [t.strip(".,;:!?¿¡").upper() for t in b.get("narration", "").split() if t.strip(".,;:!?¿¡")]
            words.extend(_align_script_to_whisper(tokens, [], cursor, d))
            cursor += d

    # Master Style: White (#FFFFFF -> &H00FFFFFF), Pastel Pink active (#EA8DF0 -> BGR &H00F08DEA), Outline=6, Shadow=4, MarginV=320
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Master,Montserrat,74,&H00FFFFFF,&H00F08DEA,&H00000000,&H90000000,-1,0,0,0,100,100,1,0,1,6,4,2,60,60,320,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    # Group into readable 2-4 word phrases (max ~22 chars per line)
    i = 0
    while i < len(words):
        chunk = [words[i]]
        char_len = len(words[i]["word"])
        i += 1
        while i < len(words) and len(chunk) < 4:
            nxt = words[i]
            if (nxt["start"] - chunk[-1]["end"]) > 0.28:
                break
            if char_len + 1 + len(nxt["word"]) > 22 and len(chunk) >= 2:
                break
            chunk.append(nxt)
            char_len += 1 + len(nxt["word"])
            i += 1

        seg_start = chunk[0]["start"]
        next_start = words[i]["start"] if i < len(words) else chunk[-1]["end"] + 0.35
        seg_end = min(next_start, max(chunk[-1]["end"] + 0.14, seg_start + 0.30))

        for k in range(len(chunk)):
            w_start = seg_start if k == 0 else max(seg_start, chunk[k]["start"])
            w_end = seg_end if k == len(chunk) - 1 else max(w_start + 0.04, min(seg_end, chunk[k + 1]["start"]))
            if w_end <= w_start:
                continue
            rendered = []
            for j, item in enumerate(chunk):
                if j == k:
                    rendered.append(f"{{\\c&H00F08DEA&}}{item['word']}{{\\c&H00FFFFFF&}}")
                else:
                    rendered.append(item["word"])
            lines.append(f"Dialogue: 0,{_fmt_ass(w_start)},{_fmt_ass(w_end)},Master,,0,0,0,,{' '.join(rendered)}")

    out_ass.write_text("\n".join(lines) + "\n", encoding="utf-8")
    Messenger.info(f"  ⚡ Subtítulos Karaoke Maestro generados ({len(words)} palabras)")


def make_subtle_watermark_badge(out_png: Path, label: str = "ENIGMAIQ • CIENCIA & TECNOLOGÍA"):
    """Small translucent pill badge top-left."""
    img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(FONT_PATH), 22)
    bbox = draw.textbbox((0, 0), label, font=font)
    tw = bbox[2] - bbox[0]
    draw.rounded_rectangle([(48, 56), (92 + tw, 102)], radius=22, fill=(10, 15, 25, 175), outline=(234, 141, 240, 140), width=2)
    draw.text((70, 67), label, font=font, fill=(255, 255, 255, 240))
    img.save(out_png)


def make_floating_hook_card(out_png: Path, hook_text: str):
    """Compact floating white Hook Card (y=148) visible from 0.000s to 4.200s without covering the whole frame."""
    img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    clean_hook = re.sub(r"[^\w\sáéíóúüñÁÉÍÓÚÜÑ¿?¡!%$€+\-.,:]", "", hook_text or "").strip().upper()
    font_size = 38 if len(clean_hook) > 42 else 42
    font = ImageFont.truetype(str(FONT_PATH), font_size)
    wrapped = textwrap.wrap(clean_hook, width=26 if len(clean_hook) > 42 else 24)[:3]
    lines_txt = "\n".join(wrapped) if wrapped else "CIENCIA EXTREMA"
    bbox = draw.multiline_textbbox((0, 0), lines_txt, font=font, spacing=10, align="center")
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad_x, pad_y = 44, 24
    box_w = min(960, tw + pad_x * 2)
    box_h = th + pad_y * 2
    x0 = (1080 - box_w) // 2
    y0 = 148
    draw.rounded_rectangle([(x0, y0), (x0 + box_w, y0 + box_h)], radius=30, fill=(255, 255, 255, 245), outline=(20, 20, 20, 40), width=3)
    draw.multiline_text((1080 // 2, y0 + pad_y - 4), lines_txt, font=font, fill=(17, 17, 17, 255), spacing=10, align="center", anchor="ma")
    img.save(out_png)


def make_mid_callout_card(out_png: Path, callout_text: str):
    """Sleek dark-neon retention pill shown briefly at the mid-video Open Loop pivot."""
    img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(FONT_PATH), 34)
    wrapped = textwrap.wrap(callout_text.strip().upper(), width=26)[:2]
    lines_txt = "\n".join(wrapped) if wrapped else "EL GIRO CRÍTICO"
    bbox = draw.multiline_textbbox((0, 0), lines_txt, font=font, spacing=8, align="center")
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad_x, pad_y = 38, 18
    box_w = min(920, tw + pad_x * 2)
    box_h = th + pad_y * 2
    x0 = (1080 - box_w) // 2
    y0 = 152
    draw.rounded_rectangle([(x0, y0), (x0 + box_w, y0 + box_h)], radius=26, fill=(12, 16, 28, 228), outline=(234, 141, 240, 220), width=3)
    draw.multiline_text((1080 // 2, y0 + pad_y - 3), lines_txt, font=font, fill=(255, 255, 255, 255), spacing=8, align="center", anchor="ma")
    img.save(out_png)


def _derive_mid_callout(ep: dict) -> str:
    if ep.get("mid_callout"):
        return str(ep["mid_callout"]).strip()
    beats = ep.get("beats") or []
    pivot_idx = min(5, max(0, len(beats) - 1))
    words = [w.strip(".,;:!?¿¡") for w in beats[pivot_idx].get("narration", "").split() if w.strip()]
    return " ".join(words[:5]).upper() or "EL VERDADERO SECRETO"


def produce_micro_doc(ep: dict, force: bool = False) -> Path:
    t0 = time.time()
    out_mp4 = OUT_DIR / f"{ep['id']}.mp4"
    work_dir = SCRATCH_DIR / ep["id"]
    if force and work_dir.exists():
        shutil.rmtree(work_dir, ignore_errors=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    Messenger.info(f"\n🎬 [MICRO-DOC V4 60FPS] Produciendo: {ep['id']} — {ep['title']}")

    voice_wav, beat_durs, total_dur, word_events = synthesize_beats_voice(ep["beats"], work_dir)
    Messenger.success(f"🎙️ Voz documental lista: {total_dur:.2f}s ({len(ep['beats'])} escenas, {len(word_events)} palabras exactas)")

    bed_wav = work_dir / "soundbed.wav"
    build_doc_soundbed(total_dur, beat_durs, bed_wav)

    ass_path = work_dir / "subtitles.ass"
    make_viral_pop_subtitles(voice_wav, ass_path, beats=ep["beats"], beat_durs=beat_durs, work_dir=work_dir, precomputed_words=word_events)

    used_ids: set[str] = set()
    used_lock = threading.Lock()
    ai_master = AIImageMaster()
    nasa = NASATool()
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [
            pool.submit(fetch_and_master_scene, i, beat, dur, work_dir, used_ids, ai_master, nasa, used_lock)
            for i, (beat, dur) in enumerate(zip(ep["beats"], beat_durs))
        ]
        clips = [f.result() for f in futures]

    concat_txt = work_dir / "video_concat.txt"
    concat_txt.write_text("\n".join(f"file '{c.resolve().as_posix()}'" for c in clips) + "\n", encoding="utf-8")

    badge_png = work_dir / "badge.png"
    make_subtle_watermark_badge(badge_png, label="ENIGMAIQ • INGENIERÍA & CIENCIA")

    hook_png = work_dir / "hook_card.png"
    hook_text = ep.get("hook_banner") or ep["title"]
    make_floating_hook_card(hook_png, hook_text)

    mid_idx = min(5, max(1, len(beat_durs) // 2))
    mid_start = sum(beat_durs[:mid_idx])
    mid_end = min(total_dur - 1.5, mid_start + 3.8)
    mid_png = work_dir / "mid_card.png"
    make_mid_callout_card(mid_png, _derive_mid_callout(ep))

    try:
        rel_fonts = FONTS_DIR.relative_to(BASE_DIR).as_posix()
        rel_ass = ass_path.relative_to(BASE_DIR).as_posix()
    except Exception:
        rel_fonts = FONTS_DIR.as_posix().replace(":", "\\:")
        rel_ass = ass_path.as_posix().replace(":", "\\:")

    sfx_path = BASE_DIR / "flows" / "image_content_generator" / "resources" / "sfx" / "swoosh.mp3"
    has_sfx = sfx_path.exists() and sfx_path.stat().st_size > 1000

    # Video chain: 60fps master + subtle brand badge + animated top progress bar + Hook card (0-4.2s) + Mid Open-Loop callout + Master Karaoke ASS
    v_chain = (
        f"[0:v][1:v]overlay=0:0:repeatlast=1[v_b];"
        f"[v_b][2:v]overlay=0:0:repeatlast=1:enable='between(t,0,4.2)'[v_h];"
        f"[v_h][3:v]overlay=0:0:repeatlast=1:enable='between(t,{mid_start:.3f},{mid_end:.3f})'[v_m];"
        f"color=c=#EA8DF0:s=1080x8:r=60:d={total_dur:.3f}[pbar];"
        f"[v_m][pbar]overlay=x='-1080+1080*t/{total_dur:.3f}':y=0:shortest=1[v_p];"
        f"[v_p]ass='{rel_ass}':fontsdir='{rel_fonts}'[v_out];"
    )

    if has_sfx:
        mid_ms = int(round(mid_start * 1000))
        a_chain = (
            f"[4:a]asplit=2[va_main][va_sc];"
            f"[5:a]volume=0.18[ba_raw];"
            f"[ba_raw][va_sc]sidechaincompress=threshold=0.025:ratio=6:attack=25:release=280[ba_duck];"
            f"[6:a]volume=0.22,adelay=20|20[sfx1];"
            f"[7:a]volume=0.20,adelay={mid_ms}|{mid_ms}[sfx2];"
            f"[va_main][ba_duck][sfx1][sfx2]amix=inputs=4:duration=first:normalize=0,alimiter=limit=0.92[a_out]"
        )
        sfx_inputs = ["-i", str(sfx_path), "-i", str(sfx_path)]
    else:
        a_chain = (
            f"[4:a]asplit=2[va_main][va_sc];"
            f"[5:a]volume=0.18[ba_raw];"
            f"[ba_raw][va_sc]sidechaincompress=threshold=0.025:ratio=6:attack=25:release=280[ba_duck];"
            f"[va_main][ba_duck]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.92[a_out]"
        )
        sfx_inputs = []

    filter_complex = v_chain + a_chain

    is_ci = os.getenv("GITHUB_ACTIONS") == "true" or os.getenv("CI") == "true"
    v_codec = ["-c:v", "libx264", "-preset", "veryfast" if is_ci else "fast", "-crf", "17"]

    subprocess.run([
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-i", str(badge_png),
        "-i", str(hook_png),
        "-i", str(mid_png),
        "-i", str(voice_wav),
        "-i", str(bed_wav),
        *sfx_inputs,
        "-filter_complex", filter_complex,
        "-map", "[v_out]", "-map", "[a_out]",
        "-t", f"{total_dur:.3f}", "-shortest",
        *v_codec, "-pix_fmt", "yuv420p", "-r", "60",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
        str(out_mp4),
    ], check=True, cwd=str(BASE_DIR), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    sz = out_mp4.stat().st_size / (1024 * 1024)
    Messenger.success(f"🎉 MICRO-DOC V4 60FPS LISTO: {out_mp4.name} ({sz:.1f} MB, {total_dur:.2f}s) en {time.time()-t0:.1f}s")
    return out_mp4


def _extract_thumbnail(mp4_path: Path, out_jpg: Path) -> bool:
    try:
        subprocess.run([
            "ffmpeg", "-y", "-ss", "0.6", "-i", str(mp4_path),
            "-frames:v", "1", "-q:v", "2", str(out_jpg),
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return out_jpg.exists() and out_jpg.stat().st_size > 10_000
    except Exception:
        return False


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Viral Micro-Documentary Engine V3 (High-RPM & Live Anti-Spam)")
    parser.add_argument("--single", action="store_true", help="Generate & optionally upload 1 fresh micro-documentary")
    parser.add_argument("--upload", action="store_true", help="Publish to Facebook Reels")
    parser.add_argument("--episode-id", type=str, default="", help="Force specific episode ID from catalog")
    parser.add_argument("--force", action="store_true", help="Force re-render and bypass cadence guard")
    args = parser.parse_args()

    page_id = os.getenv("FACEBOOK_PAGE_ID", "").strip()
    fb_token = os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN", "").strip()

    # 0. Live Facebook API Guard (prevents duplicates & spam bursts)
    can_proceed, live_fb_titles = fetch_live_fb_guard(page_id, fb_token, force=args.force)
    if args.upload and not can_proceed:
        sys.exit(0)

    # 1. Check priority pre-rendered override (for FilmCraft/manual queued reels)
    if args.single and not args.episode_id and QUEUE_FILE.exists():
        try:
            q_data = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
            pre_item = q_data.get("pre_rendered_video")
            if isinstance(pre_item, dict) and pre_item.get("file_path"):
                pre_path = BASE_DIR / pre_item["file_path"]
                if pre_path.exists():
                    pre_title = _clean_title(pre_item.get("title", ""))
                    pre_desc = pre_item.get("description", "").strip()
                    Messenger.info(f"🎯 [QUEUE PRIORITY] Video pre-renderizado encontrado: {pre_path.name}")
                    if args.upload:
                        fb = FacebookTool(page_id=page_id, access_token=fb_token)
                        res_id = fb.upload_reel(file_path=pre_path, title=pre_title, description=pre_desc)
                        thumb_jpg = pre_path.with_suffix(".thumb.jpg")
                        if _extract_thumbnail(pre_path, thumb_jpg):
                            fb.set_video_thumbnail(res_id, thumb_jpg)
                            thumb_jpg.unlink(missing_ok=True)
                        Messenger.success(f"🎉 Video prioritario publicado! Video ID: {res_id}")
                        today = datetime.date.today().isoformat()
                        with open(HISTORY_FILE, "a", encoding="utf-8") as hf:
                            hf.write(f"{today},video,{pre_title.replace(',', ' - ')}\n")
                        q_data["pre_rendered_video"] = None
                        q_data["last_executed"] = pre_title
                        q_data["executed_at"] = datetime.datetime.now().isoformat()
                        QUEUE_FILE.write_text(json.dumps(q_data, indent=2, ensure_ascii=False), encoding="utf-8")
                    return
        except Exception as e:
            Messenger.error(f"Error procesando cola prioritaria: {e}")
            sys.exit(1)

    catalog = json.loads(CATALOG_FILE.read_text(encoding="utf-8")) if CATALOG_FILE.exists() else []
    counts, _, local_titles = load_posted_history()

    # Merge local CSV titles and live FB API titles
    all_past_titles = list(dict.fromkeys(local_titles + live_fb_titles))
    clean_past = TopicValidator.clean_past_titles(all_past_titles)
    for t in all_past_titles:
        nt = _norm_title(t)
        if nt:
            counts[nt] = counts.get(nt, 0) + 1

    target_ep = None
    if args.episode_id:
        target_ep = next((e for e in catalog if e["id"] == args.episode_id), None)

    if not target_ep:
        for ep in catalog:
            ep_title = _clean_title(ep.get("title", ""))
            if counts.get(_norm_title(ep_title), 0) == 0:
                is_dup, _, _ = TopicValidator.is_duplicate(ep_title, clean_past)
                if not is_dup and len(ep.get("beats", [])) >= 10:
                    ep["title"] = ep_title
                    target_ep = ep
                    break

    if not target_ep:
        Messenger.info("✨ Generando nuevo guión High-RPM (48-57s) con Gemini...")
        fresh = generate_micro_doc_episode(catalog, all_past_titles)
        if fresh:
            catalog.append(fresh)
            CATALOG_FILE.write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8")
            target_ep = fresh
            Messenger.success(f"🆕 Nuevo guión generado: {fresh['id']} — {fresh['title']}")

    if not target_ep:
        Messenger.error("❌ No se pudo generar ningún episodio nuevo único (se prohíbe re-subir duplicados).")
        sys.exit(1)

    master_mp4 = produce_micro_doc(target_ep, force=args.force)

    if args.upload and master_mp4.exists():
        fb = FacebookTool(page_id=page_id, access_token=fb_token)
        clean_t = _clean_title(target_ep["title"])
        res_id = fb.upload_reel(file_path=master_mp4, title=clean_t, description=target_ep.get("description", ""))
        thumb_jpg = master_mp4.with_suffix(".thumb.jpg")
        if _extract_thumbnail(master_mp4, thumb_jpg):
            fb.set_video_thumbnail(res_id, thumb_jpg)
            thumb_jpg.unlink(missing_ok=True)
        Messenger.success(f"🎉 Reel V3 publicado en Facebook! Video ID: {res_id}")
        today = datetime.date.today().isoformat()
        with open(HISTORY_FILE, "a", encoding="utf-8") as hf:
            hf.write(f"{today},video,{clean_t.replace(',', ' - ')}\n")


if __name__ == "__main__":
    main()
