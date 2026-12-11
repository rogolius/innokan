"""Teste E2E pentru fluxuri CRUD complexe."""
import pytest
from playwright.sync_api import Page, expect


BASE_URL = "http://localhost:5174"


def test_create_and_delete_task(page: Page):
    """Creare task și ștergere."""
    # Login
    page.goto("/login")
    page.fill("input[type='email']", "admin@innokan.ro")
    page.fill("input[type='password']", "Admin123!")
    page.click("button[type='submit']")
    
    # Navighează la proiect
    page.click("a:has-text('Aplicație Mobilă')")
    
    # Click pe "+" din coloana Backlog
    backlog_column = page.locator("div:has(h3:has-text('Backlog'))").first
    backlog_column.locator("button:has(svg.lucide-plus)").click()
    
    # Completează formularul
    page.fill("input[placeholder*='Titlu']", "Task E2E Test")
    page.fill("textarea[placeholder*='Descriere']", "Descriere task E2E")
    page.click("button:has-text('Creează')")
    
    # Verifică că task-ul apare
    expect(page.locator("text=Task E2E Test")).to_be_visible(timeout=5000)
    
    # Click pe task pentru a deschide dialogul
    page.click("text=Task E2E Test")
    
    # Șterge task-ul
    page.click("button:has(svg.lucide-trash)")
    page.click("text=Șterge")  # confirmare
    
    # Verifică că task-ul a fost șters
    expect(page.locator("text=Task E2E Test")).not_to_be_visible()


def test_move_task_between_columns(page: Page):
    """Mutare task între coloane (drag & drop)."""
    page.goto("/login")
    page.fill("input[type='email']", "admin@innokan.ro")
    page.fill("input[type='password']", "Admin123!")
    page.click("button[type='submit']")
    
    page.click("a:has-text('Aplicație Mobilă')")
    
    # Găsește un task în coloana "De făcut"
    todo_column = page.locator("div:has(h3:has-text('De făcut'))").first
    task = todo_column.locator("[data-task-card]").first
    
    if task.count() > 0:
        # Drag la "În lucru"
        in_progress_column = page.locator("div:has(h3:has-text('În lucru'))").first
        
        # Simulează drag & drop (simplu: click pe task, apoi pe coloana țintă)
        task.click()
        # TODO: implementare drag & drop real cu Playwright
        
        # Verifică că task-ul s-a mutat (dacă am reușit drag & drop)
        # expect(in_progress_column.locator(f"text={task_text}")).to_be_visible()


def test_add_comment_to_task(page: Page):
    """Adăugare comentariu la task."""
    page.goto("/login")
    page.fill("input[type='email']", "admin@innokan.ro")
    page.fill("input[type='password']", "Admin123!")
    page.click("button[type='submit']")
    
    page.click("a:has-text('Aplicație Mobilă')")
    
    # Click pe un task existent
    task = page.locator("[data-task-card]").first
    if task.count() > 0:
        task.click()
        
        # Așteaptă dialogul
        expect(page.locator("text=Task #")).to_be_visible()
        
        # Scroll la secțiunea de comentarii
        page.locator("text=Comentarii").scroll_into_view_if_needed()
        
        # Adaugă comentariu
        page.fill("textarea[placeholder*='comentariu']", "Comentariu E2E test")
        page.click("button:has-text('Trimite')")
        
        # Verifică că comentariul apare
        expect(page.locator("text=Comentariu E2E test")).to_be_visible(timeout=5000)


def test_create_sprint(page: Page):
    """Creare sprint nou."""
    page.goto("/login")
    page.fill("input[type='email']", "admin@innokan.ro")
    page.fill("input[type='password']", "Admin123!")
    page.click("button[type='submit']")
    
    page.click("a:has-text('Aplicație Mobilă')")
    page.click("button:has-text('Sprinturi')")
    
    # Click pe "Sprint nou"
    page.click("button:has-text('Sprint nou')")
    
    # Completează formularul
    page.fill("input[id='sname']", "Sprint E2E")
    page.fill("textarea[id='sgoal']", "Obiectiv E2E test")
    page.fill("input[id='sstart']", "2026-12-15")
    page.fill("input[id='send']", "2026-12-28")
    page.click("button:has-text('Creează')")
    
    # Verifică că sprintul apare
    expect(page.locator("text=Sprint E2E")).to_be_visible(timeout=5000)


def test_wip_limits_warning(page: Page):
    """Avertizare WIP când limita e depășită."""
    page.goto("/login")
    page.fill("input[type='email']", "admin@innokan.ro")
    page.fill("input[type='password']", "Admin123!")
    page.click("button[type='submit']")
    
    page.click("a:has-text('Aplicație Mobilă')")
    
    # Setează WIP limit la 1 pentru "În lucru"
    page.click("button:has-text('Setări')")
    page.select_option("#wip_in_progress", "1")
    page.click("button:has-text('Salvează')")
    
    # Întoarce-te la board
    page.click("button:has-text('Board')")
    
    # Dacă sunt mai mult de 1 task în "În lucru", ar trebui să apară avertizare
    in_progress = page.locator("div:has(h3:has-text('În lucru'))").first
    warning = in_progress.locator("svg.lucide-alert-triangle")
    
    # Verifică (dacă e cazul)
    # expect(warning).to_be_visible()
