# CP-Tabu-Model — Hybrid CP-SAT + Tabu Search Course Timetabling Model

Thesis project implementing a hybrid Constraint Programming (CP-SAT) and Tabu Search
approach for university course timetabling.

## 1. Prerequisites

- **Python 3.14.4** (this project requires a fairly recent Python. If you have an older version
  installed, some packages may fail to install.)
- **Git**
- **VS Code** with the Python extension installed

## 2. Get access

This is a private repository. You need to be added as a collaborator first.

## 3. Clone the repository

```bash
git clone https://github.com/jdsalipande2/CP-Tabu-Model.git
cd CP-Tabu-Model
```

## 4. Set up a virtual environment

Creating an isolated environment avoids version conflicts with other Python projects
on your machine.

**Windows (PowerShell):**
```powershell
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

You'll know it worked if you see `(venv)` at the start of your terminal prompt.

In VS Code, also select this environment as your interpreter:
`Ctrl+Shift+P` (or `Cmd+Shift+P` on Mac) → `Python: Select Interpreter` → choose the one
inside `./venv`.

> **Note (Windows):** if you ever move or rename this project folder after creating
> the venv, `pip` may break with a "Fatal error in launcher" message. If that happens,
> use `python -m pip install ...` instead of `pip install ...` — this bypasses the
> broken shortcut.

## 5. Install dependencies

```bash
python -m pip install -r requirements.txt
```

This installs the exact package versions used to build and test this project:

```
absl-py==2.4.0
et_xmlfile==2.0.0
immutabledict==4.3.1
numpy==2.4.4
openpyxl==3.1.5
ortools==9.15.6755
pandas==3.0.2
protobuf==6.33.6
python-dateutil==2.9.0.post0
six==1.17.0
typing_extensions==4.15.0
tzdata==2026.2
```

## 6. Branches

- `main` — USE THIS BUT DO NOT MODIFY ANY FILES (Updated version)
- `trial` — DO NOT USE THIS (Old version)

Make sure you're on `main`:
```bash
git checkout main
git pull origin main
```

## 7. Troubleshooting

- **`ModuleNotFoundError`**: make sure your venv is activated and you ran
  `python -m pip install -r requirements.txt` inside it.
- **`Fatal error in launcher` on Windows**: happens if the project folder was moved
  or renamed after the venv was created. Use `python -m pip ...` instead of `pip ...`,
  or delete and recreate the venv.
- **OR-Tools install issues**: confirm your Python version is 3.14.4 to match the
  pinned `ortools` version.
- **Wrong Python interpreter in VS Code**: re-run `Python: Select Interpreter` and
  pick the `venv` one.

## 8. Running an evaluation trial
 
Run these in order. Each step depends on the file(s) produced by the previous one,
so don't skip ahead or run them out of order.
 
### Step 1 — Run CP-SAT
```bash
python cp_sat.py
```
Wait for it to finish. This generates two new files in the folder:
- `initial_schedule.csv`
- `runtime_stats.json`
### Step 2 — Run Tabu Search
```bash
python tabu_search.py
```
Wait for it to finish — **this step typically takes longer than CP-SAT.**
This generates:
- `final_schedule.csv`
### Step 3 — Run the evaluation
```bash
python evaluation.py
```
This is the **last** file to run. It prints the results needed for Chapter 4.
Copy the printed output and paste it into a Word file to save it.
 
You've now completed **one full run**.
 
### Step 4 — Clean up before the next run
**Important:** Once you've copied and safely saved the Step 3 results, run the
cleanup script before starting another run:
 
```bash
python cleanup.py
```
 
This deletes `initial_schedule.csv`, `runtime_stats.json`, and `final_schedule.csv`
automatically. **If you skip this step, your next run's results will be wrong** —
the scripts will read the leftover files from the previous run instead of generating
fresh ones.
 
Then you're ready to repeat Steps 1–3 for the next run.
