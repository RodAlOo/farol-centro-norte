"""Testes unitários para scripts/collect.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from collect import (
    detect_states,
    should_discard,
    mentions_other_central,
    classify_categories,
    title_similarity,
    normalize_url,
    deduplicate,
)


# ── detect_states ────────────────────────────────────────────────────────────

class TestDetectStates:
    def test_mato_grosso_por_estado(self):
        s = detect_states("Empresa expande em Mato Grosso")
        assert "MT" in s

    def test_mato_grosso_por_capital(self):
        s = detect_states("Sicredi abre agência em Cuiabá")
        assert "MT" in s

    def test_mato_grosso_por_cidade(self):
        s = detect_states("Colheita de soja em Sinop bate recorde")
        assert "MT" in s

    def test_para_por_capital(self):
        s = detect_states("Evento cultural em Belém atrai turistas")
        assert "PA" in s

    def test_multiplos_estados(self):
        s = detect_states("Cooperativa expande do Pará para Rondônia")
        assert "PA" in s
        assert "RO" in s

    def test_amazonas_zona_franca(self):
        s = detect_states("Zona Franca de Manaus registra crescimento")
        assert "AM" in s

    def test_tocantins_identificado(self):
        s = detect_states("Palmas inaugura novo terminal em Tocantins")
        assert "TO" in s

    def test_sem_estado(self):
        s = detect_states("Relatório global de fintechs 2024")
        assert len(s) == 0

    def test_case_insensitive(self):
        s = detect_states("CUIABÁ recebe investimentos")
        assert "MT" in s

    def test_acento_insensitive(self):
        s = detect_states("Rondonopolis lidera producao de soja")
        assert "MT" in s


# ── should_discard ────────────────────────────────────────────────────────────

class TestShouldDiscard:
    def test_descarta_so_tocantins(self):
        assert should_discard({"TO"}) is True

    def test_mantem_tocantins_com_outro_estado(self):
        # MT + TO → não descarta (a notícia menciona área do Sicredi também)
        assert should_discard({"MT", "TO"}) is False

    def test_mantem_sem_estado(self):
        # Sem estado detectado → não descarta (pode ser notícia nacional)
        assert should_discard(set()) is False

    def test_mantem_mt(self):
        assert should_discard({"MT"}) is False

    def test_mantem_pa_ro(self):
        assert should_discard({"PA", "RO"}) is False

    def test_descarta_sicredi_sul_sem_estado_area(self):
        text = "Sicredi Sul lança novo produto de crédito em Porto Alegre"
        states = detect_states(text)  # RS não está no mapa → set vazio
        assert should_discard(states, text) is True

    def test_mantem_sicredi_sul_com_estado_area(self):
        text = "Sicredi Sul e Sicredi Centro Norte firmam parceria em Cuiabá"
        states = detect_states(text)
        assert should_discard(states, text) is False


class TestMentionsOtherCentral:
    def test_detecta_sicredi_sul(self):
        assert mentions_other_central("Sicredi Sul abre agências no RS") is True

    def test_detecta_sicredi_pioneira(self):
        assert mentions_other_central("Sicredi Pioneira registra crescimento") is True

    def test_nao_detecta_sicredi_generico(self):
        assert mentions_other_central("Sicredi lança produto em Cuiabá") is False

    def test_nao_detecta_sicoob(self):
        assert mentions_other_central("Sicoob expande no Norte") is False


# ── title_similarity ──────────────────────────────────────────────────────────

class TestTitleSimilarity:
    def test_quase_identicos_acima_do_limiar(self):
        a = "Sicredi abre 10 novas agências no Mato Grosso"
        b = "Sicredi abre 10 novas agências no Mato Grosso em 2026"
        assert title_similarity(a, b) > 0.85

    def test_distintos_abaixo_do_limiar(self):
        a = "Sicredi abre agências no Mato Grosso"
        b = "Nubank bate 100 milhões de clientes"
        assert title_similarity(a, b) < 0.5

    def test_identicos(self):
        t = "Cooperativa lança novo produto de crédito"
        assert title_similarity(t, t) == 1.0


# ── normalize_url ─────────────────────────────────────────────────────────────

class TestNormalizeUrl:
    def test_remove_query_string(self):
        a = "https://example.com/news/article?utm_source=google&utm_medium=cpc"
        b = "https://example.com/news/article"
        assert normalize_url(a) == normalize_url(b)

    def test_remove_trailing_slash(self):
        a = "https://example.com/news/"
        b = "https://example.com/news"
        assert normalize_url(a) == normalize_url(b)

    def test_lowercase(self):
        assert normalize_url("https://Example.COM/Page") == "https://example.com/page"


# ── deduplicate ───────────────────────────────────────────────────────────────

class TestDeduplicate:
    def _item(self, title, url_norm, score, states=None):
        return {
            "title": title,
            "_url_norm": url_norm,
            "score": score,
            "states": states or [],
        }

    def test_remove_url_duplicada(self):
        items = [
            self._item("Sicredi abre agência em Cuiabá",        "https://ex.com/a", 50),
            self._item("Sicredi inaugura agência em Cuiabá MT", "https://ex.com/a", 40),  # mesma URL
            self._item("Nubank bate 100 milhões de clientes",   "https://ex.com/b", 30),
        ]
        result = deduplicate(items)
        assert len(result) == 2

    def test_remove_titulo_similar(self):
        items = [
            self._item("Banco Central sobe Selic para 12% ao ano", "https://a.com/1", 60),
            self._item("Banco Central eleva Selic a 12% ao ano",   "https://b.com/2", 55),
            self._item("Nubank anuncia novo produto de crédito",    "https://c.com/3", 40),
        ]
        result = deduplicate(items)
        assert len(result) == 2

    def test_mantém_mais_pontuado(self):
        items = [
            self._item("Sicredi lança produto X", "https://a.com/x", 70),
            self._item("Sicredi lança produto X", "https://b.com/y", 50),
        ]
        result = deduplicate(items)
        assert len(result) == 1
        assert result[0]["score"] == 70

    def test_sem_duplicatas(self):
        items = [
            self._item("Notícia totalmente diferente",  "https://a.com/1", 50),
            self._item("Outra notícia bem distinta",    "https://b.com/2", 40),
            self._item("Uma terceira notícia qualquer", "https://c.com/3", 30),
        ]
        result = deduplicate(items)
        assert len(result) == 3


# ── classify_categories ───────────────────────────────────────────────────────

class TestClassifyCategories:
    def test_cooperativismo(self):
        cats = classify_categories("Sicredi anuncia novas cooperativas no Mato Grosso")
        assert "cooperativismo" in cats

    def test_mercado_financeiro(self):
        cats = classify_categories("Banco Central mantém Selic em alta para controlar inflação")
        assert "mercado_financeiro" in cats

    def test_territorio(self):
        cats = classify_categories("Safra de soja em Mato Grosso bate recorde segundo IMEA")
        assert "territorio_centro_norte" in cats

    def test_comunicacao(self):
        cats = classify_categories("Campanha publicitária do Bradesco vence prêmio no Cannes Lions")
        assert "comunicacao_marketing" in cats

    def test_fallback_geral(self):
        cats = classify_categories("Texto completamente aleatório sem palavra-chave relevante aqui")
        assert "geral" in cats
