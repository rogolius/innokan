"""Teste E2E: autentificare, temă, navigație, permisiuni pe roluri."""
import re

from playwright.sync_api import Page, expect

from .conftest import ADMIN, login


def test_login_page_loads(page: Page):
    page.goto("/login")
    expect(page.locator("h1, h2, [class*='text-2xl']").filter(has_text="innokan").first).to_be_visible()
    expect(page.locator("#email")).to_be_visible()
    expect(page.locator("#password")).to_be_visible()


def test_login_invalid_shows_error(page: Page):
    page.goto("/login")
    page.fill("#email", "gresit@innokan.ro")
    page.fill("#password", "parolagresita")
    page.click("button[type='submit']")
    expect(page.get_by_text("Email sau parolă greșită").first).to_be_visible(timeout=10000)


def test_login_success_and_logout(page: Page):
    login(page, *ADMIN)
    expect(page.locator("h1:has-text('Proiecte')")).to_be_visible()

    page.click("[data-testid='user-menu']")
    page.click("text=Deconectare")
    expect(page).to_have_url(re.compile(r".*/login$"))


def test_theme_toggle_persists(page: Page):
    page.goto("/login")
    html = page.locator("html")

    page.click("button[title*='Temă']")
    page.click("text=Întunecat")
    expect(html).to_have_class("dark")
    assert page.evaluate("localStorage.getItem('innokan_theme')") == "dark"

    page.reload()
    expect(html).to_have_class("dark")

    page.click("button[title*='Temă']")
    page.click("text=Luminos")
    expect(html).not_to_have_class("dark")


def test_dev_doesnt_see_users_link(dev_page: Page):
    dev_page.goto("/")
    expect(dev_page.locator("nav >> text=Utilizatori")).to_have_count(0)


def test_admin_sees_users_link(admin_page: Page):
    admin_page.goto("/")
    expect(admin_page.locator("nav >> text=Utilizatori")).to_be_visible()


def test_projects_page_lists_demo_project(admin_page: Page):
    """Seed-ul demo trebuie ruleat înainte de teste (vezi CI)."""
    admin_page.goto("/")
    expect(admin_page.locator("text=Aplicație Mobilă Innokan")).to_be_visible(timeout=10000)
