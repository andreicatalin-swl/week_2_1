# How to run everything

All commands are for PowerShell. Docker Desktop has to be open.

You need two windows: one for the gateway to Claude, which has to stay open, and one for the rest.

## Window 1: the gateway

**1. Go to the root folder of this project.**

**2. Create the Python environment.** Only needed the first time.

```powershell
python -m venv .venv
```

**3. Activate it**

```powershell
.\.venv\Scripts\Activate.ps1
```

**4. Install the Claude package.** Only needed the first time; it can take a few minutes.

```powershell
pip install claude-agent-sdk
```

**5. Start the gateway.** It uses the Claude login that is already on this computer, so there is no API key. Keep this window open.

```powershell
python gateway.py
```

## Window 2: n8n and the workflow

**1. Go to the root folder of this project.**

**2. Choose the inbox.** Skip this step to use the made-up emails in `test_inbox.json`. For the real inbox (change the path if the file is somewhere else):

```powershell
$env:INBOX_FILE = "./assets/inbox.json"
```

**3. Start n8n and wait until it is ready.** This can take up to a minute the first time. Don't skip the second line: loading the workflow too early can crash n8n.

```powershell
docker compose up -d
while (-not (docker compose logs n8n | Select-String "Editor is now accessible")) { Start-Sleep 2 }
```

**4. Load the workflow into n8n.** Only needed the first time, and after `workflow.json` has changed. It replaces the copy in n8n, including changes you made in the editor.

```powershell
docker compose exec -T n8n n8n import:workflow --input=/data/workflow.json | Select-Object -Last 1
```

It should say `Successfully imported 1 workflow.`

**5. Run the workflow**

```powershell
docker compose exec -T -e N8N_RUNNERS_BROKER_PORT=5680 n8n n8n execute --id=BrandeveenTriage | Select-Object -Last 3
```

This takes roughly 5 to 10 seconds per email and shows nothing until it is done. Then you see `"status": "success"`, or the error that stopped it. (The port setting is there because n8n itself already uses the normal one.)

You can also run it in the browser: open [the workflow](http://localhost:5678/workflow/BrandeveenTriage) and click **Execute** at the bottom. The first time, n8n asks you to create an owner account. It only exists on this computer, so the email can be made up.

When it is done, see [Where the results are](#where-the-results-are).

## Stop

Press Ctrl+C in window 1. In window 2:

```powershell
docker compose stop
```

## Stop on an error, or continue

The setting `stop_on_error` decides what happens when Claude gives no answer, or an answer that fails a check. It is off.

- **Off (`false`):** the run continues. If sorting failed, the email keeps the result from the rules. If drafting failed, it goes to Ruben without a draft. This also works when the gateway is not running.
- **On (`true`):** the run stops and shows the error. Useful while testing.

To change it, open `workflow.json`, find `"name": "stop_on_error"` and change `false` to `true` (or back) on the line below it. Save the file, then do steps 4 and 5 in window 2 again.

Some errors always stop the run, for example a fact the flow calculates with that is missing in `knowledge_base.md`.

## Good to know

- **Error `the gateway gave no answer`:** the gateway in window 1 is not running.
- **Error about `knowledge_base.md`:** a fact the flow calculates with is missing there, or the date after "Now" is not the same as `nu` in the inbox.
- **The run stopped with an error:** do step 5 in window 2 again. It continues with the email where it stopped.
- **Back to the made-up emails:** run `Remove-Item Env:INBOX_FILE`, then continue from step 3.

## Where the results are

Everything the flow makes is in the `output/` folder. Git ignores this folder, so the results stay on this computer.

| File | What it is |
|---|---|
| `output/board.html` | The triage board: the page for Ruben, with what to do today, this week and later |
| `output/output.json` | The data behind the board: one entry per email. `choices.md` explains every field |

Open the board in your browser:

```powershell
Start-Process output/board.html
```

- **Both files are replaced by every new run.** Copy them to another folder first if you want to keep them.
- **The board is made at the very end.** If a run stopped with an error, `output.json` has only the emails that were finished, and `board.html` is still the one from the run before.
