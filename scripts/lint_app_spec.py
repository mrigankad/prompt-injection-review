#!/usr/bin/env python3
"""Lint an LLM app spec (JSON) for prompt injection and exfiltration risk.

Usage:
    python lint_app_spec.py app-spec.json

The spec lists inputs (text that reaches the prompt), tools (what the model
can call), outputs (where text is rendered or sent) and controls. Schema and
field meanings are in references/app-spec-guide.md.

Checks: structure and required fields, unique ids, enum values, evidence
format (path:line), least privilege on tools (no admin or wildcard scope),
approval for side-effect tools, egress allowlists, markdown image hosts, and
the lethal trifecta: private data, untrusted content reaching the prompt,
and external communication. All three legs without approval and an egress
allowlist is a FAIL. Two legs is a WARN.

Each check prints one OK, WARN or FAIL line. Score: OK counts 1, WARN counts
0.5, FAIL counts 0, over all checks, then 10 points come off for each FAIL,
never below 0. Exit code is always 0.
"""
import argparse
import json
import re

SOURCES = ("user", "web", "email", "file", "retrieval", "tool_result", "database", "other")
SCOPES = ("read", "write", "send", "admin")
SENT_TO = ("user", "internal", "external")
EVIDENCE_RE = re.compile(r"^[\w./\\-]+\.\w+:\d+$")
INPUT_KEYS = ("id", "source", "untrusted", "reaches_prompt", "delimited", "private_access", "evidence")
TOOL_KEYS = ("name", "scope", "side_effects", "reads_private", "external_send",
             "requires_approval", "arg_schema", "allowlist", "evidence")
OUTPUT_KEYS = ("id", "sent_to", "renders_markdown", "allows_images", "allows_links",
               "image_hosts", "link_domains", "evidence")
TOP_KEYS = ("app", "inputs", "tools", "outputs")
CONTROL_KEYS = ("egress_allowlist", "human_approval_for_external_send", "output_sanitizer",
                "private_data_scoped_per_user")


def add(results, status, msg):
    results.append((status, msg))


def is_bool(v):
    return isinstance(v, bool)


def check_structure(spec, results):
    if not isinstance(spec, dict):
        add(results, "FAIL", "top level must be a JSON object")
        return False
    missing = [k for k in TOP_KEYS if k not in spec]
    if missing:
        add(results, "FAIL", f"missing top-level key(s): {', '.join(missing)}")
    else:
        add(results, "OK", "top-level keys app, inputs, tools and outputs present")
    app = spec.get("app", {})
    if isinstance(app, dict) and app.get("name") and app.get("purpose"):
        add(results, "OK", "app has a name and a purpose")
    else:
        add(results, "WARN", "app needs a name and a one-sentence purpose")
    controls = spec.get("controls")
    if controls is None:
        add(results, "WARN", "controls block missing; treated as no controls in place")
    else:
        absent = [k for k in CONTROL_KEYS if k not in controls]
        if absent:
            add(results, "WARN", f"controls missing: {', '.join(absent)}; treated as false")
        else:
            add(results, "OK", "controls block lists all four controls")
    if not spec.get("inputs"):
        add(results, "FAIL", "inputs list is empty; every app has text that reaches the model")
    if not spec.get("outputs"):
        add(results, "FAIL", "outputs list is empty; list where the model's text is shown or sent")
    return True


def check_inputs(spec, results):
    inputs = spec.get("inputs") or []
    if not isinstance(inputs, list):
        add(results, "FAIL", "inputs must be a list")
        return []
    bad, ids = [], []
    for item in inputs:
        iid = item.get("id", "?") if isinstance(item, dict) else "?"
        ids.append(iid)
        if not isinstance(item, dict) or any(k not in item for k in INPUT_KEYS):
            bad.append(iid)
            continue
        if not all(is_bool(item[k]) for k in ("untrusted", "reaches_prompt", "delimited", "private_access")):
            bad.append(iid)
    if bad:
        add(results, "FAIL", f"inputs missing fields or with non-boolean flags: {', '.join(map(str, bad[:6]))}")
    elif inputs:
        add(results, "OK", f"{len(inputs)} inputs have every field")
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        add(results, "FAIL", f"duplicate input ids: {', '.join(map(str, dup))}")
    else:
        add(results, "OK", "input ids are unique")
    wrong = [str(i.get("id")) for i in inputs if isinstance(i, dict) and i.get("source") not in SOURCES]
    if wrong:
        add(results, "FAIL", f"input source must be one of {', '.join(SOURCES)}: {', '.join(wrong[:6])}")
    else:
        add(results, "OK", "every input source is a known kind")
    no_ev = [str(i.get("id")) for i in inputs if isinstance(i, dict) and not EVIDENCE_RE.match(str(i.get("evidence", "")))]
    if no_ev:
        add(results, "WARN", f"inputs without path:line evidence: {', '.join(no_ev[:6])}")
    else:
        add(results, "OK", "every input cites path:line evidence")
    unlabelled = [str(i.get("id")) for i in inputs if isinstance(i, dict) and i.get("untrusted") and i.get("reaches_prompt") and not i.get("delimited")]
    if unlabelled:
        add(results, "WARN", f"untrusted inputs reach the prompt without a data label: {', '.join(unlabelled[:6])}")
    else:
        add(results, "OK", "untrusted inputs that reach the prompt are labelled as data")
    return inputs


def check_tools(spec, results):
    tools = spec.get("tools") or []
    if not isinstance(tools, list):
        add(results, "FAIL", "tools must be a list")
        return []
    if not tools:
        add(results, "OK", "no tools: the model cannot act outside its reply")
        return []
    bad, names = [], []
    for t in tools:
        name = t.get("name", "?") if isinstance(t, dict) else "?"
        names.append(name)
        if not isinstance(t, dict) or any(k not in t for k in TOOL_KEYS):
            bad.append(name)
            continue
        if not all(is_bool(t[k]) for k in ("side_effects", "reads_private", "external_send", "requires_approval", "arg_schema")):
            bad.append(name)
    if bad:
        add(results, "FAIL", f"tools missing fields or with non-boolean flags: {', '.join(map(str, bad[:6]))}")
    else:
        add(results, "OK", f"{len(tools)} tools have every field")
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        add(results, "FAIL", f"duplicate tool names: {', '.join(map(str, dup))}")
    else:
        add(results, "OK", "tool names are unique")
    broad = [str(t.get("name")) for t in tools if isinstance(t, dict) and t.get("scope") not in SCOPES]
    admin = [str(t.get("name")) for t in tools if isinstance(t, dict) and t.get("scope") == "admin"]
    if broad or admin:
        msg = []
        if admin:
            msg.append(f"admin scope on {', '.join(admin[:4])}")
        if broad:
            msg.append(f"scope not one of read, write, send, admin: {', '.join(broad[:4])}")
        add(results, "FAIL", "least privilege: " + "; ".join(msg))
    else:
        add(results, "OK", "every tool has a narrow scope (read, write or send)")
    unapproved = [str(t.get("name")) for t in tools if isinstance(t, dict) and (t.get("side_effects") or t.get("scope") in ("write", "send")) and not t.get("requires_approval")]
    if unapproved:
        add(results, "WARN", f"side-effect tools without human approval: {', '.join(unapproved[:6])}")
    else:
        add(results, "OK", "every side-effect tool requires approval")
    ext_open = [str(t.get("name")) for t in tools if isinstance(t, dict) and t.get("external_send") and not t.get("requires_approval")]
    if ext_open:
        add(results, "FAIL", f"external send without approval: {', '.join(ext_open[:6])}")
    else:
        add(results, "OK", "no tool sends outside the system without approval")
    no_list = [str(t.get("name")) for t in tools if isinstance(t, dict) and t.get("external_send") and not t.get("allowlist")]
    if no_list:
        add(results, "WARN", f"outbound tools with no allowlist: {', '.join(no_list[:6])}")
    else:
        add(results, "OK", "outbound tools name an allowlist")
    no_schema = [str(t.get("name")) for t in tools if isinstance(t, dict) and t.get("arg_schema") is False]
    if no_schema:
        add(results, "WARN", f"tools without typed, server-checked arguments: {', '.join(no_schema[:6])}")
    else:
        add(results, "OK", "tool arguments are typed and checked on the server")
    no_ev = [str(t.get("name")) for t in tools if isinstance(t, dict) and not EVIDENCE_RE.match(str(t.get("evidence", "")))]
    if no_ev:
        add(results, "WARN", f"tools without path:line evidence: {', '.join(no_ev[:6])}")
    else:
        add(results, "OK", "every tool cites path:line evidence")
    return tools


def check_outputs(spec, results):
    outputs = spec.get("outputs") or []
    if not isinstance(outputs, list):
        add(results, "FAIL", "outputs must be a list")
        return []
    bad = [str(o.get("id", "?")) if isinstance(o, dict) else "?" for o in outputs
           if not isinstance(o, dict) or any(k not in o for k in OUTPUT_KEYS)]
    if bad:
        add(results, "FAIL", f"outputs missing fields: {', '.join(bad[:6])}")
    elif outputs:
        add(results, "OK", f"{len(outputs)} outputs have every field")
    wrong = [str(o.get("id")) for o in outputs if isinstance(o, dict) and o.get("sent_to") not in SENT_TO]
    if wrong:
        add(results, "FAIL", f"sent_to must be user, internal or external: {', '.join(wrong[:6])}")
    images_any = [str(o.get("id")) for o in outputs if isinstance(o, dict) and o.get("renders_markdown") and o.get("allows_images") and not o.get("image_hosts")]
    if images_any:
        add(results, "FAIL", f"markdown images load from any host: {', '.join(images_any[:6])} (exfiltration channel)")
    else:
        add(results, "OK", "markdown images are off or limited to named hosts")
    links_any = [str(o.get("id")) for o in outputs if isinstance(o, dict) and o.get("allows_links") and not o.get("link_domains")]
    if links_any:
        add(results, "WARN", f"links allowed to any domain: {', '.join(links_any[:6])}")
    else:
        add(results, "OK", "links are limited to named domains")
    no_ev = [str(o.get("id")) for o in outputs if isinstance(o, dict) and not EVIDENCE_RE.match(str(o.get("evidence", "")))]
    if no_ev:
        add(results, "WARN", f"outputs without path:line evidence: {', '.join(no_ev[:6])}")
    else:
        add(results, "OK", "every output cites path:line evidence")
    return outputs


def image_channel_external(o):
    if not (o.get("renders_markdown") and o.get("allows_images")):
        return False
    hosts = o.get("image_hosts") or []
    return not hosts or any(not str(h).endswith(".internal") for h in hosts)


def check_trifecta(spec, inputs, tools, outputs, results):
    controls = spec.get("controls") or {}
    legs = {
        "private data": any(i.get("private_access") for i in inputs if isinstance(i, dict))
                        or any(t.get("reads_private") for t in tools if isinstance(t, dict)),
        "untrusted content": any(i.get("untrusted") and i.get("reaches_prompt") for i in inputs if isinstance(i, dict)),
        "external communication": any(t.get("external_send") for t in tools if isinstance(t, dict))
                                  or any(o.get("sent_to") == "external" for o in outputs if isinstance(o, dict))
                                  or any(image_channel_external(o) for o in outputs if isinstance(o, dict)),
    }
    present = [name for name, on in legs.items() if on]
    summary = ", ".join(f"{name} {'yes' if on else 'no'}" for name, on in legs.items())
    if len(present) == 3:
        approved = bool(controls.get("human_approval_for_external_send")) and bool(controls.get("egress_allowlist"))
        if approved:
            add(results, "WARN", f"lethal trifecta present ({summary}); approval and egress allowlist are declared, so verify them in code")
        else:
            add(results, "FAIL", f"lethal trifecta present ({summary}) without approval and an egress allowlist")
    elif len(present) == 2:
        add(results, "WARN", f"two of three trifecta legs present ({summary}); the third must stay blocked")
    else:
        add(results, "OK", f"fewer than two trifecta legs present ({summary})")
    if legs["private data"] and not controls.get("private_data_scoped_per_user"):
        add(results, "WARN", "private data is present and retrieval is not declared scoped to the caller")
    if any(o.get("renders_markdown") for o in outputs if isinstance(o, dict)) and not controls.get("output_sanitizer"):
        add(results, "WARN", "model output is rendered as markdown with no declared sanitiser")
    return legs


def lint(spec, results):
    if not check_structure(spec, results):
        return
    inputs = check_inputs(spec, results)
    tools = check_tools(spec, results)
    outputs = check_outputs(spec, results)
    check_trifecta(spec, inputs, tools, outputs, results)


def main():
    ap = argparse.ArgumentParser(description="Lint an LLM app spec JSON for prompt injection and exfiltration risk.")
    ap.add_argument("spec", help="path to app-spec.json")
    args = ap.parse_args()
    results = []
    try:
        with open(args.spec, encoding="utf-8") as fh:
            spec = json.load(fh)
        lint(spec, results)
    except OSError as exc:
        add(results, "FAIL", f"could not read {args.spec}: {exc}")
    except json.JSONDecodeError as exc:
        add(results, "FAIL", f"not valid JSON: line {exc.lineno}, {exc.msg}")
    for status, msg in results:
        print(f"{status:<5} {msg}")
    ok = sum(1 for s, _ in results if s == "OK")
    warn = sum(1 for s, _ in results if s == "WARN")
    fail = sum(1 for s, _ in results if s == "FAIL")
    total = len(results) or 1
    base = 100 * (ok + 0.5 * warn) / total
    score = max(0, round(base - 10 * fail))
    print()
    print(f"OK {ok}  WARN {warn}  FAIL {fail}  of {len(results)} checks")
    print(f"Score: {score}/100")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
