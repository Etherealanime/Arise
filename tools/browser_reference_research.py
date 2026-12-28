"""
Direct Playwright reference research for Arise mod asset motifs.

SEARCHES ONLY PUBLIC REFERENCE MATERIAL — does NOT reference any repo
source code, file paths, or internal structure. Results are used as motif
inspiration for original procedural textures only.
"""
import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright

# Search queries for reference/motif discovery.
# No repo source code, paths, or internal structure is mentioned.
SEARCHES = [
    {
        "name": "hud_panel_ui",
        "query": "solo leveling system interface blue neon HUD panel design",
    },
    {
        "name": "hud_divider",
        "query": "solo leveling system interface blue divider separator trim",
    },
    {
        "name": "gate_portal",
        "query": "solo leveling gate portal magic circle red blue portal ring",
    },
    {
        "name": "baruka_entity",
        "query": "solo leveling baruka white ice blue hair agile silhouette",
    },
    {
        "name": "kang_taeshik_entity",
        "query": "solo leveling kang taeshik purple hair dark hunter outfit",
    },
    {
        "name": "shadow_soldier_entity",
        "query": "solo leveling shadow soldier black violet armored minion",
    },
    {
        "name": "shadow_tusk_entity",
        "query": "solo leveling shadow tusk purple mage robes horned mask",
    },
    {
        "name": "sung_jinah_entity",
        "query": "solo leveling sung jinah purple black ponytail school uniform",
    },
    {
        "name": "tusk_entity",
        "query": "solo leveling tusk purple orange robes horned skull mask staff",
    },
]


async def search_pinterest(page, query):
    """Search Pinterest for a query and extract visual motif descriptions."""
    await page.goto(f"https://www.pinterest.com/search/pins/?q={query.replace(' ', '%20')}")
    await page.wait_for_timeout(3000)

    # Extract pin descriptions and image alt text as motif references
    motifs = []
    try:
        # Look for pin description elements
        pin_descs = await page.query_selector_all('[data-test-id="pin-description"], .pinDescription, [class*="description"]')
        for desc in pin_descs[:5]:
            text = await desc.inner_text()
            if text and len(text.strip()) > 10:
                motifs.append(text.strip()[:200])

        # Also get page title
        title = await page.title()
        motifs.insert(0, f"Page title: {title}")
    except Exception as e:
        motifs.append(f"Search page loaded: {query} (extraction limited: {str(e)[:100]})")

    return motifs


async def main():
    results = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        for s in SEARCHES:
            print(f"Researching: {s['name']} ...")
            try:
                motifs = await search_pinterest(page, s["query"])
                results.append({
                    "name": s["name"],
                    "query": s["query"],
                    "motifs": motifs,
                })
                print(f"  -> {len(motifs)} motif references found")
            except Exception as e:
                print(f"  -> Error: {e}")
                results.append({
                    "name": s["name"],
                    "query": s["query"],
                    "motifs": [f"Error: {str(e)[:200]}"],
                })

        await browser.close()

    # Write reference notes (no repo source code, no image bytes)
    out = Path("browser_reference_notes.json")
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nReference notes written to {out}")


if __name__ == "__main__":
    asyncio.run(main())
