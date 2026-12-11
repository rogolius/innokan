"""Conftest pentru teste E2E Playwright (pytest).

Rulează împotriva frontend-ului de dev (Vite) cu proxy către backend.
Base URL configurabil prin E2E_BASE_URL (implicit http://localhost:5173).

Autentificarea se face o singură dată per sesiune (storage state), ca testele
să nu lovească rate-limiting-ul de la /auth/login.
"""
import os
import re

import pytest
from playwright.sync_api import Browser, Page, sync_playwright

BASE_URL = os.environ.get("E2E_BASE_URL", "http://localhost:5173")

ADMIN = ("admin@innokan.ro", "Admin123!")
DEV = ("dev@innokan.ro", "Dev12345!")


def _do_login(page: Page, email: str, password: str) -> None:
    page.goto("/login")
    page.fill("#email", email)
    page.fill("#password", password)
    page.click("button[type='submit']")
    page.wait_for_function("() => localStorage.getItem('innokan_token') !== null", timeout=15000)


def login(page: Page, email: str, password: str) -> None:
    """Login prin UI (helper pentru testele care exercită fluxul de login)."""
    _do_login(page, email, password)
    page.wait_for_url(re.compile(r".*/$|/.*/projects/.*"), timeout=15000)


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        yield b
        b.close()


def _login_state(browser: Browser, creds: tuple[str, str]) -> dict:
    context = browser.new_context(base_url=BASE_URL)
    page = context.new_page()
    page.goto("/login")
    page.fill("#email", creds[0])
    page.fill("#password", creds[1])
    page.click("button[type='submit']")
    page.wait_for_function("() => localStorage.getItem('innokan_token') !== null", timeout=15000)
    state = context.storage_state()
    context.close()
    return state


@pytest.fixture(scope="session")
def admin_state(browser: Browser) -> dict:
    return _login_state(browser, ADMIN)


@pytest.fixture(scope="session")
def dev_state(browser: Browser) -> dict:
    return _login_state(browser, DEV)


@pytest.fixture
def page(browser: Browser) -> Page:
    """Pagină anonimizată (fără login)."""
    context = browser.new_context(base_url=BASE_URL)
    p = context.new_page()
    yield p
    context.close()


@pytest.fixture
def admin_page(browser: Browser, admin_state: dict) -> Page:
    """Pagină deja autentificată ca admin (fără login nou)."""
    context = browser.new_context(base_url=BASE_URL, storage_state=admin_state)
    p = context.new_page()
    yield p
    context.close()


@pytest.fixture
def dev_page(browser: Browser, dev_state: dict) -> Page:
    """Pagină deja autentificată ca developer."""
    context = browser.new_context(base_url=BASE_URL, storage_state=dev_state)
    p = context.new_page()
    yield p
    context.close()
