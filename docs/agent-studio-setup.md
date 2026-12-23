# Agent Studio setup

Run `python scripts/agent.py check` first. Paste tools from `private/`, not from `tools/`, because only the private copies hold the class key.

## Fast way
```
python scripts/agent.py deploy --clipboard
```
Copy your Bolna key first. The script reads it from the clipboard and does not save it. This sets everything below. Then go to "Check".

## By hand
1. platform.bolna.ai, Agent Studio, new agent, name it "Airtel Internet Support".
2. **Agent tab.** Welcome message: "Hello, thank you for calling Airtel Internet Support. I'm your virtual assistant. Please tell me your registered 10-digit mobile number." Prompt: paste all of `prompts/system-prompt.md`.
3. **LLM tab.** OpenAI, gpt-4.1, temperature 0.1, max tokens 200. Do not choose gpt-4.1-mini: Bolna says it stops working on 31 December 2026.
4. **Audio tab.** Speech to text: Deepgram Flux (Multilingual), English, EndOfTurn threshold 0.9, EndOfTurn timeout 2 s, Eager EndOfTurn off. Voice: Sarvam bulbul:v3, Ritu.
5. **Engine tab.** Linear delay 500 ms, interrupt after 2 words, hang up after 25 seconds of silence. The long silence limit gives the caller time to check the cable.
6. **Call tab.** Total call timeout 360 seconds.
7. **Tools tab.** Choose "Write manually (custom function)", paste one file from `private/`, save. Repeat for all four.
8. Save.

## Check
1. Chat with agent: run T01, T02, T03 and T06. Open Call History and check each tool's parameters.
2. Web Call: run T01 again by voice.
3. Run T07 and check the agent does not promise a transfer.

## Public web-call link
1. Bolna, Developers, Web widget. Create a key. Allowed domain: `pratikshak-maker.github.io`. Raise the call limits enough for grading.
2. Put the agent ID and the `pk_` key in `index.html`. The `pk_` key is made for web pages. Never use the `bn-` key there.
3. GitHub repo, Settings, Pages, deploy from branch `main`, folder `/ (root)`.
4. Open `https://pratikshak-maker.github.io/psychic-fortnight/` in a private window and finish one call.

## Failure test copy (T10)
Duplicate the agent, change `api_token` in its verify_account tool to `Bearer wrong-key`, and call the copy. Never edit the submission agent.

## If something goes wrong
| Problem | Change |
|---|---|
| Hindi is transcribed badly (T17) | Set speech to text to Sarvam saaras:v4, Hindi, then rerun T01, T08 and T17 |
| Agent cuts callers off while they say digits | Set EndOfTurn timeout to 3 s. The Endpointing setting has no effect on Flux or Sarvam |
| Replies feel slow | Try gpt-5.4-mini, temperature 1, reasoning effort none. Rerun T01, T06 and T15 before keeping it |
| Agent speaks before the tool returns | Check the pre-call message is set and shorten it |
