# Writing the paper: how to edit, render and push

The manuscript is the `documentation/` folder of the project repo:

```
REINVENT_Boltz_Pipeline/
├── iterations/, threshold/, ...   <- code and data
└── documentation/                 <- the paper
    ├── main.tex                   <- the manuscript
    ├── references.bib             <- citations
    ├── figures/                   <- images used by main.tex
    ├── Writing_Assignments.tex    <- who writes what
    ├── tutorials/, reference/     <- background reading
    └── paper.sh                   <- render, check, push
```

**This repo is public.** Anything you push, drafts and unpublished results
included, can be read by anyone and stays in the history.

## The 30-second version

```bash
cd documentation
./paper.sh sync                          # 1. get the latest
# 2. edit your subsection in main.tex
./paper.sh build                         # 3. render -> build/main.pdf
./paper.sh save "Draft Methods 2.3"      # 4. push to GitHub
```

## One-time setup

Do this on **each machine** you write on (your laptop, Anvil, or both).

### 1. Make sure you can push

You need to be a collaborator on the repo (ask Ibrahim). If you already push your
results from this machine, you are set; skip to step 2.

```bash
ssh-keygen -t ed25519
```

Press Enter at the prompts, or set a passphrase. If it says the file already
exists, do not overwrite it; use the key you have.

```bash
cat ~/.ssh/id_ed25519.pub
```

Copy that line into <https://github.com/settings/ssh/new>. Share only the `.pub`
file, never the other one. Then test:

```bash
ssh -T git@github.com
```

It should greet you by username. If git has never been set up on this machine:

```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

### 2. Get the folder

On **Anvil**, go to your copy of the repo (replace `ibrwic` with your folder code):

```bash
cd /anvil/projects/x-bio220114/ibrwic/REINVENT_Boltz_Pipeline
```

On **your own computer**, `cd` to your copy. If you do not have one:

```bash
git clone git@github.com:ibrahimwichka/REINVENT_Boltz_Pipeline.git
```

```bash
cd REINVENT_Boltz_Pipeline
```

Then get the latest:

```bash
git pull
```

If git says untracked files in `documentation` would be overwritten, rename your
old folder with `mv documentation documentation_old` and pull again.

**If you work from your own fork,** also add the shared repo once, and pull from
it instead. `paper.sh` then syncs and pushes the paper there directly, with no
pull request.

```bash
git remote add upstream git@github.com:ibrahimwichka/REINVENT_Boltz_Pipeline.git
```

```bash
git pull upstream main
```

### 3. Install and test

```bash
cd documentation
```

```bash
./paper.sh setup
```

```bash
./paper.sh build
```

The first build downloads the LaTeX packages and takes a few minutes. Later
builds are much faster. On Anvil, building on the login node is fine (it is a
small job); run it there, not in a SLURM job, because it may need the internet.

### Installing the compiler

`./paper.sh setup` uses Homebrew on a Mac, and conda everywhere else (on Anvil it
loads the `anaconda` module for you).

- **Mac without Homebrew or conda:** install Homebrew from <https://brew.sh>, then
  run setup again.
- **Windows:** use WSL (Ubuntu) and follow the steps above. Install
  [Miniforge](https://github.com/conda-forge/miniforge) inside WSL first.

## Daily work

| Command | What it does |
|---|---|
| `./paper.sh sync` | Pull everyone's changes. **Do this before you start.** |
| `./paper.sh build` | Render `build/main.pdf`. |
| `./paper.sh watch` | Re-render every time you save. |
| `./paper.sh open` | Open the PDF. |
| `./paper.sh check` | List broken references, citations and leftover TODOs. |
| `./paper.sh build clean` | Render without the guidance boxes. |
| `./paper.sh build plan` | Render the writing plan. |
| `./paper.sh save "message"` | Compile, commit, pull, compile again, push. Only touches `documentation/`. |

`save` refuses to push a paper that does not compile, so you cannot break the
build for everyone by accident.

Push often: after each paragraph or so. Small pushes rarely collide.

## Editing and viewing the PDF

**On your computer:** any text editor works. In VS Code, open the
`documentation` folder, run `./paper.sh watch` in the terminal, and open
`build/main.pdf` beside `main.tex`. (A PDF viewer extension lets VS Code show it.)

**On Anvil,** pick one:

- **VS Code Remote-SSH** (easiest; setup is in the Anvil tutorial, Part 1). Open
  the `documentation` folder and work exactly as above.
- **Browser only:** <https://ondemand.anvil.rcac.purdue.edu>, then *Files*. Go to
  your `documentation` folder to edit `main.tex` and to download
  `build/main.pdf`. Run `./paper.sh` from *Clusters → Anvil Shell Access*.
- **Terminal only:** edit with `nano main.tex`, then copy the PDF to your laptop
  (run this on the laptop):

```bash
scp x-YOURID@anvil.rcac.purdue.edu:/anvil/projects/x-bio220114/YOURCODE/REINVENT_Boltz_Pipeline/documentation/build/main.pdf .
```

If you write on both your laptop and Anvil, `save` on one before you `sync` on
the other.

## Not stepping on each other

- Edit only your own subsections (see the writing plan).
- Put **each sentence on its own line**. Git merges line by line, so this makes
  clashes smaller and rarer. Edits on the same or neighbouring lines still clash;
  see below for the fix.
- Do not re-wrap or reformat text you do not own.
- Tell the group before changing anything above `\begin{document}`.
- If you use an assistant, paste back only your subsection, never a whole
  regenerated `main.tex`. Check that every citation it gives you really exists.
- Every number must come from a file in the code repo. Never type one from memory.

## If something goes wrong

**It says you and a teammate changed the same lines.** (Lines right next to each
other count.) Open the file and search
for `<<<<<<<`. You will see two versions:

```
<<<<<<< HEAD
the version already on GitHub
=======
your version
>>>>>>> your commit message
```

Edit it into the text you want, delete the three marker lines, then:

```bash
./paper.sh save "merge"
```

**It does not compile.** Read the first `error:` line; it gives the line number.
The usual causes are an unbalanced `{` `}`, a bare `%`, `_` or `&` (write `\%`,
`\_`, `\&`), or pasted curly quotes and symbols.

**Undo my edits since the last save** (this throws them away):

```bash
git restore main.tex
```

**See or recover an older version.** Nothing pushed is ever lost:

```bash
git log --oneline main.tex
```

```bash
git show abc1234:main.tex > old_main.tex
```

**`Permission denied (publickey)`.** Redo step 2 on this machine.

**Push is refused (`403` or `permission denied`).** You are not a collaborator
yet, or have not accepted the invitation at
<https://github.com/ibrahimwichka/REINVENT_Boltz_Pipeline/invitations>.

**It says you have unpushed commits outside `documentation/`.** You committed
code or data and have not pushed it. `save` will not publish that for you; push it
your usual way, then run `save` again.
