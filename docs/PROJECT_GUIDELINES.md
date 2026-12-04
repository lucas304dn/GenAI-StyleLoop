# Research Project — Guidelines & Deadlines (4036GENAIY 2026-27 S1, Rob Saunders)

## Deadlines & grading
| Date | What | Weight |
|---|---|---|
| Mon 21 Sep | 3 ideas on discussion forum | 5% ✅ |
| Mon 26 Oct | Slides group project proposal | 15% ✅ |
| Wed 28 / Fri 30 Oct | Present proposal | ✅ |
| **Tue 8 Dec 23:59** (Brightspace; course PDF said Mon 7) | **Submit slides for project demo / results** | **30%** |
| **Wed 9 / Fri 11 Dec** | **Present project demo / results** | (incl. above) |
| **Wed 23 Dec** | **Final report (implementation, experiments, results)** | **50%** |

## Description
Implement a creative support tool. Explore combining **multiple computational systems** to support human creativity. **One system must be Generative AI** (trained on task-specific data, fine-tuned, or pre-trained).

## Timeline
- W1 brainstorming · W2 pitches · W3-4 groups/planning · W5 spec/tech research · W6 proposals
- W7–9 core development · **W10–11 user testing, experiments, iteration** · **W12 presentation/demo**
- W13–15 documentation, final refinement

## Creativity Support Tools (Shneiderman 2007)
- Productivity tools: clear task, well-defined success metrics, known users.
- Creativity support tools: ill-defined domain/requirements, vague success measures, unpredictable users.

## Developing the idea — four questions
1. **Type of research:** explore outputs of a generative system / its parameters / ways of interacting with it / explainability.
2. **Creative activity:** by domain (go specific: genre → sub-genre), by stage (ideation, refinement/exploration, detailing/finalisation), by context (plug-in, workflow integration).
3. **Person:** familiar with gen systems (technical) vs. no experience (simple interface). Build **personas**.
4. **Background research:**
   - Existing CSTs (papers, HF, GitHub, commercial): for each → activities supported & how, GenAI techniques, intended users, limitations/gaps. How do we differ? What limitations do we address? **Which systems are baselines for comparison?** (If none in domain, look further afield.)
   - Technical resources: datasets, pre-trained models, APIs, frameworks, licensing. No dataset = opportunity (building one can be a contribution; document it).
   - Research literature: creativity research, HCI in creative domains, GenAI → Literature Review.

## Scope
Project types: **Proof-of-Concept** (small model/toy domain, e.g. Qwen3.5-0.8B/2B, focus on creative workflow) · (Re)Implementation of existing example · Ambient creative support · Multi-agent creative system (generator/critic/curator).
Ask: compute resources? **how to evaluate success?** minimum viable version? fallback for hard tech challenges?

Creative support strategy (how does it enhance creativity, responsive vs proactive):
- Inspiration & ideation (novel starting points, unexpected combinations, mood boards)
- Skill augmentation (results beyond user's abilities)
- Workflow integration (fits existing process, keeps flow)
- Exploration support (new directions, "what if", safe experimentation without commitment)

## Project management
- Resources: lab machines, Colab/Kaggle free GPU; inference with pre-trained models needs little compute.
- User interaction: Jupyter/ipywidgets, **Streamlit/Gradio**, Flask/FastAPI.
- **Git required, link submitted. Commit history over the semester expected — otherwise must explain at grading.**
- Large files: Git LFS, Drive/OneDrive (<5GB), HF Datasets.

## Final submission (23 Dec)
1. **Repository link** with commit history. **README**: how to run (requirements, dependencies), user instructions, and at the end **major milestones + task allocation among members**. Python encouraged (JS ok for web service). Must be runnable locally.
2. **Report as academic paper:**
   - a. Aims: problem, creative activity, person, how it supports creativity
   - b. Background: similar systems, resources (datasets, models, implementations), literature
   - c. Implementation: project type, resources used (acknowledge sources + how modified/extended), what we built
   - d. Example outputs (exploring capabilities AND limitations; extra files allowed)
   - e. Reflection & future work: what worked/didn't vs aims, achievements, limitations, what we'd do differently, extensions/improvements, **reflection on using GenAI to build the system**
