"""Inspeção da página existente no navegador: CTA e destino em viewport móvel. Mede e registra; não aprova.

Uso:
    python inspecionar_lp.py --url <https://...> --cta-texto <nome acessível> --cta-destino <destino esperado>
                             --saida <pasta> [--navegador msedge,chrome] [--timeout 30]

A página que o cliente já tem é observada em viewport móvel de 390 × 844 px. Registra URL, data, captura, posição e
destino declarado do CTA. A visita só inspeciona a página e seus recursos, sem clicar, preencher ou enviar o formulário.

Grava em --saida (nunca dentro do pacote): 390-dobra.png e inspecao.json.

Opcional: playwright (python -m pip install --user playwright), que usa o Edge ou o Chrome já instalado (nada é
baixado). Sem ele, ou sem navegador, a inspeção fica pendente com a limitação registrada e sai com código 0.
Código de saída: 0 quando a inspeção rodou ou ficou pendente; 2 para URL, opções ou pasta de saída inválidas.
Os achados não mudam o código: o aceite é decisão do consultor.
"""
import sys
sys.dont_write_bytecode = True
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.parse import urlsplit

PACOTE = Path(__file__).resolve().parents[1]
ESTATICOS = {"image", "stylesheet", "font", "script", "media"}
MOBILE = {"width": 390, "height": 844}

JS_CTA_EXISTENTE = r"""
e => {
  for (let p = e; p; p = p.parentElement) {
    if (Number(getComputedStyle(p).opacity) === 0) return null;
  }
  const r = e.getBoundingClientRect();
  const esquerda = Math.max(0, r.left), topo = Math.max(0, r.top);
  const direita = Math.min(visualViewport.width, r.right), base = Math.min(visualViewport.height, r.bottom);
  const emTela = direita > esquerda && base > topo;
  const sobre = emTela ? document.elementFromPoint((esquerda + direita) / 2, (topo + base) / 2) : null;
  const href = e.getAttribute('href');
  return {papel: e.getAttribute('role') || (e.tagName === 'A' ? 'link' : 'button'), href,
          destino_observado: href && new URL(href, document.baseURI).href,
          topo: Math.round(r.top), na_primeira_dobra: !!sobre && e.contains(sobre)};
}
"""


def erro_curto(exc):
    return f"{type(exc).__name__}: {str(exc).splitlines()[0][:120] if str(exc) else ''}"


def abre_navegador(canais):
    """Devolve (playwright, navegador, canal) ou levanta RuntimeError com o motivo."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise RuntimeError("playwright não instalado")
    except Exception as exc:
        raise RuntimeError(f"playwright não importou ({type(exc).__name__})")
    try:
        pw = sync_playwright().start()
    except Exception as exc:
        raise RuntimeError("playwright não iniciou (" + erro_curto(exc) + ")")
    erros = []
    for canal in [c.strip() for c in canais.split(",") if c.strip()]:
        try:
            return pw, pw.chromium.launch(channel=canal, headless=True), canal
        except Exception as exc:
            erros.append(f"{canal}: {str(exc).splitlines()[0][:80]}")
    pw.stop()
    raise RuntimeError("nenhum navegador abriu (" + "; ".join(erros) + ")")


def captura(pg, caminho, completa=False):
    try:
        pg.screenshot(path=str(caminho), full_page=completa, animations="disabled")
        return caminho.name
    except Exception as exc:
        return "falhou: " + str(exc).splitlines()[0][:80]


def cta_existente(pg, texto, destino):
    esperado = pg.evaluate("valor => new URL(valor, document.baseURI).href", destino)
    itens = pg.get_by_role("link", name=texto, exact=True).or_(pg.get_by_role("button", name=texto, exact=True))
    alvos = []
    for item in itens.all():
        if item.is_visible():
            alvo = item.evaluate(JS_CTA_EXISTENTE)
            if alvo is not None:
                alvos.append(alvo)
    comparaveis = [a["destino_observado"] for a in alvos if a["destino_observado"]]
    confere = False if any(d != esperado for d in comparaveis) else (True if comparaveis and len(comparaveis) == len(alvos) else None)
    return {"texto": texto, "destino": esperado, "encontrados": len(alvos), "alvos": alvos,
            "na_primeira_dobra": any(a["na_primeira_dobra"] for a in alvos), "href_confere": confere}


def inspecionar_existente(url, texto, destino, canais, saida, timeout_s):
    dados = {"url": url, "origem": "inspecao_tecnica", "status": "pendente",
             "inspecionado_em": datetime.now(timezone.utc).isoformat(),
             "viewport": {**MOBILE, "is_mobile": True, "has_touch": True},
             "alcance": "Página existente em viewport móvel. Nome acessível, visibilidade e destino declarado do CTA.",
             "limites": ["Sem clique, formulário ou navegação ao destino do CTA. Botões com ação por script exigem evidência adicional.",
                         "Sessão nova e sem credenciais. Requisições ativas fora do carregamento de leitura são bloqueadas."]}
    try:
        pw, nav, canal = abre_navegador(canais)
    except RuntimeError as exc:
        return {**dados, "limitacao": str(exc)}

    try:
        dados["navegador"] = f"{canal} {nav.version}"
        ctx = nav.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, reduced_motion="reduce",
                              locale="pt-BR", service_workers="block")
        pg = ctx.new_page()
        pg.set_default_timeout(timeout_s * 1000)
        bloqueios = {}
        navegou = False

        def somente_leitura(route):
            nonlocal navegou
            pedido = route.request
            tipo = pedido.resource_type
            entrada = not navegou and pedido.is_navigation_request() and pedido.frame == pg.main_frame
            if pedido.method in ("GET", "HEAD") and (entrada or tipo in ESTATICOS):
                navegou = navegou or entrada
                route.continue_()
            else:
                chave = f"{pedido.method} {tipo}"
                bloqueios[chave] = bloqueios.get(chave, 0) + 1
                route.abort()

        ctx.route("**/*", somente_leitura)
        ctx.route_web_socket("**/*", lambda socket: socket.close())
        resposta = pg.goto(url, wait_until="load", timeout=timeout_s * 1000)
        if resposta is None or resposta.status >= 400:
            motivo = "sem resposta do documento" if resposta is None else f"HTTP {resposta.status}"
            return {**dados, "limitacao": motivo}
        dados["url_observada"] = pg.url
        dados["cta"] = cta_existente(pg, texto, destino)
        dados["captura"] = captura(pg, saida / "390-dobra.png")
        dados["requisicoes_bloqueadas"] = bloqueios
        dados["status"] = "observada"
        return dados
    except Exception as exc:
        return {**dados, "limitacao": "não foi possível observar a página: " + erro_curto(exc)}
    finally:
        nav.close()
        pw.stop()


def pasta_saida(caminho):
    if caminho.is_relative_to(PACOTE):
        raise ValueError("a pasta de saída deve ficar fora do pacote: " + str(caminho))
    if caminho.is_file():
        raise ValueError("a saída deve ser uma pasta, e não um arquivo: " + str(caminho))
    return caminho


def rodar_existente(args):
    try:
        url = args.url.strip()
        partes = urlsplit(url)
        if partes.scheme not in ("http", "https") or not partes.hostname or partes.username is not None:
            raise ValueError("--url exige endereço HTTP ou HTTPS sem credenciais")
        if not args.saida or not (args.cta_texto or "").strip() or not (args.cta_destino or "").strip():
            raise ValueError("--url exige --saida, --cta-texto e --cta-destino")
        saida = pasta_saida(Path(args.saida).resolve())
        saida.mkdir(parents=True, exist_ok=True)
        resultado = inspecionar_existente(url, args.cta_texto.strip(), args.cta_destino.strip(), args.navegador, saida, args.timeout)
        (saida / "inspecao.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError) as exc:
        print("ERRO: " + str(exc))
        return 2
    print(f"Inspeção técnica da página existente · {url} · 390 × 844 px")
    if resultado["status"] == "pendente":
        print(f"  inspeção pendente: {resultado['limitacao']}")
        print("  Solicite captura ou outra evidência identificada da página e do destino combinado.")
    else:
        cta = resultado["cta"]
        if not cta["encontrados"]:
            print(f"  CTA visível não encontrado pelo nome acessível: {cta['texto']}")
        if cta["encontrados"] and not cta["na_primeira_dobra"]:
            print("  CTA fora da primeira dobra ou coberto por outro elemento.")
        if cta["href_confere"] is False:
            print("  Destino declarado diverge do combinado.")
        if cta["encontrados"] and cta["href_confere"] is None:
            print("  Destino não verificável pela declaração do botão. Solicite evidência adicional.")
    print(f"  Evidência em: {saida / 'inspecao.json'}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Inspeção da página existente no navegador: CTA e destino em viewport móvel.")
    parser.add_argument("--url", help="URL da página existente para observação sem interação")
    parser.add_argument("--cta-texto", help="nome acessível esperado do link ou botão da página existente")
    parser.add_argument("--cta-destino", help="URL ou âncora esperada do CTA da página existente")
    parser.add_argument("--saida", help="pasta da captura e do inspecao.json")
    parser.add_argument("--navegador", default="msedge,chrome", help="canais do playwright, em ordem de preferência")
    parser.add_argument("--timeout", type=int, default=30, help="segundos para carregar a página (padrão: 30)")
    args = parser.parse_args()
    if args.timeout < 1:
        parser.error("--timeout deve ser positivo")
    if args.url is None:
        parser.error("informe --url da página existente")
    return rodar_existente(args)


if __name__ == "__main__":
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
    sys.exit(main())
