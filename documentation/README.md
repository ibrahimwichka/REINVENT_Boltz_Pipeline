# Editing the paper

Edit on your own computer in VS Code. Save, and the PDF updates.

## Set up (once)

1. Install [VS Code](https://code.visualstudio.com) and [git](https://git-scm.com/downloads).
2. Get the project. If you already have it on your computer, run `git pull` in it instead.

   ```bash
   git clone https://github.com/ibrahimwichka/REINVENT_Boltz_Pipeline.git
   ```

3. In VS Code: **File → Open Folder** and pick the `documentation` folder.
4. Install the **LaTeX Studio** extension (by Bipul Raman). VS Code suggests it
   when the folder opens; you can also search for it in the **Extensions** panel.
5. Click **Yes** if VS Code asks to open the git repository in the parent folder.

You do not need to install LaTeX itself.

## Edit and check

1. Open `main.tex` and edit your section.
2. Save (**Cmd+S**, or **Ctrl+S** on Windows). The PDF rebuilds.
3. The first time, click **Download** when the extension asks. You need to be
   online, and the first build takes a few minutes.
4. To see the PDF beside your text, press **Cmd+K** then **V** (**Ctrl+K** then
   **V** on Windows).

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
