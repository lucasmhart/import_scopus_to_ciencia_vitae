#!/usr/bin/env python3
"""
Discover the structure of the outputs listing page for editing existing entries.
Logs in via Ciência ID, navigates to Outputs, dumps the listing structure, and waits.
"""

import time
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

CIENCIA_ID = "3C1A-992B-30CA"
CIENCIA_PASSWORD = "07623zwqi@Ecust"
BASE_URL = "https://www.cienciavitae.pt"

SLOW_MO = 200
AJAX_WAIT = 0.8

ID_MENU_OUTPUTS = "f_nav:producoes"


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


def navigate_to_outputs(page):
    print("Navegando para 'Outputs'...")
    page.wait_for_selector(by_id(ID_MENU_OUTPUTS), timeout=15000)
    page.click(by_id(ID_MENU_OUTPUTS))
    wait_for_ajax(page)


def dump_listing(page):
    print("\n" + "=" * 70)
    print("  LISTING PAGE DISCOVERY - Outputs")
    print("=" * 70)

    # Sorting / filtering / pagination controls
    print("\n  === CONTROLES (ordenação, filtro, paginação) ===")
    controls = [
        ("Ordenação", "f_producoes:ordenacao"),
        ("Filtro tipo", "f_producoes:filtro_tpo_producao"),
        ("Qtd exibida", "f_producoes:nro_mostrar_list"),
    ]
    for label, ctrl_id in controls:
        sel = page.locator(f'[id="{ctrl_id}_label"]')
        if sel.count() > 0:
            print(f"  {label}: id={ctrl_id} valor='{sel.first.inner_text().strip()}'")

    # Pagination info
    paginators = page.locator('.ui-paginator, [id*="paginator"]')
    for i in range(paginators.count()):
        pg_text = paginators.nth(i).inner_text().strip()[:100]
        pg_id = paginators.nth(i).get_attribute("id") or ""
        print(f"  Paginação: id={pg_id} texto='{pg_text}'")

    # Datatable rows
    rows = page.locator('#f_producoes\\:producoes_dt_data tr')
    row_count = rows.count()
    print(f"\n  === ENTRADAS NA LISTAGEM ({row_count} visíveis) ===")

    for i in range(min(row_count, 5)):
        row = rows.nth(i)
        title_el = row.locator('span.ui-title')
        title = title_el.first.inner_text().strip() if title_el.count() > 0 else "(sem título)"

        meta_spans = row.locator('span.ui-text-small')
        meta_parts = []
        for j in range(meta_spans.count()):
            t = meta_spans.nth(j).inner_text().strip()
            if t:
                meta_parts.append(t)
        meta = " ".join(meta_parts)

        # Action buttons / links
        actions = row.locator('a[id], button[id]')
        action_ids = []
        for j in range(actions.count()):
            aid = actions.nth(j).get_attribute("id") or ""
            action_ids.append(aid)

        print(f"\n  [{i}] {title}")
        print(f"      Meta: {meta}")
        if action_ids:
            print(f"      Ações: {action_ids}")

    # Full HTML of first row for detailed analysis
    if row_count > 0:
        print(f"\n  === HTML DA PRIMEIRA ENTRADA ===")
        html = rows.first.evaluate("el => el.outerHTML")
        print(f"  {html[:2000]}")

    # Check for row-expander (toggler) structure
    togglers = page.locator('.ui-row-toggler')
    print(f"\n  === ROW TOGGLERS: {togglers.count()} ===")
    if togglers.count() > 0:
        print("  (Cada linha tem um toggler para expandir detalhes)")

    print("\n" + "=" * 70)
    print("  Discovery concluído!")
    print("  O browser ficará aberto para exploração manual.")
    print("=" * 70)


def dump_edit_form(page):
    """Dump the edit form fields after clicking Edit on an entry."""
    print("\n" + "=" * 70)
    print("  EDIT FORM DISCOVERY")
    print("=" * 70)

    # Dropdowns (tipo, categoria, etc.)
    print("\n  === SELECT DROPDOWNS ===")
    selects = page.locator('.ui-selectonemenu:visible')
    for i in range(selects.count()):
        sel = selects.nth(i)
        sel_id = sel.get_attribute("id") or ""
        label_el = sel.locator('.ui-selectonemenu-label')
        label_text = label_el.first.inner_text() if label_el.count() > 0 else ""
        if "producoes" in sel_id:
            print(f"  [{i}] id={sel_id}")
            print(f"       current='{label_text}'")

    # Input fields
    print("\n  === INPUT FIELDS ===")
    inputs = page.locator('input:visible')
    for i in range(inputs.count()):
        el = inputs.nth(i)
        el_id = el.get_attribute("id") or ""
        el_type = el.get_attribute("type") or ""
        el_val = el.input_value() if el_type in ("text", "") else ""
        if "producoes" in el_id:
            print(f"  type={el_type} id={el_id}")
            if el_val:
                print(f"       value='{el_val[:80]}'")

    # Textareas
    print("\n  === TEXTAREAS ===")
    textareas = page.locator('textarea:visible')
    for i in range(textareas.count()):
        el = textareas.nth(i)
        el_id = el.get_attribute("id") or ""
        if "producoes" in el_id:
            print(f"  id={el_id}")

    # Labels
    print("\n  === LABELS ===")
    labels = page.locator('label:visible')
    for i in range(labels.count()):
        lbl = labels.nth(i)
        text = lbl.inner_text().strip()
        for_id = lbl.get_attribute("for") or ""
        if text and "producoes" in for_id:
            print(f"  '{text}' → for={for_id}")

    # Buttons (confirm, cancel)
    print("\n  === BUTTONS ===")
    buttons = page.locator('button:visible, a.ui-commandlink:visible')
    for i in range(buttons.count()):
        btn = buttons.nth(i)
        btn_id = btn.get_attribute("id") or ""
        btn_text = btn.inner_text().strip()[:50]
        if btn_text and ("producoes" in btn_id or "confirm" in btn_id.lower()):
            print(f"  id={btn_id} text='{btn_text}'")

    # Context menu / popup that appeared after clicking acoes
    print("\n  === MENUS / POPUPS ===")
    menus = page.locator('.ui-menu:visible, .ui-overlaypanel:visible, .ui-tieredmenu:visible')
    for i in range(menus.count()):
        menu = menus.nth(i)
        menu_id = menu.get_attribute("id") or "(no id)"
        menu_text = menu.inner_text().strip()[:200]
        print(f"  [{i}] id={menu_id}")
        print(f"       text='{menu_text}'")

        items = menu.locator('.ui-menuitem-text, .ui-menuitem-link')
        for j in range(items.count()):
            item_text = items.nth(j).inner_text().strip()
            item_id = items.nth(j).get_attribute("id") or ""
            if item_text:
                print(f"       item: '{item_text}' id={item_id}")

    print("\n" + "=" * 70)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=SLOW_MO)
        context = browser.new_context(viewport={"width": 1366, "height": 900})
        page = context.new_page()

        login(page)
        navigate_to_outputs(page)
        time.sleep(2)

        # Step 1: Click on the actions button of the first entry
        print("Clicando no botão de ações da primeira entrada...")
        acoes_id = "f_producoes:producoes_dt:0:acoes"
        page.click(by_id(acoes_id))
        wait_for_ajax(page)
        time.sleep(1)

        # Dump the action menu that appeared
        print("\n--- Menu de ações ---")
        menus = page.locator('.ui-menu:visible, .ui-overlaypanel:visible, .ui-tieredmenu:visible')
        for i in range(menus.count()):
            menu = menus.nth(i)
            menu_id = menu.get_attribute("id") or "(no id)"
            items = menu.locator('.ui-menuitem-text')
            print(f"  Menu id={menu_id}")
            for j in range(items.count()):
                print(f"    [{j}] '{items.nth(j).inner_text().strip()}'")

        # Step 2: Click "Edit"
        print("\nClicando em 'Edit'...")
        edit_btn = page.locator('.ui-menuitem-text:has-text("Edit"), .ui-menuitem-link:has-text("Edit")')
        if edit_btn.count() > 0:
            edit_btn.first.click()
            wait_for_ajax(page)
            time.sleep(2)

            # Step 3: Dump the edit form
            dump_edit_form(page)
        else:
            print("  AVISO: Botão 'Edit' não encontrado. Tentando variantes...")
            edit_btn = page.locator('.ui-menuitem-text:visible')
            for i in range(edit_btn.count()):
                print(f"    [{i}] '{edit_btn.nth(i).inner_text().strip()}'")

        input("\nPressione Enter para fechar o browser...")
        browser.close()


if __name__ == "__main__":
    main()
