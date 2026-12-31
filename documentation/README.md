# Editing the paper

Edit on your own computer in VS Code. Save, and the PDF updates.

## Set up (once)

1. Install [VS Code](https://code.visualstudio.com) and [git](https://git-scm.com/downloads).
2. Install `tectonic`, which turns the LaTeX into a PDF.
   - **Mac** (needs [Homebrew](https://brew.sh)): `brew install tectonic`
   - **Windows** (in PowerShell, using [Scoop](https://scoop.sh)): `scoop install tectonic`
3. Get the project. If you already have it on your computer, skip this.

   ```bash
   git clone https://github.com/ibrahimwichka/REINVENT_Boltz_Pipeline.git
   ```

4. In VS Code: **File → Open Folder** and pick the `documentation` folder.
   - Click **Install** when it suggests the **LaTeX Workshop** extension.
   - Click **Yes** if it asks to open the git repository in the parent folder.

## Edit and check

1. Open `main.tex` and edit your section.
2. Save (**Cmd+S**, or **Ctrl+S** on Windows). The PDF rebuilds.
3. View it with the **View LaTeX PDF** button at the top right. The first build
   takes a few minutes; later ones are quicker.

If the build fails, open **View → Problems**. It shows the line to fix.

Citations go in `references.bib`. Images go in `figures/`.

## Send your changes

Open the **Source Control** panel (the branch icon on the left).

1. Click **Sync Changes** or **... → Pull** before you start writing.
2. When your section builds, click **+** next to the files you changed.
3. Type a short message and click **Commit**.
4. Click **Sync Changes**. This pushes to GitHub.

If you work from your own fork, open a pull request on GitHub afterwards.

If you and someone else changed the same lines, VS Code highlights both
versions. Keep the text you want, save, then commit and sync again.

## Rules

- Edit only your own sections (see `Writing_Assignments.tex`).
- The repository is public: anyone can read what you push.
