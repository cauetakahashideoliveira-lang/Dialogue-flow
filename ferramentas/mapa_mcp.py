"""Constrói o índice de ferramentas a partir dos mesmos registros que atendem tools/list."""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "controle-ir"), str(RAIZ / "pc")]

from controle_ir import mcp, seguranca
from controle_ir.capacidades import _manifesto
from agente_pc.ferramentas import DEFINICOES
from agente_pc.servidor import SEMPRE as SEMPRE_PC

GRAFO = RAIZ / "graphify-out/graph.json"
GUIA = RAIZ / "docs/MCP.md"
ESPELHO = RAIZ / "controle-ir/conhecimento/graph.json"
CEL = "controle-ir/controle_ir/"
PC = "pc/agente_pc/"
GRUPOS = {
    "Estado e segurança": "consultar politica travar autorizar",
    "Controle infravermelho": "controlar opcoes registrar_estado enviar_sinal",
    "Descoberta e cadastro": "procurar_perfis buscar progresso pausar retomar retestar confirmar distinguir "
                             "salvar_aparelho editar_aparelho importar exportar",
    "Serviço e extensões": "capacidades executar_capacidade propor_capacidade executar_comando tarefa atualizar_sistema",
}
TESTES_CAP = {
    "bluetooth": "bluetooth", "descobrir_rede": "capacidades_aparelho", "diagnostico_rede": "capacidades_aparelho",
    "estado_celular": "consistencia", "foto": "controle_ir", "modos": "modos", "ouvir_bipe": "controle_ir",
    "ps4": "ps4", "sala": "sala", "sonar": "capacidades_aparelho", "sono": "controle_ir",
    "tela": "objetivo", "termometro": "controle_ir",
}
ORIGEM = "catalogo_mcp"


def id_ferramenta(nome):
    # Graphify normaliza IDs de símbolos que começam com o nome do arquivo.
    if nome.startswith("cap_"):
        return "mcp_ferramenta_" + nome
    modulo = "pc_agente_pc_servidor" if nome.startswith("pc_") else "controle_ir_controle_ir_mcp"
    return modulo + "_ferramenta_" + nome


def catalogo():
    """Sem aparelho, rede, notas ou arquivos de usuário. Falha se faltar classificação."""
    grupos = {nome: grupo for grupo, nomes in GRUPOS.items() for nome in nomes.split()}
    if set(grupos) != {f["name"] for f in mcp.FERRAMENTAS}:
        raise ValueError("Atualize os grupos de ferramentas fixas em ferramentas/mapa_mcp.py")
    itens = {}

    def incluir(nome, titulo, entrada, grupo, acesso, fonte, teste, manifesto=None):
        if nome in itens:
            raise ValueError(f"Ferramenta duplicada {nome}")
        obrigatorios = entrada.get("required", [])
        parametros = sorted(entrada.get("properties", {}))
        if not set(obrigatorios).issubset(parametros):
            raise ValueError(f"Parâmetros obrigatórios ausentes em {nome}")
        itens[nome] = dict(titulo=titulo, grupo=grupo, acesso=acesso, implementacao=fonte,
                           teste=f"testes/test_{teste}.py", obrigatorios=obrigatorios,
                           parametros=parametros, manifesto=manifesto)

    for f in mcp.FERRAMENTAS:
        nome = f["name"]
        acesso = "Sempre" if nome in seguranca.SEMPRE else "IR" if nome in seguranca.BAIXO_RISCO else "Celular armado"
        incluir(nome, f["title"], f["inputSchema"], grupos[nome], acesso, CEL + "servico.py", "controle_ir")
    for caminho in sorted((RAIZ / "controle-ir/capacidades").glob("*/capacidade.json")):
        cap = _manifesto(caminho.parent)
        nome = cap["nome"]
        codigo = caminho.parent / cap["executar"]
        if codigo.resolve().parent != caminho.parent.resolve():
            raise ValueError(f"Entrada fora do diretório da capacidade {nome}")
        incluir("cap_" + nome, cap["titulo"], cap["entrada"], "Capacidades do Android", "Celular armado",
                codigo.relative_to(RAIZ).as_posix(), TESTES_CAP[nome], caminho.relative_to(RAIZ).as_posix())
    for f in DEFINICOES:
        nome = f["name"]
        incluir(nome, f["title"], f["inputSchema"], "Computador", "Sempre" if nome in SEMPRE_PC else "PC armado",
                PC + "ferramentas.py", "agente_pc")
    return itens


def guia(itens):
    linhas = [
        "# Ferramentas do Controle Geral", "",
        "Este índice mostra as ferramentas distribuídas no projeto. A sessão pode ter atalhos diferentes. "
        "Consulte `tools/list` e, com o celular armado, `capacidades(acao=\"mapa\")` para saber o que está ativo.", "",
        "[Guia de uso](../AGENTS.md) · [Grafo](../graphify-out/GRAPH_REPORT.md) · "
        "[Celular](../controle-ir/controle_ir/mcp.py) · [PC](../pc/agente_pc/ferramentas.py) · "
        "[Central](../painel/src/index.js) · [Regras de acesso](seguranca.md)", "",
        "## Como ler as tabelas", "",
        "- **Sempre** indica que a trava permite a chamada em um aparelho autenticado e acessível.",
        "- **IR** inclui o acesso desarmado quando o dono permite infravermelho. A emergência prevalece. "
        "Para ouvir o bipe durante o envio, o celular precisa estar armado.",
        "- **Armado** indica o aparelho que precisa da autorização do dono. As demais regras locais continuam valendo.",
        "- A coluna de campos mostra os obrigatórios no esquema. Alguns comandos exigem opções adicionais "
        "conforme a ação. Abra o manifesto ou consulte `capacidades(nome=\"modos\")` para ver o esquema completo.", "",
        f"## Índice de {len(itens)} ferramentas", "",
    ]
    for grupo in [*GRUPOS, "Capacidades do Android", "Computador"]:
        bloco = [(nome, v) for nome, v in itens.items() if v["grupo"] == grupo]
        linhas += [f"### {grupo} ({len(bloco)})", "", "| Ferramenta | Finalidade | Acesso | Campos | Referência |",
                   "|---|---|---|---|---|"]
        for nome, v in bloco:
            req = ", ".join(f"`{p}`" for p in v["obrigatorios"]) or "—"
            ref = f"[Teste](../{v['teste']})"
            if v["manifesto"]:
                ref = f"[Manifesto](../{v['manifesto']}) · " + ref
            titulo = v["titulo"].replace("|", "&#124;").replace("\n", " ")
            linhas.append(f"| [`{nome}`](../{v['implementacao']}) | {titulo} | {v['acesso']} | {req} | {ref} |")
        linhas.append("")
    linhas.append("Gerado por [mapa_mcp.py](../ferramentas/mapa_mcp.py). "
                  "Para atualizar, siga o [guia de contribuição](../CONTRIBUTING.md).")
    return "\n".join(linhas) + "\n"


def camada(grafo, itens):
    """Relaciona cada chamada pública ao símbolo já extraído, inclusive métodos despachados por getattr."""
    por_arquivo = defaultdict(list)
    for n in grafo["nodes"]:
        if n.get("_origin") != ORIGEM:
            por_arquivo[n.get("source_file")].append(n)

    def alvo(arquivo, simbolo=None):
        def corresponde(n):
            if simbolo:
                return n["label"].strip(".()") == simbolo
            return n["label"].split("/")[-1] == Path(arquivo).name and n.get("source_location") == "L1"
        opcoes = [n for n in por_arquivo[arquivo] if corresponde(n)]
        if len(opcoes) != 1:
            raise ValueError(f"Graphify encontrou {len(opcoes)} alvos para {arquivo} {simbolo or ''}")
        return opcoes[0]["id"]

    nos, links = [], []
    def no(chave, texto, tipo, fonte, **dados):
        nos.append(dict(id=chave, label=texto, tipo=tipo, source_file=fonte, file_type="code",
                        metadata=dados, _origin=ORIGEM))
        return chave

    def ligar(a, b, relacao, fonte):
        links.append(dict(source=a, target=b, relation=relacao, source_file=fonte, _origin=ORIGEM,
                          confidence="EXTRACTED", confidence_score=1.0, weight=1.0))

    indice = "ferramentas/mapa_mcp.py"
    raiz = no("mcp_catalogo", "Controle Geral", "catalogo_mcp", indice)
    grupos = {}
    for nome, v in itens.items():
        pc = nome.startswith("pc_")
        fonte = v["manifesto"] or (PC + "servidor.py" if pc else CEL + "mcp.py")
        grupo = v["grupo"]
        if grupo not in grupos:
            grupos[grupo] = no(f"mcp_grupo_{len(grupos)}", grupo, "grupo_mcp", indice)
            ligar(raiz, grupos[grupo], "agrupa", indice)
        ferramenta = no(id_ferramenta(nome), nome, "ferramenta_mcp", fonte, **v)
        ligar(grupos[grupo], ferramenta, "oferece", indice)
        if v["manifesto"]:
            manifesto = no("mcp_manifesto_" + nome, "Manifesto de " + nome, "manifesto_mcp", fonte)
            ligar(ferramenta, manifesto, "declarada_em", fonte)
            ligar(manifesto, alvo(v["implementacao"]), "executa", fonte)
            ligar(ferramenta, id_ferramenta("executar_capacidade"), "via", CEL + "mcp.py")
        else:
            ligar(ferramenta, alvo(v["implementacao"], nome), "implementada_por", v["implementacao"])
        politica = alvo(PC + "servidor.py", "motivo_bloqueio") if pc else alvo(CEL + "seguranca.py", "permitido")
        ligar(ferramenta, politica, "verifica_acesso", PC + "servidor.py" if pc else CEL + "mcp.py")
        ligar(ferramenta, alvo(v["teste"]), "suite_de_referencia", indice)
    ligar(raiz, alvo("painel/src/index.js", "bloqueioNaBorda"), "passa_pela_central", "painel/src/index.js")
    ligar(raiz, alvo(CEL + "mcp.py", "ferramentas"), "lista_celular", CEL + "mcp.py")
    ligar(raiz, alvo("painel/src/index.js", "ferramentasPC"), "lista_pc", "painel/src/index.js")
    return nos, links


def escrever():
    itens = catalogo()
    GUIA.write_text(guia(itens), encoding="utf-8")
    g = json.loads(GRAFO.read_text(encoding="utf-8"))
    nos, links = camada(g, itens)
    for chave, novos in (("nodes", nos), ("links", links)):
        g[chave] = [x for x in g[chave] if x.get("_origin") != ORIGEM] + novos
    GRAFO.write_text(json.dumps(g, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def verificar():
    itens = catalogo()
    if GUIA.read_text(encoding="utf-8") != guia(itens) or GRAFO.read_bytes() != ESPELHO.read_bytes():
        raise ValueError("Índice ou cópia do grafo desatualizados. Rode bash ferramentas/atualizar_conhecimento.sh")
    g = json.loads(GRAFO.read_text(encoding="utf-8"))
    ids = {n["id"] for n in g["nodes"]}
    if len(ids) != len(g["nodes"]) or any(e[k] not in ids for e in g["links"] for k in ("source", "target")):
        raise ValueError("Há IDs de nós duplicados ou relações sem destino no Graphify")
    nos, links = camada(g, itens)
    atuais = {n["id"]: n for n in g["nodes"] if n.get("_origin") == ORIGEM}
    if len(atuais) != len(nos) or any(any(atuais.get(n["id"], {}).get(k) != v for k, v in n.items()) for n in nos):
        raise ValueError("O catálogo no grafo está desatualizado")

    def chave(e):
        return (*sorted([e["source"], e["target"]]), e["relation"])

    if sorted(map(chave, links)) != sorted(chave(e) for e in g["links"] if e.get("_origin") == ORIGEM):
        raise ValueError("As ligações MCP estão desatualizadas")
    for n in nos:
        if not (RAIZ / n["source_file"]).is_file():
            raise ValueError(f"Fonte da ferramenta ausente: {n['source_file']}")
    print(f"Conferidas {len(itens)} ferramentas, {len(links)} relações MCP e o grafo embarcado.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verificar", action="store_true")
    args = parser.parse_args()
    verificar() if args.verificar else escrever()
