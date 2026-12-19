"""Próxima etapa do protocolo de projetos gratuitos. Somente metadados, sem rede ou persistência."""
import json
import sys

BOOLEANOS = {"projeto_autorizado", "necessario", "gratuito_confirmado", "exige_cartao",
             "cobranca_possivel", "impedimento", "canal_protegido"}
ETAPAS = {
    "incerto": "consultar_estado",
    "sem_conta": "cadastrar",
    "conta_ativa": "preparar_recurso",
    "sem_chave": "criar_e_guardar",
    "chave_existente": "vincular",
    "configurado": "testar",
    "testado": "entregar",
}


def decidir(dados):
    """Recomenda uma etapa. A comprovação dos fatos cabe ao operador antes de cada chamada."""
    if type(dados) is not dict or any(type(dados.get(k)) is not bool for k in BOOLEANOS):
        return "pausar"
    estado = dados.get("estado")
    if type(estado) is not str:
        return "pausar"
    campos = BOOLEANOS | {"estado"}
    if estado == "aguarda_email":
        campos.add("email")
    if dados.keys() != campos or not dados["projeto_autorizado"] or dados["impedimento"]:
        return "pausar"
    if not dados["necessario"]:
        return "dispensar"
    if (not dados["gratuito_confirmado"] or dados["exige_cartao"]
            or dados["cobranca_possivel"] or not dados["canal_protegido"]):
        return "pausar"
    if estado == "aguarda_email":
        if dados["email"] == "pendente":
            return "consultar_gmail"
        if dados["email"] == "cadastro_validado":
            return "confirmar_cadastro"
        return "pausar"
    return ETAPAS.get(estado, "pausar")


def sem_duplicatas(pares):
    resultado = dict(pares)
    if len(resultado) != len(pares):
        raise ValueError
    return resultado


if __name__ == "__main__":
    try:
        entrada = sys.stdin.buffer.read(4097)
        acao = ("pausar" if len(entrada) > 4096 else
                decidir(json.loads(entrada, object_pairs_hook=sem_duplicatas)))
    except (ValueError, RecursionError):
        acao = "pausar"
    print(acao)
    sys.exit(2 if acao == "pausar" else 0)
