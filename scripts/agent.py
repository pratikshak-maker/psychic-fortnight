"""Validate, check, deploy and measure the Airtel support agent. Standard library only.

  python scripts/agent.py check                      validate tool JSON, scan for secrets, write private/ copies
  python scripts/agent.py api                        call the mock API for every branch, write evals/api-check.csv
  python scripts/agent.py deploy                     create or update the Bolna agent, then run calls
  python scripts/agent.py calls                      save real calls to private/, write evals/call-metrics.csv

deploy and calls ask for your personal Bolna key in the terminal. It is never saved or printed.
If pasting does not work there, copy the key and add --clipboard to the command.
"""
import csv, getpass, json, re, shutil, statistics, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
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
           "Please tell me your registered 10-digit mobile number.")
HANGUP = ("End the call only if the assistant has already said its closing line, which starts with 'Thank you for calling Airtel "
          "customer service', and the caller has nothing more to ask. Never end it while a question or a tool call is open.")


def class_key():
    f = PRIVATE / "class_key.txt"
    if not f.exists():
        sys.exit("Save the class key from the case study in private/class_key.txt first.")
    return f.read_text(encoding="utf-8").strip()


def bolna_key():
    """Personal key from the clipboard (--clipboard) or a hidden prompt. Never saved or printed."""
    if "--clipboard" in sys.argv:
        print("Waiting for your key. Copy the bn- key in Bolna now (up to 5 minutes)...", flush=True)
        key, deadline = "", time.monotonic() + 300
        while not re.fullmatch(r"bn-\w+", key) and time.monotonic() < deadline:
            time.sleep(1)
            key = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
                                 capture_output=True, text=True).stdout.strip()
        print("Key found. Contacting Bolna..." if key.startswith("bn-") else "No key was copied.", flush=True)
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
    unknown = set(re.findall(r"\{(.*?)\}", prompt)) - {"current_time", "timezone"}
    if unknown:
        errors.append(f"system prompt: Bolna does not fill these variables: {unknown}")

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

    folder = ROOT / "Airtel_One_Pager"  # the submission folder is a copy, rebuilt here so it cannot drift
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


def payload():
    tools, params = [], {}
    for t in load_tools():
        t["value"]["api_token"] = f"Bearer {class_key()}"
        params[t["name"]] = t.pop("value")
        tools.append(t)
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
                    "transcriber": {"provider": "deepgram", "model": "flux-general-multi", "language": "en", "stream": True,
                                    "encoding": "linear16", "sampling_rate": 16000,
                                    # Flux judges if the caller has finished: patient mid-number, quick after a full sentence.
                                    "eot_threshold": 0.9, "eot_timeout_ms": 2000},
                    "synthesizer": {"provider": "sarvam", "stream": True, "buffer_size": 150, "audio_format": "wav",
                                    "provider_config": {"voice": "Ritu", "voice_id": "ritu", "model": "bulbul:v3", "language": "en"}},
                    "input": phone, "output": phone,
                    "api_tools": {"tools": tools, "tools_params": params}},
                "task_config": {"call_terminate": 360, "incremental_delay": 500, "hangup_after_silence": 25,
                                "check_if_user_online": True, "trigger_user_online_message_after": 12,
                                "check_user_online_message": "Are you still there?",
                                "number_of_words_for_interruption": 2,
                                "hangup_after_LLMCall": True, "call_cancellation_prompt": HANGUP}}]},
        "agent_prompts": {"task_1": {"system_prompt": (ROOT / "prompts" / "system-prompt.md").read_text(encoding="utf-8")}}}


def deploy():
    id_file = PRIVATE / "agent_id.txt"
    agent_id = id_file.read_text().strip() if id_file.exists() else None
    key = bolna_key()
    code, result = request(f"{BOLNA}/{agent_id}" if agent_id else BOLNA, "PUT" if agent_id else "POST", key, payload())
    if code >= 300:
        sys.exit(f"Bolna refused the agent: HTTP {code} {result}")
    if not agent_id:
        agent_id = result["agent_id"]
        id_file.write_text(agent_id)
    print(f"Agent {'updated' if code == 200 else 'created'}. Agent ID: {agent_id}")
    save_calls(agent_id, key)


# These four gaps in a row run from the caller going silent to the agent's voice starting.
REPLY_STEPS = ("asr_end_to_user_end_ms", "llm_start_to_asr_end_ms", "tts_start_to_llm_start_ms", "agent_speech_to_tts_start_ms")


def reply_delays(turns):
    """Milliseconds from the end of the caller's speech to the agent speaking, for turns with every step measured."""
    return [round(sum(t[k] for k in REPLY_STEPS)) for t in turns or [] if all(t.get(k) is not None for k in REPLY_STEPS)]


def calls():
    id_file = PRIVATE / "agent_id.txt"
    save_calls(id_file.read_text().strip() if id_file.exists() else input("Agent ID: ").strip(), bolna_key())


def save_recordings(found, key):
    """Download each voice call's audio once. private/ is ignored by git."""
    folder = PRIVATE / "recordings"
    folder.mkdir(exist_ok=True)
    for e in found:
        url, target = (e.get("telephony_data") or {}).get("recording_url") or "", folder / f"{e['id']}.audio"
        if target.exists() or not url.startswith("https://api.bolna.ai/"):  # the key goes to Bolna only
            continue
        req = urllib.request.Request(url, headers={"User-Agent": "airtel-voice-ai"})
        req.add_unredirected_header("Authorization", f"Bearer {key}")  # Bolna redirects to file storage, which must not get the key
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                target.write_bytes(r.read())
        except OSError as err:
            why = err.read(200).decode(errors="replace") if isinstance(err, urllib.error.HTTPError) else ""
            print(f"Recording {e['id'][:8]} not saved: {err} {why}")
    print(f"{len(list(folder.glob('*.audio')))} recordings on this laptop.")


def save_calls(agent_id, key):
    code, result = request(f"{BOLNA}/{agent_id}/executions?page_size=50&page_number=1", key=key)
    if code != 200:
        sys.exit(f"Bolna refused: HTTP {code} {result}")
    found = result.get("data", [])
    detail = lambda e: request(f"https://api.bolna.ai/executions/{e['id']}/debug?include=execution,progression,logs", key=key)
    with ThreadPoolExecutor(5) as pool:
        details = list(pool.map(detail, found))
    # Full transcripts stay in private/, which git ignores.
    (PRIVATE / "calls.json").write_text(json.dumps([{"call": e, "debug_status": c, "debug": d} for e, (c, d) in zip(found, details)],
                                                   indent=1, ensure_ascii=False), encoding="utf-8")
    save_recordings(found, key)
    rows, every = [], []
    for e, (code, d) in zip(found, details):
        delays = reply_delays((d.get("progression") or {}).get("turns")) if code == 200 else []
        every += delays
        rows.append([e.get("id"), e.get("created_at"), e.get("status"), e.get("conversation_duration"), e.get("total_cost"),
                     len(delays), round(statistics.median(delays)) if delays else "", max(delays) if delays else ""])
    with open(ROOT / "evals" / "call-metrics.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([["call_id", "created_at", "status", "seconds", "bolna_total_cost", "turns_measured",
                                  "reply_delay_median_ms", "reply_delay_worst_ms"], *rows])
    failed = sum(code != 200 for code, _ in details)
    newest = max((datetime.fromisoformat(e["created_at"]) for e in found if e.get("created_at")), default=None)
    print(f"{len(found)} calls saved." + (f" Newest call: {newest.astimezone():%H:%M}." if newest else "") + (f" {failed} had no debug data." if failed else ""))
    if every:
        print(f"Reply delay per turn: median {statistics.median(every):.0f} ms, worst {max(every)} ms, {len(every)} turns")


if __name__ == "__main__":
    commands = {"check": check, "api": api, "deploy": deploy, "calls": calls}
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]]()
