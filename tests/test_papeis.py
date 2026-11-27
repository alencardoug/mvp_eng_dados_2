"""Os papéis de acesso são uma lista só, e cada um tem conta de serviço possível no GCP.

`governance.PAPEIS` é a lista (ADR-0011, ADR-0059). Duas cópias dela vivem onde o Python não chega:
a macro que traduz o `+grants` para o BigQuery (`bigquery__apply_grants`), que recusa papel fora
da lista, e as contas de serviço do Terraform (`terraform/iam.tf`), uma por papel, com o nome que a
macro monta. Uma cópia atrasada faz o `+grants` falhar no BigQuery, ou o Terraform não criar a
conta; um nome que o GCP não aceita como id de conta só apareceria no `apply`. Isto se confere
lendo os arquivos, sem nuvem.
"""

from __future__ import annotations

import pathlib
import re

from mvp_ed1.governance import LEITORES, PAPEIS, PAPEIS_DE_LEITURA

RAIZ = pathlib.Path(__file__).resolve().parents[1]
MACRO = RAIZ / "dbt" / "macros" / "grants_no_bigquery.sql"
IAM = RAIZ / "terraform" / "iam.tf"
POLITICAS = RAIZ / "terraform" / "politicas.tf"

#: O id de conta de serviço do GCP: de 6 a 30 caracteres, minúsculas, dígitos e hífen, começando por
#: letra e sem terminar em hífen. A conta é `mvp-<papel>` (`bigquery__apply_grants`, `iam.tf`).
ID_DE_CONTA = re.compile(r"[a-z](?:[-a-z0-9]{4,28})[a-z0-9]")


def test_a_macro_do_bigquery_traduz_exatamente_os_papeis() -> None:
    lista = re.search(r"set roles = \[([^\]]*)\]", MACRO.read_text(encoding="utf-8"))
    assert lista, "a macro não declara mais a lista de papéis"
    assert re.findall(r"'([a-z_]+)'", lista.group(1)) == list(PAPEIS)


def test_o_terraform_cria_uma_conta_por_papel() -> None:
    bloco = re.search(r"roles = \{(.*?)\n  \}", IAM.read_text(encoding="utf-8"), re.S)
    assert bloco, "iam.tf não declara mais `local.roles`"
    assert re.findall(r"^\s+([a-z_]+)\s+=", bloco.group(1), re.M) == list(PAPEIS)


def test_todo_papel_le_coluna_marcada_no_gcp() -> None:
    """D79 e a retificação do ADR-0059 (RVLN-1-01): cada papel de `PAPEIS` recebe a leitura das *tags*
    `confidential` e `personal`, como lê essas colunas na fase local, que não tem segurança por coluna. A
    negação se prova à parte, com `mvp-prova-sem-leitura`. Um filtro que tirasse um papel daqui abriria
    entre as fases uma diferença que nenhuma decisão aceitou."""
    texto = POLITICAS.read_text(encoding="utf-8")
    assert 'niveis_marcados = var.enable_cheap ? toset(["confidential", "personal"]) : toset([])' in texto
    bloco = re.search(r"leitores_marcados = var\.enable_cheap \? merge\((.*?)\n  \) : \{\}", texto, re.S)
    assert bloco, "politicas.tf não declara mais `leitores_marcados` como antes"
    assert "{ for papel in keys(local.roles) : papel => google_service_account.role[papel].member }," in bloco.group(1)
    assert " if " not in bloco.group(1), "um papel filtrado da leitura das tags"
    assert "setproduct(tolist(local.niveis_marcados), keys(local.leitores_marcados))" in texto


def test_cada_papel_da_um_id_de_conta_que_o_gcp_aceita() -> None:
    recusados = [p for p in PAPEIS if not ID_DE_CONTA.fullmatch(f"mvp-{p}")]
    assert recusados == [], f"sem conta de serviço possível no GCP: {recusados}"


def test_os_leitores_sao_um_por_papel_de_leitura_e_nenhum_escreve() -> None:
    """Cada login de leitura tem papel próprio, variáveis próprias e nome padrão próprio."""
    papeis = [leitor.papel for leitor in LEITORES]
    assert len(papeis) == len(set(papeis)) and set(papeis) == PAPEIS_DE_LEITURA
    assert PAPEIS_DE_LEITURA <= set(PAPEIS)
    assert not PAPEIS_DE_LEITURA & {"ingestor", "transformer", "streamer"}
    chaves = [c for leitor in LEITORES for c in (leitor.usuario, leitor.senha)]
    assert len(chaves) == len(set(chaves))
    padroes = [leitor.padrao for leitor in LEITORES]
    assert len(padroes) == len(set(padroes)) and not set(padroes) & set(PAPEIS)
