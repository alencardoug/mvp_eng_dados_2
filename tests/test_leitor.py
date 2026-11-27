"""Os logins de leitura sem banco: o que o `.env` pode declarar, o verificador da senha e o SQL emitido.

A prova de acesso — conexão de verdade com cada login, lê o que o papel dele lê,
não escreve, não escala — está em `tests/test_acesso.py`; aqui fica o que se
confere sem nada de pé.
"""

from __future__ import annotations

import base64
import hashlib
import hmac

import pytest

from mvp_ed1 import governance as g

SENHA = "A" * 12 + "b" * 12 + "0" * 8
OUTRA = "C" * 12 + "d" * 12 + "1" * 8
BI, NL_SQL = g.LEITORES


def test_sem_as_chaves_nao_ha_login() -> None:
    assert g.leitores_do_ambiente({}) == []


def test_cada_par_de_chaves_da_o_login_do_proprio_papel() -> None:
    so_o_bi = {BI.usuario: "consumption_reader", BI.senha: SENHA}
    assert g.leitores_do_ambiente(so_o_bi) == [("consumption_reader", SENHA, "analyst")]
    so_o_nl_sql = {NL_SQL.usuario: "nl_sql_reader", NL_SQL.senha: OUTRA}
    assert g.leitores_do_ambiente(so_o_nl_sql) == [("nl_sql_reader", OUTRA, "explorer")]
    assert g.leitores_do_ambiente(so_o_bi | so_o_nl_sql) == [
        ("consumption_reader", SENHA, "analyst"), ("nl_sql_reader", OUTRA, "explorer")]


@pytest.mark.parametrize("declaracao", g.LEITORES, ids=lambda d: d.papel)
@pytest.mark.parametrize(
    "valores",
    [
        ("leitor", None),
        (None, SENHA),
        ("analyst", SENHA),
        ("explorer", SENHA),
        ("mvp_warehouse", SENHA),
        ("Leitor; drop role x", SENHA),
        ("leitor", "curta123"),
        ("leitor", "x' or '1" + "a" * 30),
        ("reader\n", SENHA),           # RVL2-02: `$` aceitava
        ("leitor", SENHA + "\n"),
    ],
    ids=["so-usuario", "so-senha", "papel", "outro-papel", "superusuario", "nome-estranho", "senha-curta",
         "senha-com-aspas", "nome-com-quebra", "senha-com-quebra"],
)
def test_declaracao_incompleta_ou_perigosa_e_recusada(declaracao, valores) -> None:
    usuario, senha = valores
    ambiente = {"WAREHOUSE_DB_USER": "mvp_warehouse"}
    ambiente |= {declaracao.usuario: usuario} if usuario is not None else {}
    ambiente |= {declaracao.senha: senha} if senha is not None else {}
    with pytest.raises(RuntimeError):
        g.leitores_do_ambiente(ambiente)


def test_o_mesmo_login_em_dois_leitores_e_recusado() -> None:
    """Cada `_garantir_leitor` tira do login o papel que não é o dele: os dois se desfariam um ao outro."""
    ambiente = {BI.usuario: "leitor", BI.senha: SENHA, NL_SQL.usuario: "leitor", NL_SQL.senha: OUTRA}
    with pytest.raises(RuntimeError, match="repete o login"):
        g.leitores_do_ambiente(ambiente)


def test_o_verificador_e_o_scram_da_senha_e_nao_a_contem() -> None:
    """Recalculado à parte (RFC 5802): a chave guardada confere com a senha e o sal do próprio verificador."""
    verificador = g._verificador_scram(SENHA)
    assert SENHA not in verificador
    metodo, resto = verificador.split("$", 1)
    iteracoes_e_sal, chaves = resto.split("$")
    iteracoes, sal = iteracoes_e_sal.split(":")
    guardada, servidor = chaves.split(":")
    assert metodo == "SCRAM-SHA-256" and int(iteracoes) == 4096
    salgada = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), base64.b64decode(sal), int(iteracoes))
    cliente = hmac.new(salgada, b"Client Key", hashlib.sha256).digest()
    assert base64.b64decode(guardada) == hashlib.sha256(cliente).digest()
    assert base64.b64decode(servidor) == hmac.new(salgada, b"Server Key", hashlib.sha256).digest()
    assert g._verificador_scram(SENHA) != verificador, "o sal é novo a cada chamada"


def test_as_funcoes_fechadas_a_public_sao_as_que_escrevem_ou_tomam_lock() -> None:
    """RVL2-01: criar e escrever *large object*, e tomar *advisory lock* — nunca ler nem soltar.

    RVL2-2-01: e gravar mensagem no WAL."""
    fechadas = set(g.FECHADAS_A_PUBLIC)
    assert {"lo_create", "lo_creat", "lo_from_bytea", "lowrite", "lo_put", "lo_unlink"} <= fechadas
    assert {"pg_advisory_lock", "pg_try_advisory_lock", "pg_advisory_xact_lock"} <= fechadas
    assert "pg_logical_emit_message" in fechadas
    assert not {n for n in fechadas if "unlock" in n or n in ("lo_get", "loread", "lo_close")}
    assert len(fechadas) == len(g.FECHADAS_A_PUBLIC)


class _Dublê:
    """Responde ao que se pergunta do catálogo com um nome que fecharia o identificador."""

    PERIGOSO = 'x" from consumption_reader; alter role analyst superuser; --'

    def __init__(self) -> None:
        self.emitidos: list[str] = []

    def execute(self, sql, p=None):
        self.emitidos.append(str(sql))
        return self

    def exec_driver_sql(self, sql):
        self.emitidos.append("<alter role com o verificador>")

    def scalars(self):
        return self

    def all(self):
        return [self.PERIGOSO, *g.FECHADAS_A_PUBLIC]

    def scalar_one(self):
        return self.PERIGOSO


@pytest.mark.parametrize("declaracao", g.LEITORES, ids=lambda d: d.papel)
def test_nada_do_catalogo_entra_em_texto_python(declaracao) -> None:
    """RVL2-02: os papéis de que o login é membro, os membros do papel dele e o nome do banco se compõem
    no servidor. O SQL emitido não contém o nome perigoso, porque ninguém o pergunta em Python."""
    dublê = _Dublê()
    g._garantir_leitor(dublê, declaracao.padrao, SENHA, declaracao.papel)
    g._fechar_a_public(dublê)
    assert not [s for s in dublê.emitidos if _Dublê.PERIGOSO in s or "alter role analyst" in s]
    assert any("format('revoke %I from %I', r.rolname," in s for s in dublê.emitidos), "papel a mais do login"
    assert any(f"format('revoke %I from %I', '{declaracao.papel}', r.rolname)" in s for s in dublê.emitidos), \
        "membro a mais do papel"
    assert any(f"grant {declaracao.papel} to {declaracao.padrao}" in s for s in dublê.emitidos)
    assert any("format('revoke temporary on database %I from public', current_database())" in s
               for s in dublê.emitidos)


@pytest.mark.parametrize("papel", ["transformer", "ingestor", "streamer", "auditor", "public"])
def test_papel_que_nao_e_de_leitura_e_recusado_antes_de_qualquer_comando(papel) -> None:
    dublê = _Dublê()
    with pytest.raises(RuntimeError, match="não é de leitura"):
        g._garantir_leitor(dublê, "leitor", SENHA, papel)
    assert dublê.emitidos == []
