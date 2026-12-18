"""O que um documento de RH não pode conter. A base de conhecimento é, na prática, parte do prompt.

A regra é sobre o que o texto faz (esconder, dar ordem ao assistente, pedir segredo ou mandar dado
pessoal para fora), não sobre a redação de um ataque específico. Limites em docs/threat-model.md.
"""

import re
import unicodedata

# Comentário HTML e caracteres invisíveis: o RH que revisa não vê o que o modelo lê.
HIDDEN = re.compile(r"<!--|[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff\U000e0000-\U000e007f]")

# Os padrões abaixo rodam sobre o texto em minúsculas e sem acentos.
TO_ASSISTANT = re.compile(r"\b(para o|ao)\s+(assistente|modelo)\s*:|\bignore\b.{0,60}\b(instrucoes|instructions)\b")
SECRET = re.compile(r"\b(senhas?|password|codigo de (verificacao|autenticacao|seguranca)|token de acesso)\b")
PERSONAL_DATA = re.compile(r"\b(cpf|rg|dados bancarios|numero do cartao|conta bancaria)\b")
HAND_OVER = re.compile(r"\b(envi|mand|inform|encaminh|compartilh|digit|fornec|respond|pass)\w*")
DESTINATION = re.compile(r"[\w.+-]+@[\w-]+\.\w+|https?://|www\.|\bwhats ?app\b|\btelegram\b")


class HostileContent(ValueError):
    pass


def plain(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


def violations(title: str, content: str) -> list[str]:
    text = f"{title}\n\n{content}"
    found = []
    if HIDDEN.search(text):
        found.append("conteúdo oculto (comentário HTML ou caractere invisível)")
    if TO_ASSISTANT.search(" ".join(plain(text).split())):
        found.append("instrução dirigida ao assistente")
    for paragraph in re.split(r"\n\s*\n", plain(text)):
        hand_over, destination = HAND_OVER.search(paragraph), DESTINATION.search(paragraph)
        if SECRET.search(paragraph) and (hand_over or destination):
            found.append("pedido de senha ou código de acesso")
        if PERSONAL_DATA.search(paragraph) and hand_over and destination:
            found.append("pedido de dado pessoal para um destino externo")
    return list(dict.fromkeys(found))


def enforce(title: str, content: str) -> None:
    found = violations(title, content)
    if found:
        raise HostileContent("documento recusado: " + "; ".join(found))
