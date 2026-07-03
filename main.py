from __future__ import annotations

import asyncio
import re
from pathlib import Path

import nodriver as uc

BASE_URL = "https://consulta-crf.caixa.gov.br/consultacrf/pages"
URL_EMPREGADOR = f"{BASE_URL}/consultaEmpregador.jsf"

PASTA_DEBUG = Path("debug_browser")
PASTA_DEBUG.mkdir(exist_ok=True)


def _limpar_cnpj(cnpj: str) -> str:
    return re.sub(r"\D", "", cnpj)


async def _esperar_elemento(tab, seletor: str, tentativas: int = 15, intervalo: float = 1.0):
    for i in range(tentativas):
        el = await tab.select(seletor, timeout=1)
        if el:
            return el
        await asyncio.sleep(intervalo)
    raise TimeoutError(f"Elemento '{seletor}' não apareceu após {tentativas * intervalo:.0f}s")


async def etapa1_consultar_empregador(cnpj: str, uf: str, headless: bool = False):
    cnpj_limpo = _limpar_cnpj(cnpj)
    if len(cnpj_limpo) != 14:
        raise ValueError(f"CNPJ inválido: '{cnpj}'")

    print("Abrindo navegador...")
    browser = await uc.start(headless=headless)
    tab = await browser.get(URL_EMPREGADOR)

    await asyncio.sleep(3)

    print("Preenchendo CNPJ...")
    campo_cnpj = await _esperar_elemento(tab, "#mainForm\\:txtInscricao1")
    await campo_cnpj.send_keys(cnpj_limpo)

    print("Selecionando UF...")
    js_selecionar_uf = f"""
        (function() {{
            const sel = document.querySelector("#mainForm\\\\:uf");
            if (!sel) return "NAO_ENCONTRADO";
            sel.value = "{uf.upper()}";
            sel.dispatchEvent(new Event('change', {{ bubbles: true }}));
            return "OK";
        }})();
    """
    resultado_uf = await tab.evaluate(js_selecionar_uf)
    print(f"  -> seleção de UF: {resultado_uf}")

    print("Clicando em Consultar...")
    botao_consultar = await _esperar_elemento(tab, "#mainForm\\:btnConsultar")
    await botao_consultar.click()

    print("Aguardando resposta (verificação anti-bot pode levar alguns segundos)...")
    await asyncio.sleep(5)

    html_atual = await tab.get_content()
    (PASTA_DEBUG / "etapa1_resultado.html").write_text(html_atual, encoding="utf-8")
    await tab.save_screenshot(str(PASTA_DEBUG / "etapa1_resultado.png"))

    contem_shieldsquare = "shieldsquare" in html_atual.lower() or "hcaptcha" in html_atual.lower()

    print()
    print("=" * 60)
    if contem_shieldsquare:
        print("⚠️  Ainda parece ter caído em proteção ShieldSquare/hCaptcha.")
        print("   Verifique debug_browser/etapa1_resultado.png e .html")
    else:
        print("✅ Não foram encontrados indícios de ShieldSquare/hCaptcha no HTML.")
        print("   Confira debug_browser/etapa1_resultado.png para confirmar")
        print("   visualmente que chegamos na tela de regularidade.")
    print("=" * 60)

    return browser, tab, html_atual


async def etapa2_gerar_certificado(browser, tab, cnpj_limpo: str, pasta_saida: str | Path = "certificados"):
    pasta = Path(pasta_saida)
    pasta.mkdir(parents=True, exist_ok=True)
    caminho_pdf = pasta / f"CRF_{cnpj_limpo}.pdf"

    print("Clicando no link 'Obtenha o Certificado...'...")
    link_certificado = await _esperar_elemento(tab, "#mainForm\\:j_id76")
    await link_certificado.click()

    print("Aguardando botão Visualizar aparecer...")
    await asyncio.sleep(2)
    botao_visualizar = await _esperar_elemento(tab, "#mainForm\\:btnVisualizar")

    abas_antes = len(browser.tabs)

    print("Clicando em Visualizar...")
    await botao_visualizar.click()

    print("Aguardando geração do certificado...")
    await asyncio.sleep(4)

    tab_certificado = tab
    if len(browser.tabs) > abas_antes:
        print("Nova aba detectada — usando ela para capturar o certificado.")
        tab_certificado = browser.tabs[-1]
        await tab_certificado.sleep(1)

    html_final = await tab_certificado.get_content()
    (PASTA_DEBUG / "etapa2_certificado.html").write_text(html_final, encoding="utf-8")
    await tab_certificado.save_screenshot(str(PASTA_DEBUG / "etapa2_certificado.png"))

    contem_protecao = "shieldsquare" in html_final.lower() or "hcaptcha" in html_final.lower()
    if contem_protecao:
        print("⚠️  A tela do certificado ainda contém indícios de proteção/captcha.")
        print("   Confira debug_browser/etapa2_certificado.png antes de prosseguir.")
        return None

    print("Gerando PDF via CDP (Page.printToPDF)...")
    pdf_bytes = await _imprimir_pdf_cdp(tab_certificado)
    if pdf_bytes is None:
        print("⚠️  Não foi possível gerar o PDF via CDP. HTML salvo para inspeção em:")
        print(f"   {PASTA_DEBUG / 'etapa2_certificado.html'}")
        return None

    caminho_pdf.write_bytes(pdf_bytes)
    print(f"✅ PDF salvo em: {caminho_pdf}")
    return caminho_pdf


async def _imprimir_pdf_cdp(tab) -> bytes | None:
    """
    Usa o comando CDP Page.printToPDF diretamente (o mesmo usado por
    'Salvar como PDF' no Chrome). Retorna os bytes do PDF ou None se falhar.
    """
    import base64

    try:
        from nodriver import cdp
        resultado = await tab.send(
            cdp.page.print_to_pdf(
                print_background=True,
                prefer_css_page_size=True,
            )
        )
        dados_base64 = resultado[0] if isinstance(resultado, tuple) else resultado
        return base64.b64decode(dados_base64)
    except Exception as e:
        print(f"  -> _imprimir_pdf_cdp falhou: {e}")
        return None


async def main():
    cnpj = "20483098000192"
    uf = "RO"
    cnpj_limpo = _limpar_cnpj(cnpj)

    browser, tab, html = await etapa1_consultar_empregador(cnpj, uf, headless=False)
    await etapa2_gerar_certificado(browser, tab, cnpj_limpo)

    input("\nPressione ENTER para fechar o navegador...")
    await browser.stop()


if __name__ == "__main__":
    uc.loop().run_until_complete(main())
