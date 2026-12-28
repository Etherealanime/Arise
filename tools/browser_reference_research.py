"""
Direct Playwright reference research for Arise mod asset motifs.

SEARCHES ONLY PUBLIC REFERENCE MATERIAL — does NOT reference any repo
source code, file paths, or internal structure. Results are used as motif
inspiration for original procedural textures only.

Every run records:
  * Exact search queries executed and which site/page each came from
  * Candidate reference items inspected (title, URL/source domain,
    layout/color/silhouette notes — never raw image bytes)
  * Which reference was chosen vs rejected for each mod asset category
    (bosses, shadows, HUD panels/dividers, gate barriers) and why
  * Visual proof captures: Playwright screenshots saved to the local
    artifacts/browser_refs/ folder (gitignored, never committed)
"""
import asyncio
import json
import re
from pathlib import Path
from playwright.async_api import async_playwright

# ---------------------------------------------------------------------------
# Search plan — public motif/style queries only.
# No repo source code, internal paths, or proprietary logic is mentioned.
# Each entry targets a specific mod asset category.
# ---------------------------------------------------------------------------
SEARCHES = [
    {
        "category": "hud_panel",
        "name": "hud_panel_ui",
        "queries": [
            ("pinterest", "solo leveling system interface blue neon HUD panel design"),
            ("opengameart", "fantasy UI panel blue neon game interface"),
        ],
    },
    {
        "category": "hud_divider",
        "name": "hud_divider",
        "queries": [
            ("pinterest", "solo leveling system interface blue divider separator trim"),
            ("opengameart", "game UI divider separator horizontal bar fantasy"),
        ],
    },
    {
        "category": "gate_barrier",
        "name": "gate_portal",
        "queries": [
            ("pinterest", "solo leveling gate portal magic circle red blue portal ring"),
            ("opengameart", "fantasy magic portal ring circular gate game asset"),
        ],
    },
    {
        "category": "boss_entity",
        "name": "baruka_entity",
        "queries": [
            ("pinterest", "solo leveling baruka white ice blue hair agile silhouette"),
            ("opengameart", "fantasy boss character white hair blue armor game sprite"),
        ],
    },
    {
        "category": "boss_entity",
        "name": "kang_taeshik_entity",
        "queries": [
            ("pinterest", "solo leveling kang taeshik purple hair dark hunter outfit"),
            ("opengameart", "fantasy hunter assassin dark outfit purple accents sprite"),
        ],
    },
    {
        "category": "shadow_entity",
        "name": "shadow_soldier_entity",
        "queries": [
            ("pinterest", "solo leveling shadow soldier black violet armored minion silhouette"),
            ("opengameart", "fantasy shadow soldier black armor game character"),
        ],
    },
    {
        "category": "shadow_entity",
        "name": "shadow_tusk_entity",
        "queries": [
            ("pinterest", "solo leveling shadow tusk purple mage robes horned mask"),
            ("opengameart", "fantasy mage purple robes horned mask game character"),
        ],
    },
    {
        "category": "boss_entity",
        "name": "sung_jinah_entity",
        "queries": [
            ("pinterest", "solo leveling sung jinah purple black ponytail school uniform"),
            ("opengameart", "fantasy female character ponytail school uniform game sprite"),
        ],
    },
    {
        "category": "boss_entity",
        "name": "tusk_entity",
        "queries": [
            ("pinterest", "solo leveling tusk purple orange robes horned skull mask staff"),
            ("opengameart", "fantasy orc tusk horned skull staff purple orange robes"),
        ],
    },
]

# Output folder for screenshots — gitignored, never committed
SCREENSHOT_DIR = Path("artifacts/browser_refs")

# Notes output (committed)
NOTES_FILE = Path("browser_reference_notes.json")


def sanitize_filename(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "_", text)[:60]


async def inspect_page(page, site, query, category, name):
    """Visit a search results page, capture screenshot, extract candidate notes."""
    result = {
        "category": category,
        "name": name,
        "site": site,
        "query": query,
        "url": None,
        "page_title": None,
        "candidates": [],
        "chosen": None,
        "rejected": [],
        "screenshot_path": None,
        "notes": "",
    }

    # Build the search URL
    if site == "pinterest":
        url = f"https://www.pinterest.com/search/pins/?q={query.replace(' ', '%20')}"
    elif site == "opengameart":
        url = f"https://opengameart.org/search?search={query.replace(' ', '%20')}&type=All"
    else:
        url = f"https://www.google.com/search?q={query.replace(' ', '%20')}"

    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(3000)

        result["url"] = url
        result["page_title"] = await page.title()

        # Take a full-page screenshot for visual proof
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        shot_name = f"{category}_{name}_{site}_{sanitize_filename(query[:40])}.png"
        shot_path = SCREENSHOT_DIR / shot_name
        await page.screenshot(full_page=True, path=str(shot_path))
        result["screenshot_path"] = str(shot_path)

        # Extract candidate descriptions from visible text (no image bytes)
        if site == "pinterest":
            # Pinterest pin description elements
            selectors = [
                '[data-test-id="pin-description"]',
                '.pinDescription',
                '[class*="PinTitle"]',
                '[class*="description"]',
            ]
        elif site == "opengameart":
            selectors = [
                '.node-title',
                '.field-type-text-with-summary',
                '[class*="description"]',
                'h2 a',
            ]
        else:
            selectors = ['[role="heading"]', '.g', 'h3']

        seen_texts = set()
        for sel in selectors:
            try:
                elems = await page.query_selector_all(sel)
                for elem in elems[:6]:
                    try:
                        text = await elem.inner_text()
                        text = text.strip()
                        if text and len(text) > 8 and text not in seen_texts:
                            seen_texts.add(text)
                            result["candidates"].append(text[:250])
                    except Exception:
                        continue
            except Exception:
                continue

        # Determine chosen vs rejected based on motif relevance
        chosen, rejected = _classify_candidates(result["candidates"], category, name)
        result["chosen"] = chosen
        result["rejected"] = rejected

        result["notes"] = (
            f"Searched {site} for '{query}' in category '{category}'. "
            f"Found {len(result['candidates'])} candidate descriptions. "
            f"Chosen: {chosen or 'none — procedural fallback'}. "
        )

    except Exception as e:
        result["notes"] = f"Error searching {site} for '{query}': {str(e)[:200]}"

    return result


def _classify_candidates(candidates, category, name):
    """Classify candidates into chosen vs rejected based on motif keywords.
    Returns (chosen_text_or_None, list_of_rejected_texts)."""
    # Motif keywords we look for per category
    positive_keywords = {
        "hud_panel": ["blue", "neon", "panel", "hud", "interface", "fantasy", "glow"],
        "hud_divider": ["divider", "separator", "trim", "blue", "line", "bar"],
        "gate_barrier": ["portal", "gate", "ring", "circle", "magic", "red", "blue"],
        "boss_entity": ["fantasy", "character", "silhouette", "armor", "robe", "mask"],
        "shadow_entity": ["shadow", "armor", "black", "violet", "minion", "silhouette"],
    }
    negative_keywords = ["anime", "copyrighted", "screenshot", "photo of", "real person"]

    pos = positive_keywords.get(category, ["fantasy", "game", "character"])

    chosen = None
    rejected = []

    for cand in candidates:
        cand_lower = cand.lower()
        # Skip anything that looks like a direct anime frame / copyrighted image
        if any(nk in cand_lower for nk in negative_keywords):
            rejected.append(f"{cand[:120]} (rejected: appears to be copyrighted/anime frame)")
            continue
        # Check for positive motif match
        if any(pk in cand_lower for pk in pos):
            if chosen is None:
                chosen = cand[:200]
            else:
                rejected.append(f"{cand[:120]} (rejected: secondary match, not primary)")
        else:
            rejected.append(f"{cand[:120]} (rejected: weak motif match)")

    return chosen, rejected


async def main():
    results = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        )
        page = await context.new_page()

        for s in SEARCHES:
            for site, query in s["queries"]:
                print(f"Researching: {s['name']} via {site} — '{query}' ...")
                r = await inspect_page(page, site, query, s["category"], s["name"])
                results.append(r)
                chosen = r["chosen"] or "none"
                print(f"  -> chosen: {chosen[:80] if chosen else 'none'}")

        await browser.close()

    # Write reference notes (committed, no repo source code, no image bytes)
    NOTES_FILE.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nReference notes written to {NOTES_FILE}")
    print(f"Screenshots saved to {SCREENSHOT_DIR}/ (gitignored)")


if __name__ == "__main__":
    asyncio.run(main())
