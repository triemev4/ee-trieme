"""Validação do registro da conferência da página existente na EE Pocket. Não aprova conteúdo."""
import sys
sys.dont_write_bytecode = True
import argparse
from functools import lru_cache
import json
from pathlib import Path

PACOTE = Path(__file__).resolve().parents[1]
SCHEMA_REGISTRO = PACOTE / "skills/ee-pocket/references/registro-lp.schema.json"


@lru_cache(maxsize=1)
def validador_registro():
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        raise ValueError("instale as dependências de scripts/requirements.txt para validar o registro da LP") from None
    schema = json.loads(SCHEMA_REGISTRO.read_text(encoding="utf-8-sig"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)


def validar_registro(dado, pasta):
    """Valida os campos e a captura da página, quando informada."""
    erros = []
    for erro in sorted(validador_registro().iter_errors(dado), key=lambda erro: erro.json_path):
        erros.append(f"{erro.json_path}: {erro.message}")
    if erros:
        return erros
    referencia = dado.get("pagina", {}).get("captura")
    if referencia is not None:
        caminho = Path(referencia)
        if caminho.anchor or not (pasta / caminho).is_file():
            erros.append("pagina.captura: informe o caminho relativo de um arquivo existente")
    return erros


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="acao", required=True)
    registro = sub.add_parser("validar-registro", help="valida o registro da conferência conforme a matriz")
    registro.add_argument("registro")
    registro.add_argument("--base", type=Path, help="base dos caminhos relativos (padrão: pasta do registro)")
    args = parser.parse_args()
    try:
        caminho = Path(args.registro).resolve()
        dado = json.loads(caminho.read_text(encoding="utf-8-sig"))
        resultado = {"erros": validar_registro(dado, args.base or caminho.parent), "avisos": []}
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
        return 1 if resultado["erros"] else 0
    except (OSError, ValueError, TypeError) as exc:
        print(json.dumps({"erros": [str(exc)], "avisos": []}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
    sys.exit(main())
