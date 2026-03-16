#!/usr/bin/env python3
"""
bot_simao_edit_type.py - Change the publication type of all 'Artigo em revista'
entries to 'Artigo em jornal' in Simão Pinho's CV on Ciência Vitae.

Uses ORCID login + Curricula Management navigation (same as bot_simao.py).

Usage:
    ./venv/bin/python bot_simao_edit_type.py               # interactive mode
    ./venv/bin/python bot_simao_edit_type.py --auto         # auto-confirm
    ./venv/bin/python bot_simao_edit_type.py --limit=5      # process only 5
    ./venv/bin/python bot_simao_edit_type.py --discover     # sandbox: dump filter/type/menu labels
"""

import os
import sys
import time
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

load_dotenv()

ORCID_EMAIL = os.getenv("ORCID_EMAIL", "")
ORCID_PASSWORD = os.getenv("ORCID_PASSWORD", "")
BASE_URL = "https://www.cienciavitae.pt"

SLOW_MO = 300
AJAX_WAIT = 0.8

# PrimeFaces IDs
ID_MENU_OUTPUTS = "f_nav:producoes"
ID_TYPE = "f_producoes:tipo_producao"
ID_CONFIRM = "f_producoes:confirm"
ID_CANCEL = "f_producoes:j_idt1704"
ID_PHOTO = "f_header:topFoto"
ID_SIMAO = "f_gestao:gestao_cv_dt:0:j_idt129"
FILTER_TYPE_ID = "f_producoes:filtro_tpo_producao"

# Portuguese labels (discovered via --discover)
SOURCE_FILTER = "Artigo em revista"
SOURCE_TYPE = "Artigo em revista"
TARGET_TYPE = "Artigo em jornal"


# ─── Playwright helpers ─────────────────────────────────────────────────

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
            'button:has-text("Accept all"), '
            'button:has-text("Aceitar todos"), '
            'a:has-text("Accept"), '
            'a:has-text("Aceitar"), '
            '#onetrust-accept-btn-handler'
        )
        if cookie_btn.first.is_visible():
            cookie_btn.first.click()
            time.sleep(0.5)
    except Exception:
        pass


def pf_select(page, dropdown_id, option_text):
    label_sel = f'[id="{dropdown_id}_label"]'
    trigger_sel = f'[id="{dropdown_id}"] .ui-selectonemenu-trigger'
    panel_id = dropdown_id + "_panel"
    panel_sel = f'[id="{panel_id}"]'
    filter_sel = f'[id="{dropdown_id}_filter"]'

    try:
        page.click(label_sel)
    except Exception:
        try:
            page.click(trigger_sel)
        except Exception:
            page.click(by_id(dropdown_id))
    time.sleep(0.3)

    try:
        page.wait_for_selector(panel_sel, state="visible", timeout=5000)

        filter_input = page.locator(filter_sel)
        if filter_input.count() > 0 and filter_input.is_visible():
            filter_input.fill(option_text)
            time.sleep(0.3)

        page.locator(f'{panel_sel} li:visible').filter(has_text=option_text).first.click()
    except PlaywrightTimeout:
        input_id = dropdown_id + "_input"
        options = page.locator(f'[id="{input_id}"] option')
        for i in range(options.count()):
            if option_text in (options.nth(i).inner_text() or ""):
                val = options.nth(i).get_attribute("value")
                page.evaluate(f'''
                    var sel = document.getElementById("{input_id}");
                    sel.value = "{val}";
                    sel.dispatchEvent(new Event("change", {{ bubbles: true }}));
                ''')
                break
    wait_for_ajax(page)


# ─── Login via ORCID ────────────────────────────────────────────────────

def login_orcid(page):
    print("[1/6] Navegando para cienciavitae.pt...")
    page.goto(f"{BASE_URL}/")
    wait_for_ajax(page)
    dismiss_cookies(page)

    print("[2/6] Clicando em Login...")
    page.click("a.btn-login")
    wait_for_ajax(page)
    dismiss_cookies(page)

    print("[3/6] Clicando em 'Entrar com ORCID'...")
    orcid_btn = page.locator(
        'button:has-text("ORCID"), '
        'button[id*="orcid"], '
        'input[type="submit"][id*="orcid"]'
    )
    orcid_btn.first.wait_for(timeout=15000)
    orcid_btn.first.click()
    wait_for_ajax(page)
    dismiss_cookies(page)

    print("[4/6] Preenchendo credenciais ORCID...")
    page.wait_for_selector('#username-input, #username, input[type="email"]', timeout=30000)
    dismiss_cookies(page)
    time.sleep(0.5)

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

    page.fill(username_sel, ORCID_EMAIL)
    page.fill(password_sel, ORCID_PASSWORD)

    print("[5/6] Submetendo login ORCID...")
    submit_candidates = [
        '#signin-button', 'button#sign-in-button',
        'button:has-text("Sign in")', 'button:has-text("SIGN IN")',
        'button[type="submit"]',
    ]
    for sel in submit_candidates:
        if page.locator(sel).count() > 0:
            page.locator(sel).first.click()
            break
    wait_for_ajax(page)

    print("[6/6] Aguardando redirecionamento...")
    for attempt in range(12):
        time.sleep(5)
        current_url = page.url
        dismiss_cookies(page)

        try:
            agree = page.locator(
                'input[type="submit"][name="_eventId_proceed"], '
                'button[name="_eventId_proceed"], '
                'input[type="submit"][value="I AGREE"], '
                'input[type="submit"][value="I agree"], '
                'button:has-text("I agree"), '
                'button:has-text("I AGREE")'
            )
            if agree.count() > 0:
                print("  Tela de consentimento detectada, clicando 'I AGREE'...")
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
    print("Login ORCID realizado com sucesso!\n")


# ─── CV Management Navigation ───────────────────────────────────────────

def navigate_to_cv_management(page):
    print("Navegando para Curricula Management...")

    page.click(by_id(ID_PHOTO))
    wait_for_ajax(page)
    time.sleep(0.5)

    cv_mgmt = page.locator('.foto-menu .ui-menuitem-text:has-text("Curricula management")')
    cv_mgmt.first.wait_for(timeout=5000)
    cv_mgmt.first.click()
    wait_for_ajax(page)

    print("Selecionando CV do Simão Pinho...")
    simao_link = page.locator(by_id(ID_SIMAO))
    simao_link.wait_for(timeout=15000)
    simao_link.click()
    wait_for_ajax(page)

    page.wait_for_selector(by_id(ID_MENU_OUTPUTS), timeout=30000)
    wait_for_ajax(page)
    print("CV do Simão Pinho carregado!\n")


def navigate_to_outputs(page):
    print("Navegando para 'Produções'...")
    page.wait_for_selector(by_id(ID_MENU_OUTPUTS), timeout=15000)
    page.click(by_id(ID_MENU_OUTPUTS))
    wait_for_ajax(page)


# ─── Edit logic ─────────────────────────────────────────────────────────

def filter_by_source_type(page):
    print(f"Filtrando por '{SOURCE_FILTER}'...")
    pf_select(page, FILTER_TYPE_ID, SOURCE_FILTER)
    time.sleep(1)


def get_listing_count(page):
    rows = page.locator('#f_producoes\\:producoes_dt_data tr')
    return rows.count()


def get_entry_title(page, index):
    row = page.locator('#f_producoes\\:producoes_dt_data tr').nth(index)
    title_el = row.locator('span.ui-title')
    if title_el.count() > 0:
        return title_el.first.inner_text().strip()
    return "(sem título)"


def edit_entry(page, index):
    acoes_id = f"f_producoes:producoes_dt:{index}:acoes"
    menu_id = f"{acoes_id}-menu"

    page.click(by_id(acoes_id))
    wait_for_ajax(page)
    time.sleep(0.5)

    menu = page.locator(f'[id="{menu_id}"]')
    menu.wait_for(state="visible", timeout=5000)

    edit_btn = menu.locator(
        '.ui-menuitem-text:has-text("Editar"), '
        '.ui-menuitem-link:has-text("Editar"), '
        '.ui-menuitem-text:has-text("Edit"), '
        '.ui-menuitem-link:has-text("Edit")'
    )
    edit_btn.first.click()
    wait_for_ajax(page)
    time.sleep(1)


def change_type(page):
    current_label = page.locator(f'[id="{ID_TYPE}_label"]')
    current_type = current_label.inner_text().strip() if current_label.count() > 0 else ""
    print(f"    Tipo atual: '{current_type}'")

    if current_type == TARGET_TYPE:
        print(f"    Já é '{TARGET_TYPE}', pulando...")
        return False

    pf_select(page, ID_TYPE, TARGET_TYPE)
    time.sleep(0.5)

    new_label = page.locator(f'[id="{ID_TYPE}_label"]')
    new_type = new_label.inner_text().strip() if new_label.count() > 0 else ""
    print(f"    Tipo alterado para: '{new_type}'")
    return True


def confirm_edit(page):
    page.click(by_id(ID_CONFIRM))
    wait_for_ajax(page, timeout=20000)


def cancel_edit(page):
    page.click(by_id(ID_CANCEL))
    wait_for_ajax(page)


# ─── Discovery mode ─────────────────────────────────────────────────────

def run_discover(page):
    """Dump filter options, type dropdown options, and action menu labels."""
    print("\n" + "=" * 70)
    print("  DISCOVERY MODE")
    print("=" * 70)

    # Filter dropdown options
    print("\n  === FILTER TYPE OPTIONS ===")
    filter_input_id = FILTER_TYPE_ID + "_input"
    options = page.locator(f'[id="{filter_input_id}"] option')
    for i in range(options.count()):
        text = options.nth(i).inner_text().strip()
        val = options.nth(i).get_attribute("value") or ""
        print(f"  [{i}] value='{val}' text='{text}'")

    # Click first entry's actions to see menu labels
    print("\n  === ACTION MENU (first entry) ===")
    acoes_id = "f_producoes:producoes_dt:0:acoes"
    menu_id = f"{acoes_id}-menu"
    page.click(by_id(acoes_id))
    wait_for_ajax(page)
    time.sleep(0.5)

    menu = page.locator(f'[id="{menu_id}"]')
    if menu.count() > 0:
        items = menu.locator('.ui-menuitem-text')
        for i in range(items.count()):
            print(f"  [{i}] '{items.nth(i).inner_text().strip()}'")

    # Click Edit to see type dropdown options
    edit_btn = menu.locator(
        '.ui-menuitem-text:has-text("Editar"), '
        '.ui-menuitem-link:has-text("Editar"), '
        '.ui-menuitem-text:has-text("Edit"), '
        '.ui-menuitem-link:has-text("Edit")'
    )
    if edit_btn.count() > 0:
        edit_btn.first.click()
        wait_for_ajax(page)
        time.sleep(1)

        print("\n  === TYPE DROPDOWN OPTIONS (edit form) ===")
        type_input_id = ID_TYPE + "_input"
        type_options = page.locator(f'[id="{type_input_id}"] option')
        for i in range(type_options.count()):
            text = type_options.nth(i).inner_text().strip()
            val = type_options.nth(i).get_attribute("value") or ""
            selected = type_options.nth(i).get_attribute("selected") or ""
            marker = " ← ATUAL" if selected else ""
            print(f"  [{i}] value='{val}' text='{text}'{marker}")

        # Also show current type label
        current = page.locator(f'[id="{ID_TYPE}_label"]')
        if current.count() > 0:
            print(f"\n  Tipo atualmente selecionado: '{current.inner_text().strip()}'")

        cancel_edit(page)

    print("\n" + "=" * 70)
    print("  Discovery concluído!")
    print("=" * 70)


# ─── CLI ─────────────────────────────────────────────────────────────────

def parse_cli_args():
    auto = "--auto" in sys.argv
    discover = "--discover" in sys.argv
    limit = 0
    for arg in sys.argv[1:]:
        if arg.startswith("--limit="):
            limit = int(arg.split("=")[1])
    return auto, discover, limit


def main():
    auto_mode, discover_mode, limit = parse_cli_args()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=SLOW_MO)
        context = browser.new_context(viewport={"width": 1366, "height": 900})
        page = context.new_page()

        login_orcid(page)
        navigate_to_cv_management(page)
        navigate_to_outputs(page)
        time.sleep(2)

        if discover_mode:
            run_discover(page)
            input("\nPressione Enter para fechar o browser...")
            browser.close()
            return

        filter_by_source_type(page)
        time.sleep(1)

        changed = 0
        skipped_in_row = 0
        current_index = 0
        while True:
            remaining = get_listing_count(page)
            if remaining == 0:
                print(f"\nNenhuma entrada '{SOURCE_FILTER}' restante!")
                break

            if current_index >= remaining:
                print(f"\nTodas as {remaining} entradas restantes já são '{TARGET_TYPE}'.")
                break

            if limit > 0 and changed >= limit:
                print(f"\nLimite de {limit} atingido.")
                break

            title = get_entry_title(page, current_index)
            print(f"\n{'=' * 60}")
            print(f"  [{changed + 1}] {title[:80]}  (restantes: {remaining})")
            print(f"{'=' * 60}")

            edit_entry(page, current_index)
            type_changed = change_type(page)

            if not type_changed:
                cancel_edit(page)
                time.sleep(0.5)
                current_index += 1
                skipped_in_row += 1
                continue

            skipped_in_row = 0

            if auto_mode:
                print("    [AUTO] Confirmando...")
            else:
                print("\n    [Enter] Confirmar  |  [s] Saltar  |  [q] Sair")
                action = input("    > ").strip().lower()
                if action == "q":
                    print("\nProcesso interrompido.")
                    cancel_edit(page)
                    break
                elif action == "s":
                    print("    Saltado.")
                    cancel_edit(page)
                    time.sleep(0.5)
                    current_index += 1
                    continue

            confirm_edit(page)
            changed += 1
            current_index = 0
            print(f"    Confirmado! ({changed} alteradas)")

            time.sleep(1)

            try:
                page.wait_for_selector(by_id(ID_MENU_OUTPUTS), timeout=10000)
            except PlaywrightTimeout:
                pass
            navigate_to_outputs(page)
            filter_by_source_type(page)
            time.sleep(0.5)

        print(f"\nProcesso concluído! {changed} entradas alteradas de '{SOURCE_TYPE}' para '{TARGET_TYPE}'.")

        if not auto_mode:
            input("\nPressione Enter para fechar o browser...")
        browser.close()


if __name__ == "__main__":
    main()
