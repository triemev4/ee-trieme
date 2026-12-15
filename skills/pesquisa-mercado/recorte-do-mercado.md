# Recorte do mercado · uma definição só, do começo ao fim

O tamanho do mercado depende de três escolhas: quais produtos entram, de que ano, e como repartir o mercado de comparação para chegar ao recorte do cliente. Se cada conta escolhe de novo, o número muda de uma rodada para outra e o consultor não consegue defendê-lo. Por isso a escolha é feita uma vez, depois da coleta, e fica em `<semana>/_fonte/recorte-mercado.json`. Todas as contas de mercado saem dele.

## Quem faz o quê

- O especialista de tamanho propõe o recorte, pelas regras abaixo.
- O script confere o recorte e gera as contas de mercado.
- O consultor confirma na rodada de perguntas. Até lá, o recorte vale como proposto.
- Ninguém mais calcula o mercado por outro caminho. Quem discordar diz o motivo em "O que falta" ou nas objeções, e o consultor decide.

## Regras de escolha

1. **Produtos.** Entram todas as linhas coletadas que medem o que o cliente vende, no mesmo local, no mesmo ano e na mesma unidade. Linha parecida que fica de fora vai em `fora`, com o motivo. Na dúvida entre incluir e excluir uma classe que contém o produto do cliente, inclua e diga o que mais ela contém.
2. **Ano.** O mais recente em que todas as parcelas do mercado existem na mesma tabela ou série. Um ano mais novo que veio de outra tabela entra na curva como ponto anotado, e não na soma.
3. **Como repartir**, nesta ordem de preferência. A primeira que existir é a principal:
   1. `direto`: o mercado do produto medido no próprio recorte;
   2. `compradores`: as empresas ou pessoas compradoras do recorte sobre as do local de comparação;
   3. `demanda`: PIB, população ou renda do recorte sobre o local de comparação.

   A segunda que existir entra como conferência. Base de `oferta` (produção, abate, indústria do local) mede onde se fabrica, e não onde se compra: só entra como teto, com esse rótulo.
4. **Mesmo ano na base.** Numerador e denominador de uma base são do mesmo ano e da mesma unidade. De preferência, o ano do mercado.
5. **Premissas da conta da meta** (por exemplo, compras por ano de um cliente novo, tempo até a primeira compra, meses faturando). Cada uma traz piso, teto, fundamento e origem. O centro não se escolhe: o script usa o dado do cliente, quando houver, e, sem ele, o ponto médio entre o piso e o teto. O teto nunca vira o cenário central.
6. **Curva de vários anos.** Quando a coleta trouxe três anos ou mais dos mesmos produtos do mercado, liste os pontos em `series`. Cada ponto soma os mesmos produtos de `mercado.parcelas`, na mesma unidade, e todos os pontos têm a mesma quantidade de parcelas. Ano que veio de outra tabela ou de outro método entra como ponto, com a troca declarada em `quebras`: o script só mede o crescimento dentro de um trecho sem quebra. Se houver a mesma curva em volume (toneladas, unidades, clientes), liste também: em dinheiro a curva é em valores correntes, sem descontar a inflação, e o volume mostra o crescimento de verdade.
7. **Recorte por parte.** Quando o recorte tem mais de um local (os estados de uma região, as cidades de uma praça) e a base principal tem uma linha para cada um, dê um `rotulo` a cada linha do numerador. O script reparte o recorte entre as partes, e a soma das partes é o recorte.

## O que o script calcula

- O mercado de comparação, a participação e o recorte por base, e o centro de cada premissa.
- Para cada curva com três pontos ou mais num trecho sem quebra: a variação total e a taxa composta ao ano entre o primeiro e o último ponto do trecho. Com mais de um trecho possível, vale o que tem mais pontos; no empate, o mais recente. A primeira curva da lista responde ao item `dinheiro.crescimento`.
- Com rótulos no numerador da base principal (de dois a oito): o recorte de cada parte, que responde ao item `dinheiro.por_regiao`.
- Com uma base de `compradores`: o total de compradores do recorte, para a conta "a meta pede 1 em cada N compradores".

## Como aparece no deck

- Um número principal para o mercado de comparação e um para o recorte, com o rótulo "estimativa V4" quando houver rateio.
- A faixa aparece uma vez, como prova de que a conclusão aguenta: "mesmo pela base de conferência, a meta é X% do recorte".
- O teto de oferta entra rotulado como teto, ou fica no detalhe.
- A linha de fonte diz, em palavras simples, o que entrou no mercado, o ano e a base de rateio.
- A segunda conta, de baixo para cima (compradores vezes gasto por comprador), continua valendo quando houver parcelas, como manda o passo 6 do guia.
- A curva vai para a tela de camada "O mercado em dinheiro": o título diz se o mercado cresce ou encolhe e quanto ao ano; uma tabela curta mostra até seis anos, os mais recentes; a troca de tabela aparece numa linha, em palavras simples. Em dinheiro, o rótulo "valores correntes". A curva inteira fica no detalhe.
- O recorte por parte vai para a tela que compara as praças, com o número de cada parte e o rótulo "estimativa V4".
- A fatia da meta é medida dentro do recorte, e não contra o país. Com a contagem de compradores do recorte, ela aparece também em compradores: "a meta pede 1 em cada N".

## Formato do arquivo

Os ids são os das linhas de `dados-pesquisa.json`. O exemplo é fictício. `series` e os rótulos do numerador são opcionais: sem eles, o script calcula só o mercado, as bases e as premissas.

```json
{
  "esquema_recorte": 1,
  "produto": "o que o cliente vende, em uma linha",
  "mercado": {
    "descricao": "Receita da indústria do produto no local de comparação",
    "periodo": "2023",
    "parcelas": [
      {"id": "D101", "rotulo": "classe A do produto"},
      {"id": "D102", "rotulo": "classe B do produto"}
    ],
    "fora": [
      {"id": "D103", "motivo": "ano mais novo, de outra tabela; entra só como ponto anotado da curva"}
    ]
  },
  "bases": [
    {
      "tipo": "compradores",
      "papel": "principal",
      "descricao": "empresas compradoras do recorte sobre as do local de comparação",
      "periodo": "2023",
      "numerador": [
        {"id": "D201", "rotulo": "Estado A"},
        {"id": "D202", "rotulo": "Estado B"}
      ],
      "denominador": ["D200"]
    },
    {
      "tipo": "demanda",
      "papel": "conferencia",
      "descricao": "PIB do recorte sobre o do local de comparação",
      "periodo": "2023",
      "numerador": ["D301", "D302"],
      "denominador": ["D300"]
    }
  ],
  "series": [
    {
      "id": "receita",
      "descricao": "receita da indústria do produto no local de comparação, em valores correntes",
      "pontos": [
        {"periodo": "2021", "ids": ["D111", "D121"]},
        {"periodo": "2022", "ids": ["D112", "D122"]},
        {"periodo": "2023", "ids": ["D101", "D102"]},
        {"periodo": "2024", "ids": ["D103", "D123"]}
      ],
      "quebras": [
        {"depois_de": "2023", "motivo": "a fonte trocou de tabela; 2024 não se compara direto com os anos anteriores"}
      ]
    }
  ],
  "premissas_da_meta": [
    {
      "id": "compras_por_ano",
      "descricao": "compras por ano de um cliente novo",
      "piso": "12",
      "teto": "25",
      "fundamento": "o piso é uma compra por mês; o teto é o que a receita atual comporta",
      "origem": "premissa: consultoria (proposta), dd/mm/aaaa"
    }
  ],
  "confirmacao": {"estado": "proposto"}
}
```

Quando o consultor confirma, `confirmacao` vira `{"estado": "confirmado", "data": "dd/mm/aaaa"}`. Quando ele muda uma escolha, o arquivo é corrigido, o script roda de novo e a decisão dele entra em Decisões por encontro, na ficha.
