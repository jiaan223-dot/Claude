# Step-by-step setup guide

This takes about 30 minutes the first time. You'll need a Windows or Mac
computer, and a debit or credit card to add credit to fal.ai and the Claude API.

---

## Step 1: Download the app

1. Go to your repository on GitHub: **github.com/jiaan223-dot/Claude**
2. Click the **branch** dropdown (it says `main` or similar) and choose
   **`claude/happy-cori-1mxrvp`**.
3. Click the green **Code** button, then **Download ZIP**.
4. Find the ZIP in your Downloads, right-click it and choose **Extract All**
   (Mac: double-click it).
5. Move the extracted folder somewhere easy, like **Documents**. The app is the
   **`ai_video_app`** folder inside it.

## Step 2: Install Python

1. Go to **python.org/downloads** and click the big **Download Python** button.
2. Run the installer.
   - **Windows:** on the first screen, **tick "Add python.exe to PATH"**, then
     click **Install Now**. This tick box is important.
   - **Mac:** click through the installer.
3. Check it worked (Step 4 shows how to open a terminal):
   ```
   python --version        (Windows)
   python3 --version       (Mac)
   ```
   It should print something like `Python 3.13.1`.

## Step 3: Install ffmpeg (the video tool)

- **Windows:** open **PowerShell** (press the Windows key, type *PowerShell*,
  press Enter) and run:
  ```
  winget install ffmpeg
  ```
  Then **close PowerShell and open it again** so it finds ffmpeg.
- **Mac:** first install Homebrew: go to **brew.sh**, copy the command on the
  front page, paste it into **Terminal**, and follow what it says. Then run:
  ```
  brew install ffmpeg
  ```

Check it worked:
```
ffmpeg -version
```
It should print a version number, not "not recognized" or "not found".

## Step 4: Open a terminal in the app folder

- **Windows:** open the `ai_video_app` folder in File Explorer, click the
  **address bar** at the top, type `powershell` and press **Enter**.
- **Mac:** right-click the `ai_video_app` folder and choose
  **New Terminal at Folder**. If you don't see it, open Terminal, type `cd `
  (with a space), drag the folder into the window, and press Enter.

Every command from here on is typed in this window.

## Step 5: Install the app's packages

```
python -m pip install -r requirements.txt       (Windows)
python3 -m pip install -r requirements.txt      (Mac)
```
Wait until it finishes. Some yellow warnings are normal.

## Step 6: Free test run (Demo mode)

1. Start the app:
   ```
   python app.py        (Windows)
   python3 app.py       (Mac)
   ```
2. Wait for a line like `Running on local URL: http://127.0.0.1:7860`.
3. Open **http://127.0.0.1:7860** in your browser.
4. Make sure **Demo mode** is ticked, then click **Generate video**.
5. After about a minute, a test video with placeholder pictures appears.

If that works, your setup is correct. To stop the app, click the terminal
window and press **Ctrl + C**.

## Step 7: Add your keys

The app reads your keys from a file called `.env` in the `ai_video_app` folder.

**Create the .env file:**
```
copy .env.example .env      (Windows)
cp .env.example .env        (Mac)
```
Open it with Notepad (Windows: `notepad .env`) or TextEdit (Mac: `open -e .env`).

**fal.ai key (voice, images, video clips):**
1. Sign up at **fal.ai**.
2. Add credit under **Billing**. $10 is plenty to start.
3. Go to **Keys** in the dashboard, create a key, and copy it.
4. Paste it into `.env` right after `FAL_KEY=` (no spaces, no quotes).

**Claude key (writes the script):**
1. Go to **platform.claude.com** and create an account. This is separate from a
   claude.ai account.
2. Add credit under **Billing**. The minimum is about $5, which covers a lot of
   scripts.
3. Go to **API Keys** (platform.claude.com/keys/api-keys), create a key, and copy it.
4. Paste it into `.env` right after `ANTHROPIC_API_KEY=`.

   *Mac alternative, no key needed:* run `brew install anthropics/tap/ant`,
   then `ant auth login`, and approve in the browser tab that opens. Leave
   `ANTHROPIC_API_KEY=` empty. If you use Claude Code on this computer and it
   ever warns that its own login is expiring, run `/login` in Claude Code first.

Your `.env` should look like this (with your own keys):
```
FAL_KEY=abc123...
ANTHROPIC_API_KEY=sk-ant-...
```
**Save the file.** Never share it, post it or upload it anywhere: anyone with
these keys can spend your credit.

## Step 8: Make your first real video

1. Start the app again (`python app.py`) and open **http://127.0.0.1:7860**.
2. **Untick Demo mode.**
3. Type the two fighters, pick the winner (or let Claude decide), and set
   **Shots to 4** for your first try. It's cheap, and you can check that
   everything works.
4. Click **Generate video**. The progress box shows each step. It usually takes
   a few minutes, mostly waiting for the video clips.
5. When it's done, the video plays in the app. It's also saved in
   `ai_video_app/runs/<fighter1>_vs_<fighter2>/`.

When the 4-shot test looks good, go up to 10–14 shots for a full 45–70 second video.

## Step 9: Post it on TikTok

- On a computer: go to **tiktok.com/upload** and upload the `.mp4`.
- Or send it to your phone (Google Drive, AirDrop, or email it to yourself)
  and post from the TikTok app.

---

## If something goes wrong

| What you see | What to do |
|---|---|
| `'python' is not recognized` (Windows) | Try `py` instead of `python`. Or reinstall Python with **Add python.exe to PATH** ticked. |
| `ffmpeg` not found | Close the terminal and open a new one. If that doesn't help, install it again (Step 3). |
| "FAL_KEY is missing" | The file must be named exactly `.env`, not `.env.txt`. In File Explorer, turn on **View → File name extensions** to check. |
| "credit balance is too low" | Add credit to your Claude account under Billing. |
| A shot fails with a content or policy error | The AI video service may block famous names. Run it again; if it keeps failing, describe the characters' looks instead of naming them. |
| A shot fails with "not found" or an input error | The fal.ai model name or its settings changed. Open the model's page on fal.ai, copy its current ID into `VIDEO_MODEL` (or `IMAGE_MODEL` / `TTS_MODEL`) in `config.py`, and check its inputs match `VIDEO_ARGS`. |
| The run stopped partway | Run the same matchup again. Finished shots are reused, so you only pay for the missing ones. |
| Want a new script for the same matchup | Delete `script.json` in that matchup's `runs/` folder, then run again. |
| "Address already in use" | The app is already running in another window. Use that one, or close it with Ctrl + C. |
