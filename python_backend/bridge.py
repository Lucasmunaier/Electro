import sys
import json
import time
import logic
import os
import re
from datetime import datetime

def send_to_electron(data):
    print(json.dumps(data))
    sys.stdout.flush()

def log(message, level='info'):
    send_to_electron({'type': 'log', 'message': message, 'level': level})

def main():
    for line in sys.stdin:
        try:
            request = json.loads(line)
            command = request.get('command')
            params = request.get('params', {})
            
            if command == 'baixar_notas':
                log("🚀 Iniciando Motor de Automação Sniper...", "info")
                
                user, password = logic.carregar_credenciais()
                if not user:
                    log("❌ Erro: Credenciais não encontradas. Vá em Configurações.", "error")
                    continue
                
                logic.configurar_proxy_ambiente(user, password)
                
                # Diretório de download
                download_dir = os.path.join(os.path.expanduser("~"), "Downloads", "Notas Fiscais")
                os.makedirs(download_dir, exist_ok=True)
                
                driver = None
                try:
                    headless = params.get('headless', True)
                    log(f"Configurando Chrome (Modo: {'Oculto' if headless else 'Visível'})...", "info")
                    driver = logic.configurar_driver(download_dir, headless=headless)
                    
                    if logic.login_siloms(driver, user, password, callback_log=log):
                        if logic.acessar_documentos(driver, callback_log=log):
                            if logic.selecionar_fatura(driver, callback_log=log):
                                # Coleta as notas da tabela
                                log("Varrendo tabela de resultados (500 registros)...", "info")
                                rows = driver.find_elements(By.XPATH, "//tr[contains(@id,'Grid1ContainerRow_')]")
                                log(f"Encontradas {len(rows)} notas fiscais pendentes.", "success")
                                
                                for i in range(len(rows)):
                                    # Recaptura para evitar Stale
                                    rows = driver.find_elements(By.XPATH, "//tr[contains(@id,'Grid1ContainerRow_')]")
                                    row = rows[i]
                                    numero = row.find_element(By.XPATH, ".//span[starts-with(@id,'span_vNUMERO_DOCUMENTO_')]").text.strip()
                                    
                                    # Extrai fornecedor do HTML complexo (simplificado para o bridge)
                                    span_detalhes = driver.find_element(By.ID, f"span_vDETALHES_{row.get_attribute('id').split('_')[-1]}")
                                    texto_detalhes = span_detalhes.get_attribute('innerHTML')
                                    fornecedor = "N/A"
                                    if '<b>Fornecedor:</b>' in texto_detalhes:
                                        fornecedor = texto_detalhes.split('<b>Fornecedor:</b>')[-1].split('<br>')[0].strip()
                                    
                                    nota_data = {'numero': numero, 'fornecedor': fornecedor, 'index': i}
                                    if logic.baixar_documentos_nota(driver, nota_data, download_dir, callback_log=log):
                                        log(f"✅ Nota {numero} baixada com sucesso.", "success")
                                    
                                log("Processo de download concluído.", "success")
                            else: log("Erro ao aplicar filtros no SILOMS.", "error")
                        else: log("Erro ao acessar página de assinaturas.", "error")
                    else: log("Falha no login do SILOMS.", "error")
                        
                except Exception as e: log(f"Erro Fatal: {str(e)}", "error")
                finally:
                    if driver: driver.quit()
                    log("Navegador encerrado.", "info")
                
            elif command == 'salvar_config':
                user = params.get('user')
                password = params.get('pass')
                logic.salvar_credenciais(user, password)
                log("Credenciais salvas com segurança!", "success")
                
            elif command == 'exit': break
        except Exception as e: log(f"Erro na Ponte: {str(e)}", "error")

if __name__ == "__main__":
    from selenium.webdriver.common.by import By # Necessário para o loop do bridge
    main()
