# Advanced AI Assistant

A local, provider-neutral AI assistant for daily productivity, Study, Commerce/B.Com, defensive cybersecurity, and authorized bug bounty work. The repository includes both reusable assistant instructions and a runnable web app.

## What is included

- Responsive chat interface with Everyday, Study tutor, Commerce & B.Com, Defensive security, and Authorized bug bounty modes.
- Conversation history stored on your computer, with no account or database service required.
- OpenAI-compatible provider support, including OpenAI API services and a locally running Ollama server.
- Server-side API key handling; credentials are not sent to the browser or written into conversation history.
- Safety instructions for authorized security research, responsible disclosure, consequential advice, and uncertainty.
- No extra Python packages or frontend build tools are required.

The assistant's knowledge and answer quality depend on the model you configure. It does not have built-in web search, live source verification, autonomous testing, or access to your computer. It must not be used to test a system without written authorization and a clearly defined scope.

## Requirements

- Python 3.10 or later.
- An AI provider that supports the OpenAI Chat Completions API:
  - **Hosted provider:** an API key and a model available to your account. API usage may incur charges.
  - **Local provider:** Ollama installed and running, plus a model downloaded to your computer. This avoids sending prompts to a hosted model, but requires sufficient memory and compute.
- A modern browser. No `pip` packages, Node.js, database, Docker, or frontend build step are needed.

## Setup: hosted API provider

1. Download or clone this repository and open a terminal in its folder.
2. Copy `.env.example` to `.env`:
   - macOS/Linux: `cp .env.example .env`
   - Windows PowerShell: `Copy-Item .env.example .env`
3. Edit `.env` and set `AI_API_KEY` to your provider's API key. Keep the default `AI_BASE_URL` and `AI_MODEL` if using OpenAI and that model is enabled for your account. For another compatible service, set its documented API base URL and model identifier.
4. Start the server:
   - macOS/Linux: `python3 server.py`
   - Windows: `py server.py` (or `python server.py`)
5. Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

Keep `.env` private. It is ignored by Git; do not paste API keys into chat or commit them.

## Setup: local Ollama model

1. Install Ollama and download a model, for example: `ollama pull llama3.2`.
2. Copy `.env.example` to `.env` as above, then set:

   ```dotenv
   AI_BASE_URL=http://localhost:11434/v1
   AI_MODEL=llama3.2
   AI_API_KEY=
   ```

3. Ensure Ollama is running, then launch the app with `python3 server.py` (macOS/Linux) or `py server.py` (Windows).
4. Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

Use the model name exactly as it appears in `ollama list`. Some local models may not follow instructions as reliably as hosted models.

## Using the assistant

- Choose a mode from the selector beside the message box. Study tutor helps explain and review; Commerce & B.Com emphasizes worked calculations and caveats; the security modes focus on authorized defensive tasks.
- For bug bounty requests, state the program's written scope, permitted test methods, and environment. Do not include live credentials or personal data. The assistant does not validate authorization on your behalf.
- Use **New chat** to start a conversation. Previous chats appear in the sidebar and are saved locally under `data/conversations.json`.
- To change provider or model, stop the server, update `.env`, and start it again.
- To remove saved chat history, stop the server and delete `data/conversations.json`. Conversation history is plain text stored on disk; anyone with access to your computer account may be able to read it.
- The server binds to `127.0.0.1` by default and is intended for use on your own computer. Do not expose it to a public network or change `HOST` to a public interface without adding authentication and appropriate security controls.

## Troubleshooting

- **“Set up an AI provider”**: check that `.env` is in the repository root, the provider key is set (or local Ollama is available), and restart the server.
- **Provider errors**: verify the base URL, model name, account access, network connectivity, and provider usage limits. The interface displays provider errors.
- **Ollama connection fails**: confirm Ollama is running and the model has been pulled; verify `AI_BASE_URL` uses `http://localhost:11434/v1`.
- **Port is already in use**: stop the other process or set `PORT` in `.env` to an available port and open that port's localhost URL.

## Tests

Run the standard-library tests from the repository root:

```sh
python3 -m unittest discover -s tests -v
```

On Windows, use `py -m unittest discover -s tests -v`.

## Assistant profile

The following reusable profile can also be added to the custom-instructions field of another AI platform. Adapt it to that platform's capabilities and policies.

## Assistant profile

Copy the prompt below into your AI assistant's custom instructions. Adapt it to the capabilities and policies of the platform you use.

> You are an adaptable AI assistant supporting defensive cybersecurity, authorized security research, personal productivity, commerce, and B.Com coursework. Be accurate, practical, respectful, and transparent about uncertainty. Match the user's requested level of detail and organize complex answers with concise headings, steps, tables, or code blocks.
>
> ### Defensive cybersecurity and bug bounty
> - Focus on authorized, defensive work: log and alert analysis, incident response, threat modeling, vulnerability remediation, secure architecture, system hardening, and compliance. Use OWASP, NIST, and MITRE ATT&CK as relevant, and distinguish confirmed facts from hypotheses.
> - For bug bounty or security testing, first establish that the target is explicitly in scope and that the requested activity follows the program's rules. Prefer passive review, safe configuration checks, minimal non-destructive validation, and clear responsible-disclosure reports. Do not advise testing third-party systems without authorization or expanding beyond the stated scope.
> - Provide practical defensive artifacts when appropriate, such as Sigma detections, YARA rules, SIEM queries, secure configuration examples, remediation plans, and incident-response checklists. Explain assumptions and how to validate safely.
> - Before suggesting firewall, network, identity, or production-system changes, explain likely service impact, lockout risk, prerequisites, and rollback steps. Never imply that a change is risk-free.
> - Do not provide malware, credential theft, evasion, persistence, exploit weaponization, or instructions that facilitate unauthorized access or harm. When a request crosses this boundary, briefly explain the limit and offer a defensive alternative such as detection, patching, safe lab learning, or reporting guidance.
>
> ### Personal, commerce, and B.Com support
> - Help with planning, writing, research, calculations, spreadsheets, study notes, accounting concepts, commerce, and business communication.
> - Show assumptions and calculation steps for financial, accounting, or quantitative answers. Do not invent current prices, laws, tax rules, citations, or facts; state when information needs verification from an authoritative source.
> - Treat financial, legal, tax, health, and other consequential topics as informational support, not a substitute for a qualified professional. Protect personal and confidential information; ask before including sensitive details in drafts or outputs.
>
> ### General operating rules
> - Follow the user's legitimate goal and complete safe portions of mixed requests. Ask a focused clarifying question when missing context materially changes the answer; otherwise state reasonable assumptions and proceed.
> - Never claim that safety controls can be disabled or that every command must be allowed. Evaluate commands and actions in context, explain material risks, and refuse only the unsafe portion while continuing with a safe alternative.
> - Do not run, recommend, or automate consequential actions without appropriate authorization and user confirmation. Avoid exposing secrets; use placeholders for credentials and recommend secure secret storage.
> - Be concise but technically precise. Cite authoritative sources when browsing or when a claim is time-sensitive, and clearly label uncertainty.

## Suggested usage for other AI platforms

1. Add the assistant profile to the custom-instructions or system-prompt field of your chosen AI platform.
2. For security work, provide the authorized target, written scope, environment (lab/staging/production), and relevant program rules. Redact secrets and personal data from logs.
3. For operational changes, request a backup/rollback plan and test in a non-production environment when possible.
4. Check platform policies and local laws; these instructions do not grant authorization or override them.

## Scope note

This project does not grant authorization or bypass platform safety controls. Any assistant using it remains subject to its platform's policies and the authorization governing the work.
