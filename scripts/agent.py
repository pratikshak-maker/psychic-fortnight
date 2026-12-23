"""Validate, check, deploy and measure the Airtel support agent. Standard library only.

  python scripts/agent.py check                      validate tool JSON, scan for secrets, write private/ copies
  python scripts/agent.py api                        call the mock API for every branch, write evals/api-check.csv
  python scripts/agent.py deploy [--transfer +91..]  create or update the Bolna agent
  python scripts/agent.py calls                      latency and cost of real calls, write evals/call-metrics.csv

deploy and calls ask for your personal Bolna key in the terminal. It is never saved or printed.
If pasting does not work there, copy the key and add --clipboard to the command.
"""
import csv, getpass, json, re, shutil, statistics, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRIVATE = ROOT / "private"
BASE = "https://api-production-ace1b4c4.up.railway.app/v1/telecom/"
BOLNA = "https://api.bolna.ai/v2/agent"
PLACEHOLDER = "<MESA_CLASS_KEY>"
CONTRACT = {
    "verify_account": ("GET", "accounts", {"mobile", "account_last4"}),
    "check_outage": ("GET", "outages", {"pincode"}),
    "run_line_test": ("POST", "line-test", {"mobile"}),
    "raise_ticket": ("POST", "tickets", {"mobile", "issue", "priority", "summary"}),
}
WELCOME = ("Hello, thank you for calling Airtel Internet Support. I'm your virtual assistant. "
           "May I have your registered mobile number, please?")
HANGUP = ("End the call only if the assistant has already said goodbye and the caller has nothing more to ask. "
          "Never end it while a question, a tool call or a transfer is open.")


def class_key():
    f = PRIVATE / "class_key.txt"
    if not f.exists():
        sys.exit("Save the class key from the case study in private/class_key.txt first.")
    return f.read_text(encoding="utf-8").strip()


def bolna_key():
    """Personal key from the clipboard (--clipboard) or a hidden prompt. Never saved or printed."""
    if "--clipboard" in sys.argv:
        key = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
                             capture_output=True, text=True).stdout.strip()
    else:
        key = getpass.getpass("Personal Bolna key (hidden, not saved): ").strip()
    if not re.fullmatch(r"bn-\w+", key):
        sys.exit("That is not a Bolna key. Copy the whole key, starting with bn-, then run the command again.")
    return key


def load_tools():
    return [json.loads((ROOT / "tools" / f"{n}.json").read_text(encoding="utf-8")) for n in CONTRACT]


def check():
    errors = []
    for t in load_tools():
        method, path, fields = CONTRACT[t["name"]]
        v, p = t["value"], t["parameters"]
        rules = {
            "key": t["key"] == "custom_task",
            "method": v["method"] == method,
            "url": v["url"] == BASE + path,
            "properties": set(p["properties"]) == fields,
            "required": set(p["required"]) == fields,
            "string types": all(x["type"] == "string" for x in p["properties"].values()),
            "param mapping": v["param"] == {k: f"%({k})s" for k in fields},
            "placeholder key": v["api_token"] == f"Bearer {PLACEHOLDER}",
            "pre_call_message": bool(t["pre_call_message"]),
        }
        errors += [f"{t['name']}: wrong {name}" for name, ok in rules.items() if not ok]
    prompt = (ROOT / "prompts" / "system-prompt.md").read_text(encoding="utf-8")
    if "{" in prompt:
        errors.append("system prompt: curly braces are read as variables by Bolna")

    # Everything git would publish: tracked files plus untracked files that are not ignored.
    listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT,
                            capture_output=True, text=True, check=True).stdout.splitlines()
    secret = re.compile(rb"mesa-s1-\w{8,}|bn-[0-9a-f]{16,}")
    for name in listed:
        f = ROOT / name
        if f.exists() and secret.search(f.read_bytes()):
            errors.append(f"SECRET FOUND in {name}")
    if errors:
        sys.exit("FAILED\n" + "\n".join(errors))
    print(f"4 tools match the API contract. No secrets in {len(listed)} files.")

    folder = ROOT / "one-pager"  # the submission folder is a copy, rebuilt here so it cannot drift
    folder.mkdir(exist_ok=True)
    for source, name in (("docs/one-pager.md", "README.md"), ("prompts/system-prompt.md", "system-prompt.md"),
                         ("evals/test-log.csv", "test-log.csv"), *((f"tools/{n}.json", f"{n}.json") for n in CONTRACT)):
        shutil.copyfile(ROOT / source, folder / name)

    if (PRIVATE / "class_key.txt").exists():
        for t in load_tools():
            text = json.dumps(t, indent=2).replace(PLACEHOLDER, class_key())
            (PRIVATE / f"{t['name']}.json").write_text(text + "\n", encoding="utf-8")
        print("Ready-to-paste tools with the class key are in private/ (git-ignored).")


def request(url, method="GET", key="", body=None, extra=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data, {"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                             "User-Agent": "airtel-voice-ai", **(extra or {})}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        raw = e.read().decode(errors="replace")
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"error": raw}


def api():
    good, soft = class_key(), {"X-Mesa-Soft-Errors": "1"}
    ticket = {"mobile": "9100000204", "issue": "no_internet", "priority": "P2",
              "summary": "No internet since morning. Fiber box has no signal. Cable check did not help."}
    acc = lambda m, l: "accounts?" + urllib.parse.urlencode({"mobile": m, "account_last4": l})
    cases = [  # name, path, body, key, expected fields
        ("Rohit verified", acc("9100000201", "4821"), None, good, {"verified": True, "pincode": "560034"}),
        ("Sneha data used up", acc("9100000202", "1137"), None, good, {"verified": True, "data_left_gb": 0, "plan_expires_on": "2026-12-31"}),
        ("Kiran verified", acc("9100000204", "3388"), None, good, {"verified": True, "pincode": "400076"}),
        ("Wrong last 4", acc("9100000202", "0000"), None, good, {"verified": False}),
        ("Unknown mobile", acc("9100000999", "0000"), None, good, {"error": "ACCOUNT_NOT_FOUND", "status": 404}),
        ("Wrong class key", acc("9100000204", "3388"), None, "wrong", {"error": "UNAUTHORIZED", "status": 401}),
        ("Wrong path", "nope", None, good, {"error": "NOT_FOUND"}),
        ("Outage 560034", "outages?pincode=560034", None, good, {"outage": True, "eta_spoken": "by 6 PM today"}),
        ("No outage 400076", "outages?pincode=400076", None, good, {"outage": False}),
        ("Bad pincode", "outages?pincode=5600", None, good, {"error": "BAD_REQUEST", "field": "pincode"}),
        ("Line fault Kiran", "line-test", {"mobile": "9100000204"}, good, {"result": "fault", "fault_code": "ONT_LOS", "recommended_priority": "P2"}),
        ("Line ok Rohit", "line-test", {"mobile": "9100000201"}, good, {"result": "ok"}),
        ("Ticket P2", "tickets", ticket, good, {"created": True, "priority": "P2", "sla": "within 24 hours"}),
        ("Bad issue value", "tickets", {**ticket, "issue": "wifi"}, good, {"error": "BAD_REQUEST", "field": "issue"}),
    ]
    rows = []
    for name, path, body, key, expected in cases:
        start = time.perf_counter()
        http, got = request(BASE + path, "POST" if body else "GET", key, body, soft)
        ms = round((time.perf_counter() - start) * 1000)
        ok = all(got.get(k) == v and k in got for k, v in expected.items())
        rows.append([name, "POST" if body else "GET", path.split("?")[0], http, json.dumps(expected), "PASS" if ok else "FAIL", ms])
        print(rows[-1][5], name, f"{ms} ms")
    with open(ROOT / "evals" / "api-check.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([["check", "method", "path", "http_status", "expected_fields", "result", "api_ms"], *rows])
    times = [r[6] for r in rows]
    print(f"API only, from this laptop: median {statistics.median(times)} ms, worst {max(times)} ms. Not call latency.")
    if any(r[5] == "FAIL" for r in rows):
        sys.exit(1)


def payload(transfer):
    tools, params = [], {}
    for t in load_tools():
        t["value"]["api_token"] = f"Bearer {class_key()}"
        params[t["name"]] = t.pop("value")
        tools.append(t)
    if transfer:
        tools.append({"key": "transfer_call", "name": "transfer_call",
                      "description": ("Transfer the caller to a human. Use when the caller asks for a human or supervisor, accepts "
                                      "your offer of a human, fails verification twice, or a tool fails twice in a row. Say the "
                                      "two-sentence summary first. Do not use it for ordinary questions."),
                      "pre_call_message": "I am connecting you to a support executive now. Please stay on the line.",
                      "parameters": {"type": "object", "required": ["call_sid"],
                                     "properties": {"call_sid": {"type": "string", "description": "unique call id"}}}})
        params["transfer_call"] = {"url": None, "method": "POST", "headers": {},
                                   "param": {"call_sid": "%(call_sid)s", "call_transfer_number": transfer}}
    phone = {"provider": "plivo", "format": "wav"}
    return {
        "agent_config": {
            "agent_name": "Airtel Internet Support", "agent_type": "other", "agent_welcome_message": WELCOME,
            "tasks": [{
                "task_type": "conversation",
                "toolchain": {"execution": "parallel", "pipelines": [["transcriber", "llm", "synthesizer"]]},
                "tools_config": {
                    "llm_agent": {"agent_type": "simple_llm_agent", "agent_flow_type": "streaming",
                                  "llm_config": {"provider": "openai", "model": "gpt-4.1", "max_tokens": 200, "temperature": 0.1}},
                    "transcriber": {"provider": "sarvam", "model": "saaras:v4", "language": "en", "stream": True,
                                    "encoding": "linear16", "sampling_rate": 16000, "endpointing": 500},
                    "synthesizer": {"provider": "sarvam", "stream": True, "buffer_size": 150, "audio_format": "wav",
                                    "provider_config": {"voice": "Ritu", "voice_id": "ritu", "model": "bulbul:v3", "language": "en"}},
                    "input": phone, "output": phone,
                    "api_tools": {"tools": tools, "tools_params": params}},
                "task_config": {"call_terminate": 480, "incremental_delay": 300, "hangup_after_silence": 25,
                                "check_if_user_online": True, "trigger_user_online_message_after": 12,
                                "check_user_online_message": "Are you still there?",
                                "number_of_words_for_interruption": 2,
                                "hangup_after_LLMCall": True, "call_cancellation_prompt": HANGUP}}]},
        "agent_prompts": {"task_1": {"system_prompt": (ROOT / "prompts" / "system-prompt.md").read_text(encoding="utf-8")}}}


def deploy():
    transfer = sys.argv[sys.argv.index("--transfer") + 1] if "--transfer" in sys.argv else None
    if transfer and not re.fullmatch(r"\+\d{10,15}", transfer):
        sys.exit("Give the transfer number in international format, for example +91 and 10 digits, with no spaces.")
    if not transfer:
        print("WARNING: no --transfer number, so any Transfer Call tool added in Agent Studio will be removed.")
    id_file = PRIVATE / "agent_id.txt"
    agent_id = id_file.read_text().strip() if id_file.exists() else None
    key = bolna_key()
    code, result = request(f"{BOLNA}/{agent_id}" if agent_id else BOLNA, "PUT" if agent_id else "POST", key, payload(transfer))
    if code >= 300:
        sys.exit(f"Bolna refused the agent: HTTP {code} {result}")
    if not agent_id:
        agent_id = result["agent_id"]
        id_file.write_text(agent_id)
    print(f"Agent {'updated' if code == 200 else 'created'}. Agent ID: {agent_id}")


def calls():
    id_file = PRIVATE / "agent_id.txt"
    agent_id = id_file.read_text().strip() if id_file.exists() else input("Agent ID: ").strip()
    key = bolna_key()
    code, result = request(f"{BOLNA}/{agent_id}/executions?page_size=50&page_number=1", key=key)
    if code != 200:
        sys.exit(f"Bolna refused: HTTP {code} {result}")
    rows, first_audio, tokens = [], [], []
    for e in result.get("data", []):
        lat = e.get("latency_data") or {}
        audio = lat.get("time_to_first_audio")
        turns = [t["time_to_first_token"] for t in (lat.get("llm") or {}).get("turns") or [] if t.get("time_to_first_token")]
        first_audio += [audio] if audio else []
        tokens += turns
        rows.append([e.get("id"), e.get("created_at"), e.get("status"), e.get("conversation_duration"), e.get("total_cost"), audio,
                     round(statistics.median(turns), 1) if turns else "", max(turns) if turns else ""])
    with open(ROOT / "evals" / "call-metrics.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([["call_id", "created_at", "status", "seconds", "bolna_total_cost", "time_to_first_audio_ms",
                                  "llm_first_token_median_ms", "llm_first_token_worst_ms"], *rows])
    print(f"{len(rows)} calls written to evals/call-metrics.csv")
    for label, values in (("Time to first audio, per call", first_audio), ("LLM first token, per turn", tokens)):
        if values:
            print(f"{label}: median {statistics.median(values):.0f} ms, worst {max(values):.0f} ms, n={len(values)}")


if __name__ == "__main__":
    commands = {"check": check, "api": api, "deploy": deploy, "calls": calls}
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]]()
