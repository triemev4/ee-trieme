"""Peças comuns do Design System EE V4: CSS, motor, logo, figura com texto alternativo. Só biblioteca padrão."""
import base64, html, json, re
from pathlib import Path
ASSETS = Path(__file__).resolve().parents[1] / "padrao" / "assets" / "ee-v4"
FONTES = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
          '<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:ital,wght@0,300;0,400;0,500;0,600;1,300;1,400&display=swap" rel="stylesheet">')
TIPOS = ("barras", "colunas", "linha", "cascata", "rosca", "mercado", "funil", "mapa", "calor", "aneis", "matriz", "regua", "bpmn", "fluxo", "cronograma", "simulador")
def ler(n): return (ASSETS / n).read_text("utf-8")
def uri(p, mime=None):
    p = Path(p); mime = mime or {"png": "image/png", "svg": "image/svg+xml", "webp": "image/webp"}.get(p.suffix[1:].lower(), "image/jpeg")
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()
def motor(): return "<script data-ee-v4>\n" + ler("ee-v4.js").replace("</script", "<\\/script") + "\n</script>"
def pele():
    """CSS para molde antigo: a pele e os componentes de gráfico, estes só dentro de [data-viz]."""
    css = ler("ee-v4.css"); css = css[css.index("/* folha */"):]
    quadros = re.findall(r"@keyframes[^{]+\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", css)
    for q in quadros: css = css.replace(q, "")
    dica = re.search(r"\.tip\{[^}]*\}\.tip\.on\{[^}]*\}", css).group(0)
    return '<style id="ee-v4-pele">\n' + ler("pele.css") + "\n" + "\n".join(quadros) + "\n" + dica + "\n[data-viz]{\n" + css.replace(dica, "") + "\n}\n</style>"
def _limpo(v): return html.unescape(re.sub(r"<[^>]+>", "", v)) if isinstance(v, str) else v
def limpar(o):
    if isinstance(o, dict): return {k: limpar(v) for k, v in o.items()}
    return [limpar(v) for v in o] if isinstance(o, (list, tuple)) else _limpo(o)
def resumo(d):
    """Texto dos dados, para o DOCX, o leitor de tela sem JavaScript e os verificadores. O motor o troca pelo desenho."""
    pre, pos, sai = str(d.get("pre", "")), str(d.get("pos", "")), []
    def num(v): return pre + f"{v:,}".replace(",", "X").replace(".", ",").replace("X", ".") + pos
    def linha(i):
        if isinstance(i, dict):
            p = [num(v) if k == "v" and isinstance(v, (int, float)) else str(v) for k, v in i.items()
                 if k in ("sigla", "nome", "valor", "v", "empresas", "conta", "texto", "dia", "titulo", "t", "s", "quem", "meta") and v not in ("", None) and not isinstance(v, (list, dict))]
            return " · ".join(p + [str(m) for m in i.get("msg", [])])
        if isinstance(i, (list, tuple)) and i and isinstance(i[0], str):
            return i[0] + (": " + num(i[1]) if len(i) > 1 and isinstance(i[1], (int, float)) else "") + "".join(" · " + x for x in i[1:] if isinstance(x, str) and x != "total")
        return ""
    for k in ("niveis", "etapas", "itens", "passos", "nos", "pontos", "horizontes"):
        sai += [linha(i) for i in d.get(k, [])]
    for v in d.get("versoes", []): sai += [v.get("nome", "") + ": " + ", ".join(str(n.get("t", "")) for n in v.get("nos", []))]
    for s in d.get("series", []):
        pontos = []
        for i, (x, y) in enumerate(zip(d.get("x", []), s["v"])):
            estado = " (projeção)" if "corte" in d and i > d["corte"] else ""
            pontos.append(f"{x}{estado}: {num(y) if y is not None else 'sem dado'}")
        sai.append(s["nome"] + ": " + ", ".join(pontos))
    for l in d.get("linhas", []):
        c = l[1]
        sai += [l[0] + ": " + (", ".join(f"{a} {b}" for a, b in zip(d.get("colunas", []), c)) if c and not isinstance(c[0], (list, tuple)) else ", ".join(f"{b[2]} (mês {b[0]} a {b[1]})" for b in c))]
    if d.get("meta") and isinstance(d["meta"], (int, float)): sai.append(f"{d.get('metaRotulo', 'Meta')}: {num(d['meta'])}")
    return [s for s in sai if s]
def figura(tipo, dados, classe=""):
    if tipo not in TIPOS: raise ValueError(f"gráfico desconhecido: {tipo}. Tipos: {', '.join(TIPOS)}")
    d = limpar(dados); js = json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
    lis = "".join(f"<li>{html.escape(x)}</li>" for x in resumo(d))
    return f'<figure data-viz="{tipo}"{f" class={chr(34)}{classe}{chr(34)}" if classe else ""}><script type="application/json">{js}</script><ul class="viz-texto">{lis}</ul></figure>'
def vestir(h):
    """Garante a pele e o motor num HTML completo gerado com as classes antigas. Não repete o que já existe."""
    if "ee-v4-pele" not in h and "</head>" in h: h = h.replace("</head>", pele() + "\n</head>", 1)
    if "<script data-ee-v4>" not in h:
        i = h.rfind("</body>"); h = h[:i] + motor() + "\n" + h[i:] if i >= 0 else h + motor()
    return h
