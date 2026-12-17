"""Faz as contas do deck em Python e grava o resultado na ficha do cliente. Nenhum número do deck sai de cabeça.

Uso:
    python calcular.py <contas.json> [--ficha <ficha.md>] [--saida <resultado.json>]
    python calcular.py --funil <csv> | --midia <csv> [<csv>...] | --motivos <csv> | --tabela <_texto/arquivo.txt> --pagina N
                       | --teto-aquisicao <teto.json>
                       [--ficha <ficha.md>] [--rotulo ...] [--periodo ...] [--dono ...] [--usado-em ...] [--decisivo sim]

O QUE O AGENTE OU O GUIA ESCREVE (contas.json):
  {"contas": [
    {"id": "N12", "dado": "TAM em R$", "formula": "populacao * preco", "unidade": "R$", "periodo": "2026",
     "dono": "Trieme", "decisivo": "sim", "usado_em": "S2 · TAM",
     "formato": "moeda", "casas": 0, "escala": "milhoes",
     "entradas": {
       "populacao": {"valor": "116.725", "unidade": "habitantes", "origem": "N03"},
       "preco":     {"valor": "R$ 54,50", "unidade": "R$", "origem": "dados-pesquisa.json#D07"}}}]}
  - `id` é opcional. Sem id, a conta é reconhecida pelo texto de `dado`; conta nova ganha o próximo Nxx.
  - `formula`: só + - * / ( ), números com PONTO decimal, os nomes das entradas e min, max, round, ceil, soma
    e raiz(valor, n), a raiz de índice inteiro n (a taxa composta ao ano). Qualquer outra coisa (potência, atributo,
    chamada, vírgula decimal) é recusada.
  - `valor` da entrada: número, ou texto no padrão brasileiro ("1.234,56", "R$ 54,50", "12,5%", "7,6 milhões").
    Percentual entra como número em pontos percentuais (12,5% vale 12.5): a fórmula divide por 100 quando precisar.
  - `origem` (obrigatória, uma destas):
      id da ficha (N03): o script confere o valor com a linha vigente da ficha;
      linha do pesquisador (dados-pesquisa.json#D07): confere valor e recusa dado pendente (valor null). Número de
        fonte web só entra com o trecho achado na página da coleta (status "conferido na coleta", gravado por
        coletar_fontes.py --procurar em <pasta do dados>/coleta/indice.json, ou --coleta); sem o trecho fica pendente;
      arquivo e página de _texto (arquivo.txt · página 3): confere que o valor está no trecho (com --texto <pasta _texto>);
      premissa (premissa: consultoria (proposta), 07/10/2026): autor, estado proposto/confirmado e data.
  - `formato`: moeda (R$ 1.234,56), percentual (12,5%), inteiro (1.234) ou numero (1.234,5). Sem formato, vale a unidade.
    `casas` muda as casas; `escala` ("mil", "milhoes", "bilhoes") divide o valor e põe a palavra depois.
  - Entrada pode ter `fundamento`, `piso` e `teto`. Até quatro entradas com faixa geram os extremos de todos os cantos.
  - Conta pode ter `estimativa`: {"degrau": 2 ou 3, "teste": "como confirmar", "substitui_quando": "dado observado",
    "cobre": ["camada.item"]}. Degrau 2 usa parcelas com fonte. Degrau 3 aceita até duas premissas propostas,
    cada uma com fundamento e faixa. Toda premissa desse bloco nasce com (proposta) ou (proposto) na origem.
    Só `conferido` na entrada confirma a premissa. O cálculo grava o estado, o rótulo e a faixa na ficha.
    Contas antigas sem esse bloco conservam as regras anteriores. Proposta permanece visível mesmo sem o bloco.
  - `caminho` (opcional) segue para o resultado: "recorte" nas contas que recorte_mercado.py gera, "baixo_para_cima"
    na conta de compradores vezes gasto por comprador. O placar da Semana 2 usa o campo.
  - Dado público com `via: "api"` segue a conferência do trecho salvo na coleta, como a fonte de página.
  - prova fraca: trecho lido por OCR é prova fraca. Conta com prova fraca não pode ser decisiva até o consultor
    conferir (campo `conferido` na entrada). Dado web sem trecho achado na coleta (inclusive o que veio só pelo
    WebFetch) não é prova fraca, é pendente: só entra depois que o consultor escrever `conferido` na linha.

O QUE O SCRIPT FAZ: avalia com `ast` (sem eval), formata no padrão brasileiro e grava ou atualiza a linha na seção
"Números-fonte" da ficha (id, dado, valor, unidade, período, dono do número, fonte e data, situação, decisivo, usado em),
com a fórmula e a origem na coluna de fonte. Valor que muda vira linha nova (próximo id) e a anterior fica "substituído".
Escreve também o resultado em JSON (padrão: ao lado do contas.json, `<nome>.resultado.json`) para o deck.

RECEITAS (uma por chamada; leem CSV, TSV ou XLSX; sem --ficha só calculam):
  --funil <csv>    distribuição por etapa registrada; --ordem "A,B,C" seleciona etapas; --acumulado conta quantas
                   estão na etapa ou adiante entre as selecionadas. Para taxa de passagem comprovada, use contas.json.
  --midia <csv>... gasto por campanha, canal e total; volume e custo por evento no recorte compatível.
                   --canal "Meta" "Google" na ordem dos arquivos; --por-campanha grava também por campanha.
  --motivos <csv>  contagem e % por motivo de perda
  --tabela <arquivo de _texto> --pagina N   soma e % de uma tabela já extraída (--coluna nome ou número)
  --teto-aquisicao <teto.json>   exige contribuicao_antes_da_midia e reserva_por_pedido (por primeiro pedido)
                   e investimento_adicional (verba total a testar). Cada entrada tem valor, unidade "R$" e origem.
Requer só a biblioteca padrão (openpyxl para XLSX).
"""
import sys
sys.dont_write_bytecode = True
import argparse, ast, csv, io, json, os, re, unicodedata
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP, localcontext
from pathlib import Path
from itertools import product

for fluxo in (sys.stdout, sys.stderr):
    try:
        fluxo.reconfigure(encoding="utf-8")
    except Exception:
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))

HOJE = datetime.now().strftime("%d/%m/%Y")
COLUNAS_FICHA = ["id", "dado", "valor", "unidade", "periodo", "dono do numero", "fonte e data", "situacao", "decisivo", "usado em"]
FUNCOES = {"min", "max", "round", "ceil", "soma", "raiz"}
ESCALAS = {"mil": (Decimal(1000), "mil"), "milhoes": (Decimal(1000000), "milhões"), "bilhoes": (Decimal(10) ** 9, "bilhões")}


class ErroConta(Exception):
    pass


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s)) if unicodedata.category(c) != "Mn").lower().strip()


# ---------------------------------------------------------------- números

MULT = {"mil": Decimal(1000), "milhao": Decimal(10) ** 6, "milhoes": Decimal(10) ** 6, "mi": Decimal(10) ** 6, "mm": Decimal(10) ** 6,
        "bilhao": Decimal(10) ** 9, "bilhoes": Decimal(10) ** 9, "bi": Decimal(10) ** 9}


def parse_valor(v, modo="br"):
    """Número ou texto ("R$ 1.234,56", "12,5%", "7,6 milhões") -> (Decimal, unidade detectada ou None).
    modo "br": vírgula decimal; "us": ponto decimal (coluna de CSV exportado em inglês)."""
    if isinstance(v, bool):
        raise ValueError(f"valor inválido: {v!r}")
    if isinstance(v, (int, float, Decimal)):
        return Decimal(str(v)), None
    s = str(v).strip()
    if not s:
        raise ValueError("valor vazio")
    unid = None
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()").strip()
    if re.search(r"r\$", s, re.I):
        unid = "R$"
        s = re.sub(r"r\$", "", s, flags=re.I)
    if "%" in s:
        unid = "%"
        s = s.replace("%", "")
    s = s.replace(" ", " ").strip()
    mult = Decimal(1)
    m = re.fullmatch(r"(.*?)\s*([A-Za-zçãõé]+)", s)
    if m and sem_acento(m.group(2)) in MULT:
        mult, s = MULT[sem_acento(m.group(2))], m.group(1).strip()
    s = s.replace(" ", "")
    if s.startswith("-"):
        neg, s = True, s[1:]
    elif s.startswith("+"):
        s = s[1:]
    if not re.fullmatch(r"[\d.,]+", s) or not re.search(r"\d", s):
        raise ValueError(f"não é número: {v!r}")
    if "," in s and "." in s:
        dec = "," if s.rfind(",") > s.rfind(".") else "."
    elif "," in s:
        dec = ","
    elif "." in s:
        if modo == "us":
            dec = "."
        elif re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
            dec = None                       # 1.234 e 1.234.567 são milhar no padrão brasileiro
        else:
            dec = "."                        # 0.5 ou 12.34
    else:
        dec = None
    if dec is None:
        limpo = s.replace(".", "").replace(",", "")
    else:
        mil = "." if dec == "," else ","
        limpo = s.replace(mil, "").replace(dec, ".")
    try:
        n = Decimal(limpo)
    except InvalidOperation:
        raise ValueError(f"não é número: {v!r}")
    n = n * mult
    return (-n if neg else n), unid


def modo_da_coluna(valores):
    """"us" se a coluna do CSV usa ponto decimal (1234.56), "br" no resto (padrão)."""
    us = br = 0
    for v in valores:
        s = str(v).strip().replace("R$", "").strip()
        if re.fullmatch(r"-?\d{1,3}(,\d{3})+\.\d+", s) or re.fullmatch(r"-?\d+\.\d{1,2}", s) or re.fullmatch(r"-?\d+\.\d{4,}", s):
            us += 1
        elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+,\d+", s) or re.fullmatch(r"-?\d+,\d+", s):
            br += 1
    return "us" if us > br else "br"


def casas_de(d):
    return max(0, -d.as_tuple().exponent)


def quantiza(d, casas):
    return d.quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)


def milhar_br(d, casas):
    q = quantiza(d, casas)
    texto = f"{abs(q):,.{casas}f}".replace(",", "\0").replace(".", ",").replace("\0", ".")
    return ("-" if q < 0 else "") + texto


def formatar(d, formato=None, casas=None, unidade="", escala=None):
    """Valor no padrão brasileiro: R$ 1.234,56 · 12,5% · 1.234 · 1.234,5."""
    if not formato:
        u = (unidade or "").strip()
        formato = "moeda" if u == "R$" else "percentual" if u == "%" else None
    sufixo = ""
    if escala:
        div, palavra = ESCALAS[escala]
        d, sufixo = d / div, " " + palavra
    if formato == "moeda":
        c = 2 if casas is None else casas
        txt = milhar_br(d, c)
        return ("-R$ " + txt[1:] if txt.startswith("-") else "R$ " + txt) + sufixo
    if formato == "percentual":
        return milhar_br(d, 1 if casas is None else casas) + "%"
    if formato == "inteiro":
        return milhar_br(d, 0 if casas is None else casas) + sufixo
    c = casas if casas is not None else (0 if quantiza(d, 2) == quantiza(d, 0) else 2)
    return milhar_br(d, c) + sufixo


def formato_da_unidade(unidade):
    u = (unidade or "").strip()
    return "moeda" if u == "R$" else "percentual" if u == "%" else None


# ---------------------------------------------------------------- avaliador seguro

def avaliar(formula, valores, unidades=None):
    """Avalia a fórmula com Decimal do começo ao fim."""
    return avaliar_u(formula, valores, unidades)[0]


def _un(u):
    return sem_acento(u) if u else None


def avaliar_u(formula, valores, unidades=None):
    """Como `avaliar`, mas devolve (valor, unidade). `unidades` {nome: unidade} liga a conferência: soma, subtração,
    min, max e soma() recusam unidades diferentes. Multiplicar por número puro mantém a unidade; conta entre duas
    grandezas com unidade vira unidade desconhecida (None)."""
    if not isinstance(formula, str) or not formula.strip():
        raise ErroConta("fórmula vazia")
    if len(formula) > 500:
        raise ErroConta("fórmula longa demais (500 caracteres)")
    try:
        arvore = ast.parse(formula.strip(), mode="eval")
    except SyntaxError:
        dica = " (use ponto decimal na fórmula: 0.05, não 0,05)" if re.search(r"\d,\d", formula) else ""
        raise ErroConta(f"fórmula inválida{dica}: {formula}")
    unidades = unidades or {}
    nomes_un = {k: (str(v).strip() or None) for k, v in unidades.items()}

    def junta(us, op):
        vistas = {}
        for u in us:
            if u:
                vistas.setdefault(_un(u), u)
        if len(vistas) > 1:
            raise ErroConta(f"{op} de unidades diferentes ({' e '.join(vistas.values())}): converta antes ou use outra fórmula")
        return next(iter(vistas.values()), None)

    def no(n):
        if isinstance(n, ast.Expression):
            return no(n.body)
        if isinstance(n, ast.Constant):
            if isinstance(n.value, bool) or not isinstance(n.value, (int, float)):
                raise ErroConta(f"só número na fórmula, achei {n.value!r}")
            return Decimal(repr(n.value)), None
        if isinstance(n, ast.Name):
            if n.id in valores:
                return valores[n.id], nomes_un.get(n.id)
            if n.id in FUNCOES:
                raise ErroConta(f"'{n.id}' é função: use {n.id}(...)")
            raise ErroConta(f"nome sem entrada: {n.id}")
        if isinstance(n, ast.Tuple):
            raise ErroConta("vírgula na fórmula: use ponto como decimal (0.5, não 0,5); vírgula só separa argumentos de função")
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            v, u = no(n.operand)
            return (-v if isinstance(n.op, ast.USub) else v), u
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            (a, ua), (b, ub) = no(n.left), no(n.right)
            try:
                if isinstance(n.op, (ast.Add, ast.Sub)):
                    u = junta([ua, ub], "soma" if isinstance(n.op, ast.Add) else "subtração")
                    return (a + b if isinstance(n.op, ast.Add) else a - b), u
                if isinstance(n.op, ast.Mult):
                    return a * b, (ua if ub is None else ub if ua is None else None)
                return a / b, (ua if ub is None else None)
            except (ZeroDivisionError, InvalidOperation):
                raise ErroConta("divisão por zero")
        if isinstance(n, ast.Call):
            if not isinstance(n.func, ast.Name) or n.func.id not in FUNCOES or n.keywords:
                raise ErroConta("função não permitida (só min, max, round, ceil, soma, raiz)")
            if any(isinstance(x, ast.Starred) for x in n.args):
                raise ErroConta("argumento com * não é permitido")
            pares = [no(x) for x in n.args]
            args = [p[0] for p in pares]
            f = n.func.id
            if f == "ceil":
                if len(args) != 1:
                    raise ErroConta("ceil(valor) arredonda para cima ao inteiro")
                return args[0].to_integral_value(rounding=ROUND_CEILING), pares[0][1]
            if f == "round":
                if len(args) not in (1, 2):
                    raise ErroConta("round(valor) ou round(valor, casas)")
                casas = 0
                if len(args) == 2:
                    if args[1] != args[1].to_integral_value() or not (0 <= args[1] <= 12):
                        raise ErroConta("round: casas deve ser inteiro de 0 a 12")
                    casas = int(args[1])
                return quantiza(args[0], casas), pares[0][1]
            if f == "raiz":
                if len(args) != 2 or args[1] != args[1].to_integral_value() or not (1 <= args[1] <= 100):
                    raise ErroConta("raiz(valor, n): n é inteiro de 1 a 100")
                if args[0] < 0:
                    raise ErroConta("raiz de número negativo")
                return args[0] ** (Decimal(1) / args[1]), pares[0][1]
            if not args:
                raise ErroConta(f"{f}() sem argumentos")
            u = junta([p[1] for p in pares], "soma" if f == "soma" else f)
            return (sum(args, Decimal(0)) if f == "soma" else (min(args) if f == "min" else max(args))), u
        raise ErroConta(f"construção não permitida na fórmula ({type(n).__name__}); só + - * / ( ), números, nomes e min, max, round, ceil, soma, raiz")

    with localcontext() as ctx:
        ctx.prec = 40
        return no(arvore)


# ---------------------------------------------------------------- ficha

class Ficha:
    """Tabela "Números-fonte" da ficha, lida e regravada linha a linha, sem tocar no resto do arquivo."""

    def __init__(self, caminho):
        self.caminho = Path(caminho)
        bruto = self.caminho.read_bytes().decode("utf-8")
        self.nl = "\r\n" if "\r\n" in bruto else "\n"
        self.linhas = bruto.split(self.nl)
        self.achar_tabela()

    @staticmethod
    def celulas(linha):
        return [c.strip() for c in linha.strip().strip("|").split("|")]

    def achar_tabela(self):
        ini = None
        for i, ln in enumerate(self.linhas):
            if re.match(r"^##\s+", ln) and sem_acento(ln).replace("#", "").strip().startswith("numeros-fonte"):
                ini = i
                break
        if ini is None:
            raise ErroConta('a ficha não tem a seção "Números-fonte"')
        fim = len(self.linhas)
        for j in range(ini + 1, len(self.linhas)):
            if re.match(r"^##\s+", self.linhas[j]):
                fim = j
                break
        k = ini + 1
        while k < fim:
            if self.linhas[k].strip().startswith("|"):
                cab = [sem_acento(c) for c in self.celulas(self.linhas[k])]
                if {"valor", "situacao", "decisivo"} <= set(cab):
                    self.cab = cab
                    self.i_cab = k
                    f = k + 1
                    while f < len(self.linhas) and self.linhas[f].strip().startswith("|"):
                        f += 1
                    self.i_fim = f           # primeira linha depois da tabela
                    for obrig in ("id", "dado", "valor", "situacao", "decisivo"):
                        if obrig not in self.cab:
                            raise ErroConta(f'a tabela de Números-fonte não tem a coluna "{obrig}"')
                    return
                while k < fim and self.linhas[k].strip().startswith("|"):
                    k += 1
                continue
            k += 1
        raise ErroConta('a seção "Números-fonte" não tem a tabela (| id | dado | valor | ... | situação | decisivo | ...|)')

    def linhas_dados(self):
        """[(índice no arquivo, dict)] das linhas de dados."""
        out = []
        for i in range(self.i_cab + 1, self.i_fim):
            c = self.celulas(self.linhas[i])
            if all(re.fullmatch(r":?-{2,}:?", x) for x in c if x):
                continue
            c += [""] * (len(self.cab) - len(c))
            out.append((i, dict(zip(self.cab, c))))
        return out

    def vazia(self, d):
        return not d.get("dado") and not d.get("valor")

    def escreve(self, i, d):
        self.linhas[i] = "| " + " | ".join(d.get(c, "").replace("|", "¦") for c in self.cab) + " |"

    def novo_id(self):
        usados = [d["id"] for _, d in self.linhas_dados()]
        n = max([int(m.group(1)) for x in usados for m in [re.fullmatch(r"[Nn](\d+)", x)] if m] + [0])
        return f"N{n + 1:02d}"

    def vigente_por_id(self, ident):
        for _, d in self.linhas_dados():
            if d["id"].lower() == str(ident).lower() and sem_acento(d["situacao"]) == "vigente":
                return d
        return None

    def gravar(self, c, valor_txt, fonte_txt):
        """Grava a conta `c`. Devolve (id final, ação)."""
        linhas = self.linhas_dados()
        alvo = None
        if c.get("id"):
            for i, d in linhas:
                if d["id"].lower() == c["id"].lower() and sem_acento(d["situacao"]) == "vigente":
                    alvo = (i, d)
                    break
        if alvo is None and not c.get("id"):
            chave = sem_acento(c["dado"])
            referencia = c.get("_referencia_receita")
            for i, d in linhas:
                if sem_acento(d["dado"]) == chave and sem_acento(d["situacao"]) == "vigente":
                    if referencia and (referencia not in d.get("fonte e data", "") or not mesmo_periodo(d, c.get("periodo", ""))):
                        continue
                    alvo = (i, d)
                    break
        nova = {k: "" for k in self.cab}
        nova.update({"dado": c["dado"], "valor": valor_txt, "unidade": c.get("unidade", ""), "periodo": c.get("periodo", ""),
                     "dono do numero": c.get("dono", "Trieme"), "fonte e data": fonte_txt, "situacao": "vigente",
                     "decisivo": c.get("decisivo", "não"), "usado em": c.get("usado_em", "")})
        if alvo:
            i, velha = alvo
            if self.vazia(velha):                                   # linha-modelo (N01 em branco): preenche
                nova["id"] = velha["id"]
                self.escreve(i, nova)
                return nova["id"], "nova"
            if self.mesmo_valor(velha["valor"], valor_txt):
                nova["id"] = velha["id"]
                anterior = re.search(r" · substitui N\d+$", velha.get("fonte e data", ""))
                if anterior:
                    nova["fonte e data"] += anterior[0]
                igual = all(velha.get(k, "") == nova.get(k, "") for k in self.cab)
                self.escreve(i, nova)
                return nova["id"], "sem mudança" if igual else "atualizada"
            novo_id = self.novo_id()
            nova["id"] = novo_id
            nova["fonte e data"] = f"{fonte_txt} · substitui {velha['id']}"
            velha = dict(velha, situacao="substituído")
            velha["fonte e data"] = (velha.get("fonte e data", "") + f" · substituído por {novo_id} em {HOJE}").strip(" ·")
            self.escreve(i, velha)
            self.inserir(nova)
            return novo_id, f"substituiu {velha['id']}"
        usados = {d["id"].lower() for _, d in linhas}
        for i, d in linhas:                                         # linha-modelo em branco: preenche, não acrescenta
            if self.vazia(d) and sem_acento(d["situacao"]) in ("vigente", ""):
                outros = usados - {d["id"].lower()}
                nova["id"] = c["id"] if c.get("id") and c["id"].lower() not in outros else d["id"]
                self.escreve(i, nova)
                return nova["id"], "nova"
        nova["id"] = c["id"] if c.get("id") and c["id"].lower() not in usados else self.novo_id()
        self.inserir(nova)
        return nova["id"], "nova"

    def inserir(self, d):
        ln = "| " + " | ".join(d.get(c, "").replace("|", "¦") for c in self.cab) + " |"
        self.linhas.insert(self.i_fim, ln)
        self.i_fim += 1

    @staticmethod
    def mesmo_valor(a, b):
        if a.strip() == b.strip():
            return True
        try:
            return parse_valor(a) == parse_valor(b)
        except ValueError:
            return False

    def salvar(self):
        tmp = self.caminho.with_name(self.caminho.name + ".tmp")
        tmp.write_bytes(self.nl.join(self.linhas).encode("utf-8"))
        os.replace(tmp, self.caminho)


def mesmo_periodo(linha, periodo):
    anterior = sem_acento(linha.get("periodo", ""))
    return not anterior or not periodo or anterior == sem_acento(periodo)


def revisar_numeros_antigos(ficha, extra, a):
    """Guarda os IDs usados por métricas incompatíveis com a receita recalculada."""
    receita = extra.get("receita")
    avisos = []
    for i, linha in ficha.linhas_dados():
        dado = sem_acento(linha["dado"])
        fonte = linha.get("fonte e data", "")
        motivo = None
        if not mesmo_periodo(linha, a.periodo):
            continue
        if receita == "funil" and f"({extra['arquivo']}, contagem por etapa)" in fonte:
            if re.search(r" · conversao (?:total )?.+ → .+$", dado):
                motivo = "distribuição de uma exportação sem passagem comprovada"
        elif receita == "midia" and f"({', '.join(extra['arquivos'])}, colunas de gasto e resultados)" in fonte:
            if re.search(r" · (?:resultados(?: totais)?|custo por resultado(?: total)?)$", dado):
                motivo = "evento e recorte precisam ser identificados"
        elif receita == "teto_aquisicao" and not extra["teto_positivo"]:
            if dado == sem_acento(extra["dado_pedidos"]) and extra["referencia_receita"] in fonte:
                motivo = "teto de aquisição deixou de ser positivo"
        if not motivo:
            continue
        situacao = sem_acento(linha["situacao"])
        anotacao = f"revisão da receita: {motivo}"
        if situacao == "vigente":
            linha["situacao"] = "substituído"
            linha["fonte e data"] = f"{fonte} · {anotacao} em {HOJE}"
            ficha.escreve(i, linha)
        if situacao == "vigente" or anotacao in fonte:
            uso = linha.get("usado em") or "usos na ficha e nos materiais"
            avisos.append(f"{linha['id']} ({linha['dado']}): {motivo}. Revise o ID antes de reutilizar o número e confira {uso}.")
    return avisos


# ---------------------------------------------------------------- origens

ORIGEM_FICHA = re.compile(r"^[Nn]\d+$")
ORIGEM_DADOS = re.compile(r"^(?P<arq>[^#\s]+\.json)#(?P<id>[\w.-]+)$")
ORIGEM_TEXTO = re.compile(r"^(?P<arq>.+?\.txt)\s*(?:[·,;]|\s)\s*(?:p\.?|pág\.?|página)\s*(?P<pg>\d+)\s*$", re.I)
ORIGEM_PREMISSA = re.compile(r"^premissa\s*:\s*(?P<quem>[^,]+),\s*(?P<data>\d{2}/\d{2}/\d{4})\s*$", re.I)


def pagina_do_texto(caminho, pagina):
    """Trecho `[... · página N ...]` de um arquivo de _texto: (texto, tem OCR) ou (None, False)."""
    linhas = Path(caminho).read_text(encoding="utf-8").splitlines()
    ini = None
    for i, ln in enumerate(linhas):
        if re.fullmatch(rf"\[[^\]]*página {pagina}(\s*·[^\]]*)?\]", ln.strip()):
            ini = i
            break
    if ini is None:
        return None, False
    fim = len(linhas)
    for j in range(ini + 1, len(linhas)):
        if re.fullmatch(r"\[[^\]]*·[^\]]*\]", linhas[j].strip()):
            fim = j
            break
    return "\n".join(linhas[ini + 1:fim]), bool(re.search(r"·\s*OCR\s*\]", linhas[ini]))


def resolucao(texto):
    """Menor passo do número como está escrito ("7,6 milhões" -> 100000; "R$ 54,57" -> 0,01; "116.725" -> 1)."""
    m = re.search(r"\d[\d.,]*", str(texto))
    if not m:
        return Decimal(0)
    tok = m.group(0)
    if "," in tok:
        casas = len(tok.rsplit(",", 1)[1])
    elif re.fullmatch(r"\d+\.\d{1,2}", tok) or re.fullmatch(r"\d+\.\d{4,}", tok):
        casas = len(tok.rsplit(".", 1)[1])
    else:
        casas = 0
    mult = Decimal(1)
    resto = sem_acento(str(texto)[m.end():]).strip()
    for palavra, f in MULT.items():
        if re.match(rf"{palavra}\b", resto):
            mult = f
            break
    return Decimal(1).scaleb(-casas) * mult


def confere_com(valor, texto):
    """O valor da entrada bate com o número escrito em `texto` (ficha ou pesquisador), dentro do arredondamento mostrado."""
    v, _ = parse_valor(texto)
    return abs(valor - v) <= resolucao(texto) / 2


def aceite_confirmado(registro):
    """Aceites simples legados ou identificação datada do consultor."""
    valor = registro.get('conferido')
    if not isinstance(valor, str):
        return valor is True
    texto = sem_acento(valor)
    if texto in ('sim', 'true', 'conferido', 'consultor'):
        return True
    m = re.fullmatch(r'([^,]+),\s*(\d{2}/\d{2}/\d{4})', texto)
    if not m or m[1].strip() in ('nao', 'false', 'reprovado', 'pendente'):
        return False
    try:
        datetime.strptime(m[2], '%d/%m/%Y')
    except ValueError:
        return False
    return any(c.isalpha() for c in m[1])


def fonte_web_da(linha):
    """A linha depende da conferência do trecho de fonte externa, inclusive API."""
    return bool(re.match(r"https?://", str(linha.get("link", "")).strip(), re.I)) or         str(linha.get("via", "")).strip().lower() in ("coletor", "webfetch", "websearch", "api")


class Origens:
    def __init__(self, ficha, dados_json, texto_dir, base, coleta=None):
        self.ficha, self.texto_dir, self.base = ficha, texto_dir, base
        self.dados_json = dados_json
        self.coleta = coleta
        self._dados = {}
        self._pasta_dados = None

    def dados(self, arq):
        cand = []
        if self.dados_json:
            cand.append(Path(self.dados_json))
        cand += [self.base / arq, self.base / "_fonte" / arq, Path(arq)]
        for c in cand:
            if c.is_file():
                if c not in self._dados:
                    self._dados[c] = {d.get("id"): d for d in json.loads(c.read_text(encoding="utf-8")).get("dados", [])}
                self._pasta_dados = c.resolve().parent
                return self._dados[c]
        raise ErroConta(f"arquivo {arq} não encontrado (use --dados)")

    fonte_web = staticmethod(fonte_web_da)

    def pasta_coleta(self):
        if self.coleta:                              # --coleta manda: não procura em outro lugar
            return Path(self.coleta)
        cand = []
        for pai in (self._pasta_dados, self.base):
            if pai:
                cand += [Path(pai) / "coleta", Path(pai) / "_fonte" / "coleta"]
        return next((c for c in cand if (c / "indice.json").is_file()), cand[0] if cand else None)

    def trecho_na_coleta(self, nome, ident, linha):
        """Número de fonte web: só entra com o trecho achado na página, na coleta. Devolve onde; senão, pendente."""
        link = str(linha.get("link", "")).strip()
        if not link:
            raise ErroConta(f"entrada '{nome}': {ident} é de fonte web e a linha não tem link; sem o trecho achado na página da coleta o dado fica pendente")
        pasta = self.pasta_coleta()
        if pasta is None:
            raise ErroConta(f"entrada '{nome}': {ident} é de fonte web e não há pasta de coleta; sem o trecho achado na página o dado fica pendente (coletar_fontes.py --procurar)")
        from coletar_fontes import conferir_na_coleta
        unidade = linha.get("unidade") if linha.get("camada") and linha.get("via") != "api" else None
        ok, info = conferir_na_coleta(link, linha.get("valor"), ident, pasta, unidade=unidade,
                                      trecho=linha.get("trecho"), exigir_unidade=bool(unidade and linha.get("valor_original")))
        if not ok:
            raise ErroConta(f"entrada '{nome}': {ident} é de fonte web e o trecho não foi achado na página: {info}. "
                            "Fica pendente: rode coletar_fontes.py com --procurar, ou o consultor confere a página e escreve `conferido` na linha")
        return info

    def conferir(self, nome, ent, valor, *, dado_direto=False):
        """Confere a entrada com a origem. Devolve (descrição curta, fraca [lista de motivos])."""
        origem = str(ent.get("origem", "")).strip()
        if not origem:
            raise ErroConta(f"entrada '{nome}' sem origem")
        if ent.get("_interna"):                  # número que a própria receita leu da tabela
            return origem, []
        conferido = aceite_confirmado(ent)
        m = ORIGEM_DADOS.match(origem)
        if ORIGEM_FICHA.match(origem):
            if self.ficha is None:
                if dado_direto:
                    raise ErroConta(f"entrada '{nome}': use --ficha para conferir a fonte do dado direto")
                return origem, []
            lin = self.ficha.vigente_por_id(origem)
            if lin is None:
                raise ErroConta(f"entrada '{nome}': {origem} não está vigente na ficha")
            if dado_direto and _un(ent['unidade']) != _un(lin.get('unidade')):
                raise ErroConta(f"entrada '{nome}': preserve a unidade de {origem} no dado direto")
            try:
                v, _ = parse_valor(lin["valor"])
            except ValueError:
                raise ErroConta(f"entrada '{nome}': o valor de {origem} na ficha ({lin['valor']!r}) não é número")
            if not confere_com(valor, lin["valor"]):
                raise ErroConta(f"entrada '{nome}': valor {valor} diferente do de {origem} na ficha ({lin['valor']})")
            return origem, ([] if conferido or "prova fraca" not in lin.get("fonte e data", "").lower() else [f"{origem} (prova fraca)"])
        if m:
            linha = self.dados(m["arq"]).get(m["id"])
            if linha is None:
                raise ErroConta(f"entrada '{nome}': {m['id']} não existe em {m['arq']}")
            if linha.get("pendente") or linha.get("valor") in (None, ""):
                raise ErroConta(f"entrada '{nome}': {m['id']} está pendente (sem valor); não dá para calcular com ele")
            if dado_direto and _un(ent['unidade']) != _un(linha.get('unidade')):
                raise ErroConta(f"entrada '{nome}': preserve a unidade de {m['id']} no dado direto")
            try:
                v, _ = parse_valor(linha["valor"])
            except ValueError:
                raise ErroConta(f"entrada '{nome}': o valor de {m['id']} ({linha['valor']!r}) não é número")
            if not confere_com(valor, str(linha["valor"])):
                raise ErroConta(f"entrada '{nome}': valor {valor} diferente do de {m['id']} em {m['arq']} ({linha['valor']})")
            aceita = aceite_confirmado(linha)
            fraca = linha.get("prova") == "fraca" and not (aceita or conferido)
            if aceita:
                origem += f", conferido: {linha['conferido']}"
            elif not conferido and self.fonte_web(linha):
                origem += f", conferido na coleta: {self.trecho_na_coleta(nome, m['id'], linha)}"
                fraca = False
            return origem, ([f"{m['id']} (prova fraca)"] if fraca else [])
        m = ORIGEM_TEXTO.match(origem)
        if m:
            if not self.texto_dir:
                if dado_direto:
                    raise ErroConta(f"entrada '{nome}': use --texto para conferir a fonte do dado direto")
                return origem, []              # sem a pasta, não dá para conferir
            arq = Path(self.texto_dir) / Path(m["arq"]).name
            if not arq.is_file():
                raise ErroConta(f"entrada '{nome}': {arq.name} não está em {self.texto_dir}")
            trecho, ocr = pagina_do_texto(arq, int(m["pg"]))
            if trecho is None:
                raise ErroConta(f"entrada '{nome}': {arq.name} não tem a página {m['pg']}")
            bruto = str(ent["valor"]).strip()
            if bruto not in trecho and not any(x in trecho for x in variantes_texto(valor)):
                raise ErroConta(f"entrada '{nome}': o valor {bruto!r} não aparece em {arq.name}, página {m['pg']}")
            return origem, ([f"{arq.name} p.{m['pg']} (OCR)"] if ocr and not conferido else [])
        if ORIGEM_PREMISSA.match(origem):
            return origem, []
        raise ErroConta(f"entrada '{nome}': origem não reconhecida ({origem!r}). Use o id da ficha (N03), "
                        "dados-pesquisa.json#D07, arquivo.txt · página 3 ou premissa: consultor, dd/mm/aaaa")


def variantes_texto(d):
    """Formas em que o mesmo número pode estar escrito num trecho de _texto."""
    out = set()
    for c in (0, 1, 2):
        out.add(milhar_br(d, c))
        out.add(milhar_br(d, c).replace(".", ""))
    if d == d.to_integral_value():
        out.add(str(int(d)))
    return out


# ---------------------------------------------------------------- contas

def fmt_entrada(v, unidade):
    f = formato_da_unidade(unidade)
    casas = min(casas_de(v.normalize()), 4)
    if f:
        return formatar(v, f, 2 if f == "moeda" and casas <= 2 else casas, unidade)
    return f"{milhar_br(v, casas)} {unidade}".strip()


def estado_estimativa(conta):
    """Registra a cobertura de dado direto ou aplica as regras de método da estimativa."""
    premissas = {nome: ent for nome, ent in conta['entradas'].items()
                 if ORIGEM_PREMISSA.match(str(ent.get('origem', '')))}
    propostas = {nome: ent for nome, ent in premissas.items()
                 if re.search(r'\((proposta|proposto)\)', ent['origem'], re.I)}
    pendentes = [nome for nome, ent in propostas.items() if not aceite_confirmado(ent)]
    extras = {'premissas_propostas': pendentes} if pendentes else {}
    if 'estimativa' not in conta:
        if 'cobre' in conta:
            cobre = conta['cobre']
            if not isinstance(cobre, list) or any(not isinstance(item, str) or not item.strip() for item in cobre):
                raise ErroConta('cobre precisa ser uma lista de itens camada.item')
            if cobre and premissas:
                raise ErroConta('dado direto que declara cobre precisa de entradas com fonte, sem premissa')
            extras['cobre'] = cobre
        return extras
    estimativa = conta['estimativa']
    if not isinstance(estimativa, dict) or estimativa.get('degrau') not in (2, 3):
        raise ErroConta('estimativa precisa de degrau 2 ou 3')
    degrau = estimativa['degrau']
    if degrau == 2 and premissas:
        raise ErroConta('degrau 2 não aceita premissa: use o degrau 3')
    if degrau == 3 and not all(isinstance(estimativa.get(campo), str) and estimativa[campo].strip()
                              for campo in ('teste', 'substitui_quando')):
        raise ErroConta('estimativa de degrau 3 precisa de `teste` e de `substitui_quando`')
    for nome, ent in premissas.items():
        if nome not in propostas:
            raise ErroConta(f"entrada '{nome}': diga o estado da premissa: (proposta)")
        if not isinstance(ent.get('fundamento'), str) or not ent['fundamento'].strip():
            raise ErroConta(f"entrada '{nome}': premissa proposta sem `fundamento`: diga de onde sai o número")
        if ent.get('piso') is None or ent.get('teto') is None:
            raise ErroConta(f"entrada '{nome}': premissa proposta sem faixa: dê `piso` e `teto`")
    if len(pendentes) > 2:
        raise ErroConta('mais de 2 premissas propostas: a conta virou palpite. '
                        'Use outro caminho (contagem nominal, teste em campo) ou registre a lacuna')
    extras['estimativa'] = {**estimativa, 'rotulo': 'estimativa V4'}
    return extras


CAMPOS_META = ('base', 'meta', 'meses', 'ritmo', 'ticket_recorrente', 'permanencia')


def conferir_meta(cenario):
    """Receita no último mês. Só os clientes ainda ativos contribuem naquele mês."""
    try:
        base, meta, meses, ritmo, ticket, taxa = (parse_valor(cenario[k])[0] for k in CAMPOS_META)
    except (KeyError, ValueError, InvalidOperation) as e:
        raise ErroConta(f"Parcela da projeção inválida: {e}") from e
    if (not all(x.is_finite() for x in (base, meta, meses, ritmo, ticket, taxa)) or
            not 1 <= meses <= 600 or meses != int(meses) or ritmo < 0 or ritmo != int(ritmo)
            or ticket <= 0 or not 0 <= taxa <= 1 or min(base, meta) < 0):
        raise ErroConta("Use valores não negativos, 1 a 600 meses inteiros, ritmo inteiro, "
                        "ticket recorrente positivo e permanência entre 0 e 1")
    fator = Decimal(0)
    for _ in range(int(meses)):
        fator = fator * taxa + 1
    falta = max(Decimal(0), meta - base)
    minimo = (falta/(ticket*fator)).to_integral_value(rounding=ROUND_CEILING)
    resultado = base + ritmo * ticket * fator
    return dict(total_ativo_minimo=(falta/ticket).to_integral_value(rounding=ROUND_CEILING),
                ritmo_minimo=minimo, resultado=resultado, saldo=resultado-meta)


def resultado_meta(conta):
    """Produz o mesmo veredito a partir das entradas na conta e na revisão do deck."""
    entradas = conta['entradas']
    valores = {k: e['valor'] for k, e in entradas.items()}
    projecao = conferir_meta(valores)
    if type(conta.get('afirma_atingir')) is not bool:
        raise ErroConta('Em projeções, informe afirma_atingir como true ou false.')
    if conta['afirma_atingir'] and projecao['saldo'] < 0:
        raise ErroConta(f"Ritmo abaixo do mínimo de {projecao['ritmo_minimo']}. Saldo {projecao['saldo']}.")
    extras = {'projecao': {k: str(v) for k,v in projecao.items()}}
    if projecao['saldo'] < 0:
        unidade = entradas['ritmo']['unidade']
        ritmo = formatar(parse_valor(valores['ritmo'])[0])
        minimo = formatar(projecao['ritmo_minimo'])
        falta = formatar(-projecao['saldo'], unidade='R$')
        extras['conclusao_meta'] = (f"Com {ritmo} {unidade}, faltam {falta} para a meta. "
                                    f"O mínimo projetado é {minimo} {unidade}.")
    return extras


def avaliar_conta(conta, valores, unidades):
    formula = conta['formula'].strip()
    if not formula.startswith('meta.'):
        return avaliar_u(formula, valores, unidades)
    campo = formula[5:]
    projecao = conferir_meta(valores)
    if campo not in projecao or set(valores) != set(CAMPOS_META):
        raise ErroConta('Projeção mensal exige os seis campos e uma saída válida.')
    if any(_un(unidades[k]) != 'r$' for k in ('meta', 'base', 'ticket_recorrente')) or (
            _un(unidades['meses']) not in ('mes', 'meses') or _un(unidades['permanencia']) != 'fracao'):
        raise ErroConta('Declare base, meta e ticket em R$, meses em meses e permanência em fração.')
    if campo in ('resultado', 'saldo') and _un(conta['unidade']) != 'r$':
        raise ErroConta('O resultado e o saldo mensais são em R$.')
    ritmo = _un(unidades['ritmo']) or ''
    if ritmo not in ('contas/mes','clientes/mes','lojas/mes','assinaturas/mes','contratos/mes'):
        raise ErroConta('Informe o ritmo em contas, clientes, lojas, assinaturas ou contratos por mês.')
    if campo == 'total_ativo_minimo' and _un(conta['unidade']) != ritmo.split('/')[0]:
        raise ErroConta('O total ativo precisa contar a mesma população do ritmo.')
    if campo == 'ritmo_minimo' and _un(conta['unidade']) != _un(unidades['ritmo']):
        raise ErroConta('Preserve a unidade do ritmo mensal.')
    return projecao[campo], conta['unidade']


def propagar_premissas(c, origens):
    """Não permite que usar o ID de uma estimativa retire sua ressalva."""
    from verificar_entrega import faixa_da_ficha
    herdadas = []
    entradas = {}
    for nome, ent in c['entradas'].items():
        entradas[nome] = ent
        if not isinstance(ent, dict):
            continue
        ref = str(ent.get('origem', '')).strip()
        if not ORIGEM_FICHA.match(ref) or origens.ficha is None:
            continue
        linha = origens.ficha.vigente_por_id(ref)
        if not linha:
            continue
        if '[premissa proposta:' in linha.get('fonte e data', '').casefold():
            if c['decisivo'] == 'sim':
                raise ErroConta(f'{ref} depende de premissa proposta. Confirme a origem e recalcule.')
            herdadas.append(ref)
        faixa = faixa_da_ficha(linha)
        if faixa:
            entradas[nome] = dict(ent, piso=faixa[0], teto=faixa[1])
    for grupo in c.get('comparar', []):
        if not isinstance(grupo, list) or len(grupo) < 2 or any(k not in entradas for k in grupo):
            raise ErroConta('comparar exige grupos com dois ou mais nomes de entradas')
        bases = {_un(entradas[n].get('base')) for n in grupo}
        if not all(bases) or len(bases) != 1:
            raise ErroConta(f"bases incompatíveis em {', '.join(grupo)}. Concilie população, unidade e janela.")
    return dict(c, entradas=entradas), herdadas


def faixa_da_conta(conta, valores, unidades):
    """Avalia todos os cantos das entradas com faixa, sem alterar o valor central."""
    faixas = {}
    for nome, ent in conta['entradas'].items():
        if 'piso' not in ent and 'teto' not in ent:
            continue
        try:
            piso, _ = parse_valor(ent.get('piso', ''))
            teto, _ = parse_valor(ent.get('teto', ''))
        except ValueError as erro:
            raise ErroConta(f"entrada '{nome}': piso e teto precisam ser números: {erro}")
        if not piso <= valores[nome] <= teto:
            raise ErroConta(f"entrada '{nome}': piso deve ser menor ou igual a valor, e valor menor ou igual a teto")
        faixas[nome] = (piso, teto)
    if len(faixas) > 4:
        raise ErroConta('a conta aceita até 4 entradas com faixa')
    if not faixas:
        return {}
    resultados = [avaliar_conta(conta, {**valores, **dict(zip(faixas, canto))}, unidades)[0]
                  for canto in product(*faixas.values())]
    piso, teto = min(resultados), max(resultados)
    formato = conta.get('formato') or formato_da_unidade(conta['unidade'])
    def texto(valor):
        return formatar(valor, formato, conta.get('casas'), conta['unidade'], conta.get('escala'))
    faixa = {'piso': texto(piso), 'teto': texto(teto), 'piso_num': str(piso), 'teto_num': str(teto)}
    return {'faixa': faixa, 'valor_faixa': f"de {faixa['piso']} a {faixa['teto']}"}


def calcular_conta(c, origens):
    """Faz a conta. Devolve dict com valor, texto da fonte e avisos."""
    for obrig in ("dado", "formula", "unidade", "entradas"):
        if not c.get(obrig):
            raise ErroConta(f"conta sem '{obrig}'" + (" (nenhum número entra de cabeça: cada um vem de uma entrada com origem)" if obrig == "entradas" else ""))
    if not isinstance(c["entradas"], dict):
        raise ErroConta("entradas deve ser um objeto {nome: {valor, unidade, origem}}")
    dec = str(c.get("decisivo", "não")).strip().lower()
    if dec not in ("sim", "não", "nao"):
        raise ErroConta("decisivo é 'sim' ou 'não'")
    c["decisivo"] = "sim" if dec == "sim" else "não"
    if c.get("escala") and c["escala"] not in ESCALAS:
        raise ErroConta(f"escala deve ser uma de {', '.join(ESCALAS)}")
    if c.get("formato") and c["formato"] not in ("moeda", "percentual", "inteiro", "numero"):
        raise ErroConta("formato: moeda, percentual, inteiro ou numero")
    if c.get("casas") is not None and not (isinstance(c["casas"], int) and 0 <= c["casas"] <= 8):
        raise ErroConta("casas é inteiro de 0 a 8")
    c, herdadas = propagar_premissas(c, origens)
    dado_direto = 'estimativa' not in c and bool(c.get('cobre'))
    if dado_direto and (len(c['entradas']) != 1 or str(c['formula']).strip() not in c['entradas']):
        raise ErroConta('conta de dado direto usa o nome da única entrada como fórmula')
    valores, partes, fracas = {}, [], []
    for nome, ent in c["entradas"].items():
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", nome) or nome in FUNCOES:
            raise ErroConta(f"nome de entrada inválido: {nome!r}")
        if not isinstance(ent, dict) or "valor" not in ent or not str(ent.get("unidade", "")).strip():
            raise ErroConta(f"entrada '{nome}' precisa de valor, unidade e origem")
        if dado_direto and _un(c['unidade']) != _un(ent['unidade']):
            raise ErroConta('conta de dado direto preserva a unidade da entrada no resultado')
        try:
            v, detectada = parse_valor(ent["valor"])
        except ValueError as e:
            raise ErroConta(f"entrada '{nome}': {e}")
        if detectada and _un(detectada) != _un(ent["unidade"]):
            raise ErroConta(f"entrada '{nome}': o valor {ent['valor']!r} está em {detectada}, mas a unidade declarada é {str(ent['unidade']).strip()!r}; corrija um dos dois")
        valores[nome] = v
        desc, fraca = origens.conferir(nome, ent, v, dado_direto=dado_direto)
        fracas += fraca
        if aceite_confirmado(ent):
            desc += f"; conferido: {ent['conferido']}" if isinstance(ent["conferido"], str) else "; conferido pelo consultor"
        partes.append(f"{nome} = {fmt_entrada(v, ent['unidade'])} ({desc})")
    unidades = {n: e["unidade"] for n, e in c["entradas"].items()}
    extras = estado_estimativa(c)
    extras.update(faixa_da_conta(c, valores, unidades))
    if herdadas:
        extras.setdefault('premissas_propostas', []).extend(herdadas)
    resultado, un_res = avaliar_conta(c, valores, unidades)
    if c['formula'].strip().startswith('meta.'):
        extras.update(resultado_meta(c))

    if _un(c["unidade"]) == "%" and un_res != "%" and not any(
            isinstance(x, ast.Constant) and x.value == 100 for x in ast.walk(ast.parse(c["formula"].strip(), mode="eval"))):
        raise ErroConta("unidade % e a fórmula não tem 100: o resultado sairia 100 vezes menor (25/200 daria 0,1%). Multiplique por 100, por exemplo a/b*100")
    usados = {n.id for n in ast.walk(ast.parse(c["formula"].strip(), mode="eval")) if isinstance(n, ast.Name)}
    if 'projecao' in extras:
        usados = set(CAMPOS_META)
    avisos = [f"entrada '{n}' não é usada na fórmula" for n in valores if n not in usados]
    if c["decisivo"] == "sim" and fracas:
        raise ErroConta("não pode ser decisivo: depende de prova fraca que o consultor ainda não conferiu: " + "; ".join(fracas))
    formato = c.get("formato") or formato_da_unidade(c["unidade"])
    valor_txt = formatar(resultado, formato, c.get("casas"), c["unidade"], c.get("escala"))
    fonte = f"Cálculo: {c['formula'].strip()}; " + "; ".join(partes) + f" · {HOJE}"
    if c.get("_identificacao_receita"):
        fonte += f" · {c['_identificacao_receita']}"
    if fracas:
        fonte += " [prova fraca: " + "; ".join(fracas) + "]"
    if extras.get('estimativa'):
        fonte += f" · estimativa V4 (degrau {extras['estimativa']['degrau']})"
    if extras.get('valor_faixa'):
        fonte += ' · faixa: ' + extras['valor_faixa']
    if extras.get('premissas_propostas'):
        fonte += ' [premissa proposta: ' + ', '.join(extras['premissas_propostas']) + ']'
    return {"valor_txt": valor_txt, "valor_num": resultado, "fonte": fonte, "avisos": avisos, "fracas": fracas,
            'extras': extras}


def executar_contas(contas, ficha, origens):
    """Calcula e grava cada conta. Devolve (resultados, erros)."""
    resultados, erros = [], []
    for k, c in enumerate(contas, 1):
        rotulo = (c.get("id") or c.get("dado")) if isinstance(c, dict) else None
        rotulo = rotulo or f"conta {k}"
        try:
            if not isinstance(c, dict):
                raise ErroConta("conta deve ser um objeto")
            r = calcular_conta(c, origens)
            ident, acao = (c.get("id") or "", "calculada (sem ficha)")
            if ficha is not None:
                ident, acao = ficha.gravar(c, r["valor_txt"], r["fonte"])
            resultados.append({"id": ident, "dado": c["dado"], "valor": r["valor_txt"], "valor_num": str(r["valor_num"]),
                               "unidade": c["unidade"], "periodo": c.get("periodo", ""), "formula": c["formula"].strip(),
                               "entradas": {n: {"valor": str(e["valor"]), "unidade": e["unidade"], "origem": e["origem"],
                                                **{k: e[k] for k in ('fundamento', 'piso', 'teto', 'conferido')
                                                   if k in e and r['extras']}}
                                            for n, e in c["entradas"].items()},
                               "fonte": r["fonte"], "decisivo": c["decisivo"], "usado_em": c.get("usado_em", ""),
                               "acao": acao, "avisos": r["avisos"], "prova_fraca": r["fracas"], **r['extras'],
                               **({"caminho": c["caminho"]} if isinstance(c.get("caminho"), str) and c["caminho"].strip() else {})})
        except ErroConta as e:
            erros.append(f"{rotulo}: {e}")
    return resultados, erros


# ---------------------------------------------------------------- tabelas (receitas)

def ler_tabela(caminho, aba=None):
    """CSV, TSV ou XLSX -> lista de linhas (listas de texto). CSV: separador e codificação detectados."""
    from extrair_insumos import decodificar_csv, detectar_separador
    p = Path(caminho)
    if not p.is_file():
        raise ErroConta(f"arquivo não encontrado: {p}")
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        try:
            from openpyxl import load_workbook
        except ImportError:
            raise ErroConta("openpyxl não instalado (pip install -r scripts/requirements.txt)")
        wb = load_workbook(str(p), read_only=True, data_only=True)
        try:
            ws = wb[aba] if aba else next((w for w in wb.worksheets if w.max_row and w.max_row > 1), wb.worksheets[0])
            return [["" if c is None else str(c) for c in row] for row in ws.iter_rows(values_only=True)]
        finally:
            wb.close()
    csv.field_size_limit(10_000_000)
    texto = decodificar_csv(p.read_bytes())
    sep = detectar_separador(texto)
    return [row for row in csv.reader(io.StringIO(texto, newline=""), delimiter=sep)]


def achar_cabecalho(linhas, termos):
    """Primeira linha (nas 20 primeiras) com alguma célula que case com os termos. Devolve o índice."""
    for i, row in enumerate(linhas[:20]):
        if any(sem_acento(c) in termos for c in row):
            return i
    raise ErroConta("cabeçalho não reconhecido (esperava colunas como " + ", ".join(sorted(termos)[:6]) + "...)")


def coluna(cab, nomes):
    norm = [sem_acento(c) for c in cab]
    for n in nomes:
        if n in norm:
            return norm.index(n)
    for n in nomes:                                        # "valor usado (brl)" casa com "valor usado"
        for i, c in enumerate(norm):
            if c.startswith(n) and " por " not in c and "/" not in c:
                return i
    return None


def linhas_de_dados(linhas, i_cab):
    cab = linhas[i_cab]
    corpo = [r for r in linhas[i_cab + 1:] if any(c.strip() for c in r)]
    return cab, corpo


def num_coluna(corpo, idx):
    """Valores numéricos de uma coluna (None onde não for número)."""
    bruto = [r[idx] if idx < len(r) else "" for r in corpo]
    modo = modo_da_coluna(b for b in bruto if b.strip())
    out = []
    for b in bruto:
        try:
            out.append(parse_valor(b, modo)[0] if b.strip() not in ("", "-", "--") else None)
        except ValueError:
            out.append(None)
    return out


def conta_pronta(dado, formula, entradas, unidade, **kw):
    c = {"dado": dado, "formula": formula, "unidade": unidade, "entradas": entradas}
    c.update({k: v for k, v in kw.items() if v is not None})
    return c


def ent(valor, unidade, origem):
    return {"valor": valor, "unidade": unidade, "origem": origem, "_interna": True}


def linha_conta(dado, valor, unidade, origem, **kw):
    """Conta de um valor lido direto da tabela (fórmula = a própria entrada)."""
    return conta_pronta(dado, "v", {"v": ent(valor, unidade, origem)}, unidade, **kw)


ETAPA = ["etapa do funil", "estagio do funil", "pipeline stage", "deal stage", "etapa", "estagio", "fase", "stage", "funil"]
STATUS = ["desfecho", "status do negocio", "status da oportunidade", "deal status", "status", "situacao"]
ID_OPORTUNIDADE = ["id da oportunidade", "id do negocio", "id oportunidade", "deal id", "opportunity id", "id"]
ABERTO = {"aberto", "aberta", "open", "em aberto", "em andamento", "in progress"}
QTD = {"quantidade", "qtd", "qtde", "total", "count", "contagem", "leads", "negocios", "oportunidades", "deals", "volume", "numero de leads"}
MOTIVO = {"motivo", "motivo de perda", "motivo da perda", "motivo perda", "motivo de perda do negocio", "razao", "razao da perda",
          "loss reason", "lost reason", "reason", "motivo de descarte", "motivo do descarte"}


def celula(linha, indice):
    return linha[indice].strip() if indice is not None and indice < len(linha) else ""


def registros_contagem(cab, corpo, ir, sem_rotulo=""):
    iq = coluna(cab, sorted(QTD, key=len, reverse=True))
    qtde = num_coluna(corpo, iq) if iq is not None and iq != ir else [Decimal(1)] * len(corpo)
    for linha, q in zip(corpo, qtde):
        rot = celula(linha, ir) or sem_rotulo
        if rot and q is not None and sem_acento(rot) not in ("total", "soma", "total geral"):
            yield linha, rot, q


def contar(linhas, termos_rotulo):
    """Tabela de contagem ou registros com coluna de rótulo."""
    cab, corpo = linhas_de_dados(linhas, achar_cabecalho(linhas, termos_rotulo))
    ir = coluna(cab, sorted(termos_rotulo, key=len, reverse=True))
    contagem = Counter()
    for _, rot, q in registros_contagem(cab, corpo, ir):
        contagem[rot] += q
    if not contagem:
        raise ErroConta("nenhuma linha de dados")
    return list(contagem.items())


def receita_funil(caminho, a):
    linhas = ler_tabela(caminho, a.aba)
    ordem = [x.strip() for x in a.ordem.split(",")] if a.ordem else None
    if a.acumulado and not ordem:
        raise ErroConta("--acumulado requer --ordem com as etapas comerciais na sequência, por exemplo --ordem Lead,Proposta")
    cab, corpo = linhas_de_dados(linhas, achar_cabecalho(linhas, set(ETAPA + STATUS)))
    ie, ids = coluna(cab, ETAPA), coluna(cab, STATUS)
    cab_normalizado = [sem_acento(c) for c in cab]
    identificador = next((cab_normalizado.index(c) for c in ID_OPORTUNIDADE if c in cab_normalizado), None)
    if identificador is not None:
        chaves = [celula(linha, identificador) for linha in corpo if celula(linha, identificador)]
        if len(chaves) != len(set(chaves)):
            raise ErroConta("IDs repetidos na exportação. Para uma foto, use uma linha por oportunidade na data de corte.")
    avisos = []
    if ie is None:
        if a.acumulado:
            raise ErroConta("--acumulado requer uma coluna de etapa comercial além do status")
        ie, ids = ids, None
        avisos.append("O arquivo só identifica status. A última etapa comercial permanece desconhecida.")
    contagem, desfechos, rotulos = Counter(), {}, {}
    for linha, etapa, q in registros_contagem(cab, corpo, ie, "Etapa não informada"):
        chave = sem_acento(etapa)
        rotulos.setdefault(chave, etapa)
        contagem[chave] += q
        if ids is not None:
            status = celula(linha, ids)
            status = "Aberto" if sem_acento(status) in ABERTO else status or "Não informado"
            desfechos.setdefault(chave, Counter())[status] += q
    if not contagem:
        raise ErroConta("nenhuma linha de dados")
    selecionadas = list(contagem)
    if ordem:
        selecionadas = list(map(sem_acento, ordem))
        if len(set(selecionadas)) != len(selecionadas):
            raise ErroConta("--ordem deve listar cada etapa uma vez")
        faltam = [o for o, c in zip(ordem, selecionadas) if c not in contagem]
        if faltam:
            raise ErroConta("etapa(s) da --ordem que não existem no arquivo: " + ", ".join(faltam))
    omitidas = contagem.keys() - set(selecionadas)
    fora = [c for c in contagem if c in omitidas]
    total_exportado = sum(contagem.values())
    total_selecionado = sum(contagem[c] for c in selecionadas)
    nome = Path(caminho).name
    org = f"{nome}, distribuição por {cab[ie]} registrado"
    rot = a.rotulo or "Funil"
    contas = [linha_conta(f"{rot} · total exportado", total_exportado, a.unidade, org)]
    if ordem:
        contas.append(linha_conta(f"{rot} · total selecionado", total_selecionado, a.unidade, org))
    tabela, tabela_fora = [], []
    acumulado = total_selecionado
    for chave in selecionadas + fora:
        etapa, q = rotulos[chave], contagem[chave]
        linha = {"etapa": etapa, "quantidade": q, "quantidade_fmt": milhar_br(q, 0)}
        if chave in omitidas:
            contas.append(linha_conta(f"{rot} · fora da ordem · {etapa}", q, a.unidade, org))
            tabela_fora.append(linha)
            continue
        contas.append(linha_conta(f"{rot} · {etapa}", q, a.unidade, org))
        if ids is not None:
            linha["desfechos"] = dict(desfechos[chave])
            if any(status != "Não informado" for status in desfechos[chave]):
                abertas = desfechos[chave]["Aberto"]
                linha["abertas"] = abertas
                contas.append(linha_conta(f"{rot} · {etapa} (abertas)", abertas, a.unidade,
                                         f"{org}; desfecho explicitamente aberto em {cab[ids]}"))
        if a.acumulado:
            linha["na_etapa_ou_adiante"] = acumulado
            linha["na_etapa_ou_adiante_fmt"] = milhar_br(acumulado, 0)
            contas.append(linha_conta(f"{rot} · {etapa} (na etapa ou adiante)", acumulado, a.unidade,
                                     f"{org}; ordem {a.ordem}; população selecionada {milhar_br(total_selecionado, 0)}"))
            acumulado -= q
        tabela.append(linha)
    if fora:
        avisos.append("Os registros fora da ordem permanecem no total exportado. A última etapa comercial é desconhecida para rótulos de desfecho fora da ordem.")
    extra = {"receita": "funil", "arquivo": nome, "linhas": tabela, "total_exportado": total_exportado,
             "total_selecionado": total_selecionado, "fora_da_ordem": tabela_fora, "avisos": avisos}
    if a.acumulado:
        extra["populacao_acumulado"] = f"{milhar_br(total_selecionado, 0)} {a.unidade} nas etapas selecionadas"
    return contas, extra


def receita_motivos(caminho, a):
    linhas = ler_tabela(caminho, a.aba)
    pares = sorted(contar(linhas, MOTIVO), key=lambda x: (-x[1], x[0]))
    total = sum((q for _, q in pares), Decimal(0))
    nome = Path(caminho).name
    org = f"{nome}, contagem por motivo"
    rot = a.rotulo or "Motivo de perda"
    contas = [linha_conta(f"{rot} · total", total, a.unidade, org)]
    tabela = []
    for motivo, q in pares:
        contas.append(linha_conta(f"{rot} · {motivo} (quantidade)", q, a.unidade, org))
        contas.append(conta_pronta(f"{rot} · {motivo} (%)", "q / total * 100",
                                   {"q": ent(q, a.unidade, org), "total": ent(total, a.unidade, org)}, "%", casas=1))
        tabela.append({"motivo": motivo, "quantidade": q, "quantidade_fmt": milhar_br(q, 0),
                       "percentual_fmt": milhar_br(q / total * 100, 1) + "%" if total else ""})
    return contas, {"receita": "motivos", "arquivo": nome, "total": milhar_br(total, 0), "linhas": tabela}


CAMPANHA = ["nome da campanha", "campaign name", "campanha", "campaign", "nome do conjunto de anuncios", "ad set name"]
GASTO = ["valor usado (brl)", "valor usado", "amount spent (brl)", "amount spent", "valor gasto", "custo (brl)", "custo", "cost", "spend",
         "gasto", "investimento", "cost (brl)", "valor investido"]
RESULTADOS = ["resultados", "results", "conversoes", "conversions", "todas as conversoes", "all conversions", "leads", "compras",
              "purchases", "conversoes (todas)", "resultado"]
CANAL = ["canal", "channel", "plataforma", "platform", "rede", "network", "fonte", "source"]
TIPO_RESULTADO = ["tipo de resultado", "tipo do resultado", "indicador de resultado", "evento de conversao",
                  "result type", "result indicator", "conversion action", "acao de conversao", "evento"]
TIPOS_GENERICOS = {"-", "--", "resultado", "resultados", "result", "results", "conversao", "conversoes", "conversion", "conversions",
                  "desconhecido", "nao informado", "n/a"}
TIPOS_EQUIVALENTES = {"leads": "lead", "compras": "compra atribuída", "purchases": "compra atribuída",
                     "compra": "compra atribuída", "purchase": "compra atribuída", "compras atribuidas": "compra atribuída"}


def tipo_evento(valor):
    chave = sem_acento(valor)
    return "" if chave in TIPOS_GENERICOS else TIPOS_EQUIVALENTES.get(chave, valor)


def ler_eventos_midia(caminhos, a, avisos):
    canais_unidade = {}
    for item in a.unidade_resultado_canal:
        canal, separador, unidade = item.partition("=")
        if not (separador and canal.strip() and tipo_evento(unidade.strip())):
            raise ErroConta("--unidade-resultado-canal requer Canal=evento específico, por exemplo Meta=lead")
        canais_unidade[sem_acento(canal)] = tipo_evento(unidade.strip())
    unidade_exportacao = tipo_evento(a.unidade_resultado or "")
    if a.unidade_resultado and not unidade_exportacao:
        avisos.append("--unidade-resultado precisa identificar o evento, por exemplo lead ou compra atribuída.")
    canais_arg = list(a.canal or [])
    todas = []
    for k, cam in enumerate(caminhos):
        linhas = ler_tabela(cam, a.aba)
        i = achar_cabecalho(linhas, set(CAMPANHA) | set(GASTO))
        cab, corpo = linhas_de_dados(linhas, i)
        ic, ig = coluna(cab, CAMPANHA), coluna(cab, GASTO)
        ir, ik = coluna(cab, RESULTADOS), coluna(cab, CANAL)
        it = coluna(cab, TIPO_RESULTADO)
        idef = coluna(cab, ["definicao do evento", "regra de contagem", "counting rule", "event definition"])
        ijan = coluna(cab, ["janela de atribuicao", "attribution window", "janela"])
        iesc = coluna(cab, ["escopo de gasto", "spend scope"])
        ige = coluna(cab, ["gasto do evento", "event spend"])
        arquivo = Path(cam).name
        if ig is None:
            raise ErroConta(f"{arquivo}: não achei a coluna de gasto (Valor usado, Amount spent, Custo, Cost...)")
        gastos = num_coluna(corpo, ig)
        resultados = num_coluna(corpo, ir) if ir is not None else [None] * len(corpo)
        gastos_evento = num_coluna(corpo, ige) if ige is not None else [None] * len(corpo)
        tipo_cab = TIPOS_EQUIVALENTES.get(sem_acento(cab[ir]), "") if ir is not None else ""
        if ir is None:
            avisos.append(f"{arquivo}: sem coluna de resultados; apenas gasto neste arquivo.")
        if canais_arg:
            padrao = canais_arg[k] if k < len(canais_arg) else canais_arg[-1]
        else:
            nc = [sem_acento(c) for c in cab]
            padrao = ("Meta" if any(x in nc for x in ("nome da campanha", "campaign name")) and any("valor usado" in x or "amount spent" in x for x in nc)
                      else "Google" if any(x in nc for x in ("custo", "cost")) else Path(cam).stem)
        for r, g, res, ge in zip(corpo, gastos, resultados, gastos_evento):
            nome_c = celula(r, ic)
            if g is None or (ic is not None and not nome_c) or sem_acento(nome_c).startswith(("total", "resultado total")):
                continue
            canal = padrao if canais_arg else celula(r, ik) or padrao
            unidade = canais_unidade.get(sem_acento(canal), unidade_exportacao)
            tipo = tipo_evento(celula(r, it)) or tipo_cab or unidade
            definicao, janela = celula(r, idef), celula(r, ijan)
            # Cada exportação tem sua própria definição quando a origem não confirma equivalência.
            recorte = "" if (definicao and janela) or a.consolidar_canais or (unidade and len(caminhos) == 1) else arquivo
            escopo_gasto = sem_acento(celula(r, iesc))
            compartilhado = escopo_gasto in {"campanha", "campaign"}
            if compartilhado and not nome_c:
                raise ErroConta(f"{arquivo}: gasto com escopo de campanha requer o nome da campanha")
            todas.append({"canal": canal, "campanha": nome_c, "arquivo": arquivo, "indice_arquivo": k, "gasto": g,
                          "tipo": tipo, "definicao": definicao, "janela": janela, "recorte": recorte, "resultados": res,
                          "compartilhado": compartilhado, "gasto_evento": ge if compartilhado or ige is not None else g,
                          "escopo_gasto": escopo_gasto, "coluna_gasto_evento": ige is not None})
    return todas


def verificar_gasto_repetido(linhas, avisos):
    por_campanha = {}
    for linha in linhas:
        if linha["campanha"] and not linha["escopo_gasto"] and not linha["coluna_gasto_evento"] and linha["gasto"] > 0:
            chave = linha["indice_arquivo"], linha["canal"], linha["campanha"], linha["gasto"]
            por_campanha.setdefault(chave, []).append(linha)
    for itens in por_campanha.values():
        if len({sem_acento(t["tipo"]) for t in itens}) > 1:
            t = itens[0]
            avisos.append(f"{t['arquivo']} · {t['canal']} · {t['campanha']}: gasto repetido entre eventos. "
                          "Confira se é o total da campanha ou se cada valor pertence ao evento da linha. "
                          "O gasto exibido é a soma bruta da exportação.")
            for linha in itens:
                linha["gasto_evento"] = None
                linha["gasto_pendente_reconciliacao"] = True


def gasto_midia(linhas):
    gasto = Decimal(0)
    por_campanha = {}
    for linha in linhas:
        valor = linha["gasto"]
        if not linha["compartilhado"]:
            gasto += valor
            continue
        chave = linha["indice_arquivo"], linha["canal"], linha["campanha"]
        itens = por_campanha.setdefault(chave, [])
        itens.append(linha)
    for itens in por_campanha.values():
        total = itens[0]["gasto"]
        if any(t["gasto"] != total for t in itens) or sum(t["gasto_evento"] or 0 for t in itens) > total:
            origem = itens[0]
            raise ErroConta(f"{origem['arquivo']} · {origem['campanha']}: confira o gasto declarado da campanha e dos eventos")
        gasto += total
    return gasto


def eventos_midia(linhas, rotulo, contas, avisos):
    eventos = {}
    for linha in linhas:
        if linha["tipo"]:
            chave = tuple(sem_acento(linha[k]) for k in ("tipo", "definicao", "janela", "recorte"))
            eventos.setdefault(chave, []).append(linha)
    quantos_por_tipo = Counter(k[0] for k in eventos)
    tabela = []
    for chave, itens in eventos.items():
        primeiro = itens[0]
        tipo, definicao, janela, recorte = (primeiro[k] for k in ("tipo", "definicao", "janela", "recorte"))
        etiqueta = tipo
        if quantos_por_tipo[chave[0]] > 1:
            etiqueta += " · " + " / ".join([definicao or "definição não informada",
                                           janela or "janela não informada", recorte or "recorte documentado"])
        fontes = list(dict.fromkeys(t["arquivo"] for t in itens))
        escopo = f"{', '.join(fontes)}, evento {tipo}; definição: {definicao or 'não informada'}; janela: {janela or 'não informada'}"
        valores = [t["resultados"] for t in itens if t["resultados"] is not None]
        denominadores = [t["gasto_evento"] for t in itens if t["gasto_evento"] is not None]
        eventos_ausentes = len(itens) - len(valores)
        q = sum(valores, Decimal(0)) if not eventos_ausentes else None
        gasto = sum(denominadores, Decimal(0)) if len(denominadores) == len(itens) else None
        custo = formatar(gasto / q, "moeda") if gasto is not None and q else None
        linha = {"tipo_resultado": tipo, "definicao_evento": definicao, "janela_atribuicao": janela, "arquivos": fontes,
                 "gasto_fmt": formatar(gasto, "moeda") if gasto is not None else None,
                 "resultados_fmt": formatar(q) if q is not None else None,
                 "resultados_observados_fmt": formatar(sum(valores, Decimal(0))) if valores else None,
                 "resultados_ausentes": eventos_ausentes, "custo_por_resultado_fmt": custo}
        tabela.append(linha)
        if contas is not None:
            if gasto is not None:
                contas.append(linha_conta(f"{rotulo} · gasto do recorte · {etiqueta}", gasto, "R$", escopo))
            if q is not None:
                contas.append(linha_conta(f"{rotulo} · resultados · {etiqueta}", q, tipo, escopo))
            if custo is not None:
                contas.append(conta_pronta(f"{rotulo} · custo por {etiqueta}", "g / r",
                                           {"g": ent(gasto, "R$", escopo), "r": ent(q, tipo, escopo)}, "R$"))
        if avisos is not None:
            if q is None:
                avisos.append(f"{rotulo} · {etiqueta}: há resultados desconhecidos neste recorte; custo pendente.")
            if gasto is None:
                avisos.append(f"{rotulo} · {etiqueta}: falta gasto correspondente ao evento; custo pendente.")
    return tabela


def midia_escopo(linhas, rotulo, contas, avisos):
    eventos = eventos_midia(linhas, rotulo, contas, avisos)
    resumo = {"gasto_fmt": formatar(gasto_midia(linhas), "moeda"), "por_evento": eventos}
    if any(t.get("gasto_pendente_reconciliacao") for t in linhas):
        resumo["gasto_pendente_reconciliacao"] = True
    if len(eventos) == 1 and all(t["tipo"] for t in linhas):
        resumo.update({k: eventos[0][k] for k in ("tipo_resultado", "resultados_fmt", "custo_por_resultado_fmt")})
    return resumo


def receita_midia(caminhos, a):
    avisos = []
    todas = ler_eventos_midia(caminhos, a, avisos)
    if not todas:
        raise ErroConta("nenhuma linha de campanha com gasto")
    verificar_gasto_repetido(todas, avisos)
    nomes_arq = [Path(c).name for c in caminhos]
    arq = ", ".join(nomes_arq)
    rot = a.rotulo or "Mídia"
    canais, campanhas = {}, {}
    for t in todas:
        canais.setdefault(t["canal"], []).append(t)
        campanhas.setdefault((t["canal"], t["campanha"]), []).append(t)
    gasto_total = gasto_midia(todas)
    org = f"{arq}, colunas de gasto; totais de campanha declarados contados uma vez"
    gasto_pendente = any(t.get("gasto_pendente_reconciliacao") for t in todas)
    if gasto_pendente:
        org += "; soma bruta pendente de conciliação do gasto repetido"
    contas = [linha_conta(f"{rot} · {'gasto total reportado' if gasto_pendente else 'gasto total'}", gasto_total, "R$", org, casas=2)]
    tabela_canais = []
    for nome_c, itens in sorted(canais.items(), key=lambda x: -gasto_midia(x[1])):
        gasto = gasto_midia(itens)
        rot_c = f"{rot} · {nome_c}"
        gasto_c_pendente = any(t.get("gasto_pendente_reconciliacao") for t in itens)
        contas.append(linha_conta(f"{rot_c} · {'gasto reportado' if gasto_c_pendente else 'gasto'}", gasto, "R$", org, casas=2))
        if gasto_total and not gasto_pendente:
            contas.append(conta_pronta(f"{rot_c} · % do investimento", "g / t * 100",
                                       {"g": ent(gasto, "R$", org), "t": ent(gasto_total, "R$", org)}, "%", casas=1))
        if any(not t["tipo"] and t["resultados"] is not None for t in itens):
            avisos.append(f"{nome_c}: confirme o tipo dos resultados sem evento identificado para calcular seu custo.")
        tabela_canais.append({"canal": nome_c, "campanhas": len({t["campanha"] for t in itens}),
                              "percentual_fmt": milhar_br(gasto / gasto_total * 100, 1) + "%" if gasto_total and not gasto_pendente else "",
                              **midia_escopo(itens, rot_c, contas, avisos)})
    tabela_camp = []
    for (canal, campanha), itens in sorted(campanhas.items(), key=lambda x: (x[0][0], -gasto_midia(x[1]))):
        rot_c = f"{rot} · {canal} · {campanha or 'campanha não informada'}"
        if a.por_campanha:
            gasto_c_pendente = any(t.get("gasto_pendente_reconciliacao") for t in itens)
            contas.append(linha_conta(f"{rot_c} · {'gasto reportado' if gasto_c_pendente else 'gasto'}", gasto_midia(itens), "R$", org, casas=2))
        resumo = midia_escopo(itens, rot_c, contas if a.por_campanha else None, None)
        resumo["resultados_sem_tipo"] = [{"arquivo": t["arquivo"], "resultado_fmt": formatar(t["resultados"])
                                         if t["resultados"] is not None else None} for t in itens if not t["tipo"]]
        tabela_camp.append({"canal": canal, "campanha": campanha, **resumo})
    consolidados = []
    if a.consolidar_canais:
        consolidados = eventos_midia(todas, f"{rot} · canais consolidados", contas, avisos)
    return contas, {"receita": "midia", "arquivos": nomes_arq, "por_canal": tabela_canais, "por_campanha": tabela_camp,
                    "por_evento": consolidados, "gasto_total": formatar(gasto_total, "moeda"),
                    "gasto_total_pendente_reconciliacao": gasto_pendente, "avisos": avisos}


def receita_teto_aquisicao(caminho, a):
    arquivo = Path(caminho)
    try:
        premissas = json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ErroConta(f"{arquivo.name}: {e}") from e
    if not isinstance(premissas, dict):
        raise ErroConta("o JSON do teto de aquisição precisa ser um objeto com as três premissas")
    condicionantes = (
        "Use o cálculo como condição para escalar após sustentar a contribuição antes da mídia e a reserva por primeiro pedido. "
        "Comprove primeiros pedidos incrementais na mesma composição em comparação com o que ocorreria sem a verba adicional."
    )
    entradas, valores = {}, {}
    campos = ("contribuicao_antes_da_midia", "reserva_por_pedido", "investimento_adicional")
    for nome in campos:
        entrada = premissas.get(nome)
        if not isinstance(entrada, dict) or entrada.get("unidade") != "R$" or not entrada.get("origem"):
            raise ErroConta(f"{nome}: informe valor, unidade R$ e origem. {condicionantes}")
        try:
            valor, unidade = parse_valor(entrada.get("valor"))
        except ValueError as e:
            raise ErroConta(f"{nome}: {e}. {condicionantes}") from e
        if not valor.is_finite() or unidade not in (None, "R$") or (nome != campos[0] and valor < 0):
            raise ErroConta(f"{nome}: valor incompatível com a premissa. {condicionantes}")
        entradas[nome] = {k: v for k, v in entrada.items() if k in ("valor", "unidade", "origem", "conferido")}
        valores[nome] = valor
    teto_entradas = {nome: entradas[nome] for nome in campos[:2]}
    formula_teto = "contribuicao_antes_da_midia - reserva_por_pedido"
    prefixo = f"{a.rotulo} · " if a.rotulo else ""
    dado_pedidos = prefixo + "Primeiros pedidos incrementais necessários"
    referencia = f"teto de aquisição de {arquivo.name}"
    contas = [conta_pronta(prefixo + "Teto de aquisição por primeiro pedido", formula_teto, teto_entradas, "R$")]
    positivo = avaliar(formula_teto, valores) > 0
    avisos = []
    if positivo:
        contas.append(conta_pronta(dado_pedidos, f"ceil(investimento_adicional / ({formula_teto}))", entradas,
                                   "primeiros pedidos incrementais", formato="inteiro"))
    else:
        avisos.append("Sem teto positivo, não há meta de primeiros pedidos que sustente investimento adicional preservando a reserva.")
    for conta in contas:
        conta["_identificacao_receita"] = referencia
        conta["_referencia_receita"] = f" · {referencia}"
    return contas, {"receita": "teto_aquisicao", "arquivo": arquivo.name, "teto_positivo": positivo,
                    "dado_pedidos": dado_pedidos, "referencia_receita": referencia,
                    "condicao_de_uso": condicionantes, "avisos": avisos}


def receita_tabela(caminho, a):
    arq = Path(caminho)
    if not arq.is_file():
        raise ErroConta(f"arquivo não encontrado: {arq}")
    if not a.pagina:
        raise ErroConta("--tabela precisa de --pagina N")
    trecho, ocr = pagina_do_texto(arq, a.pagina)
    if trecho is None:
        raise ErroConta(f"{arq.name} não tem a página {a.pagina}")
    blocos, atual = [], []
    for ln in trecho.splitlines():
        if " | " in ln:
            atual.append([c.strip() for c in ln.split(" | ")])
        else:
            if atual:
                blocos.append(atual)
            atual = []
    if atual:
        blocos.append(atual)
    if not blocos:
        raise ErroConta(f"não achei tabela (linhas com ' | ') na página {a.pagina} de {arq.name}")
    bloco = max(blocos, key=len)
    n_col = max(set(len(r) for r in bloco), key=[len(r) for r in bloco].count)
    bloco = [r for r in bloco if len(r) == n_col]
    cab = None
    primeira_numerica = sum(1 for c in bloco[0] if _eh_numero(c))
    if primeira_numerica == 0 and len(bloco) > 1:
        cab, bloco = bloco[0], bloco[1:]
    numericas = [j for j in range(n_col) if sum(1 for r in bloco if _eh_numero(r[j])) >= max(1, 0.6 * len(bloco))]
    if not numericas:
        raise ErroConta("a tabela não tem coluna numérica")
    if a.coluna:
        if a.coluna.isdigit():
            j = int(a.coluna) - 1
        else:
            j = next((i for i, c in enumerate(cab or []) if sem_acento(c) == sem_acento(a.coluna)), None)
        if j is None or j not in numericas:
            raise ErroConta(f"coluna {a.coluna!r} não é uma coluna numérica da tabela (numéricas: {[(cab[i] if cab else i + 1) for i in numericas]})")
    else:
        j = numericas[0]
    rotulo_j = cab[j] if cab else f"coluna {j + 1}"
    j_rot = next((i for i in range(n_col) if i not in numericas), 0)
    modo = modo_da_coluna(r[j] for r in bloco)
    itens = []
    for r in bloco:
        rot = r[j_rot]
        if sem_acento(rot) in ("total", "soma", "total geral"):
            continue
        itens.append((rot, parse_valor(r[j], modo)[0], r[j]))
    soma = sum((v for _, v, _ in itens), Decimal(0))
    pag = f"{arq.name} · página {a.pagina}"
    rot = a.rotulo or "Tabela"
    unid = a.unidade if a.unidade != "itens" else (parse_valor(itens[0][2])[1] or "itens")
    fmt = formato_da_unidade(unid)
    contas = [linha_conta(f"{rot} · soma de {rotulo_j}", soma, unid, pag, casas=0 if unid not in ("R$",) else 2)]
    tabela = []
    for nome_i, v, bruto in itens:
        contas.append(linha_conta(f"{rot} · {nome_i} ({rotulo_j})", v, unid, pag, casas=casas_de(v) if fmt != "moeda" else 2))
        contas.append(conta_pronta(f"{rot} · {nome_i} (% de {rotulo_j})", "v / s * 100",
                                   {"v": ent(v, unid, pag), "s": ent(soma, unid, pag)}, "%", casas=1))
        tabela.append({"item": nome_i, "valor": bruto, "percentual_fmt": milhar_br(v / soma * 100, 1) + "%" if soma else ""})
    total_lido = next((parse_valor(r[j], modo)[0] for r in bloco if sem_acento(r[j_rot]) in ("total", "soma", "total geral")), None)
    avisos = []
    if total_lido is not None and total_lido != soma:
        avisos.append(f"a linha Total da tabela ({milhar_br(total_lido, 2)}) difere da soma calculada ({milhar_br(soma, 2)})")
    if ocr:
        avisos.append("página lida por OCR: prova fraca, o consultor confere antes de usar como decisivo")
    return contas, {"receita": "tabela", "arquivo": pag, "coluna": rotulo_j, "soma": formatar(soma, fmt, None, unid), "linhas": tabela,
                    "avisos": avisos, "ocr": ocr}


def _eh_numero(c):
    try:
        parse_valor(c)
        return True
    except ValueError:
        return False


# ---------------------------------------------------------------- principal

def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("contas", nargs="?", help="contas.json (o que calcular: id, dado, fórmula e entradas com valor, unidade e origem)")
    ap.add_argument("--ficha", help="ficha do cliente (<Nome>.md): grava ou atualiza as linhas de Números-fonte")
    ap.add_argument("--saida", help="resultado em JSON para o deck (padrão: ao lado do contas.json ou do CSV)")
    ap.add_argument("--dados", help="dados-pesquisa.json, para conferir origens 'dados-pesquisa.json#D07'")
    ap.add_argument("--texto", help="pasta _texto do cliente, para conferir origens 'arquivo.txt · página N'")
    ap.add_argument("--coleta", help="pasta da coleta de fontes (indice.json do coletar_fontes.py); padrão: coleta/ ao lado do dados-pesquisa.json")
    ap.add_argument("--funil", metavar="CSV", help="distribuição por etapa registrada, para uma foto da carteira")
    ap.add_argument("--midia", nargs="+", metavar="CSV", help="gasto e custo por evento de resultado identificado")
    ap.add_argument("--motivos", metavar="CSV")
    ap.add_argument("--tabela", metavar="TEXTO")
    ap.add_argument("--teto-aquisicao", metavar="JSON", help="teto de gasto por primeiro pedido e volume incremental necessário")
    ap.add_argument("--pagina", type=int)
    ap.add_argument("--coluna", help="--tabela: nome ou número da coluna numérica")
    ap.add_argument("--aba", help="planilha XLSX: aba a ler")
    ap.add_argument("--ordem", help="--funil: etapas na ordem, separadas por vírgula")
    ap.add_argument("--acumulado", action="store_true", help="--funil com --ordem: quantos estão em cada etapa ou adiante, no recorte selecionado")
    ap.add_argument("--canal", nargs="*", help="--midia: nome do canal de cada arquivo, na ordem")
    ap.add_argument("--por-campanha", action="store_true", help="--midia: grava também gasto e custo por resultado de cada campanha")
    ap.add_argument("--rotulo", help="prefixo do nome do dado nas receitas")
    ap.add_argument("--unidade", default="itens", help="receitas: unidade das contagens (padrão: itens)")
    ap.add_argument("--unidade-resultado", help="--midia: evento documentado para exportação homogênea sem coluna de tipo")
    ap.add_argument("--unidade-resultado-canal", action="append", default=[], metavar="CANAL=EVENTO",
                    help="--midia: declarar evento homogêneo por canal, por exemplo Meta=lead; pode repetir")
    ap.add_argument("--consolidar-canais", action="store_true",
                    help="--midia: confirma mesma definição, janela e resultados distintos ao consolidar canais")
    ap.add_argument("--periodo", default="")
    ap.add_argument("--dono", default="Trieme")
    ap.add_argument("--usado-em", default="")
    ap.add_argument("--decisivo", default="não")
    ap.add_argument("--data", help="data do cálculo dd/mm/aaaa (padrão: hoje)")
    a = ap.parse_args()
    global HOJE
    if a.data:
        HOJE = a.data

    receitas = [x for x in (a.funil, a.midia, a.motivos, a.tabela, a.teto_aquisicao) if x]
    if len(receitas) > 1 or (receitas and a.contas):
        print("Use um só: contas.json ou uma receita (--funil, --midia, --motivos, --tabela, --teto-aquisicao).")
        return 1
    if not receitas and not a.contas:
        ap.print_help()
        return 1
    try:
        ficha = Ficha(a.ficha) if a.ficha else None
    except (ErroConta, OSError, UnicodeDecodeError) as e:
        print(f"ERRO ficha: {e}")
        return 1

    extra, avisos_receita = {}, []
    if a.contas:
        base_dir = Path(a.contas).resolve().parent
        try:
            cj = json.loads(Path(a.contas).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"ERRO contas.json: {e}")
            return 1
        contas = cj.get("contas") if isinstance(cj, dict) else cj
        if not isinstance(contas, list) or not contas:
            print('ERRO contas.json: esperava {"contas": [ ... ]} com ao menos uma conta')
            return 1
        for c in contas:                                        # só as receitas marcam entrada como lida da tabela
            if isinstance(c, dict):
                c.pop("_referencia_receita", None)
                c.pop("_identificacao_receita", None)
                if isinstance(c.get("entradas"), dict):
                    for e in c["entradas"].values():
                        if isinstance(e, dict):
                            e.pop("_interna", None)
        saida_padrao = Path(a.contas).with_suffix("").with_name(Path(a.contas).stem + ".resultado.json")
    else:
        try:
            if a.funil:
                base_dir = Path(a.funil).resolve().parent
                contas, extra = receita_funil(a.funil, a)
            elif a.midia:
                base_dir = Path(a.midia[0]).resolve().parent
                contas, extra = receita_midia(a.midia, a)
            elif a.motivos:
                base_dir = Path(a.motivos).resolve().parent
                contas, extra = receita_motivos(a.motivos, a)
            elif a.teto_aquisicao:
                base_dir = Path(a.teto_aquisicao).resolve().parent
                contas, extra = receita_teto_aquisicao(a.teto_aquisicao, a)
            else:
                base_dir = Path(a.tabela).resolve().parent
                contas, extra = receita_tabela(a.tabela, a)
        except ErroConta as e:
            print(f"ERRO: {e}")
            return 1
        avisos_receita = extra.get("avisos", [])
        for c in contas:
            c.setdefault("periodo", a.periodo)
            c["dono"], c["usado_em"], c["decisivo"] = a.dono, a.usado_em, a.decisivo
            if a.funil or a.midia:
                origem = next(iter(c["entradas"].values()))["origem"]
                arquivos = re.split(r", (?:distribuição por|evento |colunas de gasto)", origem, maxsplit=1)[0]
                c["_referencia_receita"] = f"({arquivos}, "
            if extra.get("ocr") and c["decisivo"] == "sim":
                c["decisivo"] = "não"
        fonte_ref = receitas[0] if isinstance(receitas[0], str) else receitas[0][0]
        pasta_fonte = Path(fonte_ref).resolve().parent
        if not a.saida and any(sem_acento(x).startswith("0.") or "inputs" in sem_acento(x) or x == "_texto" for x in [pasta_fonte.name]):
            print("ERRO: o arquivo está em 0. Inputs e Transcrições; passe --saida com um caminho em _fonte/ da semana (a pasta de insumos não recebe arquivo novo).")
            return 1
        saida_padrao = Path(fonte_ref).with_name(Path(fonte_ref).stem + ".resultado.json")

    texto_dir = a.texto
    if not texto_dir:                                           # _texto ao lado, se existir
        for pai in [base_dir, *list(base_dir.parents)[:3]]:
            if (pai / "_texto").is_dir():
                texto_dir = str(pai / "_texto")
                break
            if (pai / "0. Inputs e Transcrições" / "_texto").is_dir():
                texto_dir = str(pai / "0. Inputs e Transcrições" / "_texto")
                break
    origens = Origens(ficha, a.dados, texto_dir, base_dir, a.coleta)
    resultados, erros = executar_contas(contas, ficha, origens)

    if ficha is not None and resultados:
        if not erros:
            avisos_receita += revisar_numeros_antigos(ficha, extra, a)
        ficha.salvar()
    saida = Path(a.saida) if a.saida else saida_padrao
    corpo = {"gerado_em": HOJE, "ficha": str(a.ficha) if a.ficha else None, "resultados": resultados, "erros": erros}
    if a.contas and any("projecao" in r for r in resultados):
        from manifesto_entrega import sha256
        corpo["hash_contas"] = sha256(a.contas)

    corpo.update({k: v for k, v in extra.items() if k not in ("avisos", "ocr", "referencia_receita", "dado_pedidos")})
    corpo["avisos"] = avisos_receita + [f"{r['id'] or r['dado']}: {x}" for r in resultados for x in r["avisos"]]
    try:
        saida.write_text(json.dumps(corpo, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    except OSError as e:
        print(f"ERRO ao gravar {saida}: {e}")
        return 1

    for r in resultados:
        print(f"{r['id'] or '-'} · {r['dado']} = {r['valor']} ({r['acao']})")
    for x in corpo["avisos"]:
        print(f"AVISO {x}")
    for e in erros:
        print(f"ERRO {e}")
    print(f"{len(resultados)} conta(s) feita(s), {len(erros)} com erro. " + (f"Ficha: {a.ficha}. " if a.ficha else "Sem --ficha: nada gravado na ficha. ") + f"Resultado: {saida}")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(principal())
