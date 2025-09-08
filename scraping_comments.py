import csv
import re
import time
import datetime
from typing import List, Dict, Any, Optional
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, StaleElementReferenceException

# -------------------- Selectors --------------------
COMMENTS_CONTAINER_SELECTORS = [
    '[data-e2e="browse-video-comments"]',
    '[data-e2e="comment-list"]',
    'div[data-e2e="comment-container"]',
    'div[class*="CommentList"]',
    '#comment-list',
]

COMMENT_ITEM_SELECTORS = [
    '[data-e2e="comment-item"]',
    'li[data-e2e*="comment"]',
    'div[class*="CommentItem"]',
]


TEXT_SELECTORS = [
    '[data-e2e="comment-text"]',
    'span[data-e2e="comment-level-1"]',
    'span.TUXText[style*="color: inherit"]',
    'span.TUXText[style*="color: var(--ui-text-1)"]',
]

AUTHOR_LINK_XPATH = './/a[starts-with(@href, "/@")]'


EXPAND_REPLY_XPATHS = [
    '//span[contains(text(), "Visualizar") and contains(text(), "respostas")]/ancestor::div[@role="button"]',
    '//span[contains(text(), "Ver mais")]/ancestor::div[@role="button"]',
    '//div[@role="button" and .//span[contains(text(), "respostas")]]',
]

OPEN_COMMENTS_SELECTORS = [
    '[data-e2e="comment-icon"]',
    'button[data-e2e="comment-icon"]',
    'strong[data-e2e="comment-count"]',
]

# -------------------- Funções de utilidade --------------------
def _log(msg):
    print(f"[scraping_comments] {msg}")

def _accept_cookies(driver):
    for text in ["Aceitar", "Accept", "I agree", "OK"]:
        try:
            btn = WebDriverWait(driver, 3).until(
                EC.element_to_be_clickable((By.XPATH, f"//button[contains(., '{text}')]"))
            )
            driver.execute_script("arguments[0].click();", btn)
            _log("Cookies aceitos.")
            time.sleep(1)
            return
        except Exception:
            continue

def _open_comments_panel(driver):
    _log("abrrindo painel de comentários...")

    for sel in OPEN_COMMENTS_SELECTORS:
        try:
            btn = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, sel))
            )
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
            time.sleep(0.5)
            driver.execute_script("arguments[0].click();", btn)
            _log("Painel de comentários aberto.")
            time.sleep(2)
            return True
        except Exception:
            continue

    # Fallback: scroll e tentar XPath
    driver.execute_script("window.scrollBy(0, 800);")
    time.sleep(1)
    try:
        btn = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.XPATH, "//strong[contains(@data-e2e, 'comment-count')]"))
        )
        driver.execute_script("arguments[0].click();", btn)
        _log("Painel aberto via contador de comentários.")
        time.sleep(2)
        return True
    except Exception:
        _log("Não foi possível abrir o painel de comentários.")
        return False

def _get_comments_container(driver):
    _log("Procurando container de comentários...")
    for sel in COMMENTS_CONTAINER_SELECTORS:
        try:
            container = WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, sel))
            )
            _log(f"Container encontrado: {sel}")
            return container
        except Exception:
            continue
    _log("Nenhum container de comentários encontrado.")
    return None

def _expand_all_replies(driver, container):
    _log("Expandindo respostas ocultas...")
    expanded = 0
    for xpath in EXPAND_REPLY_XPATHS:
        try:
            buttons = driver.find_elements(By.XPATH, xpath)
            for btn in buttons:
                try:
                    if btn.is_displayed() and btn.is_enabled():
                        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
                        time.sleep(0.5)
                        driver.execute_script("arguments[0].click();", btn)
                        expanded += 1
                        time.sleep(1.5)  
                except Exception as e:
                    _log(f"Erro ao expandir: {e}")
        except Exception:
            continue
    _log(f" {expanded} botões de 'Visualizar respostas' clicados.")
    return expanded

def _scroll_container(driver, container):
    _log("Rolando container de comentários...")
    last_count = 0
    no_growth = 0

    for i in range(600):
        try:
           
            driver.execute_script("window.scrollBy(0, window.innerHeight);")
        except Exception as e:
            _log(f"Erro ao rolar a página: {e}")
            pass

        time.sleep(2.5) 

        
        if i % 5 == 0:
            _expand_all_replies(driver, container)

        curr_count = len(driver.find_elements(By.CSS_SELECTOR, ", ".join(COMMENT_ITEM_SELECTORS)))
        _log(f"Round {i+1}: {curr_count} comentários")

        if curr_count == last_count:
            no_growth += 1
        else:
            no_growth = 0

        if no_growth >= 20:  
            _log("Scroll estável. Parando.")
            break

        last_count = curr_count

def _get_text(el):
    for sel in TEXT_SELECTORS:
        try:
            t = el.find_element(By.CSS_SELECTOR, sel).text.strip()
            if t:
                return t
        except Exception:
            pass
    return ""

def _get_author_username(el):
    try:
        link = el.find_element(By.XPATH, AUTHOR_LINK_XPATH)
        href = link.get_attribute("href")
        m = re.search(r"/@([^/?#]+)", href)
        return m.group(1) if m else "anônimo"
    except Exception:
        return "anônimo"

def _get_publication_date(el):
    now = datetime.datetime.now()
    try:
        spans = el.find_elements(By.CSS_SELECTOR, 'span.TUXText')
        for span in spans:
            style = span.get_attribute("style") or ""
            text = span.text.strip()
            if 'var(--ui-text-3)' in style and 'font-size: 14px' in style:
                if re.match(r'^\d{1,2}-\d{1,2}$', text):
                    try:
                        m, d = map(int, text.split('-'))
                        dt = datetime.datetime(now.year, m, d)
                        if dt > now:
                            dt = dt.replace(year=now.year - 1)
                        return dt.strftime("%Y-%m-%d")
                    except ValueError:
                        pass
    except Exception:
        pass
    return "desconhecido"

# -------------------- Função principal --------------------
def scraping_comments_for_video(driver, video_url: str,
                              out_csv: Optional[str] = None,
                              out_txt: Optional[str] = None) -> List[Dict[str, Any]]:
    _log(f"Iniciando scraping: {video_url}")
    driver.get(video_url)
    time.sleep(3)

    _accept_cookies(driver)
    if not _open_comments_panel(driver):
        _log("Não foi possível abrir os comentários.")
        return []

    container = _get_comments_container(driver)
    if not container:
        return []

    _scroll_container(driver, container)

    items = driver.find_elements(By.CSS_SELECTOR, ", ".join(COMMENT_ITEM_SELECTORS))
    _log(f" {len(items)} comentários encontrados.")

    rows = []
    for idx, el in enumerate(items, 1):
        try:
            text = _get_text(el)
            if not text:
                continue

            author = _get_author_username(el)
            pub_date = _get_publication_date(el)

            rows.append({
                "comment_id": idx,
                "author_username": author,
                "text": text,
                "publication_date": pub_date
            })
        except StaleElementReferenceException:
            continue
        except Exception as e:
            _log(f"Erro no comentário {idx}: {e}")

    _log(f" {len(rows)} comentários extraídos.")

    # vid = re.search(r"/video/(\d+)", video_url)
    # vid = vid.group(1) if vid else "video"
    # if not out_csv: out_csv = f"comentarios_{vid}.csv"
    # if not out_txt: out_txt = f"comentarios_{vid}.txt"

    # try:
    #     with open(out_csv, "w", newline="", encoding="utf-8") as f:
    #         w = csv.DictWriter(f, fieldnames=["comment_id", "author_username", "text", "publication_date"])
    #         w.writeheader()
    #         w.writerows(rows)
    #     _log(f" CSV salvo: {out_csv}")
    # except Exception as e:
    #     _log(f" Erro ao salvar CSV: {e}")

    # try:
    #     with open(out_txt, "w", encoding="utf-8") as f:
    #         for r in rows:
    #             at = f"@{r['author_username']}"
    #             f.write(f"[{at}] {r['text']} (Publicado: {r['publication_date']})\n")
    #     _log(f" TXT salvo: {out_txt}")
    # except Exception as e:
    #     _log(f" Erro ao salvar TXT: {e}")

    return rows
