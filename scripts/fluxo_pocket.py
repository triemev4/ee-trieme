"""Cadastro comum e registro das revisões Pocket na ficha de cada projeto."""
import argparse
import base64
from contextlib import contextmanager, nullcontext
from datetime import date, timedelta
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from urllib.parse import quote

from etapas_pocket import ETAPAS_POCKET
from pecas_pocket import PECAS, planejar_pecas, nome_peca, papel as tipo_peca, campos_da_peca, secoes_da_peca
from ler_ficha import cabecalho, chave, secoes
from manifesto_entrega import fora_do_pacote, gravar_atomico, sha256

RAIZ = Path(__file__).resolve().parents[1]
MERCADO, OFERTA, LP, PLANO, FINAL = (
    "pocket-mercado", "pocket-oferta", "pocket-lp", "pocket-acompanhamento", "pocket-final",
)
ETAPAS = (MERCADO, OFERTA, LP, PLANO, FINAL)
KICKOFF = "pocket-kickoff"
ENCERRAMENTO = "pocket-encerramento"
CONCLUIDOS = {"aprovado", "inaplicavel", "pendencia-tratada"}
PERGUNTA = "Qual é a modalidade desta EE: Pocket ou Normal?"
MARCADOR = re.compile(r"<!-- estado-ee-pocket\n(.*?)\n-->",
                      re.DOTALL)
FORMAS_LP = {"conferencia", "fora-do-escopo"}
FORMAS_LP_ANTIGAS = {"briefing", "producao"}
LP_DO_TIME_CRIATIVO = ("Landing page é feita pelo time criativo da agência; a Pocket só confere a página que o "
                       "cliente já tem. Formas aceitas para lp: conferencia ou fora-do-escopo.")
LP_FICHA_ANTIGA = ("A matriz desta ficha registra a LP como {forma}, forma que o plugin não atende mais: landing page "
                   "é feita pelo time criativo da agência. Registre a matriz de novo com o comando contrato, usando lp "
                   "conferencia ou fora-do-escopo, e informe resolucao se já houver revisões.")
ROTAS = {
    "passagem-venda": "passagem-venda",
    "kick-off": KICKOFF,
    "kickoff": KICKOFF,
    "pesquisa-mercado": MERCADO,
    "diagnostico-marketing": OFERTA,
    "landing-page": LP,
    "diagnostico-comercial": PLANO,
    "plano-final": PLANO,
    "planejamento-estrategico": PLANO,
    "entregaveis": FINAL,
    "entrega": FINAL,
    "encerramento": ENCERRAMENTO,
}
PASTAS_COMUNS = ("0. Inputs e Transcrições", "_ensaios-internos", "Encerramento")
PASTAS_NORMAL = (
    "1. Kick-Off/_fonte", "2. Pesquisa de Mercado/_fonte", "3. Diagnóstico de Marketing",
    "4. Diagnóstico Comercial", "5. Planejamento Estratégico + Entregáveis/Entregaveis",
)
CAMPOS = {
    MERCADO: {
        "decisao": "Decisão de mercado", "publico": "Público prioritário",
        "quem_decide": "Quem decide", "objecao": "Objeção", "evidencia": "Evidência e origem",
        "alcance": "Alcance", "condicao_revisao": "Quando rever a decisão",
    },
    OFERTA: {
        "oferta": "Oferta prioritária", "publico": "Público", "promessa": "Promessa",
        "diferencial": "Diferencial", "argumento": "Argumento de venda",
        "evidencia": "Evidência e origem", "alcance": "Alcance", "hipotese": "Hipótese",
        "teste": "Teste", "medida": "O que medir", "criterio": "Critério de revisão",
        "responsavel": "Responsável", "prazo": "Prazo",
    },
    PLANO: {
        "prioridade": "Prioridade", "acao": "Primeira ação", "responsavel": "Responsável",
        "prazo": "Prazo", "cadencia": "Cadência", "sinal": "Sinal de progresso do comprador",
        "fonte_medida": "Onde verificar", "criterio_revisao": "Quando rever a prioridade",
    },
}
OPCIONAIS = {
    "alternativa": "Alternativa considerada", "comparacao": "Comparação externa e fonte",
    "captura": "Onde o contato entra", "descoberta": "O que muda a prioridade",
    "canal": "Canal", "capacidade": "Capacidade de atendimento", "meta": "Meta",
    "fluxo": "Do contato à conversão",
    "comite": "Comitê de compra", "pergunta": "Pergunta para verificar", "fonte_consultar": "Fonte a consultar",
    "condicao_lp": "Condição para ações dependentes da página", "limite": "Limite da evidência",
    "responsavel_leitura": "Responsável pela leitura do indicador", "periodo": "Período de medição",
    "verba": "Condição de investimento", "marco": "Marco combinado",
}
CONFERENCIA = {
    "data": "Data da observação", "alcance": "Alcance", "oferta": "Oferta",
    "cta": "Ação principal", "evidencia": "Evidência da fricção", "primeira_correcao": "Primeira correção",
    "limitacao": "Limitação",
}
OBSERVACAO = {"origem": "Como observamos", "tarefa": "Tarefa do comprador", "friccao": "Fricção",
              "consequencia": "Consequência observada", "mudanca": "Mudança proposta"}


def texto(path):
    return path.read_text(encoding="utf-8-sig")


def objeto(path):
    dados = json.loads(texto(path))
    if not isinstance(dados, dict):
        raise ValueError(f"O arquivo {path.name} deve conter um objeto JSON.")
    return dados


def salvar_texto(path, conteudo):
    path = fora_do_pacote(path)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=path.parent,
                                     prefix=path.name + ".", suffix=".tmp", delete=False) as f:
        temporario = Path(f.name)
        try:
            f.write(conteudo)
            f.close()
            os.replace(temporario, path)
        finally:
            temporario.unlink(missing_ok=True)


def data_iso(valor):
    return date.fromisoformat(valor).isoformat()


def data_exibida(valor):
    return date.fromisoformat(valor).strftime("%d/%m/%Y")


@contextmanager
def mutacao_projeto(raiz):
    """Serializa os comandos do pacote que gravam na ficha e no índice da mesma EE."""
    pasta = fora_do_pacote(Path(raiz) / ".claude")
    pasta.mkdir(parents=True, exist_ok=True)
    with (pasta / "ee-trieme-projetos.lock").open("a+b") as trava:
        trava.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(trava.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(trava.fileno(), fcntl.LOCK_EX)
        yield


def raiz_instalada(ficha):
    caminho = Path(ficha).resolve()
    return next((p for p in caminho.parents if (p / "CLAUDE.md").is_file() and (p / "Clientes").is_dir()),
                caminho.parent)


def campos(dados, chaves):
    if not isinstance(dados, dict):
        raise ValueError("Esperado um objeto com campos nomeados.")
    faltam = [k for k in chaves if not isinstance(dados.get(k), str) or not dados[k].strip()]
    if faltam:
        raise ValueError("Preencha os campos: " + ", ".join(faltam))


def valor_cabecalho(documento, nome):
    for linha in cabecalho(documento.splitlines()):
        k, separador, valor = linha.partition(":")
        if separador and k == nome:
            v = valor.strip()
            if v.startswith('"') and v.endswith('"'):
                return json.loads(v)
            return v.strip("'")
    return None


def atualizar_cabecalho(documento, campo, valor):
    topo = cabecalho(documento.splitlines())
    if not topo:
        raise ValueError("A ficha precisa de um cabeçalho entre delimitadores ---.")
    linhas = documento.splitlines(keepends=True)
    pares = [i for i in range(1, len(topo) - 1) if linhas[i].startswith(f"{campo}:")]
    valor = valor if "\n" not in valor else json.dumps(valor, ensure_ascii=False)
    if pares:
        linhas[pares[0]] = f"{campo}: {valor}\n"
    else:
        linhas.insert(len(topo) - 1, f"{campo}: {valor}\n")
    return "".join(linhas)


def substituir_secao(documento, nome, corpo):
    linhas = documento.splitlines(keepends=True)
    for titulo, inicio, fim in secoes(linhas):
        if titulo == nome:
            return "".join(linhas[:inicio]) + f"## {nome}\n\n{corpo.rstrip()}\n\n" + "".join(linhas[fim:])
    return documento.rstrip() + f"\n\n## {nome}\n\n{corpo.rstrip()}\n"


def corpo_secao(documento, nome):
    linhas = documento.splitlines()
    return next((linhas[inicio + 1:fim] for titulo, inicio, fim in secoes(linhas) if titulo == nome), [])


def colunas_matriz(linha):
    colunas = re.split(r"(?<!\\)\|", linha.strip())
    return [c.strip().replace("\\|", "|") for c in colunas[1:-1]] if len(colunas) == 10 else []


def primeiro_status(documento):
    linhas = documento.splitlines()
    for titulo, inicio, fim in secoes(linhas):
        if titulo == "Status":
            return next((l[6:].strip() for l in linhas[inicio:fim] if l.startswith("- [ ] ")), None)
    return None


class Ficha:
    def __init__(self, caminho):
        self.caminho = Path(caminho).resolve()
        self.projeto = self.caminho.parent
        self.documento = texto(self.caminho)
        self.modalidade = valor_cabecalho(self.documento, "modalidade_ee") or None
        self.nome = valor_cabecalho(self.documento, "cliente") or self.caminho.stem
        if self.modalidade not in {None, "pocket", "normal"}:
            raise ValueError(f"Modalidade desconhecida na ficha: {self.modalidade}")
        controle = MARCADOR.search(self.documento)
        self.estado = json.loads(controle[1]) if controle else {"versao": 1, "etapas": {}}
        self.etapas = self.estado["etapas"]
        self.pocket = self.projeto / "Pocket"
        self.fonte = self.pocket / "_fonte"
        self.entregaveis = self.pocket / "Entregaveis"

    def exigir_pocket(self):
        if self.modalidade != "pocket":
            raise ValueError("Abra a ficha de uma EE Pocket com modalidade confirmada.")
        fora_do_pacote(self.caminho)

    def proxima_etapa(self):
        if self.modalidade != "pocket":
            passo = chave(primeiro_status(self.documento) or "")
            for prefixo, etapa in (
                ("passagem da venda", "passagem-venda"), ("pre-kickoff", "kick-off"),
                ("kickoff", "kick-off"), ("pos-kickoff", "kick-off"),
                ("semana 2", "pesquisa-mercado"), ("cliente oculto", "pesquisa-mercado"),
                ("semana 3", "diagnostico-marketing"), ("semana 4", "diagnostico-comercial"),
                ("entregaveis", "plano-final"), ("mesa", "mesa-cliente"),
                ("semana 5", "plano-final"), ("encerramento", "encerramento"),
            ):
                if passo.startswith(prefixo):
                    return etapa
            return None
        if not self.estado.get("contrato") or self.estado.get("divergencia") or self.forma_lp_antiga():
            return "passagem-venda"
        if not self.estado.get("kickoff"):
            return KICKOFF
        for etapa in ETAPAS:
            estado = self.status_etapa(etapa)
            if estado["status"] not in CONCLUIDOS:
                if etapa == LP and estado.get("acesso-pendente") and self.status_etapa(PLANO)["status"] not in CONCLUIDOS:
                    return PLANO
                return etapa
        return None if self.estado.get("encerramento") else ENCERRAMENTO

    def status_etapa(self, etapa):
        return self.etapas.get(etapa, {"status": "a-fazer", "revisao": None})

    def forma_lp_antiga(self):
        """Forma de LP gravada antes de a LP passar ao time criativo (briefing ou produção), ou None."""
        forma = (self.estado.get("contrato") or {}).get("lp")
        return forma if forma in FORMAS_LP_ANTIGAS else None

    def status(self):
        proxima = self.proxima_etapa()
        passo = primeiro_status(self.documento)
        if self.modalidade == "pocket" and proxima in ETAPAS_POCKET:
            passo = next((linha[6:] for linha in self.documento.splitlines()
                          if linha.startswith(f"- [ ] {proxima} · ")), passo)
        elif self.modalidade == "pocket" and proxima is None:
            passo = None
        etapas = {}
        if self.modalidade == "pocket":
            for etapa in ETAPAS:
                item = self.status_etapa(etapa)
                etapas[etapa] = {k: item[k] for k in ("status", "revisao", "arquivo", "revisar_motivo") if k in item}
        saida = {
            "cliente": self.nome, "modalidade_ee": self.modalidade,
            "formato": valor_cabecalho(self.documento, "formato"),
            "etapa": valor_cabecalho(self.documento, "etapa"),
            "proximo_passo": passo,
            "proxima_etapa": proxima,
            "etapas": etapas,
            "divergencia": self.estado.get("divergencia"),
        }
        if forma := self.forma_lp_antiga():
            saida["orientacao"] = LP_FICHA_ANTIGA.format(forma=forma)
        return saida

    def gravar(self):
        self.exigir_pocket()
        proxima = self.proxima_etapa()
        encerramento = self.estado.get("encerramento")
        titulo = proxima or "Pasta criada"
        if encerramento:
            tipo = " (simulação)" if encerramento["modo"] == "simulacao" else ""
            titulo = f"EE concluída{tipo} em {data_exibida(encerramento['data'])}"
        if proxima == "passagem-venda" and not self.estado.get("divergencia"):
            titulo = "Pasta criada"
        self.documento = atualizar_cabecalho(self.documento, "etapa", titulo)
        linhas = [
            f"- [x] Pasta do cliente criada · {data_exibida(self.estado.get('cadastro', date.today().isoformat()))}",
            f"- [{'x' if self.estado.get('contrato') and not self.estado.get('divergencia') else ' '}] "
            "Passagem da venda conferida · matriz e eventuais divergências na ficha",
            f"- [{'x' if self.estado.get('kickoff') else ' '}] {KICKOFF} · Preparação e abertura conforme contrato",
        ]
        for etapa in ETAPAS:
            item = self.status_etapa(etapa)
            situacao = item["status"]
            ok = "x" if situacao in CONCLUIDOS else " "
            revisao = f" · r{item['revisao']:03}" if item.get("revisao") else ""
            linhas.append(f"- [{ok}] {etapa} · {ETAPAS_POCKET[etapa]} · {situacao}{revisao}")
        linhas.append(f"- [{'x' if encerramento else ' '}] {ENCERRAMENTO} · Matriz, envio, Executar e dia 31")
        if self.estado.get("status_legado"):
            linhas.extend(["", "### Histórico de status anterior à modalidade", "", self.estado["status_legado"]])
        self.documento = substituir_secao(self.documento, "Status", "\n".join(linhas))
        estado_json = json.dumps(self.estado, ensure_ascii=False, indent=2).replace("-->", "--\\u003e")
        controle = f"<!-- estado-ee-pocket\n{estado_json}\n-->"
        self.documento = substituir_secao(self.documento, "Controle Pocket", controle)
        salvar_texto(self.caminho, self.documento)
        atualizar_indice(self.caminho, self.nome, valor_cabecalho(self.documento, "formato"), titulo)


def atualizar_indice(ficha, nome, formato, etapa, criar=False):
    indice = ficha.parent.parent / "Clientes.md"
    if not indice.is_file():
        if not criar:
            return
        indice.write_text(
            "# Clientes\n\n| N | Cliente | Formato | Etapa | Próxima data | Ficha |\n"
            "|---|---|---|---|---|---|\n", encoding="utf-8",
        )
    numero = re.match(r"^(\d+)\. ", ficha.parent.name)
    if not numero:
        return
    link = quote(ficha.relative_to(indice.parent).as_posix(), safe="/")
    linhas = texto(indice).splitlines()
    for i, linha in enumerate(linhas):
        celulas = [c.strip() for c in linha.strip().split("|")[1:-1]]
        if len(celulas) == 6 and celulas[0] == numero[1] and celulas[1] == nome:
            celulas[2:4] = [formato or "a confirmar", etapa]
            linhas[i] = "| " + " | ".join(celulas) + " |"
            break
    else:
        if not criar:
            return
        linhas.append(f"| {numero[1]} | {nome} | {formato or 'a confirmar'} | {etapa} | | [Ficha]({link}) |")
    salvar_texto(indice, "\n".join(linhas) + "\n")


def cadastro(raiz, nome, modalidade, confirmada, data):
    if not confirmada or not modalidade:
        return {"acao": "confirmar-modalidade", "pergunta": PERGUNTA, "indicada": modalidade}
    raiz = fora_do_pacote(raiz)
    if not (raiz / "CLAUDE.md").is_file():
        raise ValueError("Informe a raiz instalada de EE, que tem CLAUDE.md.")
    nome = " ".join(nome.split()).title()
    if not nome or nome.endswith(".") or re.search(r'[<>:"/\\|?*\[\]]', nome):
        raise ValueError("Nome inválido para uma pasta de cliente.")
    clientes = raiz / "Clientes"
    existentes = {int(m[1]): m[2] for p in clientes.iterdir() if p.is_dir()
                  if (m := re.fullmatch(r"(\d+)\. (.+)", p.name))}
    if any(chave(s) == chave(nome) for s in existentes.values()):
        raise ValueError("Já existe um projeto com esse nome.")
    pasta = fora_do_pacote(clientes / f"{max(existentes, default=0) + 1}. {nome}")
    ficha = pasta / f"{nome}.md"
    variaveis = {
        "{{NOME}}": nome, "{{DATA}}": data_exibida(data),
        "{{MODALIDADE_EE}}": modalidade,
        "{{VERSAO_PACOTE}}": objeto(RAIZ / ".claude-plugin/plugin.json")["version"],
    }
    fontes = RAIZ / "skills/kick-off/gerador"
    modelos = RAIZ / "modelos"
    documentos = {}
    for modelo, destino in (
        ("ficha-cliente.md", ficha),
        ("nota-preparo.md", pasta / f"Nota de preparo - {nome}.md"),
        ("registro-interno.md", pasta / "_ensaios-internos/registro.md"),
    ):
        corpo = texto(modelos / modelo)
        if modelo == "ficha-cliente.md" and modalidade == "pocket":
            corpo = ficha_pocket(corpo)
        for k, v in variaveis.items():
            corpo = corpo.replace(k, v)
        documentos[destino] = corpo
    pasta.mkdir()
    try:
        subpastas = ("Pocket/_fonte", "Pocket/Entregaveis") if modalidade == "pocket" else PASTAS_NORMAL
        for subpasta in PASTAS_COMUNS + subpastas:
            (pasta / subpasta).mkdir(parents=True, exist_ok=True)
        for destino, corpo in documentos.items():
            salvar_texto(destino, corpo)
        if modalidade == "normal":
            for tipo in ("conteudo", "registro"):
                dado = objeto(fontes / f"modelo-{tipo}.json")
                dado["cliente"] = nome
                if "slug" in dado:
                    dado["slug"] = re.sub(r"[^a-z0-9]+", "-", chave(nome)).strip("-")
                gravar_atomico(pasta / "1. Kick-Off/_fonte" / f"{tipo}.json", dado)
        else:
            projeto = Ficha(ficha)
            projeto.estado["cadastro"] = data
            projeto.gravar()
        atualizar_indice(ficha, nome, "a confirmar", "Pasta criada", criar=True)
    except Exception:
        shutil.rmtree(pasta)
        raise
    return {"acao": "cadastrado", "ficha": str(ficha), **Ficha(ficha).status()}


def ficha_pocket(documento):
    modelo = texto(RAIZ / "skills/ee-pocket/references/ficha-pocket.md")
    for titulo, inicio, fim in secoes(linhas := modelo.splitlines()):
        documento = substituir_secao(documento, titulo, "\n".join(linhas[inicio + 1:fim]))
    return documento


def definir_modalidade(ficha, modalidade, confirmada, reconciliacao=None):
    if not confirmada:
        return {"acao": "confirmar-modalidade", "pergunta": PERGUNTA, "indicada": modalidade}
    if ficha.modalidade == modalidade:
        return ficha.status()
    if ficha.modalidade and not reconciliacao:
        raise ValueError("Registre a reconciliação da modalidade com o contrato e as entregas já feitas.")
    if reconciliacao:
        campos(reconciliacao, ("contrato", "entregas", "decisao", "por", "data", "proximo_passo"))
        data_iso(reconciliacao["data"])
        ficha.documento += "\n\n### Reconciliação de modalidade\n\n" + "\n".join(
            f"- {k}: {reconciliacao[k]}" for k in ("contrato", "entregas", "decisao", "por", "data", "proximo_passo")
        ) + "\n"
    if modalidade == "pocket":
        for titulo, inicio, fim in secoes(linhas := ficha.documento.splitlines()):
            if titulo == "Status" and not ficha.estado.get("status_legado"):
                ficha.estado["status_legado"] = "\n".join(linhas[inicio + 1:fim]).strip()
                break
        fora_do_pacote(ficha.fonte).mkdir(parents=True, exist_ok=True)
        fora_do_pacote(ficha.entregaveis).mkdir(parents=True, exist_ok=True)
    elif ficha.modalidade == "pocket":
        anterior = ficha.estado.get("status_legado")
        if not anterior:
            anterior = "- [ ] " + reconciliacao["proximo_passo"]
        ficha.documento = substituir_secao(ficha.documento, "Status", anterior)
        ficha.documento = atualizar_cabecalho(ficha.documento, "etapa", reconciliacao["proximo_passo"])
    ficha.documento = atualizar_cabecalho(ficha.documento, "modalidade_ee", modalidade)
    ficha.modalidade = modalidade
    if modalidade == "pocket":
        ficha.gravar()
    else:
        salvar_texto(ficha.caminho, ficha.documento)
    return ficha.status()


def rota(ficha, comando):
    comando = comando.removeprefix("/ee-trieme:")
    status = ficha.status()
    if comando in {"status", "painel"}:
        return {"acao": "consultar-status", **status}
    if not ficha.modalidade:
        return {"acao": "confirmar-modalidade", "pergunta": PERGUNTA, **status}
    if ficha.modalidade == "normal":
        return {"acao": "normal", "etapa": comando, "modalidade_ee": "normal"}
    if ficha.forma_lp_antiga():
        return {"modalidade_ee": "pocket", "etapa": "passagem-venda", "acao": "registrar-matriz",
                "orientacao": status["orientacao"], "proxima_etapa": status["proxima_etapa"]}
    etapa = comando if comando in ETAPAS_POCKET else ROTAS.get(comando, status["proxima_etapa"])
    if comando == "plano-final" and ficha.status_etapa(PLANO)["status"] in CONCLUIDOS:
        etapa = status["proxima_etapa"] or FINAL
    if comando in {"mesa", "ensaio", "mesa-cliente", "ensaio-cliente"}:
        acao = "revisar-internamente"
    elif comando == "landing-page" and ficha.estado.get("divergencia"):
        acao = "consultar-closer"
    elif etapa == LP and ficha.status_etapa(LP)["status"] == "inaplicavel":
        acao = "inaplicavel"
    else:
        acao = "pocket"
    return {"modalidade_ee": "pocket", "etapa": etapa, "acao": acao,
            "proxima_etapa": status["proxima_etapa"], "revisao": ficha.status_etapa(etapa).get("revisao")}


def contrato(ficha, dados):
    ficha.exigir_pocket()
    campos(dados, ("modalidade_ee", "fonte", "lp", "data", "dono", "prazo"))
    data_iso(dados["data"])
    data_iso(dados["prazo"])
    if dados["lp"] in FORMAS_LP_ANTIGAS:
        raise ValueError(LP_DO_TIME_CRIATIVO)
    if dados["modalidade_ee"] not in {"normal", "pocket"} or dados["lp"] not in FORMAS_LP:
        raise ValueError("Informe a modalidade contratual e a modalidade de LP da matriz.")
    if type(dados.get("docx")) is not bool:
        raise ValueError("Informe se o DOCX consta da matriz contratual.")
    itens = dados.get("itens")
    if not isinstance(itens, list) or not itens:
        raise ValueError("Informe os itens efetivamente contratados na matriz.")
    linhas = []
    for item in itens:
        if isinstance(item, str):
            item = {"item": item, "responsavel": "Consultor", "prazo": dados["prazo"]}
        campos(item, ("item", "responsavel", "prazo"))
        tipo_peca(item)
        linhas.append(item)
    if len(linhas) != len({i["item"] for i in linhas}):
        raise ValueError("Use um nome único por linha da matriz contratual.")
    dados = {**dados, "itens": linhas}
    anterior = ficha.estado.get("contrato")
    if dados["modalidade_ee"] != ficha.modalidade:
        ficha.estado["divergencia"] = {**dados, "motivo": "Modalidade escolhida diverge do contrato."}
        ficha.gravar()
        return {"acao": "consultar-closer", **ficha.status()}
    diferenca = anterior and any(dados[c] != anterior[c] for c in ("lp", "docx", "itens"))
    if diferenca and any(ficha.status_etapa(e).get("revisao") for e in ETAPAS) and not dados.get("resolucao"):
        raise ValueError("Registre o instrumento que reconcilia a nova matriz com o trabalho já iniciado.")
    ficha.estado.pop("divergencia", None)
    ficha.estado["contrato"] = dados
    if dados["lp"] == "fora-do-escopo":
        ficha.etapas[LP] = {**ficha.status_etapa(LP), "status": "inaplicavel", "fonte": dados["fonte"]}
    elif ficha.status_etapa(LP)["status"] == "inaplicavel":
        ficha.etapas[LP]["status"] = "a-fazer"
    if diferenca:
        ficha.estado.setdefault("historico_contrato", []).append(anterior)
        afetadas = (LP, PLANO, FINAL) if dados["lp"] != anterior["lp"] else (FINAL,)
        for etapa in (MERCADO, PLANO):
            aceite = ficha.status_etapa(etapa).get("aceite", {})
            if aceite and any(not aceite["cliente"].get(k) for k in campos_da_peca(dados, etapa)):
                afetadas = (*afetadas, etapa)
        sinalizar(ficha, afetadas, "Matriz contratual revista")
    matriz = [
        f"Origem: {dados['fonte']} · conferido em {data_exibida(dados['data'])}.",
        f"Forma de LP: {dados['lp']} · DOCX do resumo: {'contratado' if dados['docx'] else 'fora da matriz'}.",
        "", "| Item do contrato | Marco do contrato | Etapa da EE | Peça | Responsável | Revisor | Data-limite | Status |",
        "|---|---|---|---|---|---|---|---|",
    ]
    if not anterior or diferenca:
        contrato_salvo = corpo_secao(ficha.documento, "Contrato")
        status_anteriores = {tuple(colunas[:-1]): colunas[-1] for linha in contrato_salvo
                             if (colunas := colunas_matriz(linha))}
        for item in linhas:
            colunas = [str(item.get(k, "")) for k in ("item", "marco", "etapa", "peca", "responsavel", "revisor", "prazo")]
            situacao = status_anteriores.get(tuple(colunas), "a fazer")
            matriz.append("| " + " | ".join(v.replace("|", "\\|").replace("\n", " ") for v in colunas + [situacao]) + " |")
        subsecoes = next((i for i, linha in enumerate(contrato_salvo) if linha.startswith("### ")), None)
        if subsecoes is not None:
            matriz.extend(["", *contrato_salvo[subsecoes:]])
        ficha.documento = substituir_secao(ficha.documento, "Contrato", "\n".join(matriz))
    ficha.gravar()
    return {"acao": "contrato-registrado", **ficha.status()}


def kickoff(ficha, dados):
    ficha.exigir_pocket()
    contrato_ativo(ficha)
    campos(dados, ("data", "fonte", "formato", "foco", "objetivo", "responsavel", "evidencia"))
    data_iso(dados["data"])
    formatos = {chave(f) for f in ("Inside Sales", "E-commerce", "PDV")}
    if any(chave(f) not in formatos for f in dados["formato"].split("+")):
        raise ValueError("Formato deve ser Inside Sales, E-commerce ou PDV.")
    ficha.estado["kickoff"] = dados
    ficha.documento = atualizar_cabecalho(ficha.documento, "formato", dados["formato"])
    ficha.gravar()
    return ficha.status()


def contrato_ativo(ficha):
    contrato = ficha.estado.get("contrato")
    if not contrato or ficha.estado.get("divergencia"):
        raise ValueError("Conclua a passagem da venda e resolva o escopo com o closer.")
    if forma := ficha.forma_lp_antiga():
        raise ValueError(LP_FICHA_ANTIGA.format(forma=forma))
    return contrato


def verificar_predecessoras(ficha, etapa):
    contrato_ativo(ficha)
    if not ficha.estado.get("kickoff"):
        raise ValueError("Registre a abertura Pocket na ficha.")
    for anterior in ETAPAS[:ETAPAS.index(etapa)]:
        status = ficha.status_etapa(anterior)
        aceita_pendente = etapa == PLANO and anterior == LP and status.get("acesso-pendente")
        if status["status"] not in CONCLUIDOS and not aceita_pendente:
            raise ValueError(f"Resolva a etapa {anterior} antes de prosseguir.")
        if status["status"] in {"aprovado", "pendencia-tratada"}:
            aceite = status["aceite"]
            arquivo = caminho_revisao(ficha, anterior, aceite["revisao"])
            if sha256(arquivo) != aceite["hash"]:
                raise ValueError(f"A revisão aceita de {anterior} mudou ou está ausente.")
            if anterior in CAMPOS:
                aprovado = campos_publicos(anterior, objeto(arquivo), status)
                campos(aprovado, set(campos_da_peca(ficha.estado["contrato"], anterior)))
                if aprovado != aceite["cliente"]:
                    raise ValueError(f"Conteúdo de {anterior} diverge do aceite.")
            verificar_evidencias(ficha, aceite.get("evidencias", {}))


def caminho_revisao(ficha, etapa, revisao):
    return ficha.fonte / etapa / f"r{revisao:03}.json"


def revisao_corrente(ficha, etapa, revisao):
    item = ficha.status_etapa(etapa)
    if item.get("revisao") != revisao or item["status"] in {"inaplicavel", "revisao-necessaria"}:
        raise ValueError(f"A revisão {revisao} não está vigente para {etapa}.")
    arquivo = caminho_revisao(ficha, etapa, revisao)
    return item, arquivo, objeto(arquivo)


def proximo_numero(ficha, etapa):
    pasta = ficha.fonte / etapa
    numeros = [int(p.stem[1:]) for p in pasta.glob("r*.json") if re.fullmatch(r"r\d+", p.stem)]
    return max(numeros, default=0) + 1


def nova_revisao(ficha, etapa, dados):
    item = ficha.status_etapa(etapa)
    revisao = proximo_numero(ficha, etapa)
    caminho = caminho_revisao(ficha, etapa, revisao)
    gravar_atomico(caminho, dados)
    ficha.etapas[etapa] = {
        **item, "status": "rascunho", "revisao": revisao, "arquivo": caminho.relative_to(ficha.projeto).as_posix(),
    }
    for chave_antiga in ("validacao", "revisar_motivo", "acesso-pendente"):
        ficha.etapas[etapa].pop(chave_antiga, None)
    ficha.gravar()
    return {"revisao": revisao, "arquivo": str(caminho), **ficha.status()}


def revisar(ficha, etapa, dados):
    ficha.exigir_pocket()
    verificar_predecessoras(ficha, etapa)
    if etapa == FINAL:
        raise ValueError("O resumo é consolidado a partir das revisões predecessoras aceitas.")
    if ficha.status_etapa(etapa)["status"] == "inaplicavel":
        raise ValueError("A matriz indica que a LP está fora do escopo.")
    if not isinstance(dados.get("cliente"), dict):
        raise ValueError("Envie um objeto cliente e guarde o roteiro apenas em interno.")
    return nova_revisao(ficha, etapa, dados)


def sinalizar(ficha, etapas, motivo):
    for etapa in etapas:
        item = ficha.etapas.get(etapa)
        if item and item["status"] not in {"a-fazer", "inaplicavel"}:
            item["status"] = "revisao-necessaria"
            item["revisar_motivo"] = motivo
            item.pop("acesso-pendente", None)
    if FINAL in etapas and ficha.estado.get("encerramento"):
        ficha.estado.setdefault("historico_encerramento", []).append(ficha.estado.pop("encerramento"))


def cliente_publico(dados, rotulos):
    return {k: v for k, v in dados.items() if k in rotulos and isinstance(v, str) and v.strip()}


def oferta_aprovada(ficha):
    item = ficha.status_etapa(OFERTA)
    return objeto(caminho_revisao(ficha, OFERTA, item["aceite"]["revisao"]))["cliente"]["oferta"]


def verificar_registro_lp(ficha, registro):
    from conferir_landing_page import validar_registro

    erros = validar_registro(registro, ficha.projeto)
    if erros:
        raise ValueError("Registro de LP inválido: " + " | ".join(erros))


def validar_lp(ficha, dados):
    contrato = contrato_ativo(ficha)
    tipo = contrato["lp"]
    registro = dados.get("registro_lp")
    if not isinstance(registro, dict) or registro.get("tipo") != tipo or registro.get("modalidade_ee") != "pocket":
        raise ValueError("Use um registro de LP Pocket correspondente à peça na matriz.")
    if registro.get("contrato") != contrato["fonte"]:
        raise ValueError("Identifique a mesma referência usada na matriz contratual.")
    verificar_registro_lp(ficha, registro)
    if tipo == "conferencia" and registro["status"] == "concluida" and registro["oferta"] != oferta_aprovada(ficha):
        raise ValueError("Use a mesma oferta da revisão aprovada.")
    captura = registro.get("pagina", {}).get("captura")
    evidencias = {captura: sha256(evidencia_local(ficha, captura))} if captura else {}
    return registro, evidencias


def validar(ficha, etapa, revisao):
    ficha.exigir_pocket()
    verificar_predecessoras(ficha, etapa)
    item, arquivo, dados = revisao_corrente(ficha, etapa, revisao)
    hash_atual = sha256(arquivo)
    aceite = item.get("aceite", {})
    if aceite.get("revisao") == revisao and aceite["hash"] != hash_atual:
        raise ValueError("A revisão aceita foi alterada. Crie uma nova revisão para registrar mudanças.")
    registro = None
    evidencias = {}
    if etapa in CAMPOS:
        campos(dados["cliente"], CAMPOS[etapa])
        if etapa == PLANO and ficha.status_etapa(LP).get("acesso-pendente"):
            campos(dados["cliente"], ("condicao_lp",))
    elif etapa == LP:
        verificar_evidencias(ficha, aceite.get("evidencias", {}) if aceite.get("revisao") == revisao else {})
        registro, evidencias = validar_lp(ficha, dados)
    else:
        erros, _ = verificar_resumo(caminho_resumo(ficha), ficha.caminho)
        if erros:
            raise ValueError(" | ".join(erros))
    if etapa in CAMPOS:
        campos(dados["cliente"], set(campos_da_peca(contrato_ativo(ficha), etapa)))
    motivos = []
    if etapa in CAMPOS and "janela" in dados["cliente"]:
        from janela_execucao import conferir_janela
        try:
            conferir_janela(dados["cliente"]["janela"])
        except ValueError as erro:
            motivos.append(str(erro))
    if etapa in (MERCADO, OFERTA):
        cliente = dados["cliente"]
        def limpar(s):
            return " ".join(re.findall(r"\w+", s.casefold()))
        resposta = "decisao" if etapa == MERCADO else "oferta"
        if len({limpar(cliente[k]) for k in (resposta, "alcance", "evidencia")}) < 3:
            motivos.append("Separe o que a fonte mostra, até onde vale e a decisão que muda.")
        if etapa == MERCADO and bool(cliente.get("pergunta")) != bool(cliente.get("fonte_consultar")):
            motivos.append("Para a lacuna indique a pergunta e a fonte a consultar.")
    aprovavel = not motivos and (not registro or registro["status"] == "concluida")
    item["validacao"] = {"hash": hash_atual, "aprovavel": aprovavel}
    if registro:
        item["validacao"]["registro_lp"] = registro
        item["validacao"]["evidencias"] = evidencias
    if item["status"] not in {"aprovado", "pendencia-tratada"}:
        item["status"] = "validado" if aprovavel else "pendente"
    if not aprovavel and etapa == LP:
        item["acesso-pendente"] = True
    ficha.gravar()
    return {"revisao": revisao, "aprovavel": aprovavel, "motivos": motivos, **ficha.status()}


def campos_publicos(etapa, dados, item):
    if etapa in CAMPOS:
        return cliente_publico(dados["cliente"], CAMPOS[etapa] | OPCIONAIS)
    if etapa == LP and item.get("validacao", {}).get("registro_lp"):
        registro = item["validacao"]["registro_lp"]
        publico = cliente_publico(registro, CONFERENCIA)
        pagina = registro.get("pagina", {})
        publico.update(cliente_publico(pagina, {"url", "captura", "revisao"}))
        if "captura" in publico:
            publico["captura"] = Path(publico["captura"]).name
        publico.update(cliente_publico(registro.get("observacao", {}), OBSERVACAO))
        if "origem" in publico:
            publico["origem"] = {
                "inspecao_tecnica": "Inspeção técnica",
                "teste_com_comprador": "Teste com comprador",
            }[publico["origem"]]
        return publico
    return {}


def aprovar(ficha, etapa, revisao, por, data, pendencia=None):
    ficha.exigir_pocket()
    verificar_predecessoras(ficha, etapa)
    item, arquivo, dados = revisao_corrente(ficha, etapa, revisao)
    if not por.strip():
        raise ValueError("Identifique o consultor que aceitou a revisão.")
    data_iso(data)
    validacao = item.get("validacao", {})
    if not validacao or validacao["hash"] != sha256(arquivo):
        raise ValueError("Valide a revisão atual antes de registrar o aceite.")
    if etapa == FINAL:
        erros, _ = verificar_resumo(caminho_resumo(ficha), ficha.caminho)
        if erros:
            raise ValueError(" | ".join(erros))
    if pendencia:
        if etapa != LP or validacao["aprovavel"]:
            raise ValueError("Trate como pendência apenas uma obrigação Pocket que permanece limitada.")
        validar_pendencia(ficha, pendencia)
    elif not validacao["aprovavel"]:
        raise ValueError("O registro pendente ainda não tem evidência para aceite da peça.")
    antigo = item.get("aceite")
    if antigo and antigo["revisao"] == revisao:
        verificar_evidencias(ficha, antigo.get("evidencias", {}))
        return ficha.status()
    evidencias = dict(validacao.get("evidencias", {}))
    verificar_evidencias(ficha, evidencias)
    atual = campos_publicos(etapa, dados, item)
    aceite = {"revisao": revisao, "por": por, "data": data, "hash": validacao["hash"], "cliente": atual}
    if evidencias:
        aceite["evidencias"] = evidencias
    if pendencia:
        aceite["pendencia"] = pendencia
    item.setdefault("historico", []).append(aceite)
    item["aceite"] = aceite
    item["status"] = "pendencia-tratada" if pendencia else "aprovado"
    if not pendencia:
        item.pop("acesso-pendente", None)
    if antigo and (antigo["cliente"], antigo.get("evidencias", {})) != (atual, evidencias):
        dependentes = {
            MERCADO: (OFERTA, LP, PLANO, FINAL), OFERTA: (LP, PLANO, FINAL),
            LP: (PLANO, FINAL), PLANO: (FINAL,),
        }
        sinalizar(ficha, dependentes.get(etapa, ()), f"{etapa} mudou na revisão r{revisao:03}")
    ficha.gravar()
    return ficha.status()


def validar_pendencia(ficha, dados):
    campos(dados, ("responsavel_cliente", "pedido_1", "pedido_2", "data_pedido_1", "data_pedido_2",
                   "data_envio_limitado", "limitacao_comunicada", "arquivo_enviado", "evidencia_envio"))
    primeiro, segundo, envio = (data_iso(dados[k]) for k in ("data_pedido_1", "data_pedido_2", "data_envio_limitado"))
    if primeiro > segundo or segundo > envio or dados["pedido_1"] == dados["pedido_2"]:
        raise ValueError("Registre dois pedidos escritos distintos e o envio da versão limitada.")
    for k in ("pedido_1", "pedido_2", "arquivo_enviado", "evidencia_envio"):
        evidencia_local(ficha, dados[k])


def evidencia_local(ficha, caminho):
    p = (ficha.projeto / caminho).resolve()
    if Path(caminho).is_absolute() or ficha.projeto not in p.parents or not p.is_file():
        raise ValueError(f"Evidência local ausente no projeto: {caminho}")
    return p


def verificar_evidencias(ficha, evidencias):
    for caminho, hash_esperado in evidencias.items():
        if sha256(evidencia_local(ficha, caminho)) != hash_esperado:
            raise ValueError(f"A evidência da revisão mudou: {caminho}")


def caminho_resumo(ficha):
    return ficha.entregaveis / f"Resumo Executivo Pocket - {ficha.caminho.stem}.html"


def render_html(nome, titulo, secoes_publicas, *, previa=False):
    logo = base64.b64encode((RAIZ / "padrao/assets/v4-trieme-logo.png").read_bytes()).decode("ascii")
    secoes = []
    for titulo_secao, dados, rotulos in secoes_publicas:
        linhas = []
        principal = next((k for k in ("decisao", "oferta", "prioridade", "primeira_correcao")
                          if k in rotulos and dados.get(k)), None)
        if principal:
            linhas.append(f'<p class="decisao-principal">{escape(dados[principal])}</p>')
        for chave, rotulo in rotulos.items():
            v = dados.get(chave, "")
            if v and chave != principal:
                linhas.append(f"<p><b>{escape(rotulo)}</b> · {escape(v)}</p>")
        if linhas:
            secoes.append(f'<section><h2 class="eyebrow">{escape(titulo_secao)}</h2>{"".join(linhas)}</section>')
    from visual_ee_v4 import aplicar_visual
    return aplicar_visual(f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(titulo)} · {escape(nome)}</title>
<style>
:root {{ --black:#F6F1E4; --surface:#FFF; --red:#A8791A; --red-deep:#7A5710; --white:#221D12; --line:#E3D9BE; }}
* {{ box-sizing:border-box }}
body {{ margin:0; background:var(--black); color:var(--white); font:1rem/1.6 Inter,Arial,sans-serif }}
main {{ max-width:65rem; margin:auto; padding:clamp(1rem,5vw,4rem) }}
section {{ padding:clamp(1.25rem,4vw,2.75rem); border-bottom:1px solid var(--line); background:var(--surface) }}
section.hero {{ background:var(--black); border-top:4px solid var(--red) }}
.eyebrow,.hero-tag {{ color:var(--red-deep); font:600 .9rem/1.35 "JetBrains Mono",monospace }}
h1 {{ font:700 clamp(2rem,5vw,4rem)/1.1 "Space Grotesk",Georgia,serif; margin:.7rem 0 }}
p {{ margin:.5rem 0; max-width:70ch; overflow-wrap:anywhere }}
img {{ max-width:13rem; height:auto }}
.hero img {{ filter:brightness(0) invert(1); opacity:1 }}
main .hero + section {{ margin-top:1rem;border-radius:22px }}
main .decisao-principal {{ font-size:clamp(1.3rem,3vw,2.1rem); line-height:1.2; margin:.8em 0 1em; max-width:42ch; font-weight:500 }}
main section:not(.hero) p:not(.decisao-principal) {{ padding:.6rem 0; border-top:1px solid var(--line) }}
main section:not(.hero) b {{ color:var(--wine);font-weight:600 }}
main h1 {{ overflow-wrap:anywhere }}
main .hero {{ background:var(--palco); color:#fff; border-radius:22px }}
@media print {{ body,section {{ background:#fff }} main {{ padding:0 }} section {{ break-inside:avoid }} }}
</style>
</head>
<body><main>
<section class="hero"><div class="hero-top"><img alt="V4 Trieme &amp; Co" src="data:image/png;base64,{logo}"></div>
<p class="hero-tag">EE Pocket{" · Prévia para revisão" if previa else ""}</p><h1>{escape(titulo)}</h1><p class="lede">{escape(nome)}</p></section>
{''.join(secoes)}
</main></body></html>\n""")


def copiar_arquivo(origem, destino):
    destino = fora_do_pacote(destino)
    with tempfile.NamedTemporaryFile(dir=destino.parent, prefix=destino.name + ".", suffix=".tmp", delete=False) as f:
        temporario = Path(f.name)
    try:
        shutil.copyfile(origem, temporario)
        os.replace(temporario, destino)
    finally:
        temporario.unlink(missing_ok=True)


def montar_peca(pasta, nome, peca, por_etapa, consultor, cargo, *, previa=False):
    alvo = pasta / nome_peca(nome, peca["tipo"], "html")
    secoes = secoes_da_peca(peca, por_etapa)
    salvar_texto(alvo, render_html(nome, peca["titulo"], secoes, previa=previa))
    if "docx" in peca["formatos"]:
        from html_para_docx import converter
        converter(alvo, alvo.with_suffix(".docx"), {"nome": consultor, "cargo": cargo, "foto": None})
    if "html" not in peca["formatos"]:
        alvo.unlink()


def previa_peca(ficha, tipo, consultor="", cargo=""):
    """Permite rever uma peça assim que as etapas que a alimentam forem aceitas."""
    ficha.exigir_pocket()
    itens = [i for i in contrato_ativo(ficha)["itens"] if tipo_peca(i) == tipo]
    if not itens:
        raise ValueError("A matriz vigente não inclui esta peça.")
    fontes = PECAS[tipo][2]
    verificar_predecessoras(ficha, ETAPAS[ETAPAS.index(fontes[-1]) + 1])
    aceites, secoes = {}, {}
    for etapa in fontes:
        item = ficha.status_etapa(etapa)
        if item.get("status") != "aprovado":
            raise ValueError(f"Confirme a revisão de {etapa} antes de visualizar a peça.")
        aceites[etapa] = item["aceite"]
        titulo = ETAPAS_POCKET[etapa].removeprefix("Pocket · ")
        secoes[etapa] = (titulo, item["aceite"]["cliente"], CAMPOS[etapa] | OPCIONAIS)
    peca, = planejar_pecas({"itens": itens}, aceites)
    versao = "-".join(f"r{aceites[e]['revisao']:03}" for e in fontes)
    pasta = fora_do_pacote(ficha.fonte / "previas" / tipo / versao)
    pasta.mkdir(parents=True, exist_ok=True)
    arquivos = [pasta / nome_peca(ficha.nome, tipo, formato) for formato in peca["formatos"]]
    with tempfile.TemporaryDirectory(dir=pasta) as temp:
        montar_peca(Path(temp), ficha.nome, peca, secoes, consultor, cargo, previa=True)
        for arquivo in arquivos:
            copiar_arquivo(Path(temp) / arquivo.name, arquivo)
    return {"tipo": tipo, "revisoes": peca["revisoes"], "arquivos": [str(p) for p in arquivos]}


def consolidar(ficha, consultor="", cargo=""):
    ficha.exigir_pocket()
    verificar_predecessoras(ficha, FINAL)
    contrato = contrato_ativo(ficha)
    insumos = {}
    publicas = []
    por_etapa = {}
    rotulos_lp = CONFERENCIA | OBSERVACAO | {
        "url": "Página observada", "captura": "Captura observada", "revisao": "Revisão da página",
    }
    for etapa in ETAPAS[:-1]:
        item = ficha.status_etapa(etapa)
        aceite = item.get("aceite", {})
        insumos[etapa] = {"status": item["status"], "revisao": aceite.get("revisao"), "hash": aceite.get("hash")}
        if item["status"] != "inaplicavel":
            arquivo = caminho_revisao(ficha, etapa, aceite["revisao"])
            if sha256(arquivo) != aceite["hash"]:
                raise ValueError(f"A revisão aceita de {etapa} mudou ou está ausente.")
            titulo = ETAPAS_POCKET[etapa].removeprefix("Pocket · ")
            publico = campos_publicos(etapa, objeto(arquivo), item)
            if publico != aceite["cliente"]:
                raise ValueError(f"Os campos públicos de {etapa} divergem da revisão aceita.")
            campos(publico, set(campos_da_peca(contrato, etapa)))
            rotulos = rotulos_lp if etapa == LP else CAMPOS[etapa] | OPCIONAIS
            publicas.append((titulo, publico, rotulos))
            por_etapa[etapa] = publicas[-1]
    pecas = planejar_pecas(contrato, insumos)
    final = ficha.status_etapa(FINAL)
    resumo = caminho_resumo(ficha)
    revisao = final.get("revisao")
    assinatura = {"pecas": pecas, "visual": "ee-v4", "insumos": insumos, "docx": contrato["docx"], "consultor": consultor, "cargo": cargo}
    if revisao:
        origem = caminho_revisao(ficha, FINAL, revisao)
        dado = objeto(origem)
        aceite_final = final.get("aceite", {})
        if aceite_final.get("revisao") == revisao and sha256(origem) != aceite_final["hash"]:
            raise ValueError("A revisão aprovada do resumo foi alterada. Confira o histórico.")
        permitidos = {resumo.name, resumo.with_suffix(".docx").name}
        permitidos.update(nome_peca(ficha.nome, tipo, fmt) for tipo in PECAS for fmt in ("docx", "html"))
        for nome, esperado in dado["arquivos"].items():
            if nome not in permitidos:
                raise ValueError("Arquivo desconhecido no histórico de consolidação.")
            existente = ficha.entregaveis / nome
            if existente.is_symlink() or (existente.exists() and sha256(existente) != esperado):
                raise ValueError(f"Preserve e concilie os ajustes manuais antes de consolidar: {nome}")
        if dado["assinatura"] == assinatura and not verificar_resumo(resumo, ficha.caminho)[0]:
            if final["status"] == "rascunho":
                validar(ficha, FINAL, revisao)
            return resultado_resumo(ficha, revisao, contrato)
    if revisao and final["status"] != "revisao-necessaria":
        if dado["assinatura"] != assinatura:
            sinalizar(ficha, (FINAL,), "Insumos da consolidação revistos")
        else:
            item = ficha.etapas[FINAL]
            if item.get("aceite", {}).get("revisao") == revisao:
                raise ValueError("A peça aprovada foi alterada. Restaure a revisão antes de continuar.")
            for nome, hash_esperado in dado["arquivos"].items():
                original = ficha.fonte / FINAL / f"r{revisao:03}" / nome
                if sha256(original) != hash_esperado:
                    raise ValueError("O arquivo de recuperação da revisão foi alterado.")
                copiar_arquivo(original, ficha.entregaveis / nome)
            if verificar_resumo(resumo, ficha.caminho)[0]:
                raise ValueError("O resumo restaurado precisa de conferência.")
            if final["status"] == "rascunho":
                validar(ficha, FINAL, revisao)
            return resultado_resumo(ficha, revisao, contrato)

    ficha.entregaveis.mkdir(parents=True, exist_ok=True)
    pasta = ficha.fonte / FINAL
    pasta.mkdir(parents=True, exist_ok=True)
    arquivos = {}
    with tempfile.TemporaryDirectory(dir=pasta) as temporario:
        preparado = Path(temporario) / resumo.name
        salvar_texto(preparado, render_html(ficha.nome, "Resumo Executivo Pocket", publicas))
        if contrato["docx"]:
            from html_para_docx import converter
            converter(preparado, preparado.with_suffix(".docx"), {"nome": consultor, "cargo": cargo, "foto": None})
        for peca in pecas:
            montar_peca(preparado.parent, ficha.nome, peca, por_etapa, consultor, cargo)
        for p in Path(temporario).iterdir():
            arquivos[p.name] = sha256(p)
        for nome in arquivos:
            existente = ficha.entregaveis / nome
            if existente.is_symlink() or (existente.exists() and (not revisao or nome not in dado["arquivos"])):
                raise ValueError(f"Concilie a peça existente antes de substituir: {nome}")
        if revisao:
            for nome in dado["arquivos"].keys() - arquivos.keys():
                if Path(nome).name != nome:
                    raise ValueError("Nome inválido no histórico da consolidação.")
                if nome != resumo.with_suffix(".docx").name:
                    retirar_docx_obsoleto(ficha, ficha.entregaveis / nome)
        revisao = proximo_numero(ficha, FINAL)
        historico = pasta / f"r{revisao:03}"
        historico.mkdir(exist_ok=True)
        for nome in arquivos:
            copiar_arquivo(Path(temporario) / nome, historico / nome)
        if not contrato["docx"]:
            retirar_docx_obsoleto(ficha, resumo.with_suffix(".docx"))
        for nome in arquivos:
            copiar_arquivo(historico / nome, ficha.entregaveis / nome)
        nova_revisao(ficha, FINAL, {"assinatura": assinatura, "arquivos": arquivos})
    erros, _ = verificar_resumo(resumo, ficha.caminho)
    if erros:
        raise ValueError(" | ".join(erros))
    validar(ficha, FINAL, revisao)
    return resultado_resumo(ficha, revisao, contrato)


def resultado_resumo(ficha, revisao, contrato):
    resumo = caminho_resumo(ficha)
    dado = objeto(caminho_revisao(ficha, FINAL, revisao))
    pecas = [str(ficha.entregaveis / nome) for nome in dado["arquivos"]
             if nome not in (resumo.name, resumo.with_suffix(".docx").name)]
    return {"pecas": pecas, "html": str(resumo), "docx": str(resumo.with_suffix(".docx")) if contrato["docx"] else None,
            "revisao": revisao, **ficha.status()}


def retirar_docx_obsoleto(ficha, docx):
    if not docx.exists():
        return
    hash_atual = sha256(docx)
    historicos = (ficha.fonte / FINAL).glob(f"r*/{docx.name}")
    if not hash_atual or not any(sha256(p) == hash_atual for p in historicos):
        raise ValueError(f"O DOCX fora da matriz precisa ser conciliado com seu arquivo de origem: {docx.name}")
    docx.unlink()


def verificar_resumo(html, ficha):
    try:
        ficha = Ficha(ficha)
        ficha.exigir_pocket()
        verificar_predecessoras(ficha, FINAL)
        contrato = contrato_ativo(ficha)
        resumo = caminho_resumo(ficha)
        if Path(html).resolve() != resumo.resolve():
            return ["O HTML não corresponde ao resumo Pocket desta ficha."], []
        item = ficha.status_etapa(FINAL)
        if not item.get("revisao") or item["status"] == "revisao-necessaria":
            return ["Consolide a revisão vigente antes da conferência."], []
        _, fonte, dado = revisao_corrente(ficha, FINAL, item["revisao"])
        aceite_final = item.get("aceite", {})
        if aceite_final.get("revisao") == item["revisao"] and sha256(fonte) != aceite_final["hash"]:
            return ["A fonte da revisão aceita do resumo foi alterada."], []
        for etapa in ETAPAS[:-1]:
            atual = ficha.status_etapa(etapa)
            aceite = atual.get("aceite", {})
            salvo = dado["assinatura"]["insumos"][etapa]
            if atual["status"] != salvo["status"] or aceite.get("revisao") != salvo["revisao"] or (
                atual["status"] != "inaplicavel" and aceite
                and sha256(caminho_revisao(ficha, etapa, aceite["revisao"])) != salvo["hash"]
            ):
                return [f"A etapa {etapa} mudou após a consolidação."], []
        esperados = [resumo, resumo.with_suffix(".docx")] if contrato["docx"] else [resumo]
        pecas = planejar_pecas(contrato, dado["assinatura"]["insumos"])
        if pecas != dado["assinatura"].get("pecas", []):
            return ["Reconcilie as peças com a matriz e os aceites vigentes."], []
        esperados.extend(resumo.parent / nome_peca(ficha.nome, p["tipo"], fmt)
                         for p in pecas for fmt in p["formatos"])
        erros = [f"Arquivo ausente ou alterado após a consolidação: {p.name}" for p in esperados
                 if not p.is_file() or sha256(p) != dado["arquivos"].get(p.name)]
        if not contrato["docx"] and resumo.with_suffix(".docx").exists():
            erros.append("O DOCX encontrado não está previsto na matriz vigente.")
        if not erros:
            conteudo = texto(resumo)
            if "<h1>Resumo Executivo Pocket</h1>" not in conteudo or "\u2014" in conteudo:
                erros.append("O HTML do resumo precisa de título Pocket e revisão de texto conforme o padrão.")
        return erros, []
    except (OSError, ValueError, KeyError) as erro:
        return [str(erro)], []


def encerrar(ficha, dados):
    ficha.exigir_pocket()
    contrato = contrato_ativo(ficha)
    resumo = caminho_resumo(ficha)
    if ficha.status_etapa(FINAL)["status"] != "aprovado":
        raise ValueError("Registre o aceite do consultor sobre a revisão do resumo final.")
    erros, _ = verificar_resumo(resumo, ficha.caminho)
    if erros:
        raise ValueError(" | ".join(erros))
    campos(dados, ("modo", "data", "data_marco", "por", "executar", "mensagem", "retrospectiva"))
    data_iso(dados["data"])
    dia_31 = (date.fromisoformat(dados["data_marco"]) + timedelta(days=31)).isoformat()
    modo = dados["modo"]
    if modo not in {"real", "simulacao"} or dados["executar"] not in {
        "contratado", "em-negociacao", "nao-contratado",
    }:
        raise ValueError("Informe modo do fechamento e situação do Executar.")
    itens = dados.get("itens", [])
    if not isinstance(itens, list) or any(not isinstance(i, dict) for i in itens):
        raise ValueError("Informe a situação de cada item da matriz.")
    matriz = {i["item"]: i for i in contrato["itens"]}
    if sorted(i.get("item", "") for i in itens) != sorted(matriz):
        raise ValueError("Registre todos os itens da matriz contratual no fechamento.")
    situacoes = {}
    for item in itens:
        campos(item, ("item", "status"))
        if modo == "simulacao":
            if item["status"] != "simulado":
                raise ValueError("Use situação simulada para os itens neste fechamento.")
            situacoes[item["item"]] = "simulado"
            continue
        if item["status"] in {"enviado", "aprovado"}:
            campos(item, ("data", "arquivo", "evidencia_envio"))
            for k in ("arquivo", "evidencia_envio"):
                evidencia_local(ficha, item[k])
            vincular_envio(ficha, matriz[item["item"]], item["arquivo"])
            situacoes[item["item"]] = f"{item['status']} em {data_exibida(item['data'])} · {item['evidencia_envio']}"
        elif item["status"] == "pendente":
            validar_pendencia(ficha, item)
            situacoes[item["item"]] = "pendente · " + " · ".join(
                item[k] for k in ("responsavel_cliente", "data_pedido_1", "data_pedido_2",
                                  "data_envio_limitado", "limitacao_comunicada", "evidencia_envio")
            )
        else:
            raise ValueError("Cada item real precisa de envio, aceite ou pendência tratada.")
    if modo == "real":
        campos(dados, ("evidencia_mensagem",))
        evidencia_local(ficha, dados["evidencia_mensagem"])
        if dados["executar"] == "contratado":
            campos(dados, ("aceite_csam",))
            evidencia_local(ficha, dados["aceite_csam"])
    ficha.documento = atualizar_status_matriz(ficha.documento, situacoes)
    pasta = ficha.projeto / ("Handoff" if modo == "real" and dados["executar"] == "contratado" else "Encerramento")
    revisao = ficha.status_etapa(FINAL)["revisao"]
    comprovante = pasta / f"Fechamento Pocket r{revisao:03} - {modo}.json"
    dados = {**dados, "dia_31": dia_31, "revisao": revisao}
    encerramento = ficha.estado.get("encerramento")
    if encerramento and encerramento["modo"] == "real" and encerramento != dados:
        raise ValueError("Já existe um fechamento real para a revisão vigente.")
    if encerramento and encerramento != dados:
        ficha.estado.setdefault("historico_encerramento", []).append(encerramento)
    gravar_atomico(comprovante, dados)
    ficha.estado["encerramento"] = dados
    ficha.gravar()
    return {"dia_31": dia_31, "comprovante": str(comprovante), **ficha.status()}


def vincular_envio(ficha, linha, nome_arquivo):
    resumo = caminho_resumo(ficha)
    nome_item = chave(linha["item"])
    papel = linha.get("peca", "")
    tipo = tipo_peca(linha)
    if tipo in PECAS:
        formato = "docx" if papel.endswith("-docx") else "html"
        esperados = [resumo.parent / nome_peca(ficha.nome, tipo, formato)]
    elif papel == "resumo-docx" or "docx" in nome_item:
        esperados = [resumo.with_suffix(".docx")]
    elif papel == "resumo-html" or "resumo executivo" in nome_item or linha.get("etapa") == FINAL:
        esperados = [resumo]
    elif papel == "lp" or linha.get("etapa") == LP:
        esperados = []
        if ficha.status_etapa(LP)["status"] == "aprovado" and ficha.estado["contrato"]["lp"] == "conferencia":
            esperados.append(resumo)
            if ficha.estado["contrato"]["docx"]:
                esperados.append(resumo.with_suffix(".docx"))
    else:
        return
    hash_envio = sha256(evidencia_local(ficha, nome_arquivo))
    if not any(arquivo.is_file() and sha256(arquivo) == hash_envio for arquivo in esperados):
        raise ValueError(f"O comprovante de {linha['item']} deve apontar para a peça aprovada.")


def atualizar_status_matriz(documento, situacoes):
    linhas = documento.splitlines(keepends=True)
    atualizadas = set()
    for titulo, inicio, fim in secoes(linhas):
        if titulo != "Contrato":
            continue
        for i in range(inicio, fim):
            celulas = colunas_matriz(linhas[i])
            nome = celulas[0] if celulas else None
            if nome in situacoes:
                colunas = re.split(r"(?<!\\)\|", linhas[i].strip())
                situacao = situacoes[nome]
                colunas[-2] = " " + situacao.replace("|", "\\|").replace("\n", " ") + " "
                linhas[i] = "|".join(colunas) + "\n"
                atualizadas.add(nome)
        break
    if faltam := set(situacoes) - atualizadas:
        raise ValueError("Confira as linhas da matriz na ficha: " + ", ".join(sorted(faltam)))
    return "".join(linhas)


def main():
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    parser = argparse.ArgumentParser(description=__doc__)
    comandos = parser.add_subparsers(dest="comando", required=True)
    p = comandos.add_parser("cadastrar")
    p.add_argument("raiz", type=Path)
    p.add_argument("nome")
    p.add_argument("--modalidade", choices=["pocket", "normal"])
    p.add_argument("--confirmada", action="store_true")
    p.add_argument("--data", default=date.today().isoformat())
    for acao in (
        "status", "rota", "definir-modalidade", "contrato", "kickoff", "revisar",
        "validar", "aprovar", "tratar-pendencia", "previa", "consolidar", "verificar", "encerrar",
    ):
        p = comandos.add_parser(acao)
        p.add_argument("ficha", type=Path)
        if acao == "rota":
            p.add_argument("guia")
        if acao == "definir-modalidade":
            p.add_argument("modalidade", choices=["pocket", "normal"])
            p.add_argument("--confirmada", action="store_true")
            p.add_argument("--reconciliacao", type=Path)
        if acao in {"revisar", "validar", "aprovar", "tratar-pendencia"}:
            p.add_argument("etapa", choices=ETAPAS)
        if acao in {"validar", "aprovar", "tratar-pendencia"}:
            p.add_argument("revisao", type=int)
        if acao in {"contrato", "kickoff", "revisar", "tratar-pendencia", "encerrar"}:
            p.add_argument("json", type=Path)
        if acao in {"aprovar", "tratar-pendencia"}:
            p.add_argument("--por", required=True)
            p.add_argument("--data", default=date.today().isoformat())
        if acao == "previa":
            p.add_argument("tipo", choices=tuple(PECAS))
        if acao in {"previa", "consolidar"}:
            p.add_argument("--consultor", default="")
            p.add_argument("--cargo", default="")
        if acao == "verificar":
            p.add_argument("html", type=Path)
    a = parser.parse_args()
    try:
        if a.comando == "cadastrar":
            if a.confirmada and a.modalidade and (a.raiz / "CLAUDE.md").is_file():
                trava = mutacao_projeto(a.raiz)
            else:
                trava = nullcontext()
            with trava:
                saida = cadastro(a.raiz, a.nome, a.modalidade, a.confirmada, data_iso(a.data))
        else:
            somente_leitura = a.comando in {"status", "rota", "verificar"} or (
                a.comando == "definir-modalidade" and not a.confirmada
            )
            if not a.ficha.is_file():
                raise ValueError("Ficha não encontrada.")
            with nullcontext() if somente_leitura else mutacao_projeto(raiz_instalada(a.ficha)):
                saida = executar_na_ficha(a)
    except (OSError, ValueError, KeyError, TypeError, ImportError, AssertionError) as erro:
        saida = {"erros": [str(erro)]}
    print(json.dumps(saida, ensure_ascii=False, indent=2))
    return 1 if saida.get("erros") else 0


def executar_na_ficha(a):
    ficha = Ficha(a.ficha)
    dados = objeto(a.json) if "json" in a else None
    if a.comando == "status":
        return ficha.status()
    if a.comando == "rota":
        return rota(ficha, a.guia)
    if a.comando == "definir-modalidade":
        return definir_modalidade(ficha, a.modalidade, a.confirmada,
                                  objeto(a.reconciliacao) if a.reconciliacao else None)
    if a.comando == "contrato":
        return contrato(ficha, dados)
    if a.comando == "kickoff":
        return kickoff(ficha, dados)
    if a.comando == "revisar":
        return revisar(ficha, a.etapa, dados)
    if a.comando == "validar":
        return validar(ficha, a.etapa, a.revisao)
    if a.comando in {"aprovar", "tratar-pendencia"}:
        return aprovar(ficha, a.etapa, a.revisao, a.por, a.data, dados)
    if a.comando == "previa":
        return previa_peca(ficha, a.tipo, a.consultor, a.cargo)
    if a.comando == "consolidar":
        return consolidar(ficha, a.consultor, a.cargo)
    if a.comando == "encerrar":
        return encerrar(ficha, dados)
    erros, avisos = verificar_resumo(a.html, a.ficha)
    return {"erros": erros, "avisos": avisos}


if __name__ == "__main__":
    raise SystemExit(main())
