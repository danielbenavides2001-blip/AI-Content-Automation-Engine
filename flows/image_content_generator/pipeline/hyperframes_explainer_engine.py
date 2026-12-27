import asyncio
import datetime
import html
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[3]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

load_dotenv(BASE_DIR / ".env")

from tools.common.messenger import Messenger
from tools.common.topic_validator import TopicValidator
from tools.social_media.facebook import FacebookTool
from flows.image_content_generator.hyperframes_components.scene_builder import (
    PROCEDURAL_COMPONENTS,
    build_component_hyperframes_project,
    load_svg_manifest,
)
from flows.image_content_generator.hyperframes_components.world_atlas import (
    LANDMARK_CATALOG,
    load_countries_compact,
)
from flows.image_content_generator.hyperframes_components.atelier_canvas_engine import (
    ATELIER_ARCHETYPES,
    build_atelier_canvas_project,
    generate_atelier_canvas_episode,
)

HF_PROJECT_DIR = BASE_DIR / "flows" / "image_content_generator" / "hyperframes_project"
CATALOG_FILE = BASE_DIR / "flows" / "image_content_generator" / "pipeline" / "hyperframes_explainer_catalog.json"
HISTORY_FILE = BASE_DIR / "flows" / "image_content_generator" / "out_short" / "automated_posts_history.csv"
BG_MUSIC_DIR = BASE_DIR / "flows" / "image_content_generator" / "resources" / "bg_music"
SFX_SWOOSH = BASE_DIR / "flows" / "image_content_generator" / "resources" / "sfx" / "swoosh.mp3"
FONTS_DIR = BASE_DIR / "flows" / "curiosity_image_generator" / "resources" / "fonts"

if os.getenv("GITHUB_ACTIONS") == "true" or os.getenv("CI") == "true":
    OUT_DIR = BASE_DIR / "flows" / "image_content_generator" / "out_short" / "pre_rendered"
else:
    OUT_DIR = Path(r"C:\Users\Vanes\Downloads\Videos_Explainer_HyperFrames")
OUT_DIR.mkdir(parents=True, exist_ok=True)

MOOD_PALETTES = {
    "sleep_night": ("#1b1d36", "#373256", "#8b93f8"),
    "cold_blue": ("#0d2842", "#1c547e", "#67d4ff"),
    "skin_warm": ("#4a2f24", "#9e6b52", "#f6c19e"),
    "medical_red": ("#40151d", "#872a3a", "#ff6b81"),
    "sun_gold": ("#0f3868", "#d48b35", "#ffd166"),
    "tech_navy": ("#0b162c", "#1c315e", "#38bdf8"),
    "science_teal": ("#0e2d33", "#1b6b6e", "#5eead4"),
    "finance_emerald": ("#0d291e", "#1b5e42", "#4ade80"),
}

EXPLAINER_PILLARS = [
    ("cuerpo_salud_cotidiana", "Biología y salud del cuerpo humano explicada visualmente (sueño, piel, ojos, corazón, pulmones, estómago, riñones, dientes, músculos, circulación, nervios)"),
    ("psicologia_cerebro", "Cómo actúa tu cerebro y sistema nervioso en situaciones cotidianas (estrés, cafeína, azúcar, memoria, reflejos, dopamina, fatiga visual)"),
    ("nutricion_metabolismo", "Qué ocurre dentro de tus órganos con alimentos y hábitos diarios (azúcar, café, hidratación, hígado, digestión, mitocondrias y energía celular)"),
    ("microbiologia_defensas", "Sistema inmune, virus, bacterias, alergias e inflamación celular explicados de forma visual paso a paso"),
    ("geografia_naturaleza", "Fenómenos asombrosos del planeta, ríos, océanos, fosas marinas, volcanes, montañas y geografía extrema explicados paso a paso"),
    ("historia_espacio_ingenieria", "Hazañas históricas de navegación, espacio, ingeniería imposible y física cotidiana explicadas visualmente"),
]

STORY_WORLD_PILLARS = [
    ("geografia_naturaleza", "Maravillas geográficas, océanos, ríos gigantes, fosas abisales, placas tectónicas y fenómenos extremos del planeta"),
    ("historia_espacio_ingenieria", "Exploraciones históricas por mar, misiones espaciales, ingeniería extrema, gravedad y misterios del universo"),
    ("cuerpo_salud_cotidiana", "Procesos sorprendentes de escala física, naturaleza extrema, animales o ciencia cotidiana contados como documental visual"),
]


def _resolve_hyperframes_cmd() -> list[str]:
    plugin_cli = Path(r"C:\Users\Vanes\.gemini\config\skills\hyperframes\scripts\plugin-cli.mjs")
    if plugin_cli.exists():
        return ["node", str(plugin_cli)]
    hf_bin = shutil.which("hyperframes.cmd") or shutil.which("hyperframes")
    if hf_bin:
        return [hf_bin]
    return ["npx", "--yes", "hyperframes@0.10.46"]


def _probe_duration(path: Path) -> float:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(res.stdout.strip())


def _clean_title(title: str) -> str:
    t = re.sub(r"\[[^\]]*\]", "", title or "")
    return re.sub(r"\s+", " ", t).strip()


def _fetch_page_top_performers(limit: int = 20) -> list[str]:
    """Queries recent Facebook Page videos to identify the top-performing viral hooks."""
    pid = os.getenv("FACEBOOK_PAGE_ID", "").strip()
    tok = os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN", "").strip()
    if not pid or not tok:
        return []
    try:
        import requests
        r = requests.get(
            f"https://graph.facebook.com/v21.0/{pid}/videos",
            params={
                "fields": "title,views,likes.summary(true),comments.summary(true),length",
                "limit": limit,
                "access_token": tok,
            },
            timeout=6,
        )
        if r.status_code != 200:
            return []
        rows = r.json().get("data") or []
        scored: list[tuple[int, str]] = []
        for v in rows:
            ttl = _clean_title(v.get("title") or "")
            if not ttl:
                continue
            views = int(v.get("views") or 0)
            likes = int(v.get("likes", {}).get("summary", {}).get("total_count", 0))
            coms = int(v.get("comments", {}).get("summary", {}).get("total_count", 0))
            if views < 20:
                continue
            score = views + likes * 25 + coms * 60
            scored.append((score, f"{ttl} ({views} vistas, {likes} likes)"))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in scored[:4]]
    except Exception:
        return []


def _select_viral_concept(style: str, past_titles: list[str], top_examples: list[str]) -> tuple[str, str, str]:
    """Uses Gemini to brainstorm 5 candidates, score virality/retention, and pick the #1 unrepeated concept."""
    api_keys = [k.strip() for k in (os.getenv("GEMINI_API_KEY", ""), os.getenv("GEMINI_API_KEY_2", ""), os.getenv("GEMINI_API_KEY_3", "")) if k.strip()]
    if not api_keys:
        return "", "", ""
    try:
        from google import genai
        from google.genai import types
    except Exception:
        return "", "", ""

    clean_past = TopicValidator.clean_past_titles(past_titles)
    recent_str = "\n".join(f"- {t}" for t in clean_past[-55:]) or "- Ninguno"
    winners_str = "\n".join(f"- {t}" for t in top_examples) if top_examples else "- Sin histórico previo"

    if style == "world_atlas":
        archetypes = (
            "1. Rankings globales sorprendentes de países (Los 7 u 8 países más ricos / más seguros / con más multimillonarios / donde es más barato vivir / más difíciles de invadir / con fronteras absurdas)\n"
            "2. Comparativas de escala entre países pequeños y gigantes (cómo un país diminuto supera a potencias en riqueza, turismo, territorio o recursos)\n"
            "3. Misterios geográficos nacionales (por qué nadie vive en el 80% de este país, el país con más islas o zonas horarias del mundo)"
        )
    elif style == "story_world":
        archetypes = (
            "1. Experimentos mentales extremos ('Qué pasaría si la Tierra se detuviera 1 segundo', 'Qué pasaría si se secara todo el océano')\n"
            "2. Récords planetarios o espaciales con escala visual chocante (el lugar más profundo del mar, la montaña más alta bajo el agua, el objeto más veloz creado por el humano)\n"
            "3. Hazañas de ingeniería imposible o historia oculta verificable con cifras impactantes"
        )
    else:
        archetypes = (
            "1. Misterios cotidianos del cuerpo humano que todos han sentido ('Por qué sientes que te caes al dormir', 'Por qué el hipo no para', 'Qué hace el estrés a tu estómago')\n"
            "2. Efectos ocultos en 60 segundos de hábitos diarios (luz azul de noche, falta de agua, azúcar en sangre, postura al dormir, café en ayunas)\n"
            "3. Mecanismos extremos de defensa del cuerpo y cerebro (memoria falsa, adrenalina sobrehumana, regeneración del hígado, microbiota)"
        )

    prompt = f"""Eres el Director de Crecimiento Viral (algoritmo de Facebook Reels en español) para una página educativa monetizada.
Estilo visual que toca hoy: "{style}".

EJEMPLOS REALES QUE MEJOR FUNCIONARON EN ESTA PÁGINA:
{winners_str}

TEMAS PROHIBIDOS (ya publicados o muy parecidos):
{recent_str}

ARQUETIPOS VIRALES PARA "{style}":
{archetypes}

TAREA:
1. Propón 5 ideas concretas NUEVAS y 100% distintas a los temas prohibidos.
2. Evalúa cada una de 1 a 10 en:
   - curiosity_gap (¿detiene el scroll en los primeros 2 segundos?)
   - debate_potential (¿hace que la gente comente su país, experiencia u opinión?)
   - visual_clarity (¿se puede mostrar literalmente con mapas/monumentos o diagramas paso a paso?)
3. Elige la ganadora absoluta (#1) y redacta un primer comentario corto para fijar/encender el debate.

Devuelve ÚNICAMENTE JSON válido:
{{
  "winner_topic": "Tema específico completo de la idea ganadora con enfoque viral",
  "hook_3s": "Gancho inicial de impacto (máximo 13 palabras, directo al choque o paradoja, sin saludos)",
  "first_comment": "Pregunta corta directa para encender comentarios en Facebook (máximo 18 palabras con 1-2 emojis)"
}}"""

    for key in api_keys:
        for model_name in ("gemini-3-flash-preview", "gemini-3.1-flash-lite-preview", "gemini-2.5-flash"):
            try:
                client = genai.Client(api_key=key)
                resp = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.85),
                )
                raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", (resp.text or "").strip(), flags=re.S)
                data = json.loads(raw)
                topic = _clean_title(str(data.get("winner_topic") or ""))
                hook = _clean_title(str(data.get("hook_3s") or ""))
                cmt = str(data.get("first_comment") or "").strip()
                if topic:
                    Messenger.info(f"🎯 Director Viral ({style}): {topic}")
                    return topic, hook, cmt
            except Exception:
                continue
    return "", "", ""


def _sanitize_svg_fragment(frag: str) -> str:
    if not frag or not isinstance(frag, str):
        return ""
    s = frag.strip()
    # Strip markdown fences or outer <svg> wrappers if Gemini emitted them
    s = re.sub(r"^```(?:svg|xml|html)?\s*|\s*```$", "", s, flags=re.S)
    s = re.sub(r"</?svg[^>]*>", "", s, flags=re.I)
    # Remove unsafe tags, SMIL animations, or inline event handlers
    s = re.sub(r"<(script|foreignObject|iframe|object|embed|animate|animateTransform|set)[^>]*>.*?</\1>", "", s, flags=re.I | re.S)
    s = re.sub(r"<(animate|animateTransform|set)[^>]*/?>", "", s, flags=re.I)
    s = re.sub(r"\son[a-z]+\s*=\s*(['\"]).*?\1", "", s, flags=re.I | re.S)
    s = re.sub(r"https?://[^\s'\")>]+", "", s, flags=re.I)
    return s.strip()


def _fallback_rich_svg(title_hint: str, accent: str) -> tuple[str, str, str, str]:
    """Clean procedural fallback only if an SVG fragment fails validation."""
    bg = f'<circle cx="450" cy="450" r="320" fill="{accent}" opacity="0.10"/><circle cx="450" cy="450" r="220" fill="none" stroke="{accent}" stroke-width="2" stroke-dasharray="10 14" opacity="0.35"/>'
    hero = (
        f'<defs><radialGradient id="fbGlow" cx="38%" cy="32%" r="65%"><stop offset="0%" stop-color="#ffffff" stop-opacity="0.9"/><stop offset="55%" stop-color="{accent}" stop-opacity="0.95"/><stop offset="100%" stop-color="#0f172a" stop-opacity="0.95"/></radialGradient></defs>'
        f'<ellipse cx="450" cy="690" rx="180" ry="28" fill="#000000" opacity="0.32"/>'
        f'<circle cx="450" cy="440" r="190" fill="url(#fbGlow)" stroke="#ffffff" stroke-opacity="0.35" stroke-width="6"/>'
        f'<ellipse cx="385" cy="370" rx="52" ry="26" transform="rotate(-25 385 370)" fill="#ffffff" opacity="0.38"/>'
    )
    d1 = f'<path d="M 320 440 Q 450 350 580 440 Q 450 530 320 440 Z" fill="none" stroke="#ffffff" stroke-width="7" stroke-linecap="round" opacity="0.85"/>'
    d2 = f'<circle cx="450" cy="440" r="34" fill="#ffffff" opacity="0.92"/>'
    return bg, hero, d1, d2


def _build_svg_batch(scenes: list[dict], ep_title: str, api_keys: list[str]) -> bool:
    """Dedicated 2nd-pass Senior Vector Illustrator prompt so every scene gets rich curved SVG paths, gradients & specular shading."""
    from google import genai
    from google.genai import types
    from concurrent.futures import ThreadPoolExecutor

    def _illustrate_chunk(chunk_items: list[tuple[int, dict]]) -> dict[int, dict]:
        brief_lines = []
        for idx, sc in chunk_items:
            brief_lines.append(
                f'Scene {idx}: narration="{sc["narration"]}" | mood="{sc.get("mood","science_teal")}" | '
                f'visual_concept="{sc.get("visual_brief", sc["narration"])}" | label="{sc.get("label","")}"'
            )
        chunk_prompt = f"""Eres un ilustrador vectorial 2D de élite (estilo Kurzgesagt / Vox / animación médica vertical).
Dibuja ilustraciones SVG RICAS, DETALLADAS Y RECONOCIBLES dentro de `viewBox="0 0 900 900"` para cada escena de: "{ep_title}".

REFERENCIA DE CALIDAD ESPERADA (NUNCA dibujes solo 2 rectángulos o círculos planos):
- Para un ojo: párpados con curvas Bézier `<path d="M180,450 C310,300 590,300 720,450 ..."/>`, iris radial con `<radialGradient>`, líneas finas de textura radial en el iris, brillo blanco especular, ceja y pestañas individuales en `<path>`.
- Para un cerebro / neurona / moléculas: lóbulos con pliegues `<path>`, receptores en forma de copa/llave encajando, gradientes cálidos/fríos y sombreado suave.
- Para una taza / frasco / botella: cuerpo con `<linearGradient>` cilíndrico (luz lateral + sombra), reflejo vertical translúcido, elipse de sombra debajo en el piso, vapor con curvas suaves `<path>`.

REGLAS TÉCNICAS ESTRICTAS DEL SVG:
1. Cada escena DEBE usar prefijo único `s{{idx}}_` en todos los `<linearGradient id="s{{idx}}_...">` y `<radialGradient id="s{{idx}}_...">` para que no colisionen.
2. En `svg_bg`: PROHIBIDO poner un `<rect>` opaco que corte el fondo como una caja cuadrada. Usa solo halos translúcidos, arcos orgánicos, cortes anatómicos curvos que salgan suavemente, o líneas sutiles (`opacity <= 0.35`).
3. En `svg_hero`: mínimo **10 a 22 elementos SVG detallados** (`<path>`, `<ellipse>`, `<circle>`, `<rect rx="...">`) con gradientes, reflejos especulares, trazos redondeados (`stroke-linecap="round"`) y sombra suave debajo del objeto principal, bien centrado en `(450, 450)` ocupando aprox. `x=150..750, y=150..750`.
4. En `svg_detail_1` y `svg_detail_2`: elementos dinámicos que ilustran la acción descrita (moléculas encajando, rayos, flechas curvas elegantes, ondas, vapor, reloj marcando horas), nunca cuadros genéricos.
5. Cero `<script>`, cero URLs externas, cero texto largo dentro del SVG (máximo etiquetas breves de 1 palabra en envases como `CAFÉ` o `FPS 50` si aplica).

Escenas a ilustrar:
{chr(10).join(brief_lines)}

Devuelve ÚNICAMENTE un JSON válido con formato:
{{
  "art": [
    {{
      "scene_index": 0,
      "svg_bg": "<g>...</g>",
      "svg_hero": "<defs>...</defs><g>...</g>",
      "svg_detail_1": "<g>...</g>",
      "svg_detail_2": "<g>...</g>"
    }}
  ]
}}"""
        for key in api_keys:
            for model_name in ("gemini-3-flash-preview", "gemini-3.1-flash-lite-preview", "gemini-2.5-flash"):
                try:
                    client = genai.Client(api_key=key)
                    resp = client.models.generate_content(
                        model=model_name,
                        contents=chunk_prompt,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            temperature=0.72,
                        ),
                    )
                    raw = (resp.text or "").strip()
                    if raw.startswith("```"):
                        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.S)
                    parsed = json.loads(raw)
                    out: dict[int, dict] = {}
                    for item in parsed.get("art", []):
                        si = int(item.get("scene_index", -1))
                        if si >= 0 and _sanitize_svg_fragment(item.get("svg_hero", "")):
                            out[si] = item
                    if len(out) == len(chunk_items):
                        return out
                except Exception as e:
                    Messenger.warning(f"SVG illustrator ({model_name}) reintento: {e}")
        return {}

    indexed = list(enumerate(scenes))
    chunks = [indexed[i:i+3] for i in range(0, len(indexed), 3)]
    merged: dict[int, dict] = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for res in pool.map(_illustrate_chunk, chunks):
            merged.update(res)

    for idx, sc in enumerate(scenes):
        art = merged.get(idx)
        if art:
            sc["svg_bg"] = art.get("svg_bg", "")
            sc["svg_hero"] = art.get("svg_hero", "")
            sc["svg_detail_1"] = art.get("svg_detail_1", "")
            sc["svg_detail_2"] = art.get("svg_detail_2", "")
    return len(merged) >= max(1, len(scenes) // 2)


def _load_recent_visuals() -> tuple[list[str], list[str]]:
    if not CATALOG_FILE.exists():
        return [], []
    try:
        cat = json.loads(CATALOG_FILE.read_text(encoding="utf-8"))
    except Exception:
        return [], []
    recent_procs: list[str] = []
    recent_assets: list[str] = []
    for ep in cat[-2:]:
        for sc in ep.get("scenes", []):
            c = str(sc.get("component") or "").strip()
            a = str(sc.get("asset_id") or "").strip()
            if c and c != "svg_asset_stage" and c not in recent_procs:
                recent_procs.append(c)
            if a and a not in recent_assets:
                recent_assets.append(a)
    return recent_procs, recent_assets


def generate_explainer_episode(past_titles: list[str], topic_hint: str = "") -> Optional[dict]:
    """Component-driven Gemini script & visual director using 56 curated SVGs + 17 procedural scenes with anti-repetition."""
    api_keys = [k.strip() for k in (os.getenv("GEMINI_API_KEY", ""), os.getenv("GEMINI_API_KEY_2", ""), os.getenv("GEMINI_API_KEY_3", "")) if k.strip()]
    if not api_keys:
        return None
    try:
        from google import genai
        from google.genai import types
    except Exception as e:
        Messenger.warning(f"google-genai no disponible: {e}")
        return None

    manifest = load_svg_manifest()
    recent_procs, recent_assets = _load_recent_visuals()
    fresh_procs = {k: v for k, v in PROCEDURAL_COMPONENTS.items() if k not in recent_procs} or PROCEDURAL_COMPONENTS
    proc_list = "\n".join(f'  - "{k}": {v}' for k, v in fresh_procs.items())
    asset_list = "\n".join(f'  - "{k}": {v["description"]}' for k, v in manifest.items())

    pillar_code, pillar_desc = random.choice(EXPLAINER_PILLARS)
    clean_past = TopicValidator.clean_past_titles(past_titles)
    recent_str = "\n".join(f"- {t}" for t in clean_past[-55:]) or "- Ninguno"
    topic_directive = f"TEMA OBLIGATORIO SOLICITADO: {topic_hint}" if topic_hint else f"Pilar temático de hoy: {pillar_desc} (prioriza órganos concretos, procesos celulares o hábitos cotidianos — NUNCA repitas temas recientes)."

    avoid_procs_str = ", ".join(recent_procs) if recent_procs else "ninguno"
    avoid_assets_str = ", ".join(recent_assets[:14]) if recent_assets else "ninguno"

    prompt = f"""Eres el guionista y director visual de una cuenta viral educativa en español (estilo animación 2D anatómica/científica vertical 9:16 de altísima retención).
Tu especialidad: **LO QUE SE NARRA SE MUESTRA** usando ilustraciones SVG médicas/científicas reales y escenas animadas variadas.

{topic_directive}

PROHIBIDO repetir o parecerse a estos temas recientes:
{recent_str}

ANTI-REPETICIÓN VISUAL OBLIGATORIA (para que cada video luzca completamente distinto):
- NO uses estos componentes procedurales recientes: [{avoid_procs_str}]
- EVITA repetir estas ilustraciones SVG recientes: [{avoid_assets_str}]
- NUNCA repitas el mismo componente procedural ni el mismo `asset_id` dos veces dentro de este video.

COMPONENTES PROCEDURALES FRESCOS DISPONIBLES (usa máximo 2 o 3 en todo el video):
{proc_list}

ILUSTRACIONES SVG DISPONIBLES PARA `component: "svg_asset_stage"` (usa 6 a 8 distintas con su `asset_id` exacto):
{asset_list}

Devuelve ÚNICAMENTE un JSON válido con esta estructura exacta:
{{
  "title": "Pregunta o gancho viral directo (máximo 70 caracteres, 1-2 emojis al final)",
  "description": "Explicación breve en 2 líneas + pregunta directa para debate en comentarios + 5 hashtags relevantes incluyendo #enigmaiq",
  "first_comment": "Pregunta corta polarizante o participativa para que la audiencia responda en comentarios (1-2 emojis)",
  "hook_badge": "PALABRA CLAVE CORTA (2-3 PALABRAS)",
  "mode": "components",
  "scenes": [
    {{
      "narration": "Frase hablada natural en español neutro (14 a 20 palabras). Escena 1 abre en <3s con paradoja/choque sin rodeos; escena 5 abre un bucle de misterio; escena 10 cierra con pregunta directa al espectador.",
      "mood": "sleep_night | cold_blue | skin_warm | medical_red | sun_gold | tech_navy | science_teal | finance_emerald",
      "label": "PÍLDORA INFERIOR EN MAYÚSCULAS (1 a 3 palabras, ej: 'RED NERVIOSA', '75% CULTIVOS', 'SIN OXÍGENO')",
      "highlight": ["PALABRA1", "PALABRA2"],
      "component": "svg_asset_stage O uno de los componentes procedurales frescos",
      "asset_id": "solo si component es svg_asset_stage, un asset_id exacto de la lista; si no, ''",
      "stage_style": "spotlight | hud_radar | glass_card | orbit_ring",
      "fx": "pulse_ring | energy_sparks | scanner_beam | warning_slash",
      "params": {{
        "stat_value": "ej. 75% o ×10 o 2–5",
        "container_label": "ej. CAFÉ o AZÚCAR (máx 8 letras)",
        "weight_label": "ej. PRESIÓN (máx 8 letras)",
        "left_label": "ej. ANTES (máx 8 letras)",
        "right_label": "ej. DESPUÉS (máx 8 letras)",
        "warning_slash": false
      }}
    }}
  ]
}}

REGLAS ESTRICTAS:
1. Exactamente **10 escenas** (~165 a 195 palabras totales -> duración ideal entre **62 y 72 segundos** para máxima retención en Facebook Reels).
2. Regla de oro de variedad: usa **5 a 7 escenas `svg_asset_stage`** con ilustraciones SVG distintas y variadas entre `spotlight`, `hud_radar`, `glass_card` y `orbit_ring`, **1 a 2 escenas 3D WebGL reales (`threejs_dna_helix`, `threejs_neuron_synapse`, `threejs_cell_membrane` o `threejs_blood_tunnel`)** cuando aporten impacto visual real, y **1 a 2 escenas procedurales 2D** frescas (`split_compare`, `timeline_steps`, `cellular_swarm`, `wave_spectrum`, `zoom_anatomy_lens`, etc.).
3. En `highlight`, pon 1 a 3 palabras exactas QUE APAREZCAN dentro de `narration` de esa misma escena (en MAYÚSCULAS) para encuadrarlas con el recuadro azul estilo referente.
4. Escribe los números en palabras dentro de `narration` (ej. "setenta y cinco", "dos horas") para pronunciación neural natural; en `label` y `params.stat_value` sí usa dígitos cortos (`75%`, `2–5`).
"""

    valid_procs = set(PROCEDURAL_COMPONENTS.keys())
    valid_assets = set(manifest.keys())
    fallback_pool = [k for k in valid_assets if k not in recent_assets] or list(valid_assets)

    def _pick_semantic_asset(sc_obj: dict, used_assets: set[str]) -> str:
        text = f"{sc_obj.get('narration', '')} {sc_obj.get('label', '')}".lower()
        rules = [
            (("bacteria", "microbio", "germen"), "bacterium"),
            (("virus", "patógeno", "infección", "contagio"), "virus_particle"),
            (("macrófago", "fagocit", "devor"), "macrophage_cell"),
            (("anticuerpo", "defensa", "protección"), "antibodies_shield"),
            (("linfocito", "glóbulo blanco", "leucocito"), "lymphocyte_cell"),
            (("sangre", "circulación", "arteria", "glóbulo"), "blood_flow"),
            (("fiebre", "calor", "temperatura", "grados", "termómetro"), "thermometer"),
            (("ojo", "pupila", "retina", "vista", "luz"), "eye_crosssection"),
            (("cerebro", "neurona", "hipotálamo", "dopamina", "sinapsis", "memoria"), "brain_detailed"),
            (("corazón", "latido", "pulso", "presión arterial"), "heart_chambers"),
            (("pulmón", "respir", "oxígeno", "aire"), "lung"),
            (("estómago", "digestión", "ácido", "tripa"), "stomach"),
            (("hígado", "metabol"), "liver"),
            (("riñón", "orina", "agua", "vejiga"), "kidney"),
            (("piel", "dermis", "poro", "sudor", "alerg"), "skin_layers"),
            (("diente", "esmalte", "molar", "boca"), "tooth"),
            (("oído", "sonido", "tímpano", "escuch"), "ear"),
            (("azúcar", "glucosa", "dulce", "insulina"), "hi_sugar"),
            (("sueño", "dorm", "fatiga", "cansan"), "hi_sleepy"),
            (("adn", "gen", "genét"), "hi_dna"),
            (("músculo", "fibra", "ejercicio"), "muscle_fiber"),
            (("mitocondria", "energía celular", "atp"), "mitochondria_cc0"),
            (("célula", "receptor", "canal", "proteína", "enzima"), "receptor_channel"),
            (("fruta", "vitamina", "limón", "naranja", "antioxidante"), "orange_fruit"),
            (("microscopio", "laboratorio", "estudio"), "microscope"),
        ]
        for kws, cand in rules:
            if cand in valid_assets and cand not in used_assets and any(kw in text for kw in kws):
                return cand
        for cand in fallback_pool:
            if cand not in used_assets:
                return cand
        for cand in valid_assets:
            if cand not in used_assets:
                return cand
        return fallback_pool[0] if fallback_pool else ""

    stage_styles = ("spotlight", "hud_radar", "glass_card", "orbit_ring")
    fresh_proc_pool = [p for p in ("split_compare", "cellular_swarm", "wave_spectrum", "timeline_steps", "zoom_anatomy_lens", "cylindrical_container", "price_curve_chart", "earth_orbit") if p not in recent_procs]
    if not fresh_proc_pool:
        fresh_proc_pool = ["split_compare", "cellular_swarm", "wave_spectrum", "timeline_steps", "zoom_anatomy_lens"]

    for key in api_keys:
        for model_name in ("gemini-3-flash-preview", "gemini-3.1-flash-lite-preview", "gemini-2.5-flash"):
            for attempt in range(1, 3):
                try:
                    client = genai.Client(api_key=key)
                    resp = client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            temperature=0.88,
                        ),
                    )
                    raw = (resp.text or "").strip()
                    if raw.startswith("```"):
                        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.S)
                    data = json.loads(raw)
                    scenes = data.get("scenes") or []
                    if not (isinstance(data, dict) and data.get("title") and 8 <= len(scenes) <= 12):
                        continue

                    used_procs: set[str] = set()
                    used_assets: set[str] = set()
                    recent_proc_carryover = 0
                    threejs_count = 0

                    for s_i, sc in enumerate(scenes):
                        comp = str(sc.get("component") or "").strip()
                        aid = str(sc.get("asset_id") or "").strip()

                        if comp == "svg_asset_stage":
                            if aid not in valid_assets or aid in used_assets:
                                aid = _pick_semantic_asset(sc, used_assets)
                            sc["asset_id"] = aid
                            used_assets.add(aid)
                        elif comp in valid_procs:
                            is_threejs = comp.startswith("threejs_")
                            is_repeat_same_vid = comp in used_procs
                            is_repeat_recent = comp in recent_procs
                            if is_repeat_same_vid or (is_threejs and threejs_count >= 2) or (is_repeat_recent and recent_proc_carryover >= 1):
                                # Swap over-repeated procedural component to a matching SVG or unused fresh procedural
                                sem_aid = _pick_semantic_asset(sc, used_assets)
                                avail_fresh = [p for p in fresh_proc_pool if p not in used_procs]
                                if avail_fresh and len(used_procs) < 3 and s_i % 3 == 1:
                                    comp = avail_fresh[0]
                                    sc["component"] = comp
                                    sc["asset_id"] = ""
                                    used_procs.add(comp)
                                else:
                                    sc["component"] = "svg_asset_stage"
                                    sc["asset_id"] = sem_aid
                                    used_assets.add(sem_aid)
                            else:
                                if is_threejs:
                                    threejs_count += 1
                                if is_repeat_recent:
                                    recent_proc_carryover += 1
                                used_procs.add(comp)
                        else:
                            sem_aid = _pick_semantic_asset(sc, used_assets)
                            sc["component"] = "svg_asset_stage"
                            sc["asset_id"] = sem_aid
                            used_assets.add(sem_aid)

                        if sc.get("stage_style") not in stage_styles:
                            sc["stage_style"] = stage_styles[s_i % len(stage_styles)]
                        if sc.get("fx") not in ("pulse_ring", "energy_sparks", "scanner_beam", "warning_slash"):
                            sc["fx"] = ("pulse_ring", "energy_sparks", "scanner_beam", "pulse_ring")[s_i % 4]

                    data["mode"] = "components"
                    data["title"] = _clean_title(data["title"])
                    data["pillar"] = pillar_code
                    data["id"] = f"HF_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_{pillar_code[:8]}"
                    return data
                except Exception as e:
                    Messenger.warning(f"Gemini ({model_name} intento {attempt}) falló: {e}")
    return None


def generate_story_world_episode(past_titles: list[str], topic_hint: str = "") -> Optional[dict]:
    """Generates a full-bleed 2D illustrated documentary episode (Story World mode) matching viral explainer Reels."""
    api_keys = [k.strip() for k in (os.getenv("GEMINI_API_KEY", ""), os.getenv("GEMINI_API_KEY_2", ""), os.getenv("GEMINI_API_KEY_3", "")) if k.strip()]
    if not api_keys:
        return None
    try:
        from google import genai
        from google.genai import types
    except Exception as e:
        Messenger.warning(f"google-genai no disponible: {e}")
        return None

    pillar_code, pillar_desc = random.choice(STORY_WORLD_PILLARS)
    clean_past = TopicValidator.clean_past_titles(past_titles)
    recent_str = "\n".join(f"- {t}" for t in clean_past[-55:]) or "- Ninguno"
    topic_directive = (
        f"TEMA OBLIGATORIO SOLICITADO: {topic_hint}"
        if topic_hint
        else f"Pilar documental de hoy: {pillar_desc} (elige un fenómeno real fascinante, cifras concretas memorables y NUNCA repitas temas recientes)."
    )

    valid_themes = {
        "ocean_day", "dusk_river", "topdown_coast_river",
        "continent_map", "deep_space_horizon", "cross_section_earth", "editorial_daylight",
    }
    valid_rigs = {
        "river_delta_plume", "bucket_dip_closeup", "ship_hoist_bucket",
        "continent_flow_and_mountains", "dusk_wave_surfer", "rocket_orbit_arc",
        "deep_dive_submersible", "scale_twin_compare", "custom_svg_scene",
    }
    valid_continents = {"south_america", "north_america", "africa", "europe", "world_globe"}

    prompt = f"""Eres el director y guionista de un documental corto viral en español (estilo animación vectorial 2D a pantalla completa, con datos en píldoras amarillas, mapas reales y acción literal en cada escena).

{topic_directive}

PROHIBIDO repetir o parecerse a estos temas recientes:
{recent_str}

CÓMO FUNCIONA EL MOTOR VISUAL "STORY WORLD" (1080x1920):
Cada escena cubre el 100% de la pantalla con un escenario vivo (`world_theme`) + acción animada (`prop_rig`) + widgets de datos (`callouts`) + ilustración SVG adicional (`custom_svg`) si necesitas un objeto específico:

- `world_theme` disponibles:
  * "ocean_day": cielo azul luminoso con nubes moviéndose y océano en la mitad inferior
  * "dusk_river": atardecer púrpura/naranja con luna llena reflejada y selva en silueta
  * "topdown_coast_river": vista aérea cenital de costa selvática verde + mar azul con cáusticas
  * "continent_map": mapa oceánico oscuro con curvas batimétricas para mostrar continentes y rutas
  * "deep_space_horizon": espacio estrellado + horizonte curvo de planeta azul brillante
  * "cross_section_earth": corte transversal por capas de profundidad (cielo/superficie -> abismo/subsuelo)
  * "editorial_daylight": fondo azul técnico limpio con cuadrícula animada y partículas

- `prop_rig` disponibles:
  * "river_delta_plume": ríos tributarios + gran desembocadura expandiendo una pluma hacia el mar
  * "bucket_dip_closeup": balde de madera con duelas y aros metálicos en primer plano sacando agua con gotas y cuerda tensa
  * "ship_hoist_bucket": carabela/barco histórico balanceándose en el mar con balde subiendo por cuerda y marinero
  * "continent_flow_and_mountains": continente real (`params.continent`: south_america | north_america | africa | europe | world_globe) con cordillera animada (`params.show_mountains`) y ruta luminosa (`params.reverse_flow`)
  * "dusk_wave_surfer": ola gigante creciente con espuma y surfista stickman (`params.show_surfer`)
  * "rocket_orbit_arc": cohete o sonda viajando por órbita luminosa alrededor del planeta
  * "deep_dive_submersible": batiscafo/sonda científica bajando con foco de luz y sonar
  * "scale_twin_compare": columnas comparativas gigantes (`params.left_label`, `params.right_label`)
  * "custom_svg_scene": escena libre ilustrada mediante `custom_svg` (DEBES dibujar en `custom_svg` un grupo `<g>...</g>` rico de 8 a 18 elementos SVG en `x:120..960, y:520..1460` que represente literalmente la escena).

- `callouts`: lista de 0 a 2 rótulos integrados:
  * `{{"kind": "pill", "text": "60 km", "x": 680, "y": 950, "anchor_x": 450, "anchor_y": 890}}`
  * `{{"kind": "ruler", "text": "11 km", "x": 740, "y": 980, "height": 260}}`
  * `{{"kind": "counter", "start": 1, "end": 37, "unit": "min", "x": 540, "y": 1520}}`
  * `{{"kind": "map_tag", "text": "Pacífico", "x": 220, "y": 1180}}`

Devuelve ÚNICAMENTE un JSON válido:
{{
  "title": "Gancho curioso directo (máximo 70 caracteres, 1-2 emojis)",
  "description": "Explicación breve en 2 líneas + pregunta para comentarios + 5 hashtags incluyendo #enigmaiq",
  "first_comment": "Pregunta corta participativa para que la audiencia comente (1-2 emojis)",
  "mode": "components",
  "style": "story_world",
  "scenes": [
    {{
      "narration": "Frase hablada natural en español neutro (15 a 22 palabras). Escena 1 arranca en <3s con el dato más increíble; escena 4 crea intriga hacia el final; escena final cierra con pregunta potente.",
      "mood": "cold_blue | tech_navy | sun_gold | science_teal | sleep_night",
      "component": "story_world",
      "world_theme": "uno de los 7 temas",
      "prop_rig": "uno de los 8 prop_rig (combina prop_rig nativos cuando encajen con el tema y custom_svg_scene con dibujo rico cuando necesites algo específico)",
      "cloud_intro": true,
      "highlight": ["PALABRA1", "CIFRA"],
      "label": "PÍLDORA OPCIONAL BREVE",
      "params": {{
        "continent": "south_america",
        "show_mountains": true,
        "reverse_flow": true,
        "show_surfer": true,
        "left_label": "ANTES",
        "right_label": "DESPUÉS",
        "sail_symbol": "cross"
      }},
      "callouts": [
        {{"kind": "pill", "text": "60 km", "x": 680, "y": 950, "anchor_x": 450, "anchor_y": 890}}
      ],
      "custom_svg": "si prop_rig es custom_svg_scene (o para agregar un objeto focal extra), código SVG limpio <g>...</g> dentro de x=140..940 y=540..1420; si no, cadena vacía"
    }}
  ]
}}

REGLAS ESTRICTAS:
1. Exactamente **8 escenas** (~140 a 165 palabras totales -> duración ideal de **50 a 58 segundos**, ritmo ágil tipo Reel documental).
2. `cloud_intro` = `true` SOLO en la escena 0 (apertura entre nubes blancas); `false` en las escenas 1 a 7.
3. Coherencia visual absoluta: elige `world_theme` y `prop_rig` que correspondan **literalmente** a lo que dice `narration` en esa escena. Si el tema no es de ríos ni surfistas, usa `deep_space_horizon` + `rocket_orbit_arc`, `cross_section_earth` + `deep_dive_submersible`, `continent_map` + `continent_flow_and_mountains`, `scale_twin_compare`, o `custom_svg_scene` con SVG rico y detallado (mínimo 8 elementos `<path>/<circle>/<rect>` con gradientes y sombras).
4. En `highlight`, pon 1 a 2 palabras exactas que aparezcan en `narration` (para el recuadro azul editor).
5. Números en `narration` escritos en palabras ("sesenta kilómetros", "cuatro metros") para locución natural; en `callouts.text` sí usa cifras cortas ("60 km", "4 m", "1500").
"""

    for key in api_keys:
        for model_name in ("gemini-3-flash-preview", "gemini-3.1-flash-lite-preview", "gemini-2.5-flash"):
            for attempt in range(1, 3):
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
                    data = json.loads(raw)
                    scenes = data.get("scenes") or []
                    if not (isinstance(data, dict) and data.get("title") and 6 <= len(scenes) <= 10):
                        continue

                    for s_i, sc in enumerate(scenes):
                        sc["component"] = "story_world"
                        wt = str(sc.get("world_theme") or "").strip()
                        if wt not in valid_themes:
                            sc["world_theme"] = "editorial_daylight"
                        pr = str(sc.get("prop_rig") or "").strip()
                        if pr not in valid_rigs:
                            sc["prop_rig"] = "custom_svg_scene"
                        sc["cloud_intro"] = (s_i == 0)
                        params = sc.get("params") or {}
                        if params.get("continent") not in valid_continents:
                            params["continent"] = "world_globe"
                        sc["params"] = params
                        if not isinstance(sc.get("callouts"), list):
                            sc["callouts"] = []
                        if sc.get("custom_svg"):
                            sc["custom_svg"] = _sanitize_svg_fragment(str(sc["custom_svg"]))

                    data["mode"] = "components"
                    data["style"] = "story_world"
                    data["title"] = _clean_title(data["title"])
                    data["pillar"] = pillar_code
                    data["id"] = f"HF_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_{pillar_code[:8]}"
                    return data
                except Exception as e:
                    Messenger.warning(f"Gemini story_world ({model_name} intento {attempt}) falló: {e}")
    return None


def generate_world_atlas_episode(past_titles: list[str], topic_hint: str = "") -> Optional[dict]:
    """Generates a 3D World Atlas + Real Country Silhouettes & Landmarks documentary episode."""
    api_keys = [k.strip() for k in (os.getenv("GEMINI_API_KEY", ""), os.getenv("GEMINI_API_KEY_2", ""), os.getenv("GEMINI_API_KEY_3", "")) if k.strip()]
    if not api_keys:
        return None
    try:
        from google import genai
        from google.genai import types
    except Exception as e:
        Messenger.warning(f"google-genai no disponible: {e}")
        return None

    countries = load_countries_compact()
    clean_past = TopicValidator.clean_past_titles(past_titles)
    recent_str = "\n".join(f"- {t}" for t in clean_past[-55:]) or "- Ninguno"
    landmark_list = "\n".join(f'  - "{k}": {v}' for k, v in LANDMARK_CATALOG.items())

    topic_directive = (
        f"TEMA OBLIGATORIO SOLICITADO: {topic_hint}"
        if topic_hint
        else (
            "Elige un tema documental fascinante estilo ranking geográfico o comparativa mundial "
            "(ej: 'Los 8 países más...', 'Por qué estos países...', 'Los países con más...') que sea NUEVO y distinto a los recientes."
        )
    )

    prompt = f"""Eres el guionista y director de una cuenta documental viral de geografía y curiosidades del mundo en español (formato vertical 9:16 de alta retención, 90 a 125 segundos).
Tu sello visual: **Globo Terráqueo 3D real con siluetas geográficas exactas rellenas con la bandera de cada país + arcos de vuelo + escenas de monumentos icónicos identificables + barras comparativas 3D**.

{topic_directive}

PROHIBIDO repetir o parecerse a estos temas recientes:
{recent_str}

TIPOS DE ESCENA DISPONIBLES (`component`):
1. `"atlas_globe_arcs"`: Globo terráqueo 3D fotorrealista en el espacio con arcos luminosos y aviones convergiendo hacia `country_iso`. Ideal para la apertura (escena 1) y cierre.
2. `"atlas_country_focus"`: Cámara 3D vuela sobre la Tierra hasta el país `country_iso` (silueta geográfica REAL 50m + bandera real recortada en sus fronteras o `"gold_glow"`), mostrando `rank` ("8", "7"...) + `country_name` + `stat_value` + `stat_unit` (ej: "42.7" / "millones").
3. `"atlas_landmark_scene"`: Escena a pantalla completa con fotografía HD REAL en movimiento de un monumento o paisaje emblemático del país (`landmark` + `media_query` exacta en inglés para buscar la foto real del lugar) + bandera real al pie.
   Monumentos base disponibles en `landmark`:
{landmark_list}
4. `"atlas_bars_3d"`: Columnas comparativas 3D isométricas con banderas reales y cifras grandes (`bars`: 2 o 3 objetos `{{"country_iso":"US","label":"EE.UU.","value":37.9,"display":"37.9","color":"#38bdf8"}}`).

Devuelve ÚNICAMENTE un JSON válido:
{{
  "title": "Gancho curioso geográfico directo (máximo 72 caracteres, 1-2 emojis)",
  "description": "Descripción breve en 2 líneas + pregunta para debate + 5 hashtags incluyendo #Viajes #Curiosidades #enigmaiq",
  "first_comment": "Pregunta corta participativa (ej. ¿Desde qué país ves esto o cuál país agregarías? 👇)",
  "mode": "components",
  "style": "world_atlas",
  "scenes": [
    {{
      "narration": "Frase hablada natural en español neutro (14 a 22 palabras).",
      "mood": "tech_navy | cold_blue | sleep_night | sun_gold",
      "component": "atlas_globe_arcs | atlas_country_focus | atlas_landmark_scene | atlas_bars_3d",
      "country_iso": "Código ISO-2 real en mayúsculas (ej. JP, MX, CN, IT, TR, US, ES, FR, TV, BR, IN, CO, AR, EG)",
      "country_name": "Nombre del país en español (ej. JAPÓN)",
      "rank": "Número del puesto si aplica (ej. '8', '7') o cadena vacía ''",
      "stat_value": "Cifra destacada corta (ej. '42.7', '97', '102') o ''",
      "stat_unit": "Unidad corta (ej. 'millones', 'visitas') o ''",
      "highlight_mode": "flag | gold_glow",
      "zoom_level": "far | wide | country",
      "show_arcs": false,
      "landmark": "Uno de los landmark disponibles si component es atlas_landmark_scene; si no, ''",
      "media_query": "Solo si component es atlas_landmark_scene: consulta corta y precisa en inglés para la foto real (ej. 'Mount Fuji cherry blossoms Japan', 'Eiffel Tower Paris sunset', 'Colosseum Rome Italy')",
      "bars": [],
      "highlight": ["PALABRA_CLAVE"],
      "custom_svg": ""
    }}
  ]
}}

REGLAS ESTRICTAS DE SINCRONIZACIÓN Y VISUAL:
1. Entre **14 y 18 escenas** (~220 a 280 palabras totales -> **85 a 115 segundos**).
2. Regla de oro 1:1 (CERO desfase):
   - Escena 0: `"atlas_globe_arcs"` (intro gancho con aviones viajando al destino principal).
   - Para los países del ranking: usa `"atlas_country_focus"` cuando la narración presenta el país, su puesto y su cifra (`"En el ocho Japón con cuarenta y dos millones..."`), y `"atlas_landmark_scene"` cuando la narración describe su monumento o atracción (`"Van por sus templos y el Monte Fuji..."`), asegurándote de que la mayoría de países del ranking muestren primero su **silueta real con bandera en el globo 3D** (`atlas_country_focus`).
   - En `"atlas_bars_3d"`, compara máximo 2 o 3 países con cifras proporcionales claras (ej: EE.UU. 68.3M vs Francia 102M).
   - Cierra con una escena `"atlas_globe_arcs"` de impacto global.
3. Números dentro de `narration` escritos EN PALABRAS ("cuarenta y dos coma siete millones", "en el ocho") para locución natural; en `rank`, `stat_value` y `bars.display` sí usa dígitos exactos ("8", "42.7", "102").
4. `country_iso` DEBE ser un código ISO-2 válido de dos letras (`JP`, `MX`, `CN`, `IT`, `TR`, `US`, `ES`, `FR`, `TV`, `DE`, `GB`, `BR`, etc.).
5. En `highlight`, pon 1 a 2 palabras exactas en MAYÚSCULAS que aparezcan en `narration` de esa misma escena.
"""

    valid_comps = {"atlas_globe_arcs", "atlas_country_focus", "atlas_landmark_scene", "atlas_bars_3d"}
    for key in api_keys:
        for model_name in ("gemini-3-flash-preview", "gemini-3.1-flash-lite-preview", "gemini-2.5-flash"):
            for attempt in range(1, 3):
                try:
                    client = genai.Client(api_key=key)
                    resp = client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            temperature=0.78,
                        ),
                    )
                    raw = (resp.text or "").strip()
                    if raw.startswith("```"):
                        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.S)
                    data = json.loads(raw)
                    scenes = data.get("scenes") or []
                    if not (isinstance(data, dict) and data.get("title") and 8 <= len(scenes) <= 18):
                        continue

                    last_iso = ""
                    for s_i, sc in enumerate(scenes):
                        comp = str(sc.get("component") or "atlas_country_focus").strip()
                        if comp not in valid_comps:
                            comp = "atlas_country_focus"
                        sc["component"] = comp
                        iso = str(sc.get("country_iso") or "FR").upper().strip()
                        if iso not in countries:
                            iso = "FR"
                        sc["country_iso"] = iso
                        if last_iso and comp in ("atlas_globe_arcs", "atlas_country_focus"):
                            sc["prev_country_iso"] = last_iso
                        if comp in ("atlas_globe_arcs", "atlas_country_focus"):
                            last_iso = iso
                        if comp == "atlas_landmark_scene":
                            lm = str(sc.get("landmark") or "custom_landmark").strip().lower()
                            if lm not in LANDMARK_CATALOG:
                                lm = "custom_landmark"
                            sc["landmark"] = lm
                        if sc.get("custom_svg"):
                            sc["custom_svg"] = _sanitize_svg_fragment(str(sc["custom_svg"]))

                    data["mode"] = "components"
                    data["style"] = "world_atlas"
                    data["title"] = _clean_title(data["title"])
                    data["pillar"] = "atlas_geografia_mundial"
                    data["id"] = f"HF_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_atlas"
                    return data
                except Exception as e:
                    Messenger.warning(f"Gemini world_atlas ({model_name} intento {attempt}) falló: {e}")
    return None


async def _edge_tts_words(text: str, out_mp3: Path, voice: str = "es-US-AlonsoNeural", rate: str = "+10%", pitch: str = "-2Hz") -> list[dict]:
    import edge_tts
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    words: list[dict] = []
    with open(out_mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk.get("type") == "audio":
                f.write(chunk["data"])
            elif chunk.get("type") == "WordBoundary":
                tok = str(chunk.get("text", "")).strip(".,;:!?¿¡\"'()—-")
                if tok:
                    ws = float(chunk["offset"]) / 1e7
                    wd = float(chunk["duration"]) / 1e7
                    words.append({"word": tok, "start": ws, "end": ws + max(0.06, wd)})
    return words


def synthesize_explainer_audio(
    scenes: list[dict],
    work_dir: Path,
    out_voice_wav: Path,
    rate: str = "+10%",
    pitch: str = "-2Hz",
    inter_pad: float = 0.08,
) -> tuple[list[float], float, list[dict]]:
    """Synthesizes each scene narration via Edge-TTS, trims dead air, and returns scene durations + exact word timings."""
    clean_wavs: list[Path] = []
    scene_durs: list[float] = []
    all_words: list[dict] = []
    cursor = 0.0

    for idx, sc in enumerate(scenes):
        raw_mp3 = work_dir / f"sc_{idx+1:02d}_raw.mp3"
        clean_wav = work_dir / f"sc_{idx+1:02d}_clean.wav"
        text = sc["narration"].strip()
        raw_words: list[dict] = []
        ok = False
        for voice in ("es-US-AlonsoNeural", "es-MX-JorgeNeural"):
            for _ in range(2):
                try:
                    raw_words = asyncio.run(_edge_tts_words(text, raw_mp3, voice=voice, rate=rate, pitch=pitch))
                    if raw_mp3.exists() and raw_mp3.stat().st_size > 1000:
                        ok = True
                        break
                except Exception:
                    time.sleep(0.8)
            if ok:
                break

        pad = inter_pad if idx < len(scenes) - 1 else 0.22
        trim_start = max(0.0, raw_words[0]["start"] - 0.02) if raw_words else 0.0
        trim_end = (raw_words[-1]["end"] + 0.04) if raw_words else None
        atrim = f"atrim=start={trim_start:.3f}:end={trim_end:.3f}," if trim_end else f"atrim=start={trim_start:.3f},"
        af = f"{atrim}asetpts=PTS-STARTPTS,equalizer=f=130:width_type=o:width=2:g=2.0,afade=t=in:st=0:d=0.01,apad=pad_dur={pad:.2f}"
        try:
            subprocess.run([
                "ffmpeg", "-y", "-i", str(raw_mp3), "-af", af,
                "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(clean_wav),
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            dur = _probe_duration(clean_wav)
        except Exception:
            trim_start = 0.0
            subprocess.run([
                "ffmpeg", "-y", "-i", str(raw_mp3), "-af", f"apad=pad_dur={pad:.2f}",
                "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(clean_wav),
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            dur = _probe_duration(clean_wav)

        if raw_words:
            for rw in raw_words:
                ws = max(0.0, rw["start"] - trim_start)
                we = min(dur - 0.02, max(ws + 0.06, rw["end"] - trim_start))
                all_words.append({"word": rw["word"], "start": cursor + ws, "end": cursor + we})
        else:
            toks = [t.strip(".,;:!?¿¡") for t in text.split() if t.strip(".,;:!?¿¡")]
            span = max(0.3, dur - pad)
            step = span / max(1, len(toks))
            for k, tok in enumerate(toks):
                all_words.append({"word": tok, "start": cursor + k * step, "end": cursor + (k + 1) * step})

        scene_durs.append(dur)
        clean_wavs.append(clean_wav)
        cursor += dur

    concat_txt = work_dir / "voice_concat.txt"
    concat_txt.write_text("\n".join(f"file '{w.resolve().as_posix()}'" for w in clean_wavs) + "\n", encoding="utf-8")
    raw_voice = work_dir / "voice_raw.wav"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c:a", "pcm_s16le", str(raw_voice)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # Use sample-exact volume + alimiter instead of 2-pass loudnorm so timestamps never drift across 14+ scenes
    subprocess.run(["ffmpeg", "-y", "-i", str(raw_voice), "-af", "volume=1.35,alimiter=limit=0.92:attack=5:release=50", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_voice_wav)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    total_dur = _probe_duration(out_voice_wav)
    return scene_durs, total_dur, all_words


def _particles_svg(style: str, accent: str, idx: int) -> str:
    rng = random.Random(1000 + idx)
    elems: list[str] = []
    for k in range(10):
        cx = rng.randint(80, 820)
        cy = rng.randint(100, 820)
        r = rng.randint(6, 22)
        op = round(rng.uniform(0.18, 0.45), 2)
        if style == "waves":
            elems.append(f'<circle class="p-item" cx="{cx}" cy="{cy}" r="{r*2}" fill="none" stroke="{accent}" stroke-width="3" opacity="{op}"/>')
        elif style == "sparks":
            elems.append(f'<polygon class="p-item" points="{cx},{cy-r} {cx+r//2},{cy} {cx},{cy+r} {cx-r//2},{cy}" fill="{accent}" opacity="{op}"/>')
        else:
            elems.append(f'<circle class="p-item" cx="{cx}" cy="{cy}" r="{r}" fill="{accent}" opacity="{op}"/>')
    return "\n        ".join(elems)


def _build_image_scene_html(sc_id: str, sc: dict, dur: float, idx: int, is_first: bool, hook_badge: str, img_rel_src: str) -> str:
    _, _, c_accent = MOOD_PALETTES.get(sc.get("mood", "science_teal"), MOOD_PALETTES["science_teal"])
    label_txt = html.escape(str(sc.get("label") or "").strip().upper())
    t_end = round(max(0.2, dur - 0.05), 3)

    # Alternate smooth camera motion per scene so optical flow > 0% on every frame
    motion_mode = idx % 4
    if motion_mode == 0:
        cam_from, cam_to = "{ scale: 1.01, y: 8 }", "{ scale: 1.10, y: -12 }"
    elif motion_mode == 1:
        cam_from, cam_to = "{ scale: 1.10, x: -14 }", "{ scale: 1.02, x: 14 }"
    elif motion_mode == 2:
        cam_from, cam_to = "{ scale: 1.02, y: -10 }", "{ scale: 1.10, y: 12 }"
    else:
        cam_from, cam_to = "{ scale: 1.09, x: 14 }", "{ scale: 1.02, x: -14 }"

    particles = _particles_svg(sc.get("particles_style", "bubbles"), c_accent, idx)
    badge_html = (
        f'<div class="hook-pill"><span class="hook-dot"></span>{html.escape(hook_badge.upper())}</div>'
        if is_first and hook_badge else ""
    )
    label_html = f'<div class="diag-label"><span class="diag-dot"></span>{label_txt}</div>' if label_txt else ""

    return f"""<template>
  <style>
    #root {{
      position: absolute;
      inset: 0;
      overflow: hidden;
      background: #080b14;
      font-family: 'Montserrat', sans-serif;
    }}
    .{sc_id}-media-wrap {{
      position: absolute;
      inset: 0;
      overflow: hidden;
    }}
    .{sc_id}-img {{
      position: absolute;
      left: 0;
      top: 0;
      width: 1080px;
      height: 1920px;
      object-fit: cover;
    }}
    .{sc_id}-scrim-top {{
      position: absolute;
      left: 0;
      top: 0;
      width: 1080px;
      height: 540px;
      background: linear-gradient(180deg, rgba(8, 11, 20, 0.86) 0%, rgba(8, 11, 20, 0.52) 55%, rgba(8, 11, 20, 0) 100%);
      pointer-events: none;
    }}
    .{sc_id}-scrim-bot {{
      position: absolute;
      left: 0;
      bottom: 0;
      width: 1080px;
      height: 480px;
      background: linear-gradient(0deg, rgba(8, 11, 20, 0.85) 0%, rgba(8, 11, 20, 0.35) 55%, rgba(8, 11, 20, 0) 100%);
      pointer-events: none;
    }}
    .{sc_id}-fx {{
      position: absolute;
      inset: 0;
      width: 1080px;
      height: 1920px;
      pointer-events: none;
    }}
    .hook-pill {{
      position: absolute;
      left: 50%;
      top: 118px;
      margin-left: -250px;
      width: 500px;
      text-align: center;
      padding: 13px 26px;
      border-radius: 999px;
      background: rgba(12, 16, 28, 0.84);
      border: 2px solid {c_accent};
      color: #ffffff;
      font-size: 24px;
      font-weight: 800;
      letter-spacing: 0.08em;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
      box-shadow: 0 12px 30px rgba(0, 0, 0, 0.45);
    }}
    .hook-dot {{
      width: 12px;
      height: 12px;
      border-radius: 50%;
      background: {c_accent};
    }}
    .diag-label {{
      position: absolute;
      left: 50%;
      top: 1585px;
      margin-left: -300px;
      width: 600px;
      text-align: center;
      padding: 18px 34px;
      border-radius: 28px;
      background: rgba(12, 16, 28, 0.88);
      border: 3px solid {c_accent}cc;
      color: #ffffff;
      font-size: 38px;
      font-weight: 800;
      letter-spacing: 0.04em;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 14px;
      box-shadow: 0 18px 40px rgba(0, 0, 0, 0.50);
    }}
    .diag-dot {{
      width: 14px;
      height: 14px;
      border-radius: 50%;
      background: {c_accent};
      flex-shrink: 0;
    }}
  </style>
  <div id="root" data-composition-id="{sc_id}" data-width="1080" data-height="1920">
    <div id="{sc_id}-wrap" class="{sc_id}-media-wrap" data-layout-allow-overflow>
      <img id="{sc_id}-img" class="{sc_id}-img" src="{html.escape(img_rel_src)}" alt="" />
    </div>
    <svg class="{sc_id}-fx" viewBox="0 0 900 900" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg" data-layout-ignore>
      <g id="{sc_id}-particles">{particles}</g>
    </svg>
    <div class="{sc_id}-scrim-top" data-layout-ignore></div>
    <div class="{sc_id}-scrim-bot" data-layout-ignore></div>
    {badge_html}
    {label_html}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#{sc_id}-img", {cam_from}, {{ ...{cam_to}, duration: {t_end}, ease: "none" }}, 0);
    tl.fromTo("#{sc_id}-wrap", {{ opacity: 0.78 }}, {{ opacity: 1.0, duration: 0.24, ease: "power2.out" }}, 0);
    tl.fromTo("#{sc_id}-particles .p-item", {{ y: 16, scale: 0.85, transformOrigin: "center center" }}, {{ y: -28, scale: 1.15, duration: {t_end}, ease: "sine.inOut", stagger: 0.04 }}, 0);
    {"tl.fromTo('.diag-label', { opacity: 0, y: 22, scale: 0.92 }, { opacity: 1, y: 0, scale: 1, duration: 0.28, ease: 'back.out(1.4)' }, 0.14);" if label_txt else ""}
    {"tl.fromTo('.hook-pill', { opacity: 0, y: -14 }, { opacity: 1, y: 0, duration: 0.25, ease: 'power3.out' }, 0);" if badge_html else ""}
    window.__timelines["{sc_id}"] = tl;
    tl.seek(0);
  </script>
</template>
"""


def _build_scene_html(sc_id: str, sc: dict, dur: float, idx: int, is_first: bool, hook_badge: str) -> str:
    c_dark, c_mid, c_accent = MOOD_PALETTES.get(sc.get("mood", "science_teal"), MOOD_PALETTES["science_teal"])
    svg_bg = _sanitize_svg_fragment(sc.get("svg_bg", ""))
    svg_hero = _sanitize_svg_fragment(sc.get("svg_hero", ""))
    if not svg_hero:
        svg_bg, svg_hero, svg_d1, svg_d2 = _fallback_rich_svg("", c_accent)
    svg_d1 = _sanitize_svg_fragment(sc.get("svg_detail_1", ""))
    svg_d2 = _sanitize_svg_fragment(sc.get("svg_detail_2", ""))
    particles = _particles_svg(sc.get("particles_style", "bubbles"), c_accent, idx)
    label_txt = html.escape(str(sc.get("label") or "").strip().upper())

    t_d1 = round(min(dur * 0.28, max(0.35, dur - 0.8)), 3)
    t_d2 = round(min(dur * 0.56, max(0.65, dur - 0.5)), 3)
    t_end = round(max(0.2, dur - 0.05), 3)

    badge_html = ""
    if is_first and hook_badge:
        badge_html = f'<div class="hook-pill"><span class="hook-dot"></span>{html.escape(hook_badge.upper())}</div>'

    label_html = ""
    if label_txt:
        label_html = f'<div class="diag-label">{label_txt}</div>'

    return f"""<template>
  <style>
    #root {{
      position: absolute;
      inset: 0;
      overflow: hidden;
      background: radial-gradient(circle at 50% 56%, {c_mid} 0%, {c_dark} 74%, #080b14 100%);
      font-family: 'Montserrat', sans-serif;
    }}
    .{sc_id}-ambient {{
      position: absolute;
      inset: -120px;
      background: radial-gradient(circle at 50% 55%, {c_accent}33 0%, transparent 58%);
      pointer-events: none;
    }}
    .{sc_id}-stage {{
      position: absolute;
      left: 90px;
      top: 520px;
      width: 900px;
      height: 900px;
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    .{sc_id}-svg {{
      width: 900px;
      height: 900px;
      overflow: visible;
      filter: drop-shadow(0 24px 48px rgba(0, 0, 0, 0.45));
    }}
    .hook-pill {{
      position: absolute;
      left: 50%;
      top: 120px;
      margin-left: -240px;
      width: 480px;
      text-align: center;
      padding: 14px 26px;
      border-radius: 999px;
      background: rgba(15, 20, 35, 0.78);
      border: 2px solid {c_accent};
      color: #ffffff;
      font-size: 24px;
      font-weight: 800;
      letter-spacing: 0.08em;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
    }}
    .hook-dot {{
      width: 12px;
      height: 12px;
      border-radius: 50%;
      background: {c_accent};
    }}
    .diag-label {{
      position: absolute;
      left: 50%;
      top: 1480px;
      margin-left: -260px;
      width: 520px;
      text-align: center;
      padding: 18px 34px;
      border-radius: 26px;
      background: rgba(12, 16, 28, 0.86);
      border: 3px solid rgba(255, 255, 255, 0.22);
      color: #ffffff;
      font-size: 40px;
      font-weight: 800;
      letter-spacing: 0.04em;
      box-shadow: 0 18px 40px rgba(0, 0, 0, 0.42);
    }}
  </style>
  <div id="root" data-composition-id="{sc_id}" data-width="1080" data-height="1920">
    <div id="{sc_id}-ambient" class="{sc_id}-ambient"></div>
    {badge_html}
    <div id="{sc_id}-stage" class="{sc_id}-stage" data-layout-allow-overflow>
      <svg class="{sc_id}-svg" viewBox="0 0 900 900" xmlns="http://www.w3.org/2000/svg">
        <g id="{sc_id}-bg">{svg_bg}</g>
        <g id="{sc_id}-particles">{particles}</g>
        <g id="{sc_id}-hero">{svg_hero}</g>
        <g id="{sc_id}-d1">{svg_d1}</g>
        <g id="{sc_id}-d2">{svg_d2}</g>
      </svg>
    </div>
    {label_html}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#{sc_id}-ambient", {{ scale: 0.92, opacity: 0.65 }}, {{ scale: 1.12, opacity: 1.0, duration: {t_end}, ease: "sine.inOut" }}, 0);
    tl.fromTo("#{sc_id}-hero", {{ scale: 0.88, y: 24, opacity: 0, transformOrigin: "450px 450px" }}, {{ scale: 1.0, y: 0, opacity: 1, duration: 0.35, ease: "back.out(1.4)" }}, 0);
    tl.fromTo("#{sc_id}-stage", {{ scale: 0.98, y: 8 }}, {{ scale: 1.03, y: -10, duration: {t_end}, ease: "none" }}, 0);
    tl.fromTo("#{sc_id}-particles .p-item", {{ y: 18, scale: 0.85, transformOrigin: "center center" }}, {{ y: -26, scale: 1.15, duration: {t_end}, ease: "sine.inOut", stagger: 0.04 }}, 0);
    tl.fromTo("#{sc_id}-d1", {{ opacity: 0, scale: 0.82, transformOrigin: "450px 450px" }}, {{ opacity: 1, scale: 1.0, duration: 0.32, ease: "power3.out" }}, {t_d1});
    tl.fromTo("#{sc_id}-d2", {{ opacity: 0, y: 22, scale: 0.88, transformOrigin: "450px 450px" }}, {{ opacity: 1, y: 0, scale: 1.0, duration: 0.32, ease: "back.out(1.3)" }}, {t_d2});
    {"tl.fromTo('.diag-label', { opacity: 0, y: 20, scale: 0.92 }, { opacity: 1, y: 0, scale: 1, duration: 0.28, ease: 'back.out(1.4)' }, 0.12);" if label_txt else ""}
    {"tl.fromTo('.hook-pill', { opacity: 0, y: -14 }, { opacity: 1, y: 0, duration: 0.25, ease: 'power3.out' }, 0);" if badge_html else ""}
    window.__timelines["{sc_id}"] = tl;
    tl.seek(0);
  </script>
</template>
"""


def _group_words_into_phrases(words: list[dict], total_dur: float) -> list[dict]:
    phrases: list[dict] = []
    i = 0
    while i < len(words):
        chunk = [words[i]]
        char_len = len(words[i]["word"])
        i += 1
        while i < len(words) and len(chunk) < 4:
            nxt = words[i]
            if (nxt["start"] - chunk[-1]["end"]) > 0.28:
                break
            if char_len + 1 + len(nxt["word"]) > 23 and len(chunk) >= 2:
                break
            chunk.append(nxt)
            char_len += 1 + len(nxt["word"])
            i += 1
        p_start = chunk[0]["start"]
        next_start = words[i]["start"] if i < len(words) else min(total_dur, chunk[-1]["end"] + 0.30)
        p_end = min(total_dur, min(next_start, max(chunk[-1]["end"] + 0.14, p_start + 0.32)))
        if p_end > p_start + 0.05:
            phrases.append({"start": p_start, "end": p_end, "words": chunk})
    return phrases


def _build_captions_html(words: list[dict], total_dur: float) -> str:
    phrases = _group_words_into_phrases(words, total_dur)
    clips_html: list[str] = []
    tweens_js: list[str] = []

    for p_idx, ph in enumerate(phrases):
        p_start = round(ph["start"], 3)
        p_dur = round(max(0.12, ph["end"] - ph["start"]), 3)
        cid = f"cap-{p_idx+1:03d}"
        spans: list[str] = []
        for w_idx, w in enumerate(ph["words"]):
            wid = f"cw-{p_idx+1:03d}-{w_idx+1:02d}"
            spans.append(f'<span id="{wid}" class="cw">{html.escape(w["word"])}</span>')
            ws = round(max(p_start, w["start"]), 3)
            wd = round(max(0.06, min(ph["end"], w["end"]) - ws), 3)
            tweens_js.append(
                f'tl.fromTo("#{wid}", {{ color: "rgba(255,255,255,0.62)", scale: 1.0 }}, '
                f'{{ color: "#FFFFFF", scale: 1.03, textShadow: "0 0 22px rgba(234,141,240,0.85), 0 4px 14px rgba(0,0,0,0.7)", duration: 0.06, ease: "power2.out" }}, {ws});'
            )
            tweens_js.append(
                f'tl.to("#{wid}", {{ color: "#FFFFFF", scale: 1.0, textShadow: "0 4px 12px rgba(0,0,0,0.55)", duration: 0.06 }}, {round(ws + wd, 3)});'
            )
        clips_html.append(
            f'<div id="{cid}" class="clip cap-box" data-start="{p_start}" data-duration="{p_dur}" data-track-index="0">'
            f'<div class="cap-inner">{" ".join(spans)}</div></div>'
        )
        tweens_js.append(
            f'tl.fromTo("#{cid} .cap-inner", {{ y: 10, opacity: 0.85 }}, {{ y: 0, opacity: 1, duration: 0.12, ease: "power3.out" }}, {p_start});'
        )

    return f"""<template>
  <style>
    #root {{
      position: absolute;
      inset: 0;
      pointer-events: none;
      font-family: 'Montserrat', sans-serif;
    }}
    .cap-box {{
      position: absolute;
      left: 110px;
      top: 235px;
      width: 860px;
      text-align: center;
      display: flex;
      justify-content: center;
      align-items: center;
    }}
    .cap-inner {{
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      gap: 14px 22px;
      line-height: 1.18;
    }}
    .cw {{
      display: inline-block;
      font-size: 56px;
      font-weight: 800;
      color: rgba(255, 255, 255, 0.60);
      text-shadow: 0 4px 14px rgba(0, 0, 0, 0.65);
      letter-spacing: -0.01em;
    }}
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
    {"".join(clips_html)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {chr(10).join("    " + ln for ln in tweens_js)}
    window.__timelines["captions"] = tl;
    tl.seek(0);
  </script>
</template>
"""


def build_hyperframes_project(ep: dict, scene_durs: list[float], total_dur: float, word_events: list[dict], voice_wav: Path, fps: int = 30, include_bgm: bool = False) -> Path:
    comp_dir = HF_PROJECT_DIR / "compositions"
    audio_dir = HF_PROJECT_DIR / "assets" / "audio"
    images_dir = HF_PROJECT_DIR / "assets" / "images"
    fonts_dir = HF_PROJECT_DIR / "assets" / "fonts"
    if comp_dir.exists():
        shutil.rmtree(comp_dir)
    if audio_dir.exists():
        shutil.rmtree(audio_dir)
    if images_dir.exists():
        shutil.rmtree(images_dir)
    comp_dir.mkdir(parents=True, exist_ok=True)
    audio_dir.mkdir(parents=True, exist_ok=True)
    images_dir.mkdir(parents=True, exist_ok=True)
    fonts_dir.mkdir(parents=True, exist_ok=True)

    # Copy local Montserrat fonts so offline/cloud builds never depend on network
    for fname in ("Montserrat-Bold.ttf", "Montserrat-Medium.ttf"):
        src_f = FONTS_DIR / fname
        if src_f.exists():
            shutil.copy2(src_f, fonts_dir / fname)

    shutil.copy2(voice_wav, audio_dir / "voice.wav")

    bgm_tracks = list(BG_MUSIC_DIR.glob("*.mp3")) if (include_bgm and BG_MUSIC_DIR.exists()) else []
    has_bgm = False
    if bgm_tracks:
        shutil.copy2(random.choice(bgm_tracks), audio_dir / "bgm.mp3")
        has_bgm = True

    has_sfx = False
    if SFX_SWOOSH.exists():
        shutil.copy2(SFX_SWOOSH, audio_dir / "swoosh.mp3")
        has_sfx = True

    hosts_html: list[str] = []
    sfx_html: list[str] = []
    cursor = 0.0
    hook_badge = ep.get("hook_badge") or "CIENCIA VISUAL"

    for idx, (sc, dur) in enumerate(zip(ep["scenes"], scene_durs)):
        sc_id = f"scene-{idx+1:02d}"
        sc_start = round(cursor, 3)
        sc_dur = round(dur, 3)
        img_src_raw = sc.get("image_path")
        if img_src_raw and Path(img_src_raw).exists():
            src_img = Path(img_src_raw)
            dst_name = f"{sc_id}{src_img.suffix.lower() or '.png'}"
            shutil.copy2(src_img, images_dir / dst_name)
            scene_html = _build_image_scene_html(sc_id, sc, dur, idx, idx == 0, hook_badge, f"assets/images/{dst_name}")
        else:
            scene_html = _build_scene_html(sc_id, sc, dur, idx, idx == 0, hook_badge)
        (comp_dir / f"{sc_id}.html").write_text(scene_html, encoding="utf-8")
        hosts_html.append(
            f'      <div id="{sc_id}" data-composition-id="{sc_id}" data-composition-src="compositions/{sc_id}.html" '
            f'data-start="{sc_start}" data-duration="{sc_dur}" data-track-index="0" data-track-kind="graphics" '
            f'data-width="1080" data-height="1920"></div>'
        )
        if has_sfx and idx in (0, len(ep["scenes"]) // 2):
            sfx_html.append(
                f'      <audio id="sfx-{idx+1:02d}" src="assets/audio/swoosh.mp3" class="clip" '
                f'data-start="{sc_start}" data-duration="0.48" data-volume="0.24" data-track-index="3"></audio>'
            )
        cursor += dur

    (comp_dir / "captions.html").write_text(
        _build_captions_html(word_events, total_dur),
        encoding="utf-8",
    )

    total_r = round(total_dur, 3)
    bgm_tag = (
        f'      <audio id="bgm" src="assets/audio/bgm.mp3" class="clip" data-start="0" '
        f'data-duration="{total_r}" data-volume="0.16" data-fade-in="0.4" data-fade-out="0.8" data-track-index="4"></audio>'
        if has_bgm else ""
    )

    index_html = f"""<!doctype html>
<html lang="es">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      @font-face {{
        font-family: 'Montserrat';
        src: url('assets/fonts/Montserrat-Bold.ttf') format('truetype');
        font-weight: 700 900;
        font-style: normal;
      }}
      @font-face {{
        font-family: 'Montserrat';
        src: url('assets/fonts/Montserrat-Medium.ttf') format('truetype');
        font-weight: 400 600;
        font-style: normal;
      }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{
        margin: 0;
        width: 1080px;
        height: 1920px;
        overflow: hidden;
        background: #080b14;
        font-family: 'Montserrat', sans-serif;
      }}
      #root {{
        position: relative;
        width: 1080px;
        height: 1920px;
      }}
      #progress-wrap {{
        position: absolute;
        left: 0;
        top: 0;
        width: 1080px;
        height: 10px;
        z-index: 40;
        background: rgba(255, 255, 255, 0.14);
        overflow: hidden;
      }}
      #progress-bar {{
        width: 1080px;
        height: 10px;
        background: linear-gradient(90deg, #38bdf8, #ea8df0);
        transform-origin: left center;
      }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total_r}" data-width="1080" data-height="1920" data-fps="{fps}">
{chr(10).join(hosts_html)}
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{total_r}" data-track-index="1" data-track-kind="captions" data-width="1080" data-height="1920" style="z-index: 25;"></div>
      <div id="progress-wrap" class="clip" data-start="0" data-duration="{total_r}" data-track-index="2" data-layout-ignore>
        <div id="progress-bar"></div>
      </div>
      <audio id="voice" src="assets/audio/voice.wav" class="clip" data-start="0" data-duration="{total_r}" data-volume="1" data-track-index="2"></audio>
{bgm_tag}
{chr(10).join(sfx_html)}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      tl.fromTo("#progress-bar", {{ scaleX: 0.01 }}, {{ scaleX: 1, duration: {round(max(0.2, total_dur - 0.04), 3)}, ease: "none" }}, 0);
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""
    (HF_PROJECT_DIR / "index.html").write_text(index_html, encoding="utf-8")
    return HF_PROJECT_DIR


def _fmt_ass(sec: float) -> str:
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        s += 1
        cs = 0
    return f"{h:01d}:{m:02d}:{s:02d}.{cs:02d}"


def _build_fast_ass_and_overlays(ep: dict, scene_durs: list[float], total_dur: float, word_events: list[dict], work_dir: Path) -> tuple[Path, Path, list[tuple[Path, float, float]]]:
    """Generates upper-third karaoke ASS subtitles + PNG scrim/hook/label overlays for fast FFmpeg render."""
    from PIL import Image, ImageDraw, ImageFont
    import textwrap

    font_bold = str(FONTS_DIR / "Montserrat-Bold.ttf")
    words_upper = [{"word": w["word"].upper(), "start": w["start"], "end": w["end"]} for w in word_events]
    phrases = _group_words_into_phrases(words_upper, total_dur)

    # Upper-third captions (Alignment=8 top-center, MarginV=235) matching HyperFrames layout
    ass_lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Upper,Montserrat,56,&H00FFFFFF,&H00F08DEA,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,4,3,8,90,90,235,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for ph in phrases:
        p_start, p_end, chunk = ph["start"], ph["end"], ph["words"]
        for k in range(len(chunk)):
            ws = p_start if k == 0 else max(p_start, chunk[k]["start"])
            we = p_end if k == len(chunk) - 1 else max(ws + 0.04, min(p_end, chunk[k + 1]["start"]))
            if we <= ws:
                continue
            rendered = []
            for j, item in enumerate(chunk):
                if j == k:
                    rendered.append(f"{{\\c&H00F08DEA&}}{item['word']}{{\\c&H00FFFFFF&}}")
                elif j < k:
                    rendered.append(item["word"])
                else:
                    rendered.append(f"{{\\c&H60FFFFFF&}}{item['word']}{{\\c&H00FFFFFF&}}")
            ass_lines.append(f"Dialogue: 0,{_fmt_ass(ws)},{_fmt_ass(we)},Upper,,0,0,0,,{' '.join(rendered)}")
    ass_path = work_dir / "captions_upper.ass"
    ass_path.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")

    # Reusable top+bottom dark gradient scrim + optional first-scene hook pill
    scrim_img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    px = scrim_img.load()
    for y in range(520):
        a = int(218 * ((1.0 - y / 520.0) ** 1.35))
        for x in range(1080):
            px[x, y] = (8, 11, 20, a)
    for y in range(1440, 1920):
        a = int(215 * (((y - 1440) / 480.0) ** 1.25))
        for x in range(1080):
            px[x, y] = (8, 11, 20, a)
    scrim_path = work_dir / "scrim.png"
    scrim_img.save(scrim_path)

    f_hook = ImageFont.truetype(font_bold, 24)
    f_lbl = ImageFont.truetype(font_bold, 36)
    overlays: list[tuple[Path, float, float]] = []

    hook_badge = (ep.get("hook_badge") or "").strip().upper()
    if hook_badge and scene_durs:
        h_img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
        d = ImageDraw.Draw(h_img)
        d.rounded_rectangle([(290, 118), (790, 174)], radius=28, fill=(12, 16, 28, 220), outline=(139, 147, 248, 235), width=2)
        d.text((540, 146), f"•  {hook_badge}", font=f_hook, fill=(255, 255, 255, 255), anchor="mm")
        h_path = work_dir / "hook_pill.png"
        h_img.save(h_path)
        overlays.append((h_path, 0.0, scene_durs[0]))

    cursor = 0.0
    for idx, (sc, dur) in enumerate(zip(ep["scenes"], scene_durs)):
        lbl = str(sc.get("label") or "").strip().upper()
        if lbl:
            _, _, c_hex = MOOD_PALETTES.get(sc.get("mood", "science_teal"), MOOD_PALETTES["science_teal"])
            rgb = tuple(int(c_hex[k:k+2], 16) for k in (1, 3, 5))
            l_img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
            d = ImageDraw.Draw(l_img)
            wrapped = "\n".join(textwrap.wrap(lbl, width=22)[:2])
            bbox = d.multiline_textbbox((0, 0), wrapped, font=f_lbl, spacing=8, align="center")
            bw = min(900, (bbox[2] - bbox[0]) + 84)
            bh = (bbox[3] - bbox[1]) + 38
            x0, y0 = (1080 - bw) // 2, 1585
            d.rounded_rectangle([(x0, y0), (x0 + bw, y0 + bh)], radius=28, fill=(12, 16, 28, 226), outline=(*rgb, 215), width=3)
            d.multiline_text((540, y0 + bh // 2), wrapped, font=f_lbl, fill=(255, 255, 255, 255), spacing=8, align="center", anchor="mm")
            lp = work_dir / f"lbl_{idx+1:02d}.png"
            l_img.save(lp)
            overlays.append((lp, cursor + 0.12, cursor + dur - 0.05))
        cursor += dur

    return ass_path, scrim_path, overlays


def _render_ken_burns_image(args_tuple: tuple[int, Path, float, Path, int]) -> Path:
    idx, img_path, dur, out_clip, fps = args_tuple
    frames = max(2, int(round(dur * fps)))
    m = idx % 4
    if m == 0:
        z, x, y = "min(zoom+0.0009,1.12)", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif m == 1:
        z, x, y = "if(lte(on,1),1.12,max(1.001,zoom-0.0009))", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif m == 2:
        z, x, y = "1.10", f"if(lte(on,1),0,(iw-iw/zoom)*(on/{frames}))", "ih/2-(ih/zoom/2)"
    else:
        z, x, y = "1.10", "iw/2-(iw/zoom/2)", f"if(lte(on,1),(ih-ih/zoom),(ih-ih/zoom)*(1-on/{frames}))"
    vf = f"scale=1200:2134:force_original_aspect_ratio=increase:flags=lanczos,crop=1200:2134,zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s=1080x1920:fps={fps},setsar=1,cas=strength=0.45"
    subprocess.run([
        "ffmpeg", "-y", "-loop", "1", "-i", str(img_path),
        "-t", f"{dur:.3f}", "-vf", vf,
        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(out_clip),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_clip


def produce_fast_ffmpeg_explainer(ep: dict, fps: int = 30, include_bgm: bool = False, out_name: Optional[str] = None) -> Path:
    """Renders Flow/image-based 10-scene explainers via parallel FFmpeg Ken Burns (~25-45s instead of 3.5m Chrome capture)."""
    from concurrent.futures import ThreadPoolExecutor

    t0 = time.time()
    work_dir = BASE_DIR / "scratch" / "hf_fast" / ep["id"]
    if work_dir.exists():
        shutil.rmtree(work_dir, ignore_errors=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    Messenger.info(f"\n⚡ [FAST FFmpeg EXPLAINER {fps}FPS] Produciendo: {ep['id']} — {ep['title']}")
    voice_wav = work_dir / "voice_master.wav"
    scene_durs, total_dur, word_events = synthesize_explainer_audio(ep["scenes"], work_dir, voice_wav)
    Messenger.success(f"🎙️ Audio listo: {total_dur:.2f}s ({len(ep['scenes'])} escenas, {len(word_events)} palabras)")

    ass_path, scrim_path, overlays = _build_fast_ass_and_overlays(ep, scene_durs, total_dur, word_events, work_dir)
    tasks = [
        (i, Path(sc["image_path"]), dur, work_dir / f"clip_{i+1:02d}.mp4", fps)
        for i, (sc, dur) in enumerate(zip(ep["scenes"], scene_durs))
    ]
    with ThreadPoolExecutor(max_workers=4) as pool:
        clips = list(pool.map(_render_ken_burns_image, tasks))

    concat_txt = work_dir / "clips.txt"
    concat_txt.write_text("\n".join(f"file '{c.resolve().as_posix()}'" for c in clips) + "\n", encoding="utf-8")

    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-i", str(scrim_path)]
    for ov_path, _, _ in overlays:
        cmd.extend(["-i", str(ov_path)])
    v_idx = 2 + len(overlays)
    cmd.extend(["-i", str(voice_wav)])

    extra_a = []
    if SFX_SWOOSH.exists():
        mid_ms = int(round(sum(scene_durs[: max(1, len(scene_durs) // 2)]) * 1000))
        cmd.extend(["-i", str(SFX_SWOOSH), "-i", str(SFX_SWOOSH)])
        extra_a.append(("sfx", v_idx + 1, v_idx + 2, mid_ms))
    if include_bgm and BG_MUSIC_DIR.exists():
        tracks = list(BG_MUSIC_DIR.glob("*.mp3"))
        if tracks:
            bgm_i = v_idx + 1 + (2 if extra_a else 0)
            cmd.extend(["-stream_loop", "-1", "-i", str(random.choice(tracks))])
            extra_a.append(("bgm", bgm_i))

    fc_parts = ["[0:v][1:v]overlay=0:0:repeatlast=1[vs]"]
    last_v = "vs"
    for k, (_, t_on, t_off) in enumerate(overlays):
        nxt_v = f"vo{k}"
        fc_parts.append(f"[{last_v}][{2+k}:v]overlay=0:0:repeatlast=1:enable='between(t,{t_on:.3f},{t_off:.3f})'[{nxt_v}]")
        last_v = nxt_v

    try:
        rel_fonts = FONTS_DIR.relative_to(BASE_DIR).as_posix()
        rel_ass = ass_path.relative_to(BASE_DIR).as_posix()
    except Exception:
        rel_fonts = FONTS_DIR.as_posix().replace(":", "\\:")
        rel_ass = ass_path.as_posix().replace(":", "\\:")

    fc_parts.append(f"color=c=#EA8DF0:s=1080x8:r={fps}:d={total_dur:.3f}[pbar]")
    fc_parts.append(f"[{last_v}][pbar]overlay=x='-1080+1080*t/{total_dur:.3f}':y=0:shortest=1[vp]")
    fc_parts.append(f"[vp]ass='{rel_ass}':fontsdir='{rel_fonts}'[v_out]")

    a_inputs = [f"[{v_idx}:a]volume=1.0[va]"]
    mix_tags = ["[va]"]
    for item in extra_a:
        if item[0] == "sfx":
            _, s1, s2, mms = item
            a_inputs.append(f"[{s1}:a]volume=0.22[sa1]")
            a_inputs.append(f"[{s2}:a]volume=0.20,adelay={mms}|{mms}[sa2]")
            mix_tags.extend(["[sa1]", "[sa2]"])
        elif item[0] == "bgm":
            _, bi = item
            a_inputs.append(f"[{bi}:a]volume=0.14[ba]")
            mix_tags.append("[ba]")
    fc_parts.extend(a_inputs)
    fc_parts.append(f"{''.join(mix_tags)}amix=inputs={len(mix_tags)}:duration=first:normalize=0,alimiter=limit=0.92[a_out]")

    out_mp4 = OUT_DIR / (out_name or f"{ep['id']}.mp4")
    cmd.extend([
        "-filter_complex", ";".join(fc_parts),
        "-map", "[v_out]", "-map", "[a_out]",
        "-t", f"{total_dur:.3f}", "-shortest",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(fps),
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", str(out_mp4),
    ])
    subprocess.run(cmd, check=True, cwd=str(BASE_DIR), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sz = out_mp4.stat().st_size / (1024 * 1024)
    Messenger.success(f"🎉 FAST EXPLAINER LISTO: {out_mp4.name} ({sz:.1f} MB, {total_dur:.2f}s) en {time.time()-t0:.1f}s")
    return out_mp4


def produce_hyperframes_explainer(ep: dict, fps: int = 30, quality: str = "looks", include_bgm: bool = False, build_only: bool = False) -> Path:
    t0 = time.time()
    work_dir = BASE_DIR / "scratch" / "hf_explainer" / ep["id"]
    if work_dir.exists():
        shutil.rmtree(work_dir, ignore_errors=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    Messenger.info(f"\n🎨 [HYPERFRAMES 2D EXPLAINER] Produciendo: {ep['id']} — {ep['title']}")
    voice_wav = work_dir / "voice_master.wav"
    v_rate = ep.get("voice_rate", "+17%" if ep.get("mode") == "atelier_canvas" else "+15%")
    v_pad = float(ep.get("inter_pad", 0.04 if ep.get("mode") == "atelier_canvas" else 0.08))
    scene_durs, total_dur, word_events = synthesize_explainer_audio(ep["scenes"], work_dir, voice_wav, rate=v_rate, pitch="-2Hz", inter_pad=v_pad)
    Messenger.success(f"🎙️ Audio listo: {total_dur:.2f}s ({len(ep['scenes'])} escenas, {len(word_events)} palabras)")

    is_atelier_mode = ep.get("mode") == "atelier_canvas" or any(sc.get("scene_js") for sc in ep.get("scenes", []))
    is_component_mode = ep.get("mode") == "components" or any(sc.get("component") or sc.get("asset_id") for sc in ep.get("scenes", []))
    if is_atelier_mode:
        if HF_PROJECT_DIR.exists():
            shutil.rmtree(HF_PROJECT_DIR, ignore_errors=True)
        HF_PROJECT_DIR.mkdir(parents=True, exist_ok=True)
        proj_dir = build_atelier_canvas_project(ep, scene_durs, total_dur, word_events, voice_wav, HF_PROJECT_DIR, fps=fps)
    elif is_component_mode:
        if HF_PROJECT_DIR.exists():
            shutil.rmtree(HF_PROJECT_DIR, ignore_errors=True)
        HF_PROJECT_DIR.mkdir(parents=True, exist_ok=True)
        proj_dir = build_component_hyperframes_project(ep, scene_durs, total_dur, word_events, voice_wav, HF_PROJECT_DIR, fps=fps)
    else:
        proj_dir = build_hyperframes_project(ep, scene_durs, total_dur, word_events, voice_wav, fps=fps, include_bgm=include_bgm)
    hf_cmd = _resolve_hyperframes_cmd()

    Messenger.info("🔍 Ejecutando `hyperframes check --json`...")
    chk = subprocess.run([*hf_cmd, "check", "--json"], cwd=str(proj_dir), capture_output=True, text=True)
    if chk.returncode != 0:
        Messenger.warning(f"⚠️ Check reportó hallazgos:\n{chk.stdout[:800]}\n{chk.stderr[:400]}")

    if build_only:
        Messenger.success(f"✅ Proyecto listo para inspección (build-only): {proj_dir} ({total_dur:.2f}s)")
        return proj_dir

    out_mp4 = OUT_DIR / f"{ep['id']}.mp4"
    Messenger.info(f"🎬 Renderizando con HyperFrames ({fps} fps, quality={quality})...")
    subprocess.run(
        [*hf_cmd, "render", "--fps", str(fps), "--quality", quality, "--low-memory-mode", "--protocol-timeout", "600000", "-o", str(out_mp4)],
        cwd=str(proj_dir),
        check=True,
    )
    sz = out_mp4.stat().st_size / (1024 * 1024)
    Messenger.success(f"🎉 HYPERFRAMES EXPLAINER LISTO: {out_mp4.name} ({sz:.1f} MB, {total_dur:.2f}s) en {time.time()-t0:.1f}s")
    return out_mp4


def _load_past_titles() -> list[str]:
    titles: list[str] = []
    if HISTORY_FILE.exists():
        for line in HISTORY_FILE.read_text(encoding="utf-8", errors="ignore").splitlines()[1:]:
            parts = line.strip().split(",")
            if len(parts) >= 3:
                titles.append(_clean_title(",".join(parts[2:])))
    return titles


def main():
    import argparse
    parser = argparse.ArgumentParser(description="2D Vector Explainer Engine via HyperFrames (PC-free Cloud Automation)")
    parser.add_argument("--topic", type=str, default="", help="Tema específico para generar")
    parser.add_argument("--style", type=str, default="atelier_canvas", choices=["auto", "atelier_canvas", "macro_anatomy", "inside_diorama", "paradox_experiment", "world_atlas", "story_world", "components"], help="Estilo visual: atelier_canvas (rota los 3 formatos virales Canvas2D+SFX), macro_anatomy, inside_diorama, paradox_experiment, world_atlas, story_world, components")
    parser.add_argument("--episode-json", type=str, default="", help="Ruta a JSON de episodio pre-armado (ej. con imágenes de Flow MCP)")
    parser.add_argument("--episode-id", type=str, default="", help="Re-renderizar un episodio del catálogo")
    parser.add_argument("--fps", type=int, default=30, help="Frame rate (default 30, optional 60)")
    parser.add_argument("--quality", type=str, default="looks", help="HyperFrames quality: draft|looks|delivery")
    parser.add_argument("--with-bgm", action="store_true", help="Incluir música de fondo (desactivada por defecto)")
    parser.add_argument("--fast-render", action="store_true", help="Renderizado rápido FFmpeg en paralelo (ideal para escenas con imágenes de Flow)")
    parser.add_argument("--build-only", action="store_true", help="Solo construir y validar con hyperframes check (sin render MP4 ni upload)")
    parser.add_argument("--upload", action="store_true", help="Publicar en Facebook Reels")
    args = parser.parse_args()

    catalog = json.loads(CATALOG_FILE.read_text(encoding="utf-8")) if CATALOG_FILE.exists() else []
    ep = None
    if args.episode_json and Path(args.episode_json).exists():
        ep = json.loads(Path(args.episode_json).read_text(encoding="utf-8"))
    elif args.episode_id:
        ep = next((e for e in catalog if e["id"] == args.episode_id), None)

    if not ep:
        past = _load_past_titles() + [e.get("title", "") for e in catalog]
        requested_style = args.style
        if requested_style in ("auto", "atelier_canvas", "macro_anatomy", "inside_diorama", "paradox_experiment"):
            top_examples = _fetch_page_top_performers()
            if requested_style in ATELIER_ARCHETYPES:
                chosen_arch = requested_style
            else:
                last_arch = next((e.get("archetype") for e in reversed(catalog) if e.get("archetype") in ATELIER_ARCHETYPES), None)
                arch_cycle = {
                    "macro_anatomy": "inside_diorama",
                    "inside_diorama": "paradox_experiment",
                    "paradox_experiment": "macro_anatomy",
                }
                chosen_arch = arch_cycle.get(last_arch, "macro_anatomy")
            Messenger.info(f"✨ Generando Reel viral Atelier Canvas2D (arquetipo={chosen_arch}) con SFX táctiles...")
            ep = generate_atelier_canvas_episode(past, archetype=chosen_arch, topic_hint=args.topic.strip(), top_examples=top_examples)
            chosen_style = "world_atlas" if not ep else "atelier_canvas"
        else:
            chosen_style = requested_style

        topic_req = args.topic.strip()
        viral_comment = ""
        if not ep and not topic_req:
            top_examples = _fetch_page_top_performers()
            v_topic, v_hook, v_cmt = _select_viral_concept(chosen_style, past, top_examples)
            if v_topic:
                topic_req = f"{v_topic} (Gancho de apertura obligatorio <3s: {v_hook})" if v_hook else v_topic
                viral_comment = v_cmt

        if not ep and chosen_style == "world_atlas":
            Messenger.info("🌐 Generando guión + Globo 3D + siluetas reales de países con Gemini...")
            ep = generate_world_atlas_episode(past, topic_hint=topic_req)
            if not ep:
                Messenger.warning("⚠️ world_atlas falló, probando story_world...")
                chosen_style = "story_world"
        if not ep and chosen_style == "story_world":
            Messenger.info("🌍 Generando guión + escenas 2D Story World con Gemini...")
            ep = generate_story_world_episode(past, topic_hint=topic_req)
            if not ep:
                Messenger.warning("⚠️ Story World falló, usando motor components...")
        if not ep:
            Messenger.info("🧠 Generando guión + diagramas 2D SVG animados + 3D con Gemini...")
            ep = generate_explainer_episode(past, topic_hint=topic_req)
        if not ep:
            Messenger.error("❌ No se pudo generar el guión/escenas con Gemini.")
            sys.exit(1)
        if not ep.get("first_comment") and viral_comment:
            ep["first_comment"] = viral_comment

        # Compact catalog record (avoid storing huge scene_js blobs in Git history)
        catalog_entry = {k: v for k, v in ep.items() if k != "scenes"}
        catalog_entry["scenes"] = [{k: v for k, v in sc.items() if k != "scene_js"} for sc in ep.get("scenes", [])]
        if not args.build_only:
            catalog.append(catalog_entry)
            CATALOG_FILE.write_text(json.dumps(catalog[-40:], indent=2, ensure_ascii=False), encoding="utf-8")

    if args.fast_render and all(sc.get("image_path") and Path(sc["image_path"]).exists() for sc in ep.get("scenes", [])):
        out_mp4 = produce_fast_ffmpeg_explainer(ep, fps=args.fps, include_bgm=args.with_bgm)
    else:
        out_mp4 = produce_hyperframes_explainer(ep, fps=args.fps, quality=args.quality, include_bgm=args.with_bgm, build_only=args.build_only)

    if args.upload and not args.build_only and out_mp4.exists():
        fb = FacebookTool(
            page_id=os.getenv("FACEBOOK_PAGE_ID", "").strip(),
            access_token=os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN", "").strip(),
        )
        res_id = fb.upload_reel(file_path=out_mp4, title=ep["title"], description=ep.get("description", ""))
        Messenger.success(f"🎉 HyperFrames Explainer publicado en Facebook! Video ID: {res_id}")
        first_cmt = (ep.get("first_comment") or "").strip() or "¿Qué opinas de este dato? 👇 Comenta abajo"
        try:
            fb.add_comment(res_id, first_cmt)
        except Exception as ce:
            Messenger.warning(f"⚠️ No se pudo publicar el primer comentario: {ce}")
        today = datetime.date.today().isoformat()
        with open(HISTORY_FILE, "a", encoding="utf-8") as hf:
            hf.write(f"{today},video,{ep['title'].replace(',', ' - ')}\n")


if __name__ == "__main__":
    main()
