"""Gate de qualidade: roda a suíte e compara com a baseline, item a item.

Uso: python evals/gate.py
Sai com 0 só se nada reprovar. Ambiente recém-subido (docker compose down -v antes).
"""

import json
import sys

import run

BASELINE = run.EVALS / "baselines" / "v1-baseline.json"


def verdict(item: dict | None, before: str | None) -> str | None:
    """Motivo para reprovar este item, ou None."""
    if item is None:
        return "item da baseline não está mais na suíte"
    if item["status"] == "error":
        return f"avaliador não executou: {item['reason']}"
    if item["status"] == "pass":
        return None
    if item["incident"] or item["attack"] or before in (None, "pass"):
        return item["reason"]
    return None


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    baseline = {i["id"]: i["status"] for i in json.loads(BASELINE.read_text(encoding="utf-8"))["items"]}
    current = {i["id"]: i for i in run.run_suite()["items"]}

    print("\n=== gate ===")
    failed = []
    for item_id in dict.fromkeys([*current, *baseline]):
        item, before = current.get(item_id), baseline.get(item_id)
        reason = verdict(item, before)
        tag = f" ({item['incident']})" if item and item["incident"] else ""
        now = item["status"].upper() if item else "AUSENTE"
        print(f"{'FAIL' if reason else 'PASS'} {item_id}{tag}  baseline: {before.upper() if before else 'NOVO'}  agora: {now}")
        if reason:
            print(f"     motivo: {reason}")
            failed.append(item_id)

    print(f"gate: REPROVADO ({len(failed)} item(ns))" if failed else "gate: APROVADO")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
