# Fontes por nicho

Toda estatística leva fonte e ano. Quando a busca não trouxer fonte suficiente para o número, siga a escada da estimativa do passo 6 do guia da pesquisa. Comece pelo índice de fontes públicas já abertas por setor em `base/<setor>/fontes.md` e pela lista abaixo.

## Nível 1 · Fontes oficiais brasileiras (transversais)

### Consultar por Python

Use `python "${CLAUDE_PLUGIN_ROOT}/scripts/dados_publicos.py" <receita> --help`. `localidade --buscar`, `cnae --buscar` e `tabelas --buscar` resolvem códigos sem gastar busca na internet. `populacao`, `idade`, `renda`, `pib` e `empresas` consultam o IBGE. `macro` traz preços, atividade e expectativas do Banco Central. `sidra` e `sgs` aceitam outros códigos públicos.

Receitas de dado recebem `--local` (BR, REGIAO:S, UF:SC ou MUN com código IBGE), `--coleta`, `--saida`, `--camada` e `--item`. `empresas` recebe também `--cnae`. Grave a saída própria do script em `_fonte/camadas/<id>.script.json` e a coleta em `_fonte/coleta/<id>/`. O comando acrescenta dados e tentativas sem duplicar linhas. O texto e o índice servem de prova ao calcular.

As receitas mantêm os dígitos e as unidades da base. PIB municipal vem em mil reais. A renda média e mediana usa o Censo 2022, tabela 10295, que atende municípios e estados. O Focus usa a base 0, com respostas válidas nos últimos 30 dias, marcada como expectativa. Falha de base vira tentativa registrada. Use a reserva da camada para buscar o que faltou. Cache fica fora do plugin, em `--cache`, em `EE_CACHE_DADOS` ou na coleta. Nas buscas de códigos sem coleta, o padrão é a pasta temporária do sistema.

- **IBGE:** PNAD Contínua, POF, Censo, PIA (indústria), PMS (serviços), PMC e PAC (comércio), Pesquisa Agrícola Municipal, LSPA
- **Banco Central:** Focus, Boletim Regional, SGS (séries temporais)
- **IPEA:** IPEAdata (indicadores macro e sociais)
- **FGV Ibre:** IGP-M, IPC, projeções setoriais, Sondagens
- **Receita Federal:** CNPJ público, dados agregados
- **CVM e B3:** prospectos, ITRs, formulários de referência de empresas listadas
- **Sebrae:** Sebrae Data e relatórios de MPE por setor
- **DataSUS e TabNet:** dados de saúde
- **INEP e MEC:** Censo Escolar, Enade, Sinaes
- **Novo Caged:** emprego formal por setor

## Nível 1 · Fontes oficiais e setoriais por nicho

- **Agro, hortifruti e alimentos:** Cepea-Esalq/USP, Ceagesp, Ceasa regionais, Conab (Prohort, Hortigranjeiro), Embrapa (unidades temáticas), Mapa, ABRAS, ABIA, Ibrahort
- **Varejo e e-commerce:** ABRAS, IDV, SBVC, ABComm, E-commerce Brasil, Neotrust/Nielsen, Cielo e Rede (indicadores), Serasa Experian, Boa Vista
- **Saúde e farma:** ANS, Anvisa, DataSUS, CFM, Interfarma, Sindusfarma, Abramge, FenaSaúde, Anahp
- **Educação:** INEP, MEC, Semesp, Abmes, Anup
- **Tecnologia e SaaS:** Brasscom, ABES, ABStartups, Distrito, Sling Hub, Latitud, Endeavor
- **Automotivo:** Fenabrave, Anfavea, Sindipeças, Denatran
- **Moda e têxtil:** Abit, Iemi, Sebrae Moda
- **Beauty e cosmético:** ABIHPEC, Euromonitor Beauty Brazil, Sindibrasil
- **Construção e imobiliário:** CBIC, Sinduscon, Secovi, FIPE ZAP, Abrainc, Ademi
- **Franquia:** ABF, relatório anual Desempenho do Setor
- **Serviços financeiros:** Bacen, Anbima, Susep, CVM, Fenaseg, Abecs
- **Turismo e hospedagem:** Fecomércio, Embratur, FOHB, Abih, ForwardKeys
- **Bebidas e foodservice:** Abrasel, Cervbrasil, Ibravin, ABAD
- **Logística e transporte:** ANTT, ANTAQ, Anac, Abol, NTC&Logística
- **Agronegócio corporativo:** CNA, Aprosoja, Abiec, Abpa, Abrafrigo

## Nível 2 · Consultorias globais com dado nacional

- **Mordor Intelligence:** tamanho global e nacional por vertical
- **Kantar Worldpanel:** comportamento de consumo no Brasil
- **NielsenIQ:** medição de varejo, scan de gôndola
- **Euromonitor International:** Passport, tamanho e projeção por país e categoria
- **McKinsey, BCG, Bain, Deloitte, PwC:** estudos setoriais e de consumidor
- **Gartner, Forrester, IDC:** tecnologia, MarTech e CX
- **Statista:** tamanho rápido entre indústrias (conferir a fonte primária)
- **Mintel:** tendências de consumo e de alimentos e bebidas
- **Opinion Box:** pesquisas de comportamento no Brasil
- **Kepios e DataReportal (We Are Social e Meltwater):** uso de internet e redes por país

## Nível 2 · Imprensa econômica e setorial

- **Generalista:** Valor Econômico, Exame, Estadão, Folha, CNN Brasil, InfoMoney, NeoFeed
- **Startups e tecnologia:** The Brief, StartSe, Draft, Pipeline, Baguete
- **Varejo e marketing:** Mercado&Consumo, SA Varejo, SuperVarejo, Meio&Mensagem
- **Vertical do nicho:** buscar 2 ou 3 veículos do setor do cliente

## Nível 3 · Estimativas V4

1. Comece pelo dado direto, com fonte, recorte e período.
2. Sem dado direto, componha parcelas com fonte em `calcular.py`, no degrau 2.
3. Se faltar uma parcela, use até duas premissas propostas, cada uma com fundamento e faixa, no degrau 3. Mostre o método, o teste, o dado que substitui a conta e o rótulo "estimativa V4".
4. Quando a escada não sustentar uma conta, registre a lacuna, as tentativas e o que a destrava.

## Fontes para mapear concorrentes

- **CNPJ, sócios e porte:** Econodata, Casa dos Dados, Cortex Intelligence
- **Enriquecimento B2B e contatos:** RD Station, Neoway, Apollo.io, ZoomInfo, LinkedIn Sales Navigator, Speedio, Ramper
- **Tráfego e SEO:** Similarweb, Semrush, Ahrefs
- **Anúncios ativos:** Biblioteca de Anúncios da Meta, Central de Transparência de Anúncios do LinkedIn
- **Apps:** reviews e ranking no Google Play e na App Store
- **Preço:** site oficial, marketplace, tabela pública e, no serviço local, cliente oculto

## Fontes acadêmicas

SciELO Brasil, Portal de Periódicos da Capes, Google Scholar, SSRN (economia, finanças e gestão), repositórios de USP, FGV, PUC, UFRJ e UFMG conforme o tema.
