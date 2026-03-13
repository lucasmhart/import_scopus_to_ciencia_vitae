import csv
import os
import sqlite3
import sys
import time
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

load_dotenv()

CIENCIA_ID = os.getenv("CIENCIA_ID")
CIENCIA_PASSWORD = os.getenv("CIENCIA_PASSWORD")
CSV_FILE = "scopus.csv"
DB_FILE = "publications.db"
BASE_URL = "https://www.cienciavitae.pt"

SLOW_MO = 300
AJAX_WAIT = 0.8

# ─── PrimeFaces IDs ─────────────────────────────────────────────────────

ID_MENU_OUTPUTS = "f_nav:producoes"
ID_BTN_ADD = "f_producoes:j_idt126"
ID_CATEGORY = "f_producoes:grp_producao"
ID_TYPE = "f_producoes:tipo_producao"

ID_TITLE = "f_producoes:producoes_accordion:txt_titulo"
ID_MAGAZINE = "f_producoes:producoes_accordion:txt_titulo_complementar"
ID_VOLUME = "f_producoes:producoes_accordion:nro_volume"
ID_ISSUE = "f_producoes:producoes_accordion:nro_edicao_numero"
ID_PAGE_START = "f_producoes:producoes_accordion:nro_pagina_inicial"
ID_PAGE_END = "f_producoes:producoes_accordion:nro_pagina_final"
ID_YEAR = "f_producoes:producoes_accordion:dta_data_p:dta_data_p_year"
ID_URL = "f_producoes:producoes_accordion:url_producao"

ID_IDENTIFIER_ADD = "f_producoes:producoes_accordion:j_idt608"

ID_AUTHOR_AC_ROW0 = (
    "f_producoes:producoes_accordion:producao_coautores_n:"
    "producao_coautores_n_dt_list:0:"
    "producao_coautores_n_autocomplete_relacionados_input"
)
ID_ADD_OTHER_AUTHOR = (
    "f_producoes:producoes_accordion:producao_coautores_n:"
    "producao_coautores_n_btn_add_other_author"
)

ID_CONFIRM = "f_producoes:confirm"
ID_CANCEL = "f_producoes:j_idt1704"


# ─── SQLite tracking ────────────────────────────────────────────────────

def init_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS publications (
            row_num   INTEGER PRIMARY KEY,
            eid       TEXT UNIQUE,
            doi       TEXT,
            title     TEXT,
            year      TEXT,
            source    TEXT,
            status    TEXT DEFAULT 'pending',
            inserted_at TEXT
        )
    """)
    conn.commit()
    return conn


def import_csv_to_db(conn):
    """Import CSV rows into the DB if they aren't there yet."""
    existing = conn.execute("SELECT COUNT(*) FROM publications").fetchone()[0]
    if existing > 0:
        return

    with open(CSV_FILE, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            conn.execute(
                """INSERT OR IGNORE INTO publications
                   (row_num, eid, doi, title, year, source, status)
                   VALUES (?, ?, ?, ?, ?, ?, 'pending')""",
                (
                    i + 1,
                    row.get("EID", "").strip(),
                    row.get("DOI", "").strip(),
                    row.get("Title", "").strip(),
                    row.get("Year", "").strip(),
                    row.get("Source title", "").strip(),
                ),
            )
    conn.commit()


def mark_inserted(conn, row_num):
    conn.execute(
        "UPDATE publications SET status = 'inserted', inserted_at = datetime('now') WHERE row_num = ?",
        (row_num,),
    )
    conn.commit()


def mark_skipped(conn, row_num):
    conn.execute(
        "UPDATE publications SET status = 'skipped' WHERE row_num = ?",
        (row_num,),
    )
    conn.commit()


def get_pending(conn):
    return conn.execute(
        "SELECT row_num FROM publications WHERE status = 'pending' ORDER BY row_num"
    ).fetchall()


def print_progress(conn):
    total = conn.execute("SELECT COUNT(*) FROM publications").fetchone()[0]
    inserted = conn.execute("SELECT COUNT(*) FROM publications WHERE status = 'inserted'").fetchone()[0]
    skipped = conn.execute("SELECT COUNT(*) FROM publications WHERE status = 'skipped'").fetchone()[0]
    pending = conn.execute("SELECT COUNT(*) FROM publications WHERE status = 'pending'").fetchone()[0]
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
    page.click(by_id(dropdown_id))
    time.sleep(0.4)
    panel_id = dropdown_id + "_panel"
    page.wait_for_selector(f'[id="{panel_id}"]', state="visible", timeout=5000)
    page.locator(f'[id="{panel_id}"] li').filter(has_text=option_text).first.click()
    wait_for_ajax(page)


# ─── Login & navigation ─────────────────────────────────────────────────

def login(page):
    print("[1/5] Navegando para cienciavitae.pt...")
    page.goto(f"{BASE_URL}/")
    wait_for_ajax(page)

    print("[2/5] Clicando em Login...")
    page.click("a.btn-login")
    wait_for_ajax(page)

    print("[3/5] Clicando em 'Entrar com Ciencia ID'...")
    page.wait_for_selector("button.colorLogin", timeout=15000)
    page.click("button.colorLogin")
    wait_for_ajax(page)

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


# ─── Form filling ───────────────────────────────────────────────────────

def open_add_form(page):
    print("  Abrindo formulario (Add > Publications > Magazine Article)...")
    page.wait_for_selector(by_id(ID_BTN_ADD), timeout=10000)
    page.click(by_id(ID_BTN_ADD))
    wait_for_ajax(page)

    pf_select(page, ID_CATEGORY, "Publications")
    pf_select(page, ID_TYPE, "Magazine article")


def add_doi_identifier(page, doi):
    if not doi:
        return

    page.click(by_id(ID_IDENTIFIER_ADD))
    wait_for_ajax(page)

    new_row_type_id = "f_producoes:producoes_accordion:dt_identificadores:1:cod_identificador"
    new_row_value_id = "f_producoes:producoes_accordion:dt_identificadores:1:txt_identificador"

    try:
        page.wait_for_selector(by_id(new_row_type_id), timeout=5000)
    except PlaywrightTimeout:
        print("    AVISO: Nao foi possivel adicionar linha de identificador DOI")
        return

    pf_select(page, new_row_type_id, "doi: Digital object identifier")
    page.fill(by_id(new_row_value_id), doi)
    time.sleep(0.3)


def parse_authors(authors_str):
    """Split the Authors CSV field into a list of individual names."""
    if not authors_str:
        return []
    return [a.strip() for a in authors_str.split(";") if a.strip()]


def add_author_via_extended_search(page, author_name):
    """Open Extended Search popup and add author without identifier."""
    page.evaluate("producao_coautores_n_showAdvSearchDlg()")
    wait_for_ajax(page)

    dlg = page.locator('.ui-dialog:visible:has-text("author")')
    dlg.first.wait_for(state="visible", timeout=8000)

    dlg.get_by_text("Add author without identifier", exact=False).first.click()
    wait_for_ajax(page)

    name_inputs = dlg.locator('input[type="text"]:visible')
    name_inputs.nth(0).fill(author_name)
    time.sleep(0.2)
    name_inputs.nth(1).fill(author_name)
    time.sleep(0.2)

    dlg.locator('button:has-text("Add"), a:has-text("Add")').first.click()
    wait_for_ajax(page)


def add_single_author(page, author_name, is_first):
    """Add one author: try autocomplete first, fall back to Extended Search."""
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

    ac_input = page.locator(".ui-coautores-autocomplete-input").last
    ac_input.click()
    ac_input.fill("")
    ac_input.press_sequentially(author_name, delay=20)
    time.sleep(2)

    ac_items = page.locator(
        ".ui-autocomplete-panel:visible .ui-autocomplete-item, "
        ".ui-autocomplete-panel:visible .ui-autocomplete-list-item, "
        ".ui-autocomplete-panel:visible li"
    )

    if ac_items.count() > 0:
        ac_items.first.click()
        wait_for_ajax(page)
    else:
        add_author_via_extended_search(page, author_name)


def add_authors(page, authors_str):
    """Parse and add all authors from the CSV Authors field."""
    authors = parse_authors(authors_str)
    if not authors:
        return

    print(f"  Adicionando {len(authors)} autores...")
    for i, author in enumerate(authors):
        is_first = i == 0
        print(f"    [{i + 1}/{len(authors)}] {author}")
        try:
            add_single_author(page, author, is_first)
        except Exception as e:
            print(f"    AVISO: Erro ao adicionar autor '{author}': {e}")


def fill_publication_form(page, pub):
    title = pub.get("Title", "").strip()
    year = pub.get("Year", "").strip()
    source = pub.get("Source title", "").strip()
    volume = pub.get("Volume", "").strip()
    issue = pub.get("Issue", "").strip()
    page_start = pub.get("Page start", "").strip()
    page_end = pub.get("Page end", "").strip()
    doi = pub.get("DOI", "").strip()
    link = pub.get("Link", "").strip()

    if title:
        page.fill(by_id(ID_TITLE), title)
        time.sleep(0.2)
    if source:
        page.fill(by_id(ID_MAGAZINE), source)
        time.sleep(0.2)
    if volume:
        page.fill(by_id(ID_VOLUME), volume)
    if issue:
        page.fill(by_id(ID_ISSUE), issue)
    if page_start:
        page.fill(by_id(ID_PAGE_START), page_start)
    if page_end:
        page.fill(by_id(ID_PAGE_END), page_end)
    if year:
        pf_select(page, ID_YEAR, year)
    if link:
        page.fill(by_id(ID_URL), link)
        time.sleep(0.2)

    add_doi_identifier(page, doi)

    authors = pub.get("Authors", "").strip()
    add_authors(page, authors)

    print("  Campos preenchidos!")


# ─── CSV reader ──────────────────────────────────────────────────────────

def read_publications():
    publications = []
    with open(CSV_FILE, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            publications.append(dict(row))
    return publications


# ─── Display ─────────────────────────────────────────────────────────────

def print_summary(pub, row_num, total):
    pages = ""
    if pub.get("Page start"):
        pages = pub["Page start"]
        if pub.get("Page end"):
            pages += f"-{pub['Page end']}"
    print(f"\n{'=' * 60}")
    print(f"  Publicacao #{row_num} (de {total})")
    print(f"  Titulo : {pub['Title'][:70]}")
    print(f"  Ano    : {pub['Year']}")
    print(f"  Revista: {pub['Source title'][:50]}")
    print(f"  Vol/Iss: {pub.get('Volume', '')} / {pub.get('Issue', '')}")
    print(f"  Paginas: {pages}")
    print(f"  DOI    : {pub.get('DOI', 'N/A')}")
    print(f"  Autores: {pub['Authors'][:60]}")
    print(f"{'=' * 60}")


# ─── Main ────────────────────────────────────────────────────────────────

def parse_cli_args():
    auto = "--auto" in sys.argv
    limit = 0
    for arg in sys.argv[1:]:
        if arg.startswith("--limit="):
            limit = int(arg.split("=")[1])
    return auto, limit


def main():
    if "--status" in sys.argv:
        conn = init_db()
        import_csv_to_db(conn)
        print_progress(conn)
        conn.close()
        return

    if "--reset" in sys.argv:
        conn = init_db()
        conn.execute("UPDATE publications SET status = 'pending', inserted_at = NULL")
        conn.commit()
        print("Todos os registros foram marcados como pendentes.")
        conn.close()
        return

    auto_mode, limit = parse_cli_args()
    conn = init_db()
    publications = read_publications()
    import_csv_to_db(conn)

    total = len(publications)
    pending_rows = get_pending(conn)
    print(f"Carregadas {total} publicacoes do CSV")
    print_progress(conn)

    if not pending_rows:
        print("\nTodas as publicacoes ja foram processadas!")
        conn.close()
        return

    if limit > 0:
        pending_rows = pending_rows[:limit]
        print(f"\nProcessando {len(pending_rows)} publicacoes (limite: {limit}).\n")
    else:
        print(f"\n{len(pending_rows)} publicacoes pendentes para processar.\n")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=SLOW_MO)
        context = browser.new_context(viewport={"width": 1366, "height": 900})
        page = context.new_page()

        login(page)
        navigate_to_outputs(page)

        processed = 0
        for row_ref in pending_rows:
            row_num = row_ref["row_num"]
            pub = publications[row_num - 1]

            print_summary(pub, row_num, total)
            print_progress(conn)

            open_add_form(page)
            fill_publication_form(page, pub)

            if auto_mode:
                action = ""
                print("\n  [AUTO] Confirmando automaticamente...")
            else:
                print("\n  [Enter] Confirmar  |  [s] Saltar  |  [q] Sair")
                action = input("  > ").strip().lower()

            if action == "q":
                print(f"\nProcesso interrompido.")
                print_progress(conn)
                print("Execute novamente para retomar de onde parou.")
                break
            elif action == "s":
                print("  Publicacao saltada.")
                mark_skipped(conn, row_num)
                page.click(by_id(ID_CANCEL))
                wait_for_ajax(page)
            else:
                page.click(by_id(ID_CONFIRM))
                wait_for_ajax(page, timeout=20000)
                mark_inserted(conn, row_num)
                processed += 1
                print(f"  Publicacao #{row_num} confirmada e marcada como inserida!")

            time.sleep(1)
            try:
                page.wait_for_selector(by_id(ID_BTN_ADD), timeout=10000)
            except PlaywrightTimeout:
                navigate_to_outputs(page)

        print(f"\nProcesso concluido! {processed} publicacoes inseridas nesta sessao.")
        print_progress(conn)
        if not auto_mode:
            input("Pressione Enter para fechar o browser...")
        browser.close()

    conn.close()


if __name__ == "__main__":
    main()
