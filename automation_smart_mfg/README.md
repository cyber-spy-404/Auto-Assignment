# Smart Manufacturing Coding Challenge Automation (`automation_smart_mfg`)

Minimal, modular Python automation for **Data-Driven Manufacturing in Action** (`Smart_Manufacturing_Seminar_Coding_Challenge_and_Exam_Key (1).docx` Part 1 & `Instructor_Evaluation_Guide.ipynb`).

## Architecture

| Module | Responsibility |
| :--- | :--- |
| `notebook_generator.py` | Builds and executes `Smart_Manufacturing_Solution.ipynb` covering strictly **Tasks A–D** directly from the public UCI AI4I 2020 URL. |
| `run_smart_mfg_automation.py` | CLI entrypoint with interactive student/author prompt (`-y` / `--non-interactive`, `--author`, `--output-root`). |

## Quick Start

```bash
pip install -r automation_smart_mfg/requirements.txt
python automation_smart_mfg/run_smart_mfg_automation.py
```

### Non-Interactive / Custom Author
```bash
python automation_smart_mfg/run_smart_mfg_automation.py --author "Your Name" -y
```
