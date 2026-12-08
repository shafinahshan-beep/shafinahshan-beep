# Setup (about 10 minutes)

1. **Create the special repo.** On GitHub make a new **public** repo named exactly
   `shafinahshan-beep` (same as your username). Tick "Add a README".
2. **Upload these files** keeping the folders: `README.md`, `assets/`, `.github/workflows/snake.yml`, `tools/`.
3. **Allow the snake to push.** Repo → Settings → Actions → General → Workflow permissions →
   "Read and write permissions" → Save.
4. **Run the snake once.** Actions tab → "Generate snake" → Run workflow. After ~1 min an `output`
   branch appears and the snake shows up on your profile. It then refreshes every 12 hours.
5. **Fill in your links.** In `README.md` replace `YOUR-LINKEDIN` and `YOUR-EMAIL`.
6. **(Optional) Real ASCII portrait.** `pip install pillow`, then
   `python tools/make_portrait.py my-photo.jpg` (add `--invert` if it looks like a negative).
   Commit the new `assets/portrait.svg`.
7. **Edit your about card.** Open `assets/about.svg` in any text editor. The text is plain
   `<text>` lines, so you can change the title, stack chips and highlights directly.

Tip: also pin your best 4-6 repos (Profile → Customize your pins). That pinned grid is half of
what makes the reference profile look good.
