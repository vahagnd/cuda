# CUDA Study: course rules

@AGENTS.md

How the app works is in [AGENTS.md](AGENTS.md), imported above. This file holds the rules of **this course**. The git rules of the repo are in [../AGENTS.md](../AGENTS.md) and apply here too.

> **Ask if anything is unclear.** If you're unsure whether a rule is general or only for this course, ask before doing the work.

## Course files

- The course is the repo around this folder: a fork of `gagikh/cuda`. Its files are **read only** for the app and for work on the app: never modify, rename or delete anything outside `study/`. To try something on them, copy them to a scratch folder first.
- Updates come from the original repo, brought in by the user. After one, run `make tests-content`: a failure shows which heading, link or question changed.
- The course has no slides and no videos of its own. Its material is Markdown, SVG diagrams, `template.cu` files and a few interactive HTML pages.

## Days

- A day is a folder `dayNN` with a `README.md`; the title comes from its first heading (`# Day 3: …`). There are 15.
- After the days come the reference documents, in this order: Course Overview (`README.md`), Glossary, API Index, Intrinsics, Architecture, Performance, Tasks, Midterm, Final Exam. They are listed in `REFERENCES` in [course.py](backend/services/course.py).

## Language

- The course is written in English and Armenian, mixed. It is shown as it is.
- The app's own interface is in English.
- Model answers are in **Armenian, with technical terms in English** (kernel, warp, shared memory), the way the course writes them.

## Videos

- Videos are English, picked by hand: 1 to 3 per day, only where one matches the day's topic well. Otherwise leave the day out; Day 11 (textures) and Day 15 (stream-ordered allocation) have none for this reason.
- Prefer NVIDIA, university courses and GPU MODE. "Programming Massively Parallel Processors" (Izzat El Hajj's lectures) is the main source. Skip re-uploads of other people's videos.
- Every video must be embeddable (see "Adding videos" in AGENTS.md). Record its exact title, channel, duration and section.

## Mock exam questions

- Exactly the 40 theory questions of [FINAL.md](../FINAL.md), word for word, with their number in front (`**Q8.**`), under the day FINAL.md names. No questions of our own, none from the midterm or the self-checks.
- The model answers are ours, not the course's. Base them on the day's README and the reference documents, and follow the marking scheme in FINAL.md: definitions first, then the explanation with an example or a calculation.
- Check every computed result by running it before adding it.
- Each question names the section that answers it.
