# sahelper — Agents & Skills Reference

This directory defines the AI agents and coding skills for the `sahelper` project.

## Agents

| Agent | File | Purpose |
|-------|------|---------|
| Agent 1 | [agent1_plan_design.md](agents/agent1_plan_design.md) | Plan & Design (Python + Streamlit expert) |
| Agent 2 | [agent2_sw_design_refactor.md](agents/agent2_sw_design_refactor.md) | SW Design & Refactoring |
| Agent 3 | [agent3_test_validate.md](agents/agent3_test_validate.md) | Test & Validate |
| Agent 4 | [agent4_requirements_recorder.md](agents/agent4_requirements_recorder.md) | Requirements Recorder |

## Skills

| Skill | Folder | Rule |
|-------|--------|------|
| File Size Limit | [skills/file_size_limit/](skills/file_size_limit/SKILL.md) | No `.py` file may exceed 1500 lines |
| Logging Standard | [skills/logging_standard/](skills/logging_standard/SKILL.md) | Replace `print()` with structured `logging` |

## How to Use

### Activating an Agent

Reference agents by name in your prompt to the AI assistant:

- _"Using Agent 1, design a Streamlit UI for the portfolio page"_
- _"Using Agent 2, refactor automation.py for clean separation"_
- _"Using Agent 3, write tests for the login_google function"_
- _"Using Agent 4, update REQUIREMENTS.md with the new Streamlit feature"_

### Skills are Always Active

Both skills apply automatically to **all Python file edits** regardless of which agent is active.

## Recommended Workflow

```
Agent 4 → capture requirements
    ↓
Agent 1 → design the solution
    ↓
Agent 2 → review and refactor
    ↓
Agent 3 → test and validate
    ↓
Agent 4 → update requirements with implemented status
```
