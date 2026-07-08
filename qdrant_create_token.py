import argparse
import os
import sys
import time

import jwt
from dotenv import load_dotenv

load_dotenv()


def prompt_text(message: str, *, default: str | None = None) -> str:
    suffix = f" [{default}]" if default else ""
    while True:
        value = input(f"{message}{suffix}: ").strip()
        if value:
            return value
        if default is not None:
            return default
        print("Valor obrigatorio.")


def prompt_choice(message: str, choices: list[str], *, default: str) -> str:
    options = "/".join(choices)
    while True:
        value = input(f"{message} ({options}) [{default}]: ").strip().lower()
        if not value:
            return default
        if value in choices:
            return value
        print(f"Opcao invalida. Use uma destas: {options}.")


def prompt_int(message: str, *, default: int) -> int:
    while True:
        value = input(f"{message} [ex: {default}]: ").strip()
        if not value:
            return default
        try:
            return int(value)
        except ValueError:
            print("Informe um numero inteiro.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera um JWT do Qdrant."
    )
    parser.add_argument(
        "--collection",
        help="Collection que o token pode acessar.",
    )
    parser.add_argument(
        "--access",
        choices=["r", "rw"],
        help="Nivel de acesso na collection.",
    )
    parser.add_argument(
        "--expires-in-days",
        type=int,
        help="Validade do token em dias.",
    )
    parser.add_argument(
        "--api-key",
        default=os.getenv("QDRANT__SERVICE__API_KEY"),
        help="API key base do Qdrant. Se omitida, usa QDRANT__SERVICE__API_KEY do ambiente.",
    )
    return parser.parse_args()


def fill_missing_args(args: argparse.Namespace) -> argparse.Namespace:
    if args.collection is None:
        print("Collection para acesso do token.")
        args.collection = prompt_text(
            "Informe a collection",
        )

    if args.access is None:
        print("Nivel de acesso permitido na collection.")
        args.access = prompt_choice(
            "Escolha o acesso",
            ["r", "rw"],
            default="r",
        )

    if args.expires_in_days is None:
        print("Validade do token em dias.")
        args.expires_in_days = prompt_int(
            "Informe a expiracao em dias",
            default=7,
        )

    if args.api_key is None:
        env_key = os.getenv("QDRANT__SERVICE__API_KEY")
        print("API key base do servidor Qdrant usada para assinar o JWT.")
        if env_key:
            print("Opcao disponivel: pressionar Enter para usar QDRANT__SERVICE__API_KEY do ambiente.")
        args.api_key = prompt_text(
            "Informe a API key base",
            default=env_key,
        )

    return args


def build_payload(
    collection: str,
    access: str,
    expires_in_days: int,
) -> dict:
    return {
        "exp": int(time.time()) + expires_in_days * 24 * 60 * 60,
        "access": [
            {
                "collection": collection,
                "access": access,
            }
        ],
    }


def main() -> int:
    args = fill_missing_args(parse_args())

    if not args.api_key:
        print(
            "Erro: informe --api-key ou defina QDRANT__SERVICE__API_KEY no ambiente.",
            file=sys.stderr,
        )
        return 1

    payload = build_payload(
        collection=args.collection,
        access=args.access,
        expires_in_days=args.expires_in_days,
    )

    if hasattr(jwt, "encode"):
        token = jwt.encode(payload, args.api_key, algorithm="HS256")
    elif hasattr(jwt, "JWT") and hasattr(jwt, "jwk"):
        signer = jwt.jwk.OctetJWK(args.api_key.encode("utf-8"))
        token = jwt.JWT().encode(payload, signer, alg="HS256")
    else:
        print(
            "Erro: biblioteca JWT instalada nao suporta encode no formato esperado.",
            file=sys.stderr,
        )
        return 1

    print(token)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
