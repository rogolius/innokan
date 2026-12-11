"""Teste E2E: fluxuri pe board, task, sprinturi, epice, rapoarte, setări."""
import random
import re

from playwright.sync_api import Page, expect

from .conftest import ADMIN, login


def open_demo_project(page: Page) -> None:
    page.goto("/")
    page.click("text=Aplicație Mobilă Innokan")
    expect(page.locator("h3:has-text('Backlog')")).to_be_visible(timeout=10000)


def goto_tab(page: Page, name: str, slug: str) -> None:
    """Click pe tabul de navigație și așteaptă schimbarea rutei (fără race la randare)."""
    page.get_by_role("link", name=name).click()
    page.wait_for_url(re.compile(rf".*/{slug}$"))


def test_board_columns_visible(admin_page: Page):
    open_demo_project(admin_page)
    for col in ["Backlog", "De făcut", "În lucru", "Revizuire", "Terminat"]:
        expect(admin_page.locator(f"h3:has-text('{col}')")).to_be_visible()


def test_demo_task_cards_visible(admin_page: Page):
    open_demo_project(admin_page)
    expect(admin_page.locator("[data-testid='task-card']").first).to_be_visible()


def test_open_task_dialog(admin_page: Page):
    open_demo_project(admin_page)
    admin_page.locator("[data-testid='task-card']").first.click()
    expect(admin_page.locator("text=Task #")).to_be_visible(timeout=5000)
    expect(admin_page.locator("text=Story points")).to_be_visible()
    expect(admin_page.locator("text=Responsabil")).to_be_visible()


def test_create_task_via_board(admin_page: Page):
    open_demo_project(admin_page)
    admin_page.click("[data-testid='add-task-backlog']")

    dialog = admin_page.locator("[role='dialog']")
    expect(dialog).to_be_visible()
    title = f"Task E2E {random.randint(1000, 9999)}"
    dialog.locator("input").first.fill(title)
    dialog.locator("button[type='submit']").last.click()
    expect(
        admin_page.locator(f"[data-testid='task-card']:has-text('{title}')").first
    ).to_be_visible(timeout=10000)


def test_sprints_page(admin_page: Page):
    open_demo_project(admin_page)
    goto_tab(admin_page, "Sprinturi", "sprints")
    expect(admin_page.locator("text=Sprint 1")).to_be_visible(timeout=5000)
    expect(admin_page.locator("text=Sprint 3")).to_be_visible()


def test_epics_page(admin_page: Page):
    open_demo_project(admin_page)
    goto_tab(admin_page, "Epice", "epics")
    expect(admin_page.locator("h3:has-text('Autentificare')")).to_be_visible(timeout=5000)


def test_reports_page(admin_page: Page):
    open_demo_project(admin_page)
    goto_tab(admin_page, "Rapoarte", "reports")
    expect(admin_page.locator("text=Burndown chart")).to_be_visible(timeout=5000)
    expect(admin_page.locator("text=Velocity")).to_be_visible()


def test_settings_page_wip(admin_page: Page):
    open_demo_project(admin_page)
    goto_tab(admin_page, "Setări", "settings")
    expect(admin_page.locator("text=Limitări WIP")).to_be_visible(timeout=5000)
    expect(admin_page.get_by_text("Etichete", exact=True).first).to_be_visible()
