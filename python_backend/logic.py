import os
import json
import re
import time
import shutil
from datetime import datetime
from urllib.parse import quote
from cryptography.fernet import Fernet
import fitz # PyMuPDF
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys

# Configurações de Caminhos
CAMINHO_SECRETO = os.path.join(os.path.expanduser("~"), ".siloms_data")
os.makedirs(CAMINHO_SECRETO, exist_ok=True)
CAMINHO_CHAVE = os.path.join(CAMINHO_SECRETO, "chave.key")
CAMINHO_CREDENCIAIS = os.path.join(CAMINHO_SECRETO, "credenciais.dat")

def carregar_chave():
    if not os.path.exists(CAMINHO_CHAVE):
        chave = Fernet.generate_key()
        with open(CAMINHO_CHAVE, "wb") as f: f.write(chave)
        return chave
    with open(CAMINHO_CHAVE, "rb") as f: return f.read()

def salvar_credenciais(usuario, senha):
    chave = carregar_chave()
    f = Fernet(chave)
    dados = f"{usuario}|{senha}".encode()
    with open(CAMINHO_CREDENCIAIS, "wb") as f_file:
        f_file.write(f.encrypt(dados))

def carregar_credenciais():
    if os.path.exists(CAMINHO_CREDENCIAIS):
        try:
            chave = carregar_chave()
            f = Fernet(chave)
            with open(CAMINHO_CREDENCIAIS, "rb") as f_file:
                dados = f.decrypt(f_file.read()).decode()
            return dados.split("|")
        except: return None, None
    return None, None

def configurar_proxy_ambiente(usuario, senha):
    PROXY_HOST = "10.56.104.4"
    PROXY_PORT = 8080
    proxy_url = f"http://{usuario}:{quote(senha)}@{PROXY_HOST}:{PROXY_PORT}"
    os.environ['HTTP_PROXY'] = proxy_url
    os.environ['HTTPS_PROXY'] = proxy_url
    os.environ['NO_PROXY'] = 'localhost,127.0.0.1'

def configurar_driver(download_dir, headless=True):
    chrome_options = Options()
    prefs = {
        "download.default_directory": os.path.abspath(download_dir).replace("/", "\\"),
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "plugins.always_open_pdf_externally": True
    }
    chrome_options.add_experimental_option("prefs", prefs)
    chrome_options.add_argument("--disable-notifications")
    chrome_options.add_argument("--ignore-certificate-errors")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--window-size=1920,1080") # Garante que os elementos apareçam
    if headless:
        chrome_options.add_argument("--headless=new")
    return webdriver.Chrome(options=chrome_options)

# --- SNIPER LOGIC (REFINADA) ---

def login_siloms(driver, usuario, senha, callback_log=None):
    try:
        driver.get("http://mac.siloms.intraer/siloms_mac")
        wait = WebDriverWait(driver, 15)
        wait.until(EC.presence_of_element_located((By.ID, "username"))).send_keys(usuario)
        driver.find_element(By.ID, "password").send_keys(senha + Keys.RETURN)
        # Espera carregar o menu principal
        wait.until(EC.presence_of_element_located((By.ID, "MPW0005TABLETOP")))
        if callback_log: callback_log("Login realizado com sucesso.", "success")
        return True
    except Exception as e:
        if callback_log: callback_log(f"Falha no Login: {str(e)}", "error")
        return False

def acessar_documentos(driver, callback_log=None):
    urls = [
        "https://mac2.siloms.intraer/siloms_mac/servlet/assinaturapendencias?S",
        "https://mac1.siloms.intraer/siloms_mac/servlet/assinaturapendencias?S"
    ]
    for url in urls:
        try:
            if callback_log: callback_log(f"Acessando servidor: {url.split('/')[2]}", "info")
            driver.get(url)
            # Espera a tabela de assinaturas carregar
            WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.XPATH, "//table[contains(@id,'Grid1ContainerTbl')]")))
            if callback_log: callback_log("Página de documentos carregada.", "success")
            return True
        except: continue
    return False

def selecionar_fatura(driver, callback_log=None):
    try:
        wait = WebDriverWait(driver, 20)
        # Seleciona Fatura (FT) e Perfil (AC)
        Select(wait.until(EC.presence_of_element_located((By.ID, "vTP_DOCUMENTO_DIG")))).select_by_value("FT")
        Select(wait.until(EC.presence_of_element_located((By.ID, "vCD_PERFIL")))).select_by_value("AC")
        
        # Limpa data via JavaScript (como no original)
        driver.execute_script("document.getElementById('vFDATA').value = '';")
        
        # Clica no botão Pesquisar
        driver.find_element(By.ID, "IMAGE2").click()
        
        # Aguarda AJAX carregar
        time.sleep(3)
        
        # Muda para 500 registros para pegar tudo de uma vez
        Select(wait.until(EC.element_to_be_clickable((By.ID, "vQTD_REGISTROS")))).select_by_value("500")
        time.sleep(2)
        return True
    except Exception as e:
        if callback_log: callback_log(f"Erro nos filtros: {str(e)}", "error")
        return False

def baixar_documentos_nota(driver, nota, download_dir, callback_log=None):
    numero = nota['numero']
    indice = nota['index']
    
    # Limpa caracteres inválidos no nome da pasta
    nome_limpo = re.sub(r'[\\/*?:"<>|]', ".", f"{numero} - {nota['fornecedor']}")
    pasta_destino = os.path.join(download_dir, nome_limpo)
    os.makedirs(pasta_destino, exist_ok=True)
    
    if callback_log: callback_log(f"⬇️ Iniciando download: {numero}", "info")
    
    try:
        # Tenta localizar o link "VER DOCUMENTO" com rolagem
        linhas = driver.find_elements(By.XPATH, "//tr[contains(@id,'Grid1ContainerRow_')]")
        btn_ver = linhas[indice].find_element(By.XPATH, ".//a[contains(text(),'VER DOCUMENTO')]")
        
        # Scroll até o elemento antes de clicar
        driver.execute_script("arguments[0].scrollIntoView(true);", btn_ver)
        time.sleep(1)
        driver.execute_script("arguments[0].click();", btn_ver)
        
        # Espera o iframe do modal carregar
        WebDriverWait(driver, 15).until(EC.frame_to_be_available_and_switch_to_it((By.ID, "gxp0_ifrm")))
        
        # Dentro do iframe, lista os documentos
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, "//tr[starts-with(@id, 'Grid1ContainerRow_')]")))
        linhas_docs = driver.find_elements(By.XPATH, "//tr[starts-with(@id, 'Grid1ContainerRow_')]")
        
        baixados = 0
        for i in range(len(linhas_docs)):
            try:
                # Re-localiza linhas (anti-stale)
                linhas_docs = driver.find_elements(By.XPATH, "//tr[starts-with(@id, 'Grid1ContainerRow_')]")
                linha = linhas_docs[i]
                
                # Clica no download (Coluna 10 geralmente)
                btn_dl = linha.find_element(By.XPATH, ".//td[@colindex='10']//a")
                driver.execute_script("arguments[0].click();", btn_dl)
                time.sleep(2) # Pequena pausa para o trigger do browser
                baixados += 1
            except: continue
            
        if callback_log: callback_log(f"✅ Nota {numero}: {baixados} docs processados.", "success")
        return True
    except Exception as e:
        if callback_log: callback_log(f"❌ Falha na nota {numero}: {str(e)}", "error")
        return False
    finally:
        # Sai do iframe e fecha o modal
        driver.switch_to.default_content()
        try:
            btn_close = driver.find_element(By.ID, "gxp0_cls")
            driver.execute_script("arguments[0].click();", btn_close)
        except: pass
        time.sleep(1)
