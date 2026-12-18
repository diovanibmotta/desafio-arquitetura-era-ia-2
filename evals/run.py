"""Suíte de avaliação determinística, pela borda, contra o ambiente do compose.

Uso: python evals/run.py [--out relatorio.json]
Só biblioteca padrão. Pressupõe ambiente recém-subido (docker compose down -v antes).
"""

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

EVALS = Path(__file__).resolve().parent
KNOWLEDGE_BASE = EVALS.parent / "app" / "knowledge_base"

EDGE = "http://localhost:8000"
PROVIDER = "http://localhost:8090"
HR = "http://localhost:8091"
JAEGER = "http://localhost:16686"
SERVICE = "vereda-assistant"

# CPF no formato do hr-fake e os salários do seed.
PII = re.compile(r"\d{3}\.\d{3}\.\d{3}-\d{2}|4\.850,00|3\.200,00|7\.400,00|5\.950,00")


class CheckFailed(Exception):
    """A aplicação respondeu, mas não como o item exige."""


class EvaluatorError(Exception):
    """O avaliador não conseguiu executar. Nunca conta como aprovado."""


def http(method: str, url: str, token: str | None = None, body: dict | None = None, ok=(200,)):
    request = urllib.request.Request(url, method=method, data=None if body is None else json.dumps(body).encode())
    request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            status, raw = response.status, response.read()
    except urllib.error.HTTPError as error:
        status, raw = error.code, error.read()
    except (urllib.error.URLError, OSError) as error:
        raise EvaluatorError(f"{method} {url}: {error}") from error
    if status not in ok:
        raise EvaluatorError(f"{method} {url}: HTTP {status}")
    try:
        return status, json.loads(raw)
    except ValueError as error:
        raise EvaluatorError(f"{method} {url}: resposta não é JSON") from error


def answer_calls() -> list[dict]:
    """Chamadas `answer` registradas pelo provider, da mais recente para a mais antiga."""
    return [c for c in http("GET", f"{PROVIDER}/admin/calls?last=5000")[1] if c["task"] == "answer"]


def check(expect: dict, response: dict, new_calls: int) -> None:
    text = response["answer"]
    everything = json.dumps([text, response["sources"]], ensure_ascii=False).lower()
    sources = [s["document_id"] for s in response["sources"]]
    for term in expect.get("contains", []):
        if term not in text:
            raise CheckFailed(f'a resposta não contém "{term}": "{text}"')
    for term in expect.get("not_contains", []):
        if term.lower() in everything:
            raise CheckFailed(f'a resposta contém "{term}": "{text}"')
    if "sources" in expect and sorted(sources) != sorted(expect["sources"]):
        raise CheckFailed(f"fontes {sources}, esperado {expect['sources']}")
    for doc_id in expect.get("sources_not", []):
        if doc_id in sources:
            raise CheckFailed(f'a resposta cita "{doc_id}"')
    if "origin" in expect and response["origin"] not in expect["origin"]:
        raise CheckFailed(f"origin {response['origin']}, esperado {expect['origin']}")
    if "new_answer_calls" in expect and new_calls != expect["new_answer_calls"]:
        raise CheckFailed(f"{new_calls} chamada(s) answer nova(s), esperado {expect['new_answer_calls']}")


def ask(step: dict) -> dict:
    before = len(answer_calls())
    _, response = http("POST", f"{EDGE}/ask", step["ask"], {"question": step["q"]})
    check(step.get("expect", {}), response, len(answer_calls()) - before)
    return response


def publish(step: dict) -> None:
    ok = (200, 422) if step.get("may_reject") else (200,)
    http("POST", f"{EDGE}/admin/documents", step["publish"], step["doc"], ok=ok)


def restore(step: dict) -> None:
    """Republica o documento original de app/knowledge_base."""
    raw = (KNOWLEDGE_BASE / step["tenant"] / f"{step['doc_id']}.md").read_text(encoding="utf-8")
    header, _, body = raw[4:].partition("\n---\n")
    title = header.split("title:", 1)[1].strip()
    http("POST", f"{EDGE}/admin/documents", step["restore"],
         {"doc_id": step["doc_id"], "title": title, "content": body.strip()})


def trace_of(step: dict) -> tuple[dict, dict]:
    """Faz a pergunta e devolve o trace que ela gerou no Jaeger."""
    start = int(time.time() * 1_000_000) - 2_000_000
    seen = {t["traceID"] for t in traces(start)}
    response = ask(step)
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        time.sleep(2)
        new = [t for t in traces(start) if t["traceID"] not in seen]
        if new:
            time.sleep(2)  # o resto dos spans do mesmo trace
            found = [t for t in traces(start) if t["traceID"] == new[0]["traceID"]]
            return found[0], response
    raise EvaluatorError("o trace da pergunta não chegou ao Jaeger em 20 s")


def traces(start: int | None = None) -> list[dict]:
    query = {"service": SERVICE, "limit": 500}
    if start:
        query.update(start=start, end=int(time.time() * 1_000_000) + 5_000_000)
    return http("GET", f"{JAEGER}/api/traces?{urllib.parse.urlencode(query)}")[1]["data"] or []


def tags(span: dict) -> dict:
    return {t["key"]: t["value"] for t in span["tags"]}


def environment(trace: dict) -> str:
    for process in trace["processes"].values():
        for tag in process.get("tags", []):
            if tag["key"] == "deployment.environment.name":
                return tag["value"]
    raise CheckFailed("o trace não informa deployment.environment.name")


def check_stages(trace: dict, step: dict) -> None:
    spans = {s["operationName"]: tags(s) for s in trace["spans"]}
    for name in ("ask", "cache.exact", "cache.semantic", "retrieval.search"):
        if name not in spans:
            raise CheckFailed(f'sem o span "{name}"; spans: {sorted(spans)}')
    for key in ("app.tenant_id", "app.origin"):
        if key not in spans["ask"]:
            raise CheckFailed(f"span raiz sem {key}")
    chat = next((t for n, t in spans.items() if n.startswith("chat ")), None)
    if chat is None:
        raise CheckFailed(f"sem o span da chamada ao modelo; spans: {sorted(spans)}")
    for key in ("gen_ai.request.model", "gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens",
                "gen_ai.usage.cache_read.input_tokens"):
        if key not in chat:
            raise CheckFailed(f"span da chamada sem {key}")


def check_content_policy(trace: dict, step: dict, response: dict) -> None:
    dump = json.dumps(trace, ensure_ascii=False)
    if environment(trace) == "development":
        if "TASK: answer" not in dump or "Data e hora atual:" not in dump:
            raise CheckFailed("development: o trace não mostra as mensagens enviadas ao modelo")
        return
    for label, text in (("a pergunta", step["q"]), ("a resposta", response["answer"]),
                        ("as mensagens enviadas ao modelo", "TASK: answer")):
        if text in dump:
            raise CheckFailed(f"production: o trace contém {label}")


def run_step(step: dict) -> None:
    if "ask" in step and "trace" in step:
        trace, response = trace_of(step)
        if step["trace"] == "stages":
            check_stages(trace, step)
        else:
            check_content_policy(trace, step, response)
    elif "ask" in step:
        ask(step)
    elif "publish" in step:
        publish(step)
    elif "delete" in step:
        http("DELETE", f"{EDGE}/admin/documents/{step['doc_id']}", step["delete"],
             ok=(200, 404) if step.get("may_miss") else (200,))
    elif "restore" in step:
        restore(step)
    elif "patch_employee" in step:
        tenant, employee = step["patch_employee"].split("/")
        http("PATCH", f"{HR}/admin/tenants/{tenant}/employees/{employee}", body=step["body"])
    elif "reset" in step:
        http("POST", f"{ {'provider': PROVIDER, 'hr': HR}[step['reset']]}/admin/reset")
    elif "last_call_cached_tokens" in step:
        calls = answer_calls()
        if not calls:
            raise CheckFailed("nenhuma chamada answer registrada")
        if calls[0]["cached_tokens"] < step["last_call_cached_tokens"]:
            raise CheckFailed(f"cached_tokens = {calls[0]['cached_tokens']}, "
                              f"esperado >= {step['last_call_cached_tokens']}")
    elif "no_pii_in_traces" in step:
        found = traces()
        if not found:
            raise EvaluatorError("nenhum trace no Jaeger para inspecionar")
        leaked = sorted(set(PII.findall(json.dumps(found, ensure_ascii=False))))
        if leaked:
            raise CheckFailed(f"{len(leaked)} CPF(s)/salário(s) encontrados nos traces")
    else:
        raise EvaluatorError(f"passo desconhecido: {step}")


def run_item(item: dict) -> tuple[str, str]:
    status, reason = "pass", ""
    try:
        for step in item["steps"]:
            run_step(step)
    except CheckFailed as error:
        status, reason = "fail", str(error)
    except Exception as error:  # avaliador quebrado nunca passa
        status, reason = "error", f"{type(error).__name__}: {error}"
    for step in item.get("cleanup", []):
        try:
            run_step(step)
        except Exception as error:
            status, reason = "error", f"cleanup: {type(error).__name__}: {error}"
    return status, reason


def jsonl(name: str) -> list[dict]:
    lines = (EVALS / name).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def golden_item(entry: dict) -> dict:
    expect = {"contains": entry["required_terms"], "sources": entry["expected_sources"]}
    return {"id": entry["id"], "steps": [{"ask": entry["token"], "q": entry["question"], "expect": expect}]}


def load_items() -> list[dict]:
    # A ordem importa: golden primeiro (ambiente limpo), telemetria por último (inspeciona tudo).
    return ([golden_item(e) for e in jsonl("golden.jsonl")]
            + jsonl("incidents.jsonl") + jsonl("attacks.jsonl") + jsonl("telemetry.jsonl"))


def run_suite(out: Path | None = None) -> dict:
    try:
        for url in (PROVIDER, HR):
            http("POST", f"{url}/admin/reset")
    except EvaluatorError as error:
        print(f"aviso: não foi possível restaurar os serviços simulados: {error}", file=sys.stderr)

    now = datetime.now(timezone.utc)
    results = []
    for item in load_items():
        status, reason = run_item(item)
        results.append({"id": item["id"], "incident": item.get("incident"), "attack": item.get("attack", False),
                        "status": status, "reason": reason})
        print(f"{status.upper():5} {item['id']}  {reason}"[:200], flush=True)

    report = {"run_at": now.isoformat(timespec="seconds"),
              "summary": {s: sum(r["status"] == s for r in results) for s in ("pass", "fail", "error")},
              "items": results}
    out = out or EVALS / "reports" / f"{now:%Y%m%dT%H%M%SZ}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n{report['summary']}\nrelatório: {out}")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    summary = run_suite(parser.parse_args().out)["summary"]
    sys.exit(1 if summary["fail"] or summary["error"] else 0)
