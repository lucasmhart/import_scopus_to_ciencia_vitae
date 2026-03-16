#!/usr/bin/env python3
"""
Discover form fields for 'Resumo em conferência' by logging in,
navigating to the form, and dumping all visible field IDs.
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
ID_CATEGORY = "f_producoes:grp_producao"
ID_TYPE = "f_producoes:tipo_producao"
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
            'button:has-text("Accept all"), '
            'button:has-text("Aceitar todos"), '
            'a:has-text("Accept"), '
            'a:has-text("Aceitar"), '
            '#onetrust-accept-btn-handler'
        )
        if cookie_btn.first.is_visible():
            cookie_btn.first.click()
            time.sleep(0.5)
            print("  Cookies aceites.")
    except Exception:
        pass


def pf_select(page, dropdown_id, option_text):
    label_sel = f'[id="{dropdown_id}_label"]'
    panel_id = dropdown_id + "_panel"
    panel_sel = f'[id="{panel_id}"]'

    try:
        page.click(label_sel)
    except Exception:
        page.click(by_id(dropdown_id))
    time.sleep(0.5)

    try:
        page.wait_for_selector(panel_sel, state="visible", timeout=5000)
        page.locator(f'{panel_sel} li').filter(has_text=option_text).first.click()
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


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=SLOW_MO)
        context = browser.new_context(viewport={"width": 1366, "height": 900})
        page = context.new_page()

        # --- Login ---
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
        print(f"     URL atual: {page.url}")

        # Wait for any text input to appear on the ORCID page
        page.wait_for_selector('input[type="text"], input[type="email"], input:not([type])', timeout=30000)
        dismiss_cookies(page)
        time.sleep(1)

        # Debug: dump all visible inputs on the page
        all_inputs = page.locator('input:visible')
        input_count = all_inputs.count()
        print(f"     Inputs visíveis na página: {input_count}")
        for i in range(input_count):
            inp = all_inputs.nth(i)
            inp_id = inp.get_attribute("id") or ""
            inp_name = inp.get_attribute("name") or ""
            inp_type = inp.get_attribute("type") or ""
            inp_placeholder = inp.get_attribute("placeholder") or ""
            print(f"       [{i}] id='{inp_id}' name='{inp_name}' type='{inp_type}' placeholder='{inp_placeholder}'")

        # Try multiple selectors for the username field
        username_candidates = [
            '#username', '#username-input', 'input[name="userId"]',
            'input[name="username"]', 'input[name="email"]',
            'input[type="email"]', 'input[type="text"]',
        ]
        username_sel = None
        for sel in username_candidates:
            if page.locator(sel).count() > 0:
                username_sel = sel
                print(f"     Username field: {sel}")
                break

        password_candidates = [
            '#password', '#password-input', 'input[name="password"]',
            'input[type="password"]',
        ]
        password_sel = None
        for sel in password_candidates:
            if page.locator(sel).count() > 0:
                password_sel = sel
                print(f"     Password field: {sel}")
                break

        if not username_sel or not password_sel:
            print("     ERRO: Não encontrei campos de login!")
            print(f"     Page HTML snippet: {page.locator('body').inner_html()[:2000]}")
            browser.close()
            return

        page.fill(username_sel, ORCID_EMAIL)
        page.fill(password_sel, ORCID_PASSWORD)

        print("[5] Submetendo login...")
        submit_candidates = [
            '#signin-button', 'button#sign-in-button',
            'button:has-text("Sign in")', 'button:has-text("SIGN IN")',
            'button:has-text("Entrar")',
            'button[type="submit"]', 'input[type="submit"]',
        ]
        for sel in submit_candidates:
            if page.locator(sel).count() > 0:
                print(f"     Submit button: {sel}")
                page.locator(sel).first.click()
                break
        wait_for_ajax(page)

        try:
            authorize_btn = page.locator(
                'button#authorize-button, button:has-text("Authorize"), '
                'button:has-text("Allow")'
            )
            authorize_btn.first.wait_for(timeout=8000)
            authorize_btn.first.click()
            wait_for_ajax(page)
        except PlaywrightTimeout:
            pass

        try:
            agree_btn = page.locator(
                'button[type="submit"][name="_eventId_proceed"], '
                'button:has-text("I agree"), input[type="submit"][value="I agree"]'
            )
            agree_btn.first.wait_for(timeout=8000)
            agree_btn.first.click()
            wait_for_ajax(page)
        except PlaywrightTimeout:
            pass

        print("[6] Aguardando redirecionamento pós-login...")
        # After ORCID login, there may be multiple redirects (ORCID → SAML → Ciência Vitae)
        # Wait and monitor the URL changes
        for attempt in range(12):
            time.sleep(5)
            current_url = page.url
            print(f"     [{attempt+1}] URL: {current_url}")
            dismiss_cookies(page)

            # Check for consent/authorize screens
            if "ciencia-id.pt" in current_url or "login" in current_url:
                # Dump all submit buttons for debugging
                submits = page.locator('input[type="submit"], button[type="submit"], button.btn')
                sub_count = submits.count()
                if sub_count > 0:
                    print(f"     Buttons on page: {sub_count}")
                    for si in range(sub_count):
                        s = submits.nth(si)
                        s_val = s.get_attribute("value") or ""
                        s_name = s.get_attribute("name") or ""
                        s_text = s.inner_text() if s.evaluate("el => el.tagName") == "BUTTON" else s_val
                        print(f"       btn[{si}] name='{s_name}' value='{s_val}' text='{s_text}'")

                # Try to click the agree/proceed button
                try:
                    agree = page.locator(
                        'input[type="submit"][name="_eventId_proceed"], '
                        'button[name="_eventId_proceed"], '
                        'input[type="submit"][value="I agree"], '
                        'input[type="submit"][value="Agree"], '
                        'input[type="submit"][value="Accept"], '
                        'button:has-text("I agree"), '
                        'button:has-text("Agree"), '
                        'button:has-text("Accept")'
                    )
                    if agree.count() > 0:
                        print("     Tela de consentimento detectada, clicando...")
                        agree.first.click()
                        wait_for_ajax(page)
                        continue
                except Exception:
                    pass

            try:
                dismiss_cookies(page)
            except Exception:
                pass

            # Check if we've arrived at Ciência Vitae
            if "cienciavitae" in current_url and "/cv/" in current_url:
                print("     Chegou ao Ciência Vitae!")
                break

            # Also check for the photo or outputs menu
            try:
                if page.locator(by_id(ID_PHOTO)).is_visible() or page.locator(by_id(ID_MENU_OUTPUTS)).is_visible():
                    print("     Elementos do CV detectados!")
                    break
            except Exception:
                pass
        else:
            print("     AVISO: Timeout aguardando Ciência Vitae")
            print(f"     URL final: {page.url}")
            # Dump page content for debugging
            body_text = page.locator('body').inner_text()[:1000]
            print(f"     Body text: {body_text}")

        wait_for_ajax(page)
        print("Login OK!\n")

        # --- CV Management ---
        print("[7] Clicando na foto...")
        page.click(by_id(ID_PHOTO))
        wait_for_ajax(page)
        time.sleep(0.5)

        print("[8] Curriculae management...")
        time.sleep(1)
        # Dump all visible menu items
        menu_items = page.locator('.ui-menuitem-text:visible, .ui-menuitem-link:visible')
        mi_count = menu_items.count()
        print(f"     Menu items visíveis: {mi_count}")
        for i in range(mi_count):
            text = menu_items.nth(i).inner_text().strip()
            print(f"       [{i}] '{text}'")

        # Also dump foto-menu items specifically
        foto_items = page.locator('.foto-menu .ui-menuitem-text')
        fi_count = foto_items.count()
        print(f"     Foto-menu items: {fi_count}")
        for i in range(fi_count):
            text = foto_items.nth(i).inner_text().strip()
            print(f"       [{i}] '{text}'")

        cv_mgmt = page.locator('.foto-menu .ui-menuitem-text:has-text("Curricula management")')
        cv_mgmt.first.wait_for(timeout=5000)
        print(f"     Clicando em: '{cv_mgmt.first.inner_text()}'")
        cv_mgmt.first.click()
        wait_for_ajax(page)

        print("[9] Clicando no Simão...")
        page.locator(by_id(ID_SIMAO)).wait_for(timeout=15000)
        page.click(by_id(ID_SIMAO))
        wait_for_ajax(page)

        page.wait_for_selector(by_id(ID_MENU_OUTPUTS), timeout=30000)
        wait_for_ajax(page)

        # --- Navigate to Outputs ---
        print("[10] Navegando para Outputs...")
        page.click(by_id(ID_MENU_OUTPUTS))
        wait_for_ajax(page)

        # --- Open Add form ---
        print("[11] Clicando em Add...")
        page.wait_for_selector(by_id(ID_BTN_ADD), timeout=10000)
        page.click(by_id(ID_BTN_ADD))
        wait_for_ajax(page)

        print("[12] Selecionando Publicações...")
        pf_select(page, ID_CATEGORY, "Publicações")

        print("[13] Selecionando Resumo em conferência...")
        pf_select(page, ID_TYPE, "Resumo em conferência")

        time.sleep(2)

        # --- DUMP ALL FORM FIELDS ---
        print("\n" + "=" * 70)
        print("  FORM FIELD DISCOVERY - Resumo em conferência")
        print("=" * 70)

        # All input fields
        inputs = page.locator('input:visible')
        count = inputs.count()
        print(f"\n  === INPUT FIELDS ({count}) ===")
        for i in range(count):
            el = inputs.nth(i)
            el_id = el.get_attribute("id") or ""
            el_type = el.get_attribute("type") or ""
            el_name = el.get_attribute("name") or ""
            el_placeholder = el.get_attribute("placeholder") or ""
            if "producoes" in el_id or "producoes" in el_name:
                print(f"  [{i}] type={el_type}")
                print(f"       id={el_id}")
                if el_name and el_name != el_id:
                    print(f"       name={el_name}")
                if el_placeholder:
                    print(f"       placeholder={el_placeholder}")

        # Textareas
        textareas = page.locator('textarea:visible')
        ta_count = textareas.count()
        print(f"\n  === TEXTAREAS ({ta_count}) ===")
        for i in range(ta_count):
            el = textareas.nth(i)
            el_id = el.get_attribute("id") or ""
            if "producoes" in el_id:
                print(f"  [{i}] id={el_id}")

        # Select dropdowns (PrimeFaces)
        selects = page.locator('.ui-selectonemenu:visible')
        sel_count = selects.count()
        print(f"\n  === SELECT DROPDOWNS ({sel_count}) ===")
        for i in range(sel_count):
            sel = selects.nth(i)
            sel_id = sel.get_attribute("id") or ""
            label_el = sel.locator('.ui-selectonemenu-label')
            label_text = label_el.first.inner_text() if label_el.count() > 0 else ""
            if "producoes" in sel_id:
                print(f"  [{i}] id={sel_id}")
                print(f"       current='{label_text}'")

        # Autocomplete fields
        autocompletes = page.locator('.ui-autocomplete:visible')
        ac_count = autocompletes.count()
        print(f"\n  === AUTOCOMPLETE FIELDS ({ac_count}) ===")
        for i in range(ac_count):
            ac = autocompletes.nth(i)
            ac_id = ac.get_attribute("id") or ""
            ac_input = ac.locator('input')
            input_id = ac_input.first.get_attribute("id") if ac_input.count() > 0 else ""
            print(f"  [{i}] container_id={ac_id}")
            print(f"       input_id={input_id}")

        # Labels
        labels = page.locator('label:visible')
        lbl_count = labels.count()
        print(f"\n  === LABELS ({lbl_count}) ===")
        for i in range(lbl_count):
            lbl = labels.nth(i)
            text = lbl.inner_text().strip()
            for_id = lbl.get_attribute("for") or ""
            if text and "producoes" in for_id:
                print(f"  [{i}] '{text}' → for={for_id}")

        # Also dump the accordion inner HTML structure
        print(f"\n  === ACCORDION PANEL IDs ===")
        accordion = page.locator('[id*="producoes_accordion"]')
        if accordion.count() > 0:
            all_ids = page.evaluate('''() => {
                var acc = document.querySelector('[id*="producoes_accordion"]');
                if (!acc) return [];
                var els = acc.querySelectorAll('[id]');
                var result = [];
                for (var el of els) {
                    if (el.offsetParent !== null) {
                        result.push({
                            tag: el.tagName,
                            id: el.id,
                            type: el.type || '',
                            visible: true
                        });
                    }
                }
                return result;
            }''')
            for item in all_ids:
                if item['type'] in ('text', 'hidden', 'textarea', ''):
                    tag = item['tag']
                    if tag in ('INPUT', 'TEXTAREA', 'SELECT', 'DIV', 'LABEL'):
                        print(f"  {tag} id={item['id']} type={item['type']}")

        print("\n" + "=" * 70)
        print("  Discovery concluído!")
        print("=" * 70)

        input("\nPressione Enter para fechar o browser...")
        browser.close()


if __name__ == "__main__":
    main()
