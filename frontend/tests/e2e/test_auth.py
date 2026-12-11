"""Teste E2E cu Playwright pentru innokan."""
import pytest
from playwright.sync_api import Page, expect


BASE_URL = "http://localhost:5174"


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {
        **browser_context_args,
        "base_url": BASE_URL,
        "viewport": {"width": 1280, "height": 720},
    }


def test_login_page_loads(page: Page):
    """Pagina de login se încarcă corect."""
    page.goto("/login")
    expect(page.locator("h1:has-text('innokan')")).to_be_visible()
    expect(page.locator("input[type='email']")).to_be_visible()
    expect(page.locator("input[type='password']")).to_be_visible()


def test_login_with_invalid_credentials(page: Page):
    """Login cu credențiale greșite arată eroare."""
    page.goto("/login")
    page.fill("input[type='email']", "gresit@innokan.ro")
    page.fill("input[type='password']", "parolagresita")
    page.click("button[type='submit']")
    
    # Ar trebui să apară toast cu eroare
    expect(page.locator("text=Email sau parolă greșită")).to_be_visible(timeout=5000)


def test_login_and_logout(page: Page):
    """Login success și logout."""
    page.goto("/login")
    page.fill("input[type='email']", "admin@innokan.ro")
    page.fill("input[type='password']", "Admin123!")
    page.click("button[type='submit'])
    
    # Redirect la pagina de proiecte
    expect(page).to_have_url(f"{BASE_URL}/")
    expect(page.locator("text=Proiecte")).to_be_visible()
    
    # Logout din dropdown
    page.click("button:has(svg.lucide-user)")
    page.click("text=Deconectare")
    
    # Redirect la login
    expect(page).to_have_url(f"{BASE_URL}/login")


def test_theme_toggle(page: Page):
    """Comutatorul de temă funcționează."""
    page.goto("/login")
    
    # Temă implicită: system (nu are clasa dark pe html)
    html = page.locator("html")
    initial_dark = html.evaluate("el => el.classList.contains('dark')")
    
    # Deschide dropdown și schimbă la dark
    page.click("button[title*='Temă']")
    page.click("text=Întunecat")
    
    # Acum ar trebui să fie dark
    expect(html).to_have_class(/dark/)
    
    # Verifică persistență în localStorage
    stored = page.evaluate("localStorage.getItem('innokan_theme')")
    expect(stored).to_equal("dark")


def test_create_project(page: Page):
    """Creare proiect nou (admin)."""
    # Login
    page.goto("/login")
    page.fill("input[type='email']", "admin@innokan.ro")
    page.fill("input[type='password']", "Admin123!")
    page.click("button[type='submit']")
    
    # Click pe "Proiect nou"
    page.click("button:has-text('Proiect nou')")
    
    # Completează formularul
    page.fill("input[id='pname']", "Proiect E2E Test")
    page.fill("input[id='pkey']", "E2E")
    page.fill("textarea[id='pdesc']", "Descriere test")
    page.click("button:has-text('Creează')")
    
    # Verifică că proiectul apare în listă
    expect(page.locator("text=Proiect E2E Test")).to_be_visible(timeout=5000)


def test_kanban_board_drag_drop(page: Page):
    """Drag & drop pe board (dacă există task-uri)."""
    # Login și navighează la un proiect cu task-uri
    page.goto("/login")
    page.fill("input[type='email']", "admin@innokan.ro")
    page.fill("input[type='password']", "Admin123!")
    page.click("button[type='submit']")
    
    # Click pe primul proiect
    page.click("a:has-text('Aplicație Mobilă')")
    
    # Verifică că board-ul se încarcă
    expect(page.locator("text=Backlog")).to_be_visible()
    expect(page.locator("text=De făcut")).to_be_visible()
    
    # TODO: test drag & drop real (necesită task-uri în DB)


def test_task_dialog(page: Page):
    """Dialog de task se deschide și are toate câmpurile."""
    page.goto("/login")
    page.fill("input[type='email']", "admin@innokan.ro")
    page.fill("input[type='password']", "Admin123!")
    page.click("button[type='submit']")
    
    # Navighează la proiect
    page.click("a:has-text('Aplicație Mobilă')")
    
    # Click pe un task (dacă există)
    task_card = page.locator("[data-task-card]").first
    if task_card.count() > 0:
        task_card.click()
        
        # Verifică că dialog-ul se deschide
        expect(page.locator("text=Task #")).to_be_visible()
        expect(page.locator("text=Titlu")).to_be_visible()
        expect(page.locator("text=Descriere")).to_be_visible()
        expect(page.locator("text=Story points")).to_be_visible()


def test_reports_page(page: Page):
    """Pagina de rapoarte se încarcă."""
    page.goto("/login")
    page.fill("input[type='email']", "admin@innokan.ro")
    page.fill("input[type='password']", "Admin123!")
    page.click("button[type='submit']")
    
    # Navighează la proiect -> rapoarte
    page.click("a:has-text('Aplicație Mobilă')")
    page.click("button:has-text('Rapoarte')")
    
    # Verifică că graficele se încarcă
    expect(page.locator("text=Burndown chart")).to_be_visible()
    expect(page.locator("text=Velocity")).to_be_visible()


def test_sprints_page(page: Page):
    """Pagina de sprinturi se încarcă."""
    page.goto("/login")
    page.fill("input[type='email']", "admin@innokan.ro")
    page.fill("input[type='password']", "Admin123!")
    page.click("button[type='submit']")
    
    page.click("a:has-text('Aplicație Mobilă')")
    page.click("button:has-text('Sprinturi')")
    
    # Verifică că sprinturile apar
    expect(page.locator("text=Sprint 1")).to_be_visible()
    expect(page.locator("text=Sprint 2")).to_be_visible()


def test_epics_page(page: Page):
    """Pagina de epice se încarcă."""
    page.goto("/login")
    page.fill("input[type='email']", "admin@innokan.ro")
    page.fill("input[type='password']", "Admin123!")
    page.click("button[type='submit']")
    
    page.click("a:has-text('Aplicație Mobilă')")
    page.click("button:has-text('Epice')")
    
    # Verifică că epicele apar
    expect(page.locator("text=Autentificare")).to_be_visible()
    expect(page.locator("text=Interfață")).to_be_visible()


def test_settings_page(page: Page):
    """Pagina de setări se încarcă."""
    page.goto("/login")
    page.fill("input[type='email']", "admin@innokan.ro")
    page.fill("input[type='password']", "Admin123!")
    page.click("button[type='submit']")
    
    page.click("a:has-text('Aplicație Mobilă')")
    page.click("button:has-text('Setări')")
    
    # Verifică că formularul WIP limits e vizibil
    expect(page.locator("text=Limitări WIP")).to_be_visible()
    expect(page.locator("text=Coloana „De făcut”")).to_be_visible()


def test_users_page_admin_only(page: Page):
    """Pagina de utilizatori e accesibilă doar admin."""
    # Login ca developer
    page.goto("/login")
    page.fill("input[type='email']", "dev@innokan.ro")
    page.fill("input[type='password']", "Dev12345!")
    page.click("button[type='submit']")
    
    # Verifică că nu vede link-ul "Utilizatori" în nav
    expect(page.locator("nav >> text=Utilizatori")).not_to_be_visible()
    
    # Login ca admin
    page.click("button:has(svg.lucide-user)")
    page.click("text=Deconectare")
    page.fill("input[type='email']", "admin@innokan.ro")
    page.fill("input[type='password']", "Admin123!")
    page.click("button[type='submit']")
    
    # Acum vede link-ul
    expect(page.locator("nav >> text=Utilizatori")).to_be_visible()
