#!/usr/bin/env python3
"""
bot_simao.py - Insert conference abstracts from the 'simoes' table
into Ciência Vitae via ORCID login and CV management.

Usage:
    ./venv/bin/python bot_simao.py                  # interactive mode
    ./venv/bin/python bot_simao.py --auto           # auto-confirm
    ./venv/bin/python bot_simao.py --limit=3        # process 3 entries
    ./venv/bin/python bot_simao.py --status         # show progress
    ./venv/bin/python bot_simao.py --reset          # mark all pending
    ./venv/bin/python bot_simao.py --full-check     # verify inserted entries against live listing
"""

import os
import sqlite3
import sys
import time
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

load_dotenv()

ORCID_EMAIL = os.getenv("ORCID_EMAIL", "")
ORCID_PASSWORD = os.getenv("ORCID_PASSWORD", "")
DB_FILE = "publications.db"
BASE_URL = "https://www.cienciavitae.pt"

SLOW_MO = 300
AJAX_WAIT = 0.8

# ─── PrimeFaces IDs (discovered from live form) ─────────────────────────

ID_MENU_OUTPUTS = "f_nav:producoes"
ID_BTN_ADD = "f_producoes:j_idt126"
ID_CATEGORY = "f_producoes:grp_producao"
ID_TYPE = "f_producoes:tipo_producao"

ID_TITLE = "f_producoes:producoes_accordion:txt_titulo-publicacao-conferencia"
ID_CONFERENCE_NAME = "f_producoes:producoes_accordion:nme_conferencia_input"
ID_COUNTRY = "f_producoes:producoes_accordion:sgl_pais_s"
ID_CITY = "f_producoes:producoes_accordion:txt_cidade_s"
ID_YEAR = "f_producoes:producoes_accordion:dta_data_p:dta_data_p_year"

ID_ADD_OTHER_AUTHOR = (
    "f_producoes:producoes_accordion:producao_coautores_n:"
    "producao_coautores_n_btn_add_other_author"
)

ID_CONFIRM = "f_producoes:confirm"
ID_CANCEL = "f_producoes:j_idt1704"

ID_PHOTO = "f_header:topFoto"
ID_SIMAO = "f_gestao:gestao_cv_dt:0:j_idt129"

# ─── Country name mapping (DB variants → Portuguese dropdown names) ──────

COUNTRY_MAP = {
    "EUA": "Estados Unidos",
    "Escócia": "Reino Unido",
    "Suiça": "Suíça",
    "Austria": "Áustria",
    "India": "Índia",
    "Russia": "Rússia",
    "Grécia": "Grécia",
    "Polónia": "Polónia",
    "Estónia": "Estónia",
    "República Checa": "República Checa",
    "Canadá": "Canadá",
    "África do Sul": "África do Sul",
}


# ─── SQLite helpers ──────────────────────────────────────────────────────

def get_pending(conn):
    return conn.execute(
        "SELECT * FROM simoes WHERE status = 'pending' ORDER BY id"
    ).fetchall()


def mark_inserted(conn, row_id):
    conn.execute(
        "UPDATE simoes SET status = 'inserted', inserted_at = datetime('now') WHERE id = ?",
        (row_id,),
    )
    conn.commit()


def mark_skipped(conn, row_id):
    conn.execute(
        "UPDATE simoes SET status = 'skipped' WHERE id = ?",
        (row_id,),
    )
    conn.commit()


def print_progress(conn):
    total = conn.execute("SELECT COUNT(*) FROM simoes").fetchone()[0]
    inserted = conn.execute("SELECT COUNT(*) FROM simoes WHERE status = 'inserted'").fetchone()[0]
    skipped = conn.execute("SELECT COUNT(*) FROM simoes WHERE status = 'skipped'").fetchone()[0]
    pending = conn.execute("SELECT COUNT(*) FROM simoes WHERE status = 'pending'").fetchone()[0]
    print(f"  Progresso: {inserted} inseridas | {skipped} saltadas | {pending} pendentes | {total} total")


# ─── Playwright helpers ─────────────────────────────────────────────────

def by_id(pf_id):
    return f'[id="{pf_id}"]'


def wait_for_ajax(page, timeout=15000):
    try:
        page.wait_for_load_state("networkidle", timeout=timeout)
    except PlaywrightTimeout:
        pass
    time.sleep(AJAX_WAIT)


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

        # If the dropdown has a filter input, use it to narrow down the list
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


def normalize_country(country_raw):
    """Map DB country names to the exact Portuguese name in the dropdown.
    Most names pass through unchanged; only abbreviations/variants need mapping."""
    if not country_raw:
        return ""
    name = country_raw.strip()
    return COUNTRY_MAP.get(name, name)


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
            print("  Banner de cookies aceite.")
    except Exception:
        pass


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
    # After ORCID login, handle SAML consent screen and redirects
    for attempt in range(12):
        time.sleep(5)
        current_url = page.url
        dismiss_cookies(page)

        # Handle SAML/Ciência ID consent screen ("I AGREE")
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
    print("Navegando para 'Outputs'...")
    page.wait_for_selector(by_id(ID_MENU_OUTPUTS), timeout=15000)
    page.click(by_id(ID_MENU_OUTPUTS))
    wait_for_ajax(page)


# ─── Author handling ────────────────────────────────────────────────────

def parse_authors(authors_str):
    if not authors_str:
        return []
    return [a.strip() for a in authors_str.split(",") if a.strip()]


def add_author_via_extended_search(page, author_name):
    page.evaluate("producao_coautores_n_showAdvSearchDlg()")
    wait_for_ajax(page)

    dlg = page.locator(
        '.ui-dialog:visible:has-text("author"), '
        '.ui-dialog:visible:has-text("autor")'
    )
    dlg.first.wait_for(state="visible", timeout=8000)

    # PT: "Adicionar autor sem identificador" / EN: "Add author without identifier"
    no_id_btn = dlg.locator(
        'a:has-text("sem identificador"), '
        'a:has-text("without identifier"), '
        'button:has-text("sem identificador"), '
        'button:has-text("without identifier")'
    )
    no_id_btn.first.click()
    wait_for_ajax(page)

    name_inputs = dlg.locator('input[type="text"]:visible')
    name_inputs.nth(0).fill(author_name)
    name_inputs.nth(1).fill(author_name)
    time.sleep(0.2)

    # PT: "Adicionar" / EN: "Add"
    add_btn = dlg.locator(
        'button:has-text("Adicionar"), a:has-text("Adicionar"), '
        'button:has-text("Add"), a:has-text("Add")'
    )
    add_btn.first.click()
    wait_for_ajax(page)

    # Check for error/warning inside the dialog after clicking Add
    dlg_errors = dlg.locator(
        '.ui-message-error:visible, .ui-messages-error:visible, '
        '.ui-message-warn:visible, .ui-messages-warn:visible'
    )
    if dlg_errors.count() > 0:
        for i in range(dlg_errors.count()):
            err_txt = dlg_errors.nth(i).inner_text().strip()
            if err_txt:
                print(f"    ⚠ Erro no diálogo do autor: {err_txt}")
        raise Exception(f"Erro ao adicionar autor '{author_name}' no diálogo")


def count_authors_in_list(page):
    """Count how many authors are currently visible in the coautores list."""
    visible = page.locator(
        '[id*="producao_coautores_n"] .ui-coautores-citation-name, '
        '[id*="producao_coautores_n"] .ui-coautores-name, '
        '[id*="producao_coautores_n"] span.coautor-name, '
        '[id*="producao_coautores_n_dt_list"] td'
    )
    names = []
    for i in range(visible.count()):
        text = visible.nth(i).inner_text().strip()
        if text:
            names.append(text)
    return len(names)


MAX_AUTHOR_RETRIES = 2


def add_single_author(page, author_name, is_first):
    if not is_first:
        btn = page.locator(by_id(ID_ADD_OTHER_AUTHOR))
        try:
            btn.wait_for(state="visible", timeout=5000)
            page.wait_for_function(
                f'!document.getElementById("{ID_ADD_OTHER_AUTHOR}").disabled',
                timeout=5000,
            )
        except PlaywrightTimeout:
            pass
        btn.click()
        wait_for_ajax(page)

    # Type name in autocomplete then add via extended search
    ac_input = page.locator(".ui-coautores-autocomplete-input").last
    ac_input.click()
    ac_input.fill(author_name)
    time.sleep(1)

    add_author_via_extended_search(page, author_name)


def add_authors(page, authors_str):
    authors = parse_authors(authors_str)
    if not authors:
        return

    print(f"  Adicionando {len(authors)} autores...")
    for i, author in enumerate(authors):
        is_first = i == 0
        print(f"    [{i + 1}/{len(authors)}] {author}")

        before_count = count_authors_in_list(page)

        for attempt in range(1, MAX_AUTHOR_RETRIES + 1):
            try:
                if attempt > 1:
                    print(f"      Tentativa {attempt}/{MAX_AUTHOR_RETRIES}...")
                    is_first = False
                add_single_author(page, author, is_first)
            except Exception as e:
                print(f"    AVISO: Erro ao adicionar autor '{author}': {e}")
                continue

            time.sleep(0.5)
            after_count = count_authors_in_list(page)
            if after_count > before_count:
                break

            print(f"      ⚠ Autor não apareceu na lista (antes={before_count}, depois={after_count}). Tentando novamente...")
        else:
            print(f"    ⚠ Falha ao adicionar '{author}' após {MAX_AUTHOR_RETRIES} tentativas.")


# ─── Validation ─────────────────────────────────────────────────────────

def validate_authors(page, authors_str):
    """Check that added authors appear in the coautores list."""
    expected = parse_authors(authors_str)
    if not expected:
        return

    visible_authors = page.locator(
        '[id*="producao_coautores_n"] .ui-coautores-citation-name, '
        '[id*="producao_coautores_n"] .ui-coautores-name, '
        '[id*="producao_coautores_n"] span.coautor-name, '
        '[id*="producao_coautores_n_dt_list"] td'
    )
    count = visible_authors.count()
    found_names = []
    for i in range(count):
        text = visible_authors.nth(i).inner_text().strip()
        if text:
            found_names.append(text)

    if count == 0:
        print(f"  ⚠ AVISO: Nenhum autor visível na lista!")
    else:
        print(f"  Autores na lista: {count} encontrados")

    missing = []
    for author in expected:
        surname = author.split()[-1].lower() if author.split() else ""
        if surname and not any(surname in name.lower() for name in found_names):
            missing.append(author)

    if missing:
        print(f"  ⚠ AVISO: Autores possivelmente em falta: {', '.join(missing)}")


def check_form_errors(page):
    """Check for validation error messages on the form. Returns True if errors found."""
    error_msgs = page.locator(
        '.ui-message-error:visible, '
        '.ui-messages-error:visible, '
        '.ui-growl-message:visible, '
        '.ui-message-error-detail:visible'
    )
    error_count = error_msgs.count()
    if error_count > 0:
        print(f"  ⚠ ERRO no formulário:")
        for i in range(error_count):
            text = error_msgs.nth(i).inner_text().strip()
            if text:
                print(f"    - {text}")
        return True
    return False


# ─── Form filling ───────────────────────────────────────────────────────

def open_add_form(page):
    print("  Abrindo formulario (Add > Publicações > Resumo em conferência)...")
    page.wait_for_selector(by_id(ID_BTN_ADD), timeout=10000)
    page.click(by_id(ID_BTN_ADD))
    wait_for_ajax(page)

    pf_select(page, ID_CATEGORY, "Publicações")
    pf_select(page, ID_TYPE, "Resumo em conferência")


def fill_conference_form(page, entry):
    title = entry["title"]
    conference = entry["conference"]
    city = entry["city"]
    country_pt = entry["country"]
    year = entry["year"]
    authors = entry["authors"]

    country = normalize_country(country_pt)

    # Title (plain text input)
    if title:
        page.fill(by_id(ID_TITLE), title)
        time.sleep(0.3)

    # Conference name (autocomplete - fill directly and dismiss)
    if conference:
        conf_input = page.locator(by_id(ID_CONFERENCE_NAME))
        conf_input.click()
        conf_input.fill(conference)
        time.sleep(1)
        conf_input.press("Escape")
        time.sleep(0.3)

    # Country (dropdown in Portuguese)
    if country:
        try:
            pf_select(page, ID_COUNTRY, country)
        except Exception:
            print(f"    AVISO: País '{country}' não encontrado no dropdown")

    # City (plain text input)
    if city:
        page.fill(by_id(ID_CITY), city)
        time.sleep(0.2)

    # Year (dropdown)
    if year:
        pf_select(page, ID_YEAR, year)

    # Authors
    add_authors(page, authors)

    # Validate: check that authors appear in the list
    validate_authors(page, authors)

    print("  Campos preenchidos!")


# ─── Display ─────────────────────────────────────────────────────────────

def print_summary(entry, idx, total):
    print(f"\n{'=' * 60}")
    print(f"  Conferência #{idx} (de {total})")
    print(f"  Título     : {entry['title'][:70]}")
    print(f"  Conferência: {entry['conference'][:50]}")
    print(f"  Local      : {entry['city']}, {entry['country']}")
    print(f"  Ano        : {entry['year']}")
    print(f"  Tipo       : {entry['presentation_type']} ({entry['scope']})")
    print(f"  Autores    : {entry['authors'][:60]}...")
    print(f"{'=' * 60}")


# ─── Main ────────────────────────────────────────────────────────────────

def parse_cli_args():
    auto = "--auto" in sys.argv
    status = "--status" in sys.argv
    reset = "--reset" in sys.argv
    full_check = "--full-check" in sys.argv
    limit = 0
    for arg in sys.argv[1:]:
        if arg.startswith("--limit="):
            limit = int(arg.split("=")[1])
    return auto, status, reset, full_check, limit


# ─── Full-check: compare DB vs live listing ──────────────────────────────

def get_all_listing_titles(page):
    """Extract all visible publication titles from the outputs listing page."""
    # Filter by "Resumo em conferência" to only see our entries
    print("  Filtrando por 'Resumo em conferência'...")
    pf_select(page, "f_producoes:filtro_tpo_producao", "Resumo em conferência")
    time.sleep(1)

    # Show all entries (no pagination)
    print("  Selecionando 'Todos' para exibir tudo...")
    pf_select(page, "f_producoes:nro_mostrar_list", "Todos")
    time.sleep(2)

    # Extract titles
    title_elements = page.locator('#f_producoes\\:producoes_dt_data span.ui-title')
    count = title_elements.count()
    titles = []
    for i in range(count):
        text = title_elements.nth(i).inner_text().strip()
        if text:
            titles.append(text)

    print(f"  {len(titles)} títulos encontrados na listagem.")
    return titles


def normalize_title(title):
    """Normalize a title for fuzzy comparison (lowercase, strip whitespace/punctuation)."""
    import re
    return re.sub(r'\s+', ' ', title.lower().strip())


def run_full_check(conn, page):
    """Compare DB entries marked as 'inserted' against the live listing."""
    print("\n" + "=" * 60)
    print("  FULL-CHECK: Verificando entradas inseridas")
    print("=" * 60)

    inserted = conn.execute(
        "SELECT id, title FROM simoes WHERE status = 'inserted' ORDER BY id"
    ).fetchall()

    if not inserted:
        print("  Nenhuma entrada marcada como 'inserted' no banco.")
        return

    print(f"  {len(inserted)} entradas marcadas como 'inserted' no banco.")

    navigate_to_outputs(page)
    listing_titles = get_all_listing_titles(page)

    listing_normalized = [normalize_title(t) for t in listing_titles]

    not_found = []
    found_count = 0
    for row in inserted:
        db_title = normalize_title(row["title"])
        if any(db_title in lt or lt in db_title for lt in listing_normalized):
            found_count += 1
        else:
            not_found.append(row)

    print(f"\n  Resultado:")
    print(f"    ✓ Encontrados na listagem: {found_count}")
    print(f"    ✗ NÃO encontrados:         {len(not_found)}")

    if not_found:
        print(f"\n  Entradas não encontradas (serão marcadas como 'pending'):")
        for row in not_found:
            print(f"    - [id={row['id']}] {row['title'][:80]}")
            conn.execute(
                "UPDATE simoes SET status = 'pending', inserted_at = NULL WHERE id = ?",
                (row["id"],),
            )
        conn.commit()
        print(f"\n  {len(not_found)} entradas remarcadas como pendentes.")
    else:
        print("\n  Todas as entradas inseridas foram confirmadas na listagem!")

    print("=" * 60)


def main():
    auto_mode, show_status, reset, full_check, limit = parse_cli_args()

    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row

    if show_status:
        print_progress(conn)
        conn.close()
        return

    if reset:
        conn.execute("UPDATE simoes SET status = 'pending', inserted_at = NULL")
        conn.commit()
        print("Todos os registros da tabela simoes foram marcados como pendentes.")
        conn.close()
        return

    if full_check:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False, slow_mo=SLOW_MO)
            context = browser.new_context(viewport={"width": 1366, "height": 900})
            page = context.new_page()

            login_orcid(page)
            navigate_to_cv_management(page)
            run_full_check(conn, page)

            print_progress(conn)
            input("\nPressione Enter para fechar o browser...")
            browser.close()
        conn.close()
        return

    pending = get_pending(conn)
    total = conn.execute("SELECT COUNT(*) FROM simoes").fetchone()[0]

    print(f"Total de {total} conferências na tabela simoes")
    print_progress(conn)

    if not pending:
        print("\nTodas as conferências já foram processadas!")
        conn.close()
        return

    if limit > 0:
        pending = pending[:limit]
        print(f"\nProcessando {len(pending)} conferências (limite: {limit}).\n")
    else:
        print(f"\n{len(pending)} conferências pendentes para processar.\n")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=SLOW_MO)
        context = browser.new_context(viewport={"width": 1366, "height": 900})
        page = context.new_page()

        login_orcid(page)
        navigate_to_cv_management(page)
        navigate_to_outputs(page)

        processed = 0
        for entry in pending:
            entry = dict(entry)
            idx = entry["id"]

            print_summary(entry, idx, total)
            print_progress(conn)

            open_add_form(page)
            fill_conference_form(page, entry)

            # Pre-confirm validation
            has_form_errors = check_form_errors(page)

            if has_form_errors:
                print("  ⚠ Erros detectados no formulário. Saltando esta entrada.")
                page.click(by_id(ID_CANCEL))
                wait_for_ajax(page)
                continue

            if auto_mode:
                print("\n  [AUTO] Confirmando automaticamente...")
                action = ""
            else:
                print("\n  [Enter] Confirmar  |  [s] Saltar  |  [q] Sair")
                action = input("  > ").strip().lower()

            if action == "q":
                print("\nProcesso interrompido.")
                print_progress(conn)
                print("Execute novamente para retomar de onde parou.")
                break
            elif action == "s":
                print("  Conferência saltada.")
                mark_skipped(conn, idx)
                page.click(by_id(ID_CANCEL))
                wait_for_ajax(page)
            else:
                page.click(by_id(ID_CONFIRM))
                wait_for_ajax(page, timeout=20000)

                # Check for errors after confirm click
                post_errors = check_form_errors(page)
                if post_errors:
                    print("  ⚠ Erros após confirmar. Entrada NÃO marcada como inserida.")
                    try:
                        page.click(by_id(ID_CANCEL))
                        wait_for_ajax(page)
                    except Exception:
                        pass
                else:
                    mark_inserted(conn, idx)
                    processed += 1
                    print(f"  Conferência #{idx} confirmada e marcada como inserida!")

            time.sleep(1)
            try:
                page.wait_for_selector(by_id(ID_BTN_ADD), timeout=10000)
            except PlaywrightTimeout:
                navigate_to_outputs(page)

        print(f"\nProcesso concluído! {processed} conferências inseridas nesta sessão.")
        print_progress(conn)
        if not auto_mode:
            input("Pressione Enter para fechar o browser...")
        browser.close()

    conn.close()


if __name__ == "__main__":
    main()
