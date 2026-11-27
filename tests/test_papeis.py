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
