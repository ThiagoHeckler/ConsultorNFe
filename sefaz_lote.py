# ============================================================================
#  sefaz_lote.py  -  Motor de exportacao em lote (le do sefaz_config.json)
#
#  Le a lista de empresas e configuracoes do sefaz_config.json (mesma pasta),
#  loga uma vez e exporta Emitidas/Recebidas de cada empresa.
#
#  Rodar:  python sefaz_lote.py
# ============================================================================

import os
import json
import calendar
from datetime import date
import time
from playwright.sync_api import sync_playwright

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "sefaz_config.json")

TIPOS    = {"Emitidas": "0", "Recebidas": "1"}  # Emissor / Destinatario
CERT_URL = "https://www.sefaz.mt.gov.br/acesso/pages/login-certificado/login-certificado.xhtml"
ORIGIN   = "https://www.sefaz.mt.gov.br"


def periodo_mes_anterior():
    hoje = date.today()
    ano, mes = hoje.year, hoje.month - 1
    if mes == 0:
        mes, ano = 12, ano - 1
    ultimo = calendar.monthrange(ano, mes)[1]
    return f"01/{mes:02d}/{ano}", f"{ultimo:02d}/{mes:02d}/{ano}"


def clicar_em_frames(page, descricao, criar_locator, espera_total=15, silencioso=False):
    fim = time.time() + espera_total
    while time.time() < fim:
        for fr in page.frames:
            try:
                loc = criar_locator(fr)
                if loc.count() > 0 and loc.first.is_visible():
                    loc.first.click(timeout=4000)
                    if not silencioso:
                        print(f"   OK: {descricao}")
                    return True
            except Exception:
                continue
        time.sleep(0.5)
    if not silencioso:
        print(f"   NAO achei: {descricao}")
    return False


def preencher_em_frames(page, descricao, seletor, texto, espera_total=15):
    fim = time.time() + espera_total
    while time.time() < fim:
        for fr in page.frames:
            try:
                loc = fr.locator(seletor)
                if loc.count() > 0 and loc.first.is_visible():
                    el = loc.first
                    el.click()
                    el.press("Control+a")
                    el.press("Delete")
                    el.press_sequentially(texto, delay=60)
                    print(f"   OK: {descricao} = {texto}")
                    return True
            except Exception:
                continue
        time.sleep(0.5)
    print(f"   NAO achei: {descricao}")
    return False


def set_data_js(page, descricao, seletor, valor, espera_total=15):
    fim = time.time() + espera_total
    while time.time() < fim:
        for fr in page.frames:
            try:
                if fr.locator(seletor).count() > 0:
                    fr.eval_on_selector(seletor, """(el, val) => {
                        el.value = val;
                        ['input','keyup','change','blur'].forEach(ev =>
                            el.dispatchEvent(new Event(ev, {bubbles:true})));
                    }""", valor)
                    print(f"   OK: {descricao} = {valor}")
                    return True
            except Exception:
                continue
        time.sleep(0.5)
    print(f"   NAO achei: {descricao}")
    return False


def esperar_exportar(page, timeout=30):
    fim = time.time() + timeout
    while time.time() < fim:
        for fr in page.frames:
            try:
                loc = fr.locator(':is(button,a)', has_text="Exportar para Excel")
                if loc.count() > 0 and loc.first.is_visible():
                    return True
            except Exception:
                pass
        time.sleep(1)
    return False


def abrir_dados_consulta(page):
    for fr in page.frames:
        try:
            loc = fr.locator('[id$="numrDoct"]')
            if loc.count() > 0 and loc.first.is_visible():
                return
        except Exception:
            pass
    clicar_em_frames(page, "abrir 'Dados para Consulta'",
                     lambda fr: fr.locator(".ui-accordion-header", has_text="Dados para Consulta"),
                     espera_total=10, silencioso=True)
    time.sleep(1.2)


def exportar_um(page, emp, data_ini, data_fim, rotulo, pasta_mes):
    ie, nome, pasta = emp["ie"], emp["nome"], emp["pasta"]
    filial = str(emp.get("filial", "")).strip()
    idx = TIPOS[rotulo]
    print(f"\n--- {nome} | {rotulo} (IE {ie}) ---")

    abrir_dados_consulta(page)
    clicar_em_frames(page, f"radio {rotulo}",
                     lambda fr: fr.locator(f'label[for$="sorEmissorDest:{idx}"]'),
                     espera_total=10, silencioso=True)
    time.sleep(1.5)
    preencher_em_frames(page, "IE", '[id$="numrDoct"]', ie)
    time.sleep(1.5)
    set_data_js(page, "Data Inicial", '[id$="dataInicial_input"]', data_ini)
    set_data_js(page, "Data Final", '[id$="dataFinal_input"]', data_fim)
    clicar_em_frames(page, "Consultar", lambda fr: fr.locator('[id$="btnConsEmitReceb"]'), espera_total=10)
    time.sleep(4)

    if not esperar_exportar(page, timeout=30):
        print(f"   >> Sem resultados ({rotulo}) para {nome} (pulado).")
        return "sem_notas"

    # Pasta final = pasta base da empresa + subpasta do mes (ex: 07.2026)
    partes_pasta = [pasta]
    if pasta_mes:
        partes_pasta.append(pasta_mes)
    if filial:
        partes_pasta.append(filial)
    pasta_final = os.path.join(*partes_pasta)
    os.makedirs(pasta_final, exist_ok=True)
    try:
        with page.expect_download(timeout=60000) as dl_info:
            clicar_em_frames(page, "Exportar para Excel",
                             lambda fr: fr.locator(':is(button,a)', has_text="Exportar para Excel"),
                             espera_total=10, silencioso=True)
        download = dl_info.value
        comp = data_ini.replace("/", "-") + "_a_" + data_fim.replace("/", "-")
        destino = os.path.join(pasta_final, f"{nome}_{rotulo}_{comp}.xls")
        download.save_as(destino)
        print(f"   ===> SALVO: {destino}")
        return "ok"
    except Exception as e:
        print(f"   Falha no export de {nome} ({rotulo}): {e}")
        return "erro"


def carregar_config():
    if not os.path.exists(CONFIG_PATH):
        raise SystemExit(f"Config nao encontrado: {CONFIG_PATH}\nAbra o sefaz_gui.py e salve as configuracoes primeiro.")
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)


def main():
    cfg = carregar_config()
    pfx_path = cfg.get("pfx_path", "")
    pfx_pass = cfg.get("pfx_pass", "")
    headless = bool(cfg.get("headless", False))
    consultar = cfg.get("consultar", ["Emitidas", "Recebidas"])
    empresas = cfg.get("empresas", [])

    if cfg.get("periodo_mes_anterior", True) or not cfg.get("data_inicial") or not cfg.get("data_final"):
        data_ini, data_fim = periodo_mes_anterior()
    else:
        data_ini, data_fim = cfg["data_inicial"], cfg["data_final"]

    # Subpasta do mes (ex: 07.2026). Se vazio, deriva MM.AAAA da data inicial.
    pasta_mes = cfg.get("pasta_mes", "").strip()
    if not pasta_mes:
        partes = data_ini.split("/")
        if len(partes) == 3:
            pasta_mes = f"{partes[1]}.{partes[2]}"

    if not empresas:
        raise SystemExit("Nenhuma empresa cadastrada no config.")

    print(f"Periodo: {data_ini} a {data_fim}  |  Subpasta: {pasta_mes}")
    print(f"Empresas: {len(empresas)}  |  Consultas: {', '.join(consultar)}  |  Headless: {headless}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            client_certificates=[{"origin": ORIGIN, "pfxPath": pfx_path, "passphrase": pfx_pass}],
            accept_downloads=True,
        )
        page = context.new_page()
        page.set_default_timeout(15000)

        print("1) Login por certificado...")
        page.goto(CERT_URL)
        time.sleep(2)

        print("2) Selecionando 'Contabilista'...")
        try:
            page.locator('[id$="selectTipoUsuario"] .ui-selectonemenu-trigger').click()
            time.sleep(0.6)
            opcao = page.locator('li[data-label="Contabilista"]')
            if opcao.count() == 0:
                opcao = page.locator('li.ui-selectonemenu-item', has_text="Contabilista")
            opcao.first.click()
        except Exception as e:
            print("   erro ao escolher Contabilista:", e)

        print("3) Efetuar Login...")
        try:
            page.get_by_role("button", name="Efetuar Login").click()
        except Exception:
            page.get_by_text("Efetuar Login", exact=False).click()
        time.sleep(3)

        print("4) Navegando ate 'Consulta de NF-e Emitida/Recebida'...")
        clicar_em_frames(page, "Consulta NFe",
                         lambda fr: fr.locator(".ui-panelmenu-header:visible", has_text="Consulta NFe"))
        clicar_em_frames(page, "Consultas",
                         lambda fr: fr.locator("a.ui-menuitem-link:visible", has_text="Consultas"))
        clicar_em_frames(page, "Consulta de NF-e Emitida/Recebida",
                         lambda fr: fr.locator("a.ui-menuitem-link:visible", has_text="Consulta de NF-e Emitida"))
        time.sleep(2)

        resumo = {"ok": 0, "sem_notas": 0, "erro": 0}
        for emp in empresas:
            for rotulo in consultar:
                try:
                    r = exportar_um(page, emp, data_ini, data_fim, rotulo, pasta_mes)
                except Exception as e:
                    print(f"   Erro inesperado em {emp.get('nome')} ({rotulo}): {e}")
                    r = "erro"
                resumo[r] = resumo.get(r, 0) + 1

        print("\n================ RESUMO ================")
        print(f"  Exportadas: {resumo['ok']}")
        print(f"  Sem notas : {resumo['sem_notas']}")
        print(f"  Com erro  : {resumo['erro']}")
        print("=======================================")

        if not headless:
            input("\nENTER para fechar o navegador...")
        browser.close()


if __name__ == "__main__":
    main()
