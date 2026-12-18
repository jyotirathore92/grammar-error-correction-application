# Grammar Error Correction

A web app that finds, explains and corrects grammar mistakes in English text. Assignment for the course NLP Applications.

It has three parts: a page in HTML, CSS and JavaScript, a Flask API, and an NLP engine. The engine combines a pretrained T5 model with LanguageTool. A gate then scores every suggested change and rejects the doubtful ones, so that correct sentences stay as they are.

| You type | The app answers | Type of mistake |
|---|---|---|
| She go to college every day. | She **goes** to college every day. | Subject-verb agreement |
| He run yesterday. | He **ran** yesterday. | Verb tense and aspect |
| He bought an university book. | He bought **a** university book. | Article and determiner |
| The students completed their assignments. | Unchanged | No error |

## What you need

- Python 3.13 (the version we tested)
- Java 17 or later, for LanguageTool. Check it with `java -version`.
- About 4 GB of free disk space
- An internet connection for the installation and the first start

No graphics card is needed.

## Installation

We built the app on Windows 11 and also ran it on a Linux machine in the BITS Prayogshala lab.

### Windows (PowerShell)

```powershell
git clone https://github.com/jyotirathore92/grammar-error-correction-application.git
cd grammar-error-correction-application
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

### Linux, for example the BITS Prayogshala lab (bash)

On Linux the paths use `/`, and the environment's programs are in `.venv/bin/`, not `.venv\Scripts\`.

```bash
git clone https://github.com/jyotirathore92/grammar-error-correction-application.git
cd grammar-error-correction-application
python3 --version                # needs 3.11 or later; we used 3.13
java -version                    # needs 17 or later
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

If a step fails:

| Message | Fix |
|---|---|
| `ensurepip is not available` | `sudo apt install python3-venv` |
| `java: command not found` | `sudo apt install openjdk-17-jre-headless` |
| No space left on the disk | On Linux, the normal `torch` also installs graphics-card libraries of several GB. Install the smaller CPU version first: `.venv/bin/python -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu`, then run the `-r requirements.txt` command again. |

On macOS, use the Linux commands.

## Running the app

Windows:

```powershell
.venv\Scripts\python -m flask --app backend.app run --port 5001
```

Linux:

```bash
.venv/bin/python -m flask --app backend.app run --port 5001
```

Then open http://localhost:5001.

- **The first start takes several minutes**, because it downloads the T5 model (about 1.7 GB) and LanguageTool (about 400 MB). Later starts take about 10 seconds.
- Do not add `--debug`, because it loads the models twice.
- A short sentence takes about half a second. The limit is 2,000 characters, which take about 30 seconds.

## The API

`POST /correct` with the header `Content-Type: application/json`:

```json
{"text": "She go to college every day."}
```

The response, with the explanation shortened:

```json
{
  "results": [
    {
      "original": "She go to college every day.",
      "error_category": "Subject-verb agreement",
      "corrected": "She goes to college every day.",
      "has_error": true,
      "errors": [
        {
          "start": 4,
          "end": 6,
          "original": "go",
          "replacement": "goes",
          "category": "Subject-verb agreement",
          "explanation": "..."
        }
      ]
    }
  ]
}
```

If something is wrong with the request, the response is `{"error": "message"}`.

## Tests and evaluation

| Command, after `.venv\Scripts\python -m` (Windows) or `.venv/bin/python -m` (Linux) | What it does |
|---|---|
| `pytest` | Runs the normal tests, in seconds |
| `pytest -m slow` | Runs the tests that load the real models |
| `evaluation` | Makes the result tables from the saved answers |
| `evaluation --rerun` | Runs the whole evaluation again, in about 10 minutes |
| `dataset.prepare` | Downloads the dataset and chooses the practice sentences again |
| `dataset.tune` | Looks for the best cut-offs for the gate, in about 7 minutes |

The scores on 60 new sentences are in [evaluation/results/tables.md](evaluation/results/tables.md). Every sentence with our output is in [evaluation/results/sentences.md](evaluation/results/sentences.md), and in `sentences.html` for a browser.

## Folders

| Folder | Content |
|---|---|
| `frontend/` | The web page |
| `backend/` | The Flask API, with the NLP engine in `backend/nlp/` |
| `dataset/` | Preparing the dataset and tuning the gate |
| `data/` | The 300 practice sentences |
| `evaluation/` | The test sentences, the scoring and the results |
| `tests/` | The automatic tests |
| `dev/` | A fake server that was used to build the page first |

## Credits and licences

- **JFLEG dataset**, licence [CC BY-NC-SA 4.0](http://creativecommons.org/licenses/by-nc-sa/4.0/), from [github.com/keisks/jfleg](https://github.com/keisks/jfleg). We used the [copy on Kaggle](https://www.kaggle.com/datasets/pranav082001/grammaratical-error-correction-dataset). `data/tuning_set.csv` contains 300 sentences from it, with tidied spacing and punctuation and our own labels, and is under the same licence.
  - Courtney Napoles, Keisuke Sakaguchi and Joel Tetreault. 2017. JFLEG: A Fluency Corpus and Benchmark for Grammatical Error Correction. EACL.
  - Michael Heilman, Aoife Cahill, Nitin Madnani, Melissa Lopez, Matthew Mulholland and Joel Tetreault. 2014. Predicting Grammaticality on an Ordinal Scale. ACL.
- **T5 model**: [vennify/t5-base-grammar-correction](https://huggingface.co/vennify/t5-base-grammar-correction) by Vennify AI, trained on JFLEG, licence CC BY-NC-SA 4.0. We use it as it is and did not train it further.
- **Other tools**: [LanguageTool](https://languagetool.org) for grammar rules, [ERRANT](https://github.com/chrisjbryant/errant) for naming and scoring changes, and [spaCy](https://spacy.io) for splitting sentences.

The dataset and the model may not be used commercially.
