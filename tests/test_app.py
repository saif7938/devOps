"""Selenium functional tests for the deployed Task Manager application."""
import os
import time
import urllib.request
import uuid

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.environ.get("APP_URL", "http://web:5000")
TIMEOUT = 15


@pytest.fixture(scope="session", autouse=True)
def wait_for_app():
    """Block until the application and its database answer."""
    deadline = time.time() + 60
    while True:
        try:
            urllib.request.urlopen(BASE_URL + "/health", timeout=3)
            return
        except OSError:
            if time.time() > deadline:
                raise
            time.sleep(2)


@pytest.fixture
def driver():
    """Start a headless Chrome browser for one test."""
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    if os.environ.get("CHROME_BIN"):
        options.binary_location = os.environ["CHROME_BIN"]
    service = Service(os.environ.get("CHROMEDRIVER_PATH"))
    browser = webdriver.Chrome(service=service, options=options)
    browser.get(BASE_URL)
    yield browser
    browser.quit()


def task_titles(browser):
    """Return the titles currently listed on the page."""
    items = browser.find_elements(By.CLASS_NAME, "task-title")
    return [item.text for item in items]


def submit_task(browser, title):
    """Type a title, submit the form and wait for the new page."""
    old_page = browser.find_element(By.TAG_NAME, "html")
    browser.find_element(By.ID, "title").send_keys(title)
    browser.find_element(By.ID, "add-button").click()
    WebDriverWait(browser, TIMEOUT).until(EC.staleness_of(old_page))
    WebDriverWait(browser, TIMEOUT).until(
        EC.presence_of_element_located((By.ID, "task-list")))


def delete_task(browser, title):
    """Press the Delete button next to the given task."""
    button = browser.find_element(
        By.XPATH, f"//li[span[text()='{title}']]//button")
    button.click()
    WebDriverWait(browser, TIMEOUT).until(EC.staleness_of(button))
    WebDriverWait(browser, TIMEOUT).until(
        EC.presence_of_element_located((By.ID, "task-list")))


def test_home_page_loads(driver):
    """TC1: the home page shows the heading and the input form."""
    assert driver.title == "Task Manager"
    assert driver.find_element(By.TAG_NAME, "h1").text == "Task Manager"
    assert driver.find_element(By.ID, "title").is_displayed()


def test_added_task_is_saved_in_database(driver):
    """TC2: a new task is still listed after the page is reloaded."""
    title = f"task-{uuid.uuid4().hex[:8]}"
    submit_task(driver, title)
    driver.refresh()
    assert title in task_titles(driver)
    delete_task(driver, title)


def test_task_can_be_deleted(driver):
    """TC3: a deleted task disappears from the list."""
    title = f"task-{uuid.uuid4().hex[:8]}"
    submit_task(driver, title)
    delete_task(driver, title)
    assert title not in task_titles(driver)


def test_empty_task_is_rejected(driver):
    """TC4: submitting an empty title shows an error and saves nothing."""
    before = task_titles(driver)
    submit_task(driver, "")
    assert driver.find_element(By.ID, "error").is_displayed()
    assert task_titles(driver) == before
