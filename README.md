# 🔦 Farol Centro Norte

Radar diário de notícias para o time da **AMP Propaganda** e da **Sicredi Centro Norte**.
Coleta, filtra e pontua notícias toda manhã; publica uma página estática no GitHub Pages.

---

## Estrutura do projeto

```
farol-centro-norte/
├── scripts/
│   ├── collect.py        # coleta, filtra, pontua → data/news.json
│   └── enrich.py         # enriquecimento via OpenAI (opcional)
├── config/
│   ├── feeds.yaml        # fontes RSS — adicione/remova aqui
│   └── scoring.yaml      # pesos de pontuação — ajuste aqui
├── data/
│   ├── news.json         # dados do dia atual
│   └── archive/          # histórico (AAAA-MM-DD.json)
├── site/
│   ├── index.html
│   ├── app.js
│   └── style.css
├── tests/
│   └── test_collect.py
├── .github/workflows/
│   └── radar.yml         # GitHub Actions: roda todo dia às 06h (Brasília)
└── requirements.txt
```

---

## Rodando localmente

### Pré-requisitos
- Python 3.11+

### 1. Clonar e instalar dependências

```bash
git clone https://github.com/SEU_USUARIO/farol-centro-norte.git
cd farol-centro-norte
pip install -r requirements.txt
```

### 2. Coletar notícias

```bash
python scripts/collect.py
```

Ao final, o script exibe:
- Quantas notícias foram coletadas por editoria e por estado
- Quais feeds falharam (se houver)

O resultado é salvo em `data/news.json` e em `data/archive/AAAA-MM-DD.json`.

### 3. Enriquecer com IA (opcional)

```bash
export OPENAI_API_KEY="sk-..."
python scripts/enrich.py
```

Adiciona `resumo`, `por que importa` e `gancho criativo` às top-40 notícias.
Sem a chave, o script encerra sem erro.

### 4. Ver o site localmente

Qualquer servidor HTTP estático serve. Exemplo simples:

```bash
cd site
python -m http.server 8080
# acesse http://localhost:8080
```

> O `fetch("data/news.json")` precisa de um servidor — abrir o index.html direto
> no navegador (protocolo `file://`) vai falhar por CORS.

### 5. Rodar os testes

```bash
pytest tests/ -v
```

---

## Como adicionar uma fonte de notícias

Edite `config/feeds.yaml` e acrescente um bloco:

```yaml
- name: "Google News: Sua busca"
  url: "https://news.google.com/rss/search?q=SUA+BUSCA&hl=pt-BR&gl=BR&ceid=BR:pt-419"
```

Para montar a URL de busca do Google News:
1. Acesse `news.google.com` e faça a busca no navegador.
2. Cole o resultado em `https://news.google.com/rss/search?q=...`
   (substitua o `q=` pelo termo, substituindo espaços por `+`).

Portais com RSS próprio podem ser adicionados diretamente:

```yaml
- name: "Cooperativismo Brasil"
  url: "https://www.cooperativismoebusiness.com.br/feed/"
```

---

## Como ajustar os pesos de pontuação

Edite `config/scoring.yaml`. Os principais controles:

| Parâmetro | Padrão | Descrição |
|---|---|---|
| `weights.sicredi` | 40 | Bônus por mencionar Sicredi |
| `weights.cooperativa` | 25 | Bônus por mencionar concorrente cooperativo |
| `state_weights.MT` | 30 | Bônus por Mato Grosso |
| `state_weights.*` | 20 | Bônus por outros estados da área |
| `state_weights.GO` | 10 | Bônus por Goiás (peso menor) |

Para aumentar MT: suba `state_weights.MT` para 40 ou 50.
Para dar mais peso a comunicação: suba `weights.comunicacao` de 15 para 25.

---

## Configurando no GitHub

### Ativar o GitHub Pages

1. Vá em **Settings → Pages**.
2. Em *Source*, selecione **GitHub Actions**.
3. Salve.

Na primeira execução do workflow (`Actions → Farol Centro Norte → Run workflow`),
o site será publicado em `https://SEU_USUARIO.github.io/farol-centro-norte/`.

### Configurar a chave da OpenAI (opcional)

1. Vá em **Settings → Secrets and variables → Actions**.
2. Clique em **New repository secret**.
3. Nome: `OPENAI_API_KEY` | Valor: `sk-...`
4. Salve.

A partir da próxima execução automática, as notícias serão enriquecidas com
resumo, "por que importa" e gancho criativo.

### Executar manualmente

**Actions → Farol Centro Norte — Atualização Diária → Run workflow**

Há um checkbox opcional para pular o enriquecimento de IA.

---

## Privacidade do site

O GitHub Pages publica sites **publicamente** por padrão.
Se quiser proteger com senha, as opções mais práticas são:

- **Vercel / Netlify** com *Password Protection* (disponível nos planos pagos).
- **Cloudflare Access** na frente do Pages (gratuito para uso pessoal).

---

## Dicas de ajuste fino

Peça ajustes pequenos e objetivos após a primeira rodada:

- *"MT está vindo pouco — adicione mais buscas de Sinop e Rondonópolis"*
- *"Aumente o peso de comunicação de 15 para 25"*
- *"Adicione uma editoria 'Concorrência de Agências' com as palavras-chave X, Y, Z"*

---

*Farol Centro Norte — AMP Propaganda × Sicredi Centro Norte*
