"""Farol Centro Norte — enriquecimento opcional via OpenAI.

Lê data/news.json, adiciona para as top-N notícias:
  - ai_summary   : resumo de 2 linhas
  - ai_importa   : por que importa para o Sicredi (1 linha)
  - ai_gancho    : gancho criativo / pauta para a agência (1 linha)

Se OPENAI_API_KEY não estiver definida, o script encerra sem erro.
"""

import json
import os
import logging
from pathlib import Path

log = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
)

ROOT = Path(__file__).parent.parent
DATA = ROOT / "data"
MAX_ITEMS = 40  # limite diário para controlar custo

CATEGORY_LABELS = {
    "mercado_financeiro": "Mercado Financeiro",
    "cooperativismo": "Cooperativismo",
    "comunicacao_marketing": "Comunicação & Marketing",
    "trends_comportamento": "Trends & Comportamento",
    "territorio_centro_norte": "Território Centro Norte",
    "geral": "Geral",
}


def enrich() -> None:
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        log.info("OPENAI_API_KEY não configurada — enriquecimento pulado.")
        return

    try:
        from openai import OpenAI
    except ImportError:
        log.error("Pacote 'openai' não instalado. Execute: pip install openai")
        return

    client = OpenAI(api_key=api_key)

    with open(DATA / "news.json", encoding="utf-8") as f:
        data = json.load(f)

    items = data.get("items", [])
    to_enrich = [i for i in items if not i.get("ai_summary")][:MAX_ITEMS]

    if not to_enrich:
        log.info("Nenhuma notícia nova para enriquecer.")
        return

    log.info("Enriquecendo %d notícias com IA (modelo gpt-4o-mini)…", len(to_enrich))
    ok = 0
    errors = 0

    for item in to_enrich:
        cats = ", ".join(
            CATEGORY_LABELS.get(c, c) for c in item.get("categories", [])
        )
        states = ", ".join(item.get("states", []))
        prompt = f"""Você é analista sênior de comunicação e marketing do setor cooperativista.

Notícia:   {item['title']}
Trecho:    {item.get('description', '')[:400]}
Editoria:  {cats}
Estados:   {states}

Responda em JSON com exatamente estas três chaves (todas em português brasileiro):
- "resumo": resumo neutro e informativo da notícia em até 2 linhas
- "importa_sicredi": por que esta notícia importa para o Sicredi Centro Norte (1 linha direta)
- "gancho_criativo": ideia de gancho criativo ou pauta para a agência (1 linha instigante)
"""
        try:
            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=320,
                response_format={"type": "json_object"},
                timeout=20,
            )
            result = json.loads(resp.choices[0].message.content)
            item["ai_summary"] = result.get("resumo", "")
            item["ai_importa"] = result.get("importa_sicredi", "")
            item["ai_gancho"] = result.get("gancho_criativo", "")
            ok += 1
            log.info("  ✓ %s", item["title"][:70])
        except Exception as exc:
            errors += 1
            log.warning("  ✗ %s — %s", item["title"][:50], exc)

    with open(DATA / "news.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    log.info("Enriquecimento concluído: %d OK, %d erros.", ok, errors)


if __name__ == "__main__":
    enrich()
