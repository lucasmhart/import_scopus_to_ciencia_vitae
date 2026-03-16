#!/usr/bin/env python3
"""
Discover the structure of the outputs listing page to understand
what data is visible for each publication entry.
"""

import os
import time
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

load_dotenv()

ORCID_EMAIL = os.getenv("ORCID_EMAIL", "")
ORCID_PASSWORD = os.getenv("ORCID_PASSWORD", "")
BASE_URL = "https://www.cienciavitae.pt"

SLOW_MO = 200
AJAX_WAIT = 0.8

ID_MENU_OUTPUTS = "f_nav:producoes"
ID_BTN_ADD = "f_producoes:j_idt126"
ID_PHOTO = "f_header:topFoto"
ID_SIMAO = "f_gestao:gestao_cv_dt:0:j_idt129"


def by_id(pf_id):
    return f'[id="{pf_id}"]'


def wait_for_ajax(page, timeout=15000):
    try:
        page.wait_for_load_state("networkidle", timeout=timeout)
    except PlaywrightTimeout:
        pass
    time.sleep(AJAX_WAIT)


def dismiss_cookies(page):
    try:
        cookie_btn = page.locator(
            'button:has-text("Accept"), '
            'button:has-text("Aceitar"), '
            '#onetrust-accept-btn-handler'
        )
        if cookie_btn.first.is_visible():
            cookie_btn.first.click()
            time.sleep(0.5)
    except Exception:
        pass


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=SLOW_MO)
        context = browser.new_context(viewport={"width": 1366, "height": 900})
        page = context.new_page()

        # --- Login (same as discover_fields.py) ---
        print("[1] Navegando para cienciavitae.pt...")
        page.goto(f"{BASE_URL}/")
        wait_for_ajax(page)
        dismiss_cookies(page)

        print("[2] Clicando em Login...")
        page.click("a.btn-login")
        wait_for_ajax(page)
        dismiss_cookies(page)

        print("[3] Clicando em ORCID...")
        orcid_btn = page.locator(
            'button:has-text("ORCID"), '
            'button[id*="orcid"], '
            'input[type="submit"][id*="orcid"]'
        )
        orcid_btn.first.wait_for(timeout=15000)
        orcid_btn.first.click()
        wait_for_ajax(page)
        dismiss_cookies(page)

        print("[4] Preenchendo credenciais ORCID...")
        page.wait_for_selector('#username-input, #username, input[type="email"]', timeout=30000)
        dismiss_cookies(page)
        time.sleep(1)

        username_candidates = [
            '#username-input', '#username', 'input[name="userId"]',
            'input[name="username"]', 'input[type="email"]',
        ]
        username_sel = None
        for sel in username_candidates:
            if page.locator(sel).count() > 0:
                username_sel = sel
                break

        password_candidates = [
            '#password', '#password-input', 'input[name="password"]',
            'input[type="password"]',
        ]
        password_sel = None
        for sel in password_candidates:
            if page.locator(sel).count() > 0:
                password_sel = sel
                break

        if not username_sel or not password_sel:
            print("ERRO: campos de login não encontrados")
            browser.close()
            return

        page.fill(username_sel, ORCID_EMAIL)
        page.fill(password_sel, ORCID_PASSWORD)

        print("[5] Submetendo login...")
        submit_candidates = [
            '#signin-button', 'button#sign-in-button',
            'button:has-text("Sign in")', 'button[type="submit"]',
        ]
        for sel in submit_candidates:
            if page.locator(sel).count() > 0:
                page.locator(sel).first.click()
                break
        wait_for_ajax(page)

        # Handle redirects/consent
        for attempt in range(12):
            time.sleep(5)
            current_url = page.url
            print(f"  [{attempt+1}] URL: {current_url}")
            dismiss_cookies(page)

            try:
                agree = page.locator(
                    'input[type="submit"][name="_eventId_proceed"], '
                    'input[type="submit"][value="I AGREE"], '
                    'input[type="submit"][value="I agree"], '
                    'button:has-text("I agree")'
                )
                if agree.count() > 0:
                    agree.first.click()
                    wait_for_ajax(page)
                    continue
            except Exception:
                pass

            if "cienciavitae" in current_url and "/cv/" in current_url:
                break
            try:
                if page.locator(by_id(ID_PHOTO)).is_visible():
                    break
            except Exception:
                pass

        wait_for_ajax(page)
        print("Login OK!\n")

        # --- CV Management ---
        print("[6] Clicando na foto...")
        page.click(by_id(ID_PHOTO))
        wait_for_ajax(page)
        time.sleep(0.5)

        print("[7] Curricula management...")
        cv_mgmt = page.locator('.foto-menu .ui-menuitem-text:has-text("Curricula management")')
        cv_mgmt.first.wait_for(timeout=5000)
        cv_mgmt.first.click()
        wait_for_ajax(page)

        print("[8] Clicando no Simão...")
        page.locator(by_id(ID_SIMAO)).wait_for(timeout=15000)
        page.click(by_id(ID_SIMAO))
        wait_for_ajax(page)

        page.wait_for_selector(by_id(ID_MENU_OUTPUTS), timeout=30000)
        wait_for_ajax(page)

        # --- Navigate to Outputs ---
        print("[9] Navegando para Outputs...")
        page.click(by_id(ID_MENU_OUTPUTS))
        wait_for_ajax(page)
        time.sleep(2)

        # ======================================================
        # LISTING PAGE DISCOVERY
        # ======================================================
        print("\n" + "=" * 70)
        print("  LISTING PAGE DISCOVERY - Outputs")
        print("=" * 70)

        # 1. Dump all elements with IDs containing 'producoes'
        print("\n  === ALL ELEMENTS WITH 'producoes' IN ID ===")
        producoes_els = page.evaluate('''() => {
            var els = document.querySelectorAll('[id*="producoes"]');
            var result = [];
            for (var el of els) {
                if (el.offsetParent !== null || el.style.display !== 'none') {
                    result.push({
                        tag: el.tagName,
                        id: el.id,
                        className: el.className.substring(0, 80),
                        text: el.textContent.substring(0, 100).trim()
                    });
                }
            }
            return result;
        }''')
        for item in producoes_els[:50]:
            print(f"  {item['tag']} id={item['id']}")
            if item['className']:
                print(f"       class={item['className']}")
            if item['text']:
                print(f"       text={item['text'][:80]}")

        # 2. Look for data tables / lists
        print("\n  === DATA TABLES / LISTS ===")
        tables = page.locator('.ui-datatable, .ui-datalist, .ui-dataview, table')
        t_count = tables.count()
        print(f"  Found {t_count} table/list elements")
        for i in range(min(t_count, 10)):
            t = tables.nth(i)
            t_id = t.get_attribute("id") or ""
            print(f"  [{i}] id={t_id}")

        # 3. Look for individual publication entries / rows
        print("\n  === PUBLICATION ENTRIES (rows/items) ===")
        # Try common PrimeFaces data list patterns
        for selector_name, selector in [
            ("datalist items", ".ui-datalist-item"),
            ("datatable rows", ".ui-datatable tbody tr"),
            ("panel items", ".ui-outputpanel.ui-container-row"),
            ("list items", '[id*="producoes"] li'),
            ("generic rows", '[id*="producoes"] .ui-widget-content'),
        ]:
            items = page.locator(selector)
            count = items.count()
            if count > 0:
                print(f"\n  --- {selector_name} ({selector}): {count} items ---")
                for i in range(min(count, 3)):
                    item = items.nth(i)
                    text = item.inner_text().strip()[:200]
                    item_id = item.get_attribute("id") or "(no id)"
                    classes = item.get_attribute("class") or ""
                    print(f"  [{i}] id={item_id}")
                    print(f"       class={classes[:80]}")
                    print(f"       text={text}")

                    # Dump child structure
                    children = item.locator('[id]')
                    c_count = children.count()
                    if c_count > 0:
                        print(f"       children with IDs ({c_count}):")
                        for ci in range(min(c_count, 8)):
                            child = children.nth(ci)
                            c_id = child.get_attribute("id") or ""
                            c_tag = child.evaluate("el => el.tagName")
                            c_text = child.inner_text().strip()[:80]
                            print(f"         {c_tag} id={c_id} → '{c_text}'")

        # 4. Dump first few visible entries' full HTML
        print("\n  === FIRST ENTRY FULL HTML (outer) ===")
        first_entries = page.locator('.ui-datalist-item, .ui-datatable tbody tr')
        if first_entries.count() > 0:
            html = first_entries.first.evaluate("el => el.outerHTML")
            print(f"  {html[:2000]}")
        else:
            print("  No datalist/datatable entries found. Trying broader search...")
            body_html = page.locator('[id*="producoes"]').first.evaluate("el => el.outerHTML")
            print(f"  {body_html[:3000]}")

        # 5. Check for pagination
        print("\n  === PAGINATION ===")
        paginators = page.locator('.ui-paginator, [id*="paginator"]')
        pg_count = paginators.count()
        print(f"  Found {pg_count} paginator elements")
        for i in range(pg_count):
            pg = paginators.nth(i)
            pg_id = pg.get_attribute("id") or ""
            pg_text = pg.inner_text().strip()[:100]
            print(f"  [{i}] id={pg_id} text='{pg_text}'")

        # 6. Count total entries visible
        print("\n  === SUMMARY ===")
        all_text = page.locator('[id*="producoes"]').first.inner_text()
        lines = [l.strip() for l in all_text.split('\n') if l.strip()]
        print(f"  Total text lines in producoes section: {len(lines)}")
        for i, line in enumerate(lines[:20]):
            print(f"  [{i}] {line[:120]}")

        print("\n" + "=" * 70)
        print("  Discovery concluído!")
        print("=" * 70)

        input("\nPressione Enter para fechar o browser...")
        browser.close()


if __name__ == "__main__":
    main()
