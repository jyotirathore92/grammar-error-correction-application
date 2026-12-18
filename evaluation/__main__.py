"""Makes all evaluation results again.

python -m evaluation           the score tables, from the saved answers (seconds)
python -m evaluation --rerun   everything, with the real models (about 10 minutes)
"""
import argparse

from evaluation import overcorrection, run_modes, sentences, tables, trace


def main():
    parser = argparse.ArgumentParser(description="Make the evaluation results again.")
    parser.add_argument("--rerun", action="store_true", help="run the models again")
    if parser.parse_args().rerun:
        run_modes.main()
        trace.main()
        overcorrection.main()
    tables.main()
    sentences.main()


if __name__ == "__main__":
    main()
