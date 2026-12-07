"""Farol Centro Norte — coleta, filtra, pontua e salva notícias."""

import feedparser
import yaml
import json
import re
import logging
import unicodedata
import hashlib
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from pathlib import Path
from collections import defaultdict

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

ROOT = Path(__file__).parent.parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
(DATA / "archive").mkdir(exist_ok=True)

WINDOW_HOURS = 48

# Centrais Sicredi de outras regiões — descarta se mencionadas sem estado da área
OTHER_SICREDI_CENTRALS = [
    # Centrais do Sul/Sudeste — fora da área Centro Norte
    "sicredi sul", "sicredi pioneira", "sicredi sudeste", "sicredi noroeste",
    "sicredi vale", "sicredi conexão", "sicredi conexao",
    "sicredi serrana", "sicredi região dos pinhais", "sicredi regiao dos pinhais",
    "sicredi centro-sul", "sicredi centro sul",
    # NÃO incluir: Sicredi Integração MT/AP/PA, Sicredi Ouro Verde MT/PA,
    # Sicredi Sudoeste Araxinguá MT/PA, Sicredi Celeiro Centro Norte MT/RR,
    # Sicredi Grandes Rios e Biomas MT/PA/AM, Sicredi Univales MT/RO
]

CENTRO_NORTE_STATES = {"MT", "PA", "RO", "AC", "AM", "AP", "RR", "GO"}

# ── Mapeamento de estados ────────────────────────────────────────────────────
STATES_MAP: dict[str, list[str]] = {
    "MT": [
        "mato grosso", "cuiabá", "cuiaba", "várzea grande", "varzea grande",
        "rondonópolis", "rondonopolis", "sinop", "sorriso",
        "lucas do rio verde", "tangará da serra", "tangara da serra",
        "cáceres", "caceres", "barra do garças", "barra do garcas",
        "alta floresta", "colíder", "colider", "primavera do leste",
        "campo novo do parecis", "diamantino", "pontes e lacerda",
        "juína", "juina", "imea", "aprosoja", "famato",
    ],
    "PA": [
        "pará", "para", "belém", "belem", "santarém", "santarem",
        "marabá", "maraba", "altamira", "parauapebas", "ananindeua",
        "castanhal", "barcarena", "tucuruí", "tucurui",
        "redenção", "redencao", "itaituba", "oriximiná", "oriximina",
    ],
    "RO": [
        "rondônia", "rondonia", "porto velho", "ji-paraná", "ji paraná",
        "ariquemes", "cacoal", "vilhena", "rolim de moura",
        "guajará-mirim", "guajara mirim",
    ],
    "AC": [
        "acre", "rio branco", "cruzeiro do sul", "sena madureira",
        "tarauacá", "tarauaca", "feijó", "feijo",
    ],
    "AM": [
        "amazonas", "manaus", "parintins", "itacoatiara", "tefé", "tefe",
        "coari", "tabatinga", "humaitá", "humaita",
        "são gabriel da cachoeira", "sao gabriel da cachoeira",
        "manicoré", "manicore", "zona franca",
    ],
    "AP": [
        "amapá", "amapa", "macapá", "macapa",
        "laranjal do jari", "oiapoque", "mazagão", "mazagao",
    ],
    "RR": [
        "roraima", "boa vista", "rorainópolis", "rorainopolis",
        "caracaraí", "caracarai", "mucajaí", "mucajai",
    ],
    "GO": [
        "goiás", "goias", "goiânia", "goiania", "anápolis", "anapolis",
        "rio verde goias", "aparecida de goiânia", "aparecida de goiania",
        "jataí", "jatai", "catalão", "catalao",
    ],
    "TO": [
        "tocantins", "palmas", "araguaína", "araguaina", "gurupi",
        "porto nacional", "paraíso do tocantins", "paraiso do tocantins",
        "araguatins", "guaraí", "guarai", "miracema do tocantins",
    ],
}

# ── Palavras-chave por editoria ──────────────────────────────────────────────
CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "mercado_financeiro": [
        "banco central", "selic", "pix", "open finance", "open banking",
        "crédito", "credito", "inadimplência", "inadimplencia",
        "febraban", "fintech", "banco digital", "nubank", "banco inter",
        "banco do brasil", "caixa econômica", "caixa economica",
        "itaú", "itau", "bradesco", "santander", "c6 bank",
        "banco da amazônia", "banco da amazonia", "basa",
        "taxa de juros", "inflação", "inflacao", "ipca", "câmbio", "cambio",
        "spread bancário", "spread bancario", "cdi", "poupança", "poupanca",
        "mercado financeiro", "sistema financeiro",
    ],
    "cooperativismo": [
        "sicredi", "sicoob", "cresol", "unicred", "ailos", "ocb",
        "cooperativa de crédito", "cooperativa de credito",
        "sistema ocb", "woccu", "dia c", "cooperativismo",
        "cooperativa financeira", "cooperado", "assembleia geral",
        "dia internacional do cooperativismo", "copersucar",
        # Cooperativas da Central Sicredi Centro Norte
        "sicredi ouro verde", "sicredi integração", "sicredi integracao",
        "sicredi sudoeste araxinguá", "sicredi sudoeste araxingua",
        "sicredi celeiro centro norte", "sicredi grandes rios e biomas",
        "sicredi univales",
    ],
    "comunicacao_marketing": [
        "campanha", "publicidade", "propaganda", "marketing",
        "patrocínio", "patrocinio", "embaixador", "influenciador",
        "mídia", "midia", "anúncio", "anuncio",
        "meio & mensagem", "propmark", "clube de criação",
        "clube de criacao", "cannes lions", "b9", "rebrand",
        "identidade visual", "agência de publicidade", "agencia de publicidade",
        "comunicação bancária", "comunicacao bancaria",
    ],
    "trends_comportamento": [
        "educação financeira", "educacao financeira",
        "geração z", "geracao z", "millennial",
        "comportamento do consumidor", "inteligência artificial",
        "inteligencia artificial", "ia e banco", "creator",
        "criador de conteúdo", "criador de conteudo",
        "redes sociais", "tendência", "tendencia",
    ],
    "territorio_centro_norte": [
        "soja", "milho", "algodão", "algodao", "pecuária", "pecuaria",
        "safra", "frete", "br-163", "agronegócio", "agronegocio",
        "festival de parintins", "círio de nazaré", "cirio de nazare",
        "festa do peão", "festa do peao", "rodeio",
        "sertanejo", "música nortista", "musica nortista",
        "boi gordo", "grãos", "graos", "armazenagem",
        "porto de santarém", "porto de santarem",
        "imea", "aprosoja", "famato", "frigorífico", "frigorifico",
    ],
}


# ── Helpers ──────────────────────────────────────────────────────────────────

def _strip_accents(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", text)
        if unicodedata.category(c) != "Mn"
    )


def normalize_text(text: str) -> str:
    return _strip_accents(text.lower())


def normalize_url(url: str) -> str:
    url = re.sub(r"\?.*", "", url)
    return url.rstrip("/").lower()


def title_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", " ", text).strip()


# ── Detecção de estados e editorias ──────────────────────────────────────────

def detect_states(text: str) -> set[str]:
    norm = normalize_text(text)
    found: set[str] = set()
    for state, keywords in STATES_MAP.items():
        for kw in keywords:
            if normalize_text(kw) in norm:
                found.add(state)
                break
    return found


def mentions_other_central(text: str) -> bool:
    norm = normalize_text(text)
    return any(normalize_text(c) in norm for c in OTHER_SICREDI_CENTRALS)


def should_discard(states: set[str], text: str = "") -> bool:
    """Descarta notícias fora da área:
    - único estado identificado é Tocantins
    - menciona central Sicredi de outra região sem citar nenhum estado da área
    """
    if bool(states) and states <= {"TO"}:
        return True
    if text and mentions_other_central(text):
        if not (states & CENTRO_NORTE_STATES):
            return True
    return False


def classify_categories(text: str) -> list[str]:
    norm = normalize_text(text)
    found = []
    for cat, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if normalize_text(kw) in norm:
                found.append(cat)
                break
    return found or ["geral"]


# ── Pontuação ────────────────────────────────────────────────────────────────

def score_item(item: dict, scoring: dict) -> float:
    score = 0.0
    text = normalize_text(
        item.get("title", "") + " " + item.get("description", "")
    )
    weights = scoring.get("weights", {})

    # Recência (0–15)
    try:
        pub_dt: datetime | None = item.get("_pub_dt")
        if pub_dt:
            age_h = (datetime.now(timezone.utc) - pub_dt).total_seconds() / 3600
            score += weights.get("recencia", 15) * max(0.0, 1 - age_h / WINDOW_HOURS)
    except Exception:
        pass

    # Sicredi
    if "sicredi" in text:
        score += weights.get("sicredi", 40)

    # Cooperativas concorrentes
    for kw in ["sicoob", "cresol", "unicred", "ailos"]:
        if kw in text:
            score += weights.get("cooperativa", 25)
            break

    # Comunicação
    for kw in ["campanha", "publicidade", "propaganda", "patrocinio", "embaixador"]:
        if kw in text:
            score += weights.get("comunicacao", 15)
            break

    # Bônus por editoria
    for cat in item.get("categories", []):
        score += scoring.get("category_bonus", {}).get(cat, 0)

    # Bônus por estado
    state_weights = scoring.get("state_weights", {})
    for state in item.get("states", []):
        score += state_weights.get(state, state_weights.get("default", 0))

    # Penalidades
    for pen in scoring.get("penalties", []):
        if normalize_text(pen.get("keyword", "")) in text:
            score += pen.get("value", 0)

    return round(min(100.0, max(0.0, score)), 1)


# ── Coleta de feed ────────────────────────────────────────────────────────────

def _parse_date(entry) -> datetime:
    for attr in ("published_parsed", "updated_parsed", "created_parsed"):
        t = getattr(entry, attr, None)
        if t:
            try:
                return datetime(*t[:6], tzinfo=timezone.utc)
            except Exception:
                pass
    return datetime.now(timezone.utc)


def fetch_feed(feed_cfg: dict) -> tuple[list[dict], str | None]:
    """Retorna (items, error_or_None)."""
    url = feed_cfg.get("url", "")
    name = feed_cfg.get("name", url)
    cutoff = datetime.now(timezone.utc) - timedelta(hours=WINDOW_HOURS)

    items: list[dict] = []
    try:
        d = feedparser.parse(
            url,
            agent="FarolCentroNorte/1.0 (+https://github.com/amp/farol-centro-norte)",
            request_headers={"Accept-Language": "pt-BR,pt;q=0.9"},
        )
        if d.bozo and not d.entries:
            raise ValueError(f"bozo: {d.bozo_exception}")

        for entry in d.entries:
            pub_dt = _parse_date(entry)
            if pub_dt < cutoff:
                continue

            title = strip_html(entry.get("title", "")).strip()
            link = entry.get("link", "").strip()
            if not title or not link:
                continue

            summary = strip_html(entry.get("summary", ""))[:600]
            source = getattr(d.feed, "title", name)
            full_text = title + " " + summary
            states = detect_states(full_text)

            if should_discard(states, full_text):
                continue

            categories = classify_categories(full_text)
            item_id = hashlib.md5(link.encode()).hexdigest()[:12]

            items.append({
                "id": item_id,
                "title": title,
                "link": link,
                "_url_norm": normalize_url(link),
                "source": source,
                "feed_name": name,
                "description": summary,
                "pub_date": pub_dt.isoformat(),
                "_pub_dt": pub_dt,
                "states": sorted(states),
                "categories": categories,
                "score": 0.0,
            })

        log.info("  %-45s → %d item(s)", name[:45], len(items))
    except Exception as exc:
        log.warning("  FALHOU %-40s : %s", name[:40], exc)
        return [], name

    return items, None


# ── Deduplicação ──────────────────────────────────────────────────────────────

def deduplicate(items: list[dict]) -> list[dict]:
    seen_urls: set[str] = set()
    seen_titles: list[str] = []
    result: list[dict] = []

    for item in sorted(items, key=lambda x: x["score"], reverse=True):
        url = item["_url_norm"]
        title = item["title"]

        if url in seen_urls:
            continue
        if any(title_similarity(title, t) > 0.85 for t in seen_titles):
            continue

        seen_urls.add(url)
        seen_titles.append(title)
        result.append(item)

    return result


# ── Main ──────────────────────────────────────────────────────────────────────

def run() -> tuple[list[dict], list[str]]:
    with open(ROOT / "config" / "feeds.yaml") as f:
        feeds_cfg = yaml.safe_load(f)
    with open(ROOT / "config" / "scoring.yaml") as f:
        scoring = yaml.safe_load(f)

    all_items: list[dict] = []
    failed: list[str] = []

    log.info("Iniciando coleta em %d feeds…", len(feeds_cfg["feeds"]))
    for feed in feeds_cfg["feeds"]:
        items, err = fetch_feed(feed)
        if err:
            failed.append(err)
        else:
            all_items.extend(items)

    log.info("Brutos: %d | Pontuando…", len(all_items))
    for item in all_items:
        item["score"] = score_item(item, scoring)

    unique = deduplicate(all_items)
    log.info("Únicos após dedup: %d", len(unique))

    # Remover campos internos antes de salvar
    for item in unique:
        item.pop("_pub_dt", None)
        item.pop("_url_norm", None)

    unique.sort(key=lambda x: x["score"], reverse=True)

    # Estatísticas
    by_cat: dict[str, int] = defaultdict(int)
    by_state: dict[str, int] = defaultdict(int)
    for item in unique:
        for c in item["categories"]:
            by_cat[c] += 1
        for s in item["states"]:
            by_state[s] += 1

    log.info("\n── Por editoria ─────────────────────────")
    for cat, n in sorted(by_cat.items(), key=lambda x: -x[1]):
        log.info("  %-35s %d", cat, n)

    log.info("\n── Por estado ───────────────────────────")
    for st, n in sorted(by_state.items(), key=lambda x: -x[1]):
        log.info("  %-6s %d", st, n)

    if failed:
        log.warning("\n── Feeds que falharam (%d) ──────────────", len(failed))
        for f in failed:
            log.warning("  - %s", f)

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    output = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "total": len(unique),
        "items": unique,
        "stats": {
            "by_category": dict(by_cat),
            "by_state": dict(by_state),
            "failed_feeds": failed,
        },
    }

    with open(DATA / "news.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    archive = DATA / "archive" / f"{today}.json"
    with open(archive, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    log.info("\nSalvo → data/news.json e data/archive/%s.json", today)
    log.info("Total final: %d notícias", len(unique))

    return unique, failed


if __name__ == "__main__":
    run()
