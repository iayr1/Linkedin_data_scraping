import time
import pandas as pd
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# ---------------- CONFIG ----------------
LINKEDIN_EMAIL = "enter your email" # ← Your LinkedIn login 
LINKEDIN_PASSWORD = "enter your password" # ← Your LinkedIn password

TARGET_ROLES = [
    "Creative Director",
    "Head of Marketing",
    "Chief Marketing Officer",
]

PROFILE_LIMIT = 10
# ---------------------------------------


def setup_driver():
    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver


# ---------------- LOGIN ----------------
def login(driver):
    driver.get("https://www.linkedin.com/login")
    time.sleep(3)

    driver.find_element(By.ID, "username").send_keys(LINKEDIN_EMAIL)
    driver.find_element(By.ID, "password").send_keys(LINKEDIN_PASSWORD)
    driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

    time.sleep(5)

    if "challenge" in driver.current_url:
        input("Solve captcha then press ENTER")

# ---------- EMAIL FALLBACK ----------
def extract_email_from_text(driver):
    try:
        text = driver.page_source
        emails = re.findall(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", text)
        return emails[0] if emails else ""
    except:
        return ""


# ---------- SCRAPE PROFILE ----------
def scrape_profile(driver, url):
    print(f"\nOpening: {url}")
    driver.get(url)

    wait = WebDriverWait(driver, 15)
    time.sleep(3)

    # ---------- NAME ----------
    try:
        name = driver.find_element(
            By.XPATH, "//main//*[self::h1 or self::h2][1]"
        ).text.strip()
    except:
        name = ""

    # ---------- HEADLINE ----------
    try:
        headline = driver.find_element(
            By.XPATH,
            "(//main//p[contains(@class,'_28f78c11')])[1]"
        ).text.strip()
    except:
        headline = ""

    # ---------- CURRENT ROLE + COMPANY (FIXED FOR YOUR DOM) ----------
    try:
        # Locate Experience section
        experience_section = driver.find_element(
            By.XPATH, "//h2[text()='Experience']/ancestor::div[1]/following-sibling::div"
        )

        # First experience item
        first_exp = experience_section.find_element(
            By.XPATH, ".//div[@componentkey][1]"
        )

        # Role (Job Title)
        try:
            role = first_exp.find_element(
                By.XPATH, ".//p[contains(@class,'_28f78c11')]"
            ).text.strip()
        except:
            role = ""

        # Company Name
        try:
            company_full = first_exp.find_element(
                By.XPATH, ".//p[contains(@class,'_29555f2d')]"
            ).text.strip()

            # Remove "· Internship" part
            company = company_full.split("·")[0].strip()
        except:
            company = ""

    except Exception as e:
        print("Experience extraction failed:", e)
        role = ""
        company = ""

    # ---------- OPEN CONTACT INFO ----------
    try:
        contact_btn = wait.until(
            EC.element_to_be_clickable((By.XPATH, "//a[contains(@href,'contact-info')]"))
        )
        contact_btn.click()
        time.sleep(2)
    except:
        print("Contact button not found")

    # ---------- EMAIL ----------
    try:
        email = driver.find_element(
            By.XPATH, "//a[starts-with(@href,'mailto:')]"
        ).text
    except:
        email = ""

    # ---------- PHONE ----------
    try:
        phone = driver.find_element(
            By.XPATH, "//p[text()='Phone']/following-sibling::p//span"
        ).text
    except:
        phone = ""

    # ---------- WEBSITE ----------
    try:
        website = driver.find_element(
            By.XPATH, "//p[text()='Website']/following-sibling::p//span"
        ).text
    except:
        website = ""

    # ---------- ADDRESS ----------
    try:
        address = driver.find_element(
            By.XPATH, "//p[text()='Address']/following-sibling::p//a"
        ).text
    except:
        address = ""

    return {
        "Name": name,
        "Headline": headline,
        "Current Role": role,
        "Current Company": company,
        "Email": email,
        "Phone": phone,
        "Website": website,
        "Address": address,
        "Profile": url
    }



# ---------------- MAIN SEARCH LOGIC ----------------
def scrape_first_profiles(driver, role):
    print(f"\nSearching: {role}")

    search_url = f"https://www.linkedin.com/search/results/people/?keywords={role.replace(' ', '%20')}"
    driver.get(search_url)
    time.sleep(5)

    profiles_data = []

    # Scroll once to load profiles
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(3)

    cards = driver.find_elements(By.XPATH, "//a[contains(@href,'/in/')]")

    unique_links = []
    for c in cards:
        link = c.get_attribute("href")
        if link and "/in/" in link:
            clean = link.split("?")[0]
            if clean not in unique_links:
                unique_links.append(clean)

    print(f"Found {len(unique_links)} profiles")

    # Open first 5 profiles
    for i in range(min(PROFILE_LIMIT, len(unique_links))):
        url = unique_links[i]
        print(f"Opening {i+1}: {url}")

        data = scrape_profile(driver, url)
        profiles_data.append(data)

        time.sleep(3)

    return profiles_data


# ---------------- MAIN ----------------
def main():
    driver = setup_driver()
    login(driver)

    all_data = []

    for role in TARGET_ROLES:
        data = scrape_first_profiles(driver, role)
        all_data.extend(data)

    df = pd.DataFrame(all_data)
    filename = f"linkedin_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    df.to_excel(filename, index=False)

    print(f"\nSaved: {filename}")
    driver.quit()


if __name__ == "__main__":
    main()