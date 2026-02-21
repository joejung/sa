---
name: file_size_limit
description: Coding rule enforcing a maximum of 1500 lines per Python source file. Apply this skill whenever creating or editing .py files to ensure files stay maintainable and modular.
---

# Skill: File Size Limit (1500 Lines)

## Rule

**No Python source file (`.py`) may exceed 1500 lines.**

This is a hard project-wide constraint enforced by all agents.

## Why This Matters

- Large files are harder to review, test, and maintain
- Exceeding 1500 lines is a strong signal that a file has **too many responsibilities**
- Smaller files lead to cleaner imports, better testability, and easier refactoring

## How to Apply This Skill

### When Creating a New File

1. Estimate the total lines the file will have when complete
2. If the estimate exceeds 1500 lines, split into multiple files **before writing**
3. Common split strategies:
   - **By responsibility**: separate UI, logic, and data access
   - **By domain**: e.g. `portfolio.py`, `auth.py`, `stock.py`
   - **By type**: `models.py`, `utils.py`, `constants.py`

### When Editing an Existing File

1. Count lines before and after the edit
2. If the edited file would exceed 1500 lines, **stop and split first**
3. Extract the most self-contained section into a new file
4. Update all imports accordingly

### When Reviewing Code (Agent 2)

Run this check after any edit:

```powershell
# Count lines in all Python files
Get-ChildItem -Path . -Filter *.py -Recurse | ForEach-Object {
    $lines = (Get-Content $_.FullName | Measure-Object -Line).Lines
    if ($lines -gt 1200) {
        Write-Host "WARNING: $($_.Name) has $lines lines"
    }
    if ($lines -gt 1500) {
        Write-Host "ERROR: $($_.Name) EXCEEDS 1500 lines — must split!"
    }
}
```

## File Split Naming Convention

When splitting a file `module.py`, name the sub-files:

| Original File | Split Into |
|---|---|
| `automation.py` | `automation_browser.py`, `automation_auth.py`, `automation_portfolio.py` |
| `main.py` | `main.py` (entry point only), `routes.py`, `models.py` |
| `app.py` (Streamlit) | `app.py` (entry), `ui_sidebar.py`, `ui_dashboard.py` |

## Tracking

Each time a file is split, add an entry to `.agents/file_split_log.md`:

```
## YYYY-MM-DD — Split: original_file.py
- Reason: exceeded / approaching 1500 lines
- Split into: file_a.py (N lines), file_b.py (N lines)
- Approved by: Agent 2
```
