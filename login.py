from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium_stealth import stealth
import undetected_chromedriver as uc
import time
import pandas as pd

from scraping_comments import scraping_comments_for_video
from upload_to_drive import upload_csv_to_drive, authenticate_google_drive

try:
    with open('user.txt', 'r', encoding='utf-8') as f:
        lines = f.readlines()
        username = lines[0].strip()
        password = lines[1].strip()
    print(f"Usuário lido: {username}")
except Exception as e:
    print(f"Erro ao ler user.txt: {e}")
    exit(1)

options = uc.ChromeOptions()
options.add_argument("--no-first-run --no-service-autorun --password-store=basic")
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_argument("--window-size=1200,900")

driver = uc.Chrome(use_subprocess=True, headless=False, options=options)

stealth(driver,
    languages=["en-US", "en"],
    vendor="Google Inc.",
    platform="Win32",
    webgl_vendor="Intel Inc.",
    renderer="Intel Iris OpenGL",
    fix_hairline=True,
)

# Login no TikTok
print("Acessando página de login...")
driver.get("https://www.tiktok.com/login/phone-or-email/email")

try:
    email_input = WebDriverWait(driver, 20).until(
        EC.presence_of_element_located((By.XPATH, "//input[@placeholder='Email or username']"))
    )
    email_input.send_keys(username)
    print(" Email inserido.")
    
    password_input = driver.find_element(By.XPATH, "//input[@placeholder='Password']")
    password_input.send_keys(password)
    print(" Senha inserida.")

    login_button = driver.find_element(By.XPATH, "//button[@type='submit']")
    login_button.click()
    print(" Enviando formulário de login...")

    WebDriverWait(driver, 30).until(
        EC.presence_of_element_located((By.XPATH, "//*[contains(@href,'/foryou')]"))
    )
    print(" Login bem-sucedido!")
except Exception as e:
    print(f" Login pode ter falhado: {e}")
    time.sleep(5)  
# CSV de vídeos
arquivo_csv = "multimodal_fakenews - videos - Página1.csv"
df = pd.read_csv(arquivo_csv, sep=None, engine="python")

drive_service = authenticate_google_drive()

for idx, video_url in enumerate(df["Link"]):
    print(f"\n Processando vídeo {idx}: {video_url}")
    rows = scraping_comments_for_video(driver, video_url)

    if not rows:
        print(" Nenhum comentário extraído, pulando upload.")
        continue
    # Enviar direto para o Drive
    file_name = f"comentarios_{idx}.csv"
    upload_csv_to_drive(drive_service, rows, file_name, "1tsKyy3iuJ4bTF5XbKm4zDWmvtme-X9v9")
    print(f" Vídeo {idx} processado.")
    
    if idx == 2:  # apenas para teste
        break

driver.quit()
