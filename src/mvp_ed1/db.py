"""Montagem da URL de conexão a partir do ambiente.

A credencial vive só no `.env` (regra inviolável 1 do `CLAUDE.md`): nenhum
arquivo versionado a contém, e nenhum módulo a recebe por argumento. Quem
precisa de conexão pede a URL aqui, e quem esquece de carregar o `.env` recebe
uma mensagem que diz o que fazer — não um `KeyError`.
"""

from __future__ import annotations

import os
from urllib.parse import quote_plus

#: Prefixo das variáveis de cada banco declarado no `.env.example`.
SOURCE = "SOURCE_DB"
LEGACY = "LEGACY_DB"
WAREHOUSE = "WAREHOUSE_DB"

BANCOS = (SOURCE, LEGACY, WAREHOUSE)

_CAMPOS = ("USER", "PASSWORD", "NAME", "PORT")


def database_url(prefix: str = SOURCE) -> str:
    """URL SQLAlchemy do banco indicado, montada do ambiente.

    O `host` tem padrão `localhost` porque o Python roda fora dos contêineres;
    dentro da composição ele é sobrescrito pelo nome do serviço.
    """
    ausentes = [f"{prefix}_{campo}" for campo in _CAMPOS if not os.environ.get(f"{prefix}_{campo}")]
    if ausentes:
        raise RuntimeError(
            "variáveis de ambiente ausentes: " + ", ".join(ausentes) + ". "
            "Use os alvos do Makefile, que carregam o .env antes de executar."
        )
    user = quote_plus(os.environ[f"{prefix}_USER"])
    password = quote_plus(os.environ[f"{prefix}_PASSWORD"])
    host = os.environ.get(f"{prefix}_HOST", "localhost")
    port = os.environ[f"{prefix}_PORT"]
    name = os.environ[f"{prefix}_NAME"]
    return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{name}"


def reader_url(usuario: str = "WAREHOUSE_READER_USER", senha: str = "WAREHOUSE_READER_PASSWORD") -> str:
    """URL de um login só de leitura, no banco e na porta do armazém.

    É a conexão de quem consome de fora, e cada consumidor tem a sua: `usuario` e
    `senha` são as variáveis do `.env` de um dos `governance.LEITORES` — por padrão,
    o dos consumidores das views (`WAREHOUSE_READER_*`), que lê `consumption`. O que
    cada um alcança é a Governança §7. Ausente no `.env`, a mensagem diz o que falta.
    """
    ausentes = [v for v in (usuario, senha) if not os.environ.get(v)]
    if ausentes:
        raise RuntimeError(
            "variáveis de ambiente ausentes: " + ", ".join(ausentes) + ". "
            "Acrescente-as ao .env (ver .env.example) e rode `make dbt-build`, que cria o login."
        )
    base = database_url(WAREHOUSE)
    _, resto = base.split("@", 1)
    return f"postgresql+psycopg://{quote_plus(os.environ[usuario])}:{quote_plus(os.environ[senha])}@{resto}"
