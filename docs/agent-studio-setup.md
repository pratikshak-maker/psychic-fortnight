# Agent Studio setup

Run `python scripts/agent.py check` first. Paste tools from `private/`, not from `tools/`, because only the private copies hold the class key.

## Fast way
```
python scripts/agent.py deploy --transfer +91XXXXXXXXXX
```
Paste your Bolna key when the terminal asks. It is hidden and not saved. This sets everything below. Use only a transfer number your instructor approved. Then go to "Check".

## By hand
1. platform.bolna.ai, Agent Studio, new agent, name it "Airtel Internet Support".
2. **Agent tab.** Welcome message: "Hello, thank you for calling Airtel Internet Support. I'm your virtual assistant. May I have your registered mobile number, please?" Prompt: paste all of `prompts/system-prompt.md`.
3. **LLM tab.** OpenAI, gpt-4.1, temperature 0.1, max tokens 200. Do not choose gpt-4.1-mini: Bolna says it stops working on 31 December 2026.
4. **Audio tab.** Speech to text: Sarvam saaras:v4, English. Voice: Sarvam bulbul:v3, Ritu.
5. **Engine tab.** Endpointing 500 ms, linear delay 300 ms, interrupt after 2 words, hang up after 25 seconds of silence. The long silence limit gives the caller time to check the cable.
6. **Call tab.** Total call timeout 480 seconds.
7. **Tools tab.** Choose "Write manually (custom function)", paste one file from `private/`, save. Repeat for all four.
8. **Tools tab, Add Transfer Call.** Destination: the approved number with +91. Description: "Transfer the caller to a human. Use when the caller asks for a human or supervisor, accepts your offer of a human, fails verification twice, or a tool fails twice in a row. Say the two-sentence summary first."
9. Save.

## Check
1. Chat with agent: run T01, T02, T03 and T06. Open Call History and check each tool's parameters.
2. Web Call: run T01 again by voice.
3. Call the agent by phone for T07. Transfer on web calls is not documented.

## Public web-call link
1. Bolna, Developers, Web widget. Create a key. Allowed domain: `<your-github-username>.github.io`. Raise the call limits enough for grading.
2. Put the agent ID and the `pk_` key in `index.html`. The `pk_` key is made for web pages. Never use the `bn-` key there.
3. GitHub repo, Settings, Pages, deploy from branch `main`, folder `/ (root)`.
4. Open `https://<your-github-username>.github.io/airtel-voice-ai/` in a private window and finish one call.

## Failure test copy (T10)
Duplicate the agent, change `api_token` in its verify_account tool to `Bearer wrong-key`, and call the copy. Never edit the submission agent.

## If something goes wrong
| Problem | Change |
|---|---|
| Hindi is transcribed badly (T17) | Set speech-to-text language to Hindi, then rerun T01, T08 and T17 |
| Agent cuts callers off while they say digits | Endpointing 700 |
| Replies feel slow | Try gpt-5.4-mini, temperature 1, reasoning effort none. Rerun T01, T06 and T15 before keeping it |
| Agent speaks before the tool returns | Check the pre-call message is set and shorten it |
