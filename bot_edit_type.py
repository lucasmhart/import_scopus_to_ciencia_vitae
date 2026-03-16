#!/usr/bin/env python3
"""
bot_edit_type.py - Change the publication type of all 'Journal article'
entries to 'Magazine article' in Ciência Vitae.

Usage:
    ./venv/bin/python bot_edit_type.py               # interactive mode
    ./venv/bin/python bot_edit_type.py --auto         # auto-confirm
    ./venv/bin/python bot_edit_type.py --limit=5      # process only 5
"""

import sys
import time
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

CIENCIA_ID = "3C1A-992B-30CA"
CIENCIA_PASSWORD = "07623zwqi@Ecust"
BASE_URL = "https://www.cienciavitae.pt"

SLOW_MO = 300
AJAX_WAIT = 0.8

ID_MENU_OUTPUTS = "f_nav:producoes"
ID_TYPE = "f_producoes:tipo_producao"
ID_CONFIRM = "f_producoes:confirm"
ID_CANCEL = "f_producoes:j_idt1704"
FILTER_TYPE_ID = "f_producoes:filtro_tpo_producao"
SHOW_COUNT_ID = "f_producoes:nro_mostrar_list"

SOURCE_TYPE = "Magazine article"
TARGET_TYPE = "Journal article"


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


def login(page):
    print("[1/5] Navegando para cienciavitae.pt...")
    page.goto(f"{BASE_URL}/")
    wait_for_ajax(page)
    dismiss_cookies(page)

    print("[2/5] Clicando em Login...")
    page.click("a.btn-login")
    wait_for_ajax(page)
    dismiss_cookies(page)

    print("[3/5] Clicando em 'Entrar com Ciencia ID'...")
    page.wait_for_selector("button.colorLogin", timeout=15000)
    page.click("button.colorLogin")
    wait_for_ajax(page)
    dismiss_cookies(page)

    print("[4/5] Preenchendo credenciais...")
    page.wait_for_selector(
        'input[name="j_username"], input#username, input[type="text"]',
        timeout=20000,
    )

    username_sel = (
        'input[name="j_username"]'
        if page.locator('input[name="j_username"]').count() > 0
        else 'input#username'
        if page.locator('input#username').count() > 0
        else 'input[type="text"]'
    )
    password_sel = (
        'input[name="j_password"]'
        if page.locator('input[name="j_password"]').count() > 0
        else 'input#password'
        if page.locator('input#password').count() > 0
        else 'input[type="password"]'
    )

    page.fill(username_sel, CIENCIA_ID)
    page.fill(password_sel, CIENCIA_PASSWORD)

    print("[5/5] Submetendo login...")
    submit = page.locator('button[type="submit"], input[type="submit"]').first
    submit.click()
    wait_for_ajax(page)

    try:
        agree_btn = page.locator(
            'button[type="submit"][name="_eventId_proceed"], '
            'input[type="submit"][value="I agree"], '
            'button:has-text("I agree"), '
            'input[type="submit"][name="_eventId_proceed"]'
        )
        agree_btn.first.wait_for(timeout=8000)
        print("  Tela de consentimento detectada, clicando 'I agree'...")
        agree_btn.first.click()
        wait_for_ajax(page)
    except PlaywrightTimeout:
        pass

    page.wait_for_selector(by_id(ID_MENU_OUTPUTS), timeout=60000)
    wait_for_ajax(page)
    print("Login realizado com sucesso!\n")


def navigate_to_outputs(page):
    print("Navegando para 'Outputs'...")
    page.wait_for_selector(by_id(ID_MENU_OUTPUTS), timeout=15000)
    page.click(by_id(ID_MENU_OUTPUTS))
    wait_for_ajax(page)


def filter_by_journal_article(page):
    """Filter the listing to show only 'Journal article' entries."""
    print(f"Filtrando por '{SOURCE_TYPE}'...")
    pf_select(page, FILTER_TYPE_ID, SOURCE_TYPE)
    time.sleep(1)


def get_listing_count(page):
    """Get the number of entries currently visible in the datatable."""
    rows = page.locator('#f_producoes\\:producoes_dt_data tr')
    return rows.count()


def get_entry_title(page, index):
    """Get the title of entry at given index."""
    row = page.locator(f'#f_producoes\\:producoes_dt_data tr').nth(index)
    title_el = row.locator('span.ui-title')
    if title_el.count() > 0:
        return title_el.first.inner_text().strip()
    return "(sem título)"


def edit_entry(page, index):
    """Click actions → Edit for the entry at the given index."""
    acoes_id = f"f_producoes:producoes_dt:{index}:acoes"
    menu_id = f"{acoes_id}-menu"

    page.click(by_id(acoes_id))
    wait_for_ajax(page)
    time.sleep(0.5)

    menu = page.locator(f'[id="{menu_id}"]')
    menu.wait_for(state="visible", timeout=5000)

    edit_btn = menu.locator('.ui-menuitem-text:has-text("Edit"), .ui-menuitem-link:has-text("Edit")')
    edit_btn.first.click()
    wait_for_ajax(page)
    time.sleep(1)


def change_type_to_magazine(page):
    """Change the Type dropdown from 'Journal article' to 'Magazine article'."""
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
    """Click the Confirm button."""
    page.click(by_id(ID_CONFIRM))
    wait_for_ajax(page, timeout=20000)


def cancel_edit(page):
    """Click the Cancel button."""
    page.click(by_id(ID_CANCEL))
    wait_for_ajax(page)


def parse_cli_args():
    auto = "--auto" in sys.argv
    limit = 0
    for arg in sys.argv[1:]:
        if arg.startswith("--limit="):
            limit = int(arg.split("=")[1])
    return auto, limit


def main():
    auto_mode, limit = parse_cli_args()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=SLOW_MO)
        context = browser.new_context(viewport={"width": 1366, "height": 900})
        page = context.new_page()

        login(page)
        navigate_to_outputs(page)
        time.sleep(1)

        filter_by_journal_article(page)
        time.sleep(1)

        changed = 0
        while True:
            remaining = get_listing_count(page)
            if remaining == 0:
                print(f"\nNenhuma entrada '{SOURCE_TYPE}' restante!")
                break

            if limit > 0 and changed >= limit:
                print(f"\nLimite de {limit} atingido.")
                break

            title = get_entry_title(page, 0)
            print(f"\n{'=' * 60}")
            print(f"  [{changed + 1}] {title[:80]}  (restantes: {remaining})")
            print(f"{'=' * 60}")

            edit_entry(page, 0)
            type_changed = change_type_to_magazine(page)

            if not type_changed:
                cancel_edit(page)
                time.sleep(0.5)
                navigate_to_outputs(page)
                filter_by_journal_article(page)
                continue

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
                    navigate_to_outputs(page)
                    filter_by_journal_article(page)
                    continue

            confirm_edit(page)
            changed += 1
            print(f"    Confirmado! ({changed} alteradas)")

            time.sleep(1)

            try:
                page.wait_for_selector(by_id(ID_MENU_OUTPUTS), timeout=10000)
            except PlaywrightTimeout:
                pass
            navigate_to_outputs(page)
            filter_by_journal_article(page)
            time.sleep(0.5)

        print(f"\nProcesso concluído! {changed} entradas alteradas de '{SOURCE_TYPE}' para '{TARGET_TYPE}'.")

        if not auto_mode:
            input("\nPressione Enter para fechar o browser...")
        browser.close()


if __name__ == "__main__":
    main()
