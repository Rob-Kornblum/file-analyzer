# File Analyzer — Words, Phrases, and Pictures

Welcome! This tool reads plain-text files, counts the most common words and phrases, and saves friendly charts you can share. It’s perfect for poking at essays, notes, or any text you’re curious about.

## Quick Start

- Requirements: Python 3.9+
- Input folder: `files` (put your `.txt` files here)
- Output folder: `output` (charts appear here as PNGs)

### 1) Set up the environment

macOS/Linux:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Windows:

```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2) Add your files

Place your `.txt` files in the `files` folder.

### 3) Run the analyzer

You can now run the analyzer without specifying a file:

```bash
python main.py
```

The tool will list available `.txt` files in the `files` folder and prompt you to select one interactively.

Or, you can specify a file directly:

```bash
python main.py --input test_file.txt
```

Other options (see --help for all):
- `--top-k 10` to show top 10 items
- `--ngrams 1,2,3` to analyze unigrams, bigrams, trigrams
- `--open` to open charts after saving

### 4) View the results

Charts (PNG images) will be saved in the `output` folder. Each run creates two files:
- `filename_top20_words_output_v<version>.png` — top 20 single words (1grams)
- `filename_top20_word_combos_output_v<version>.png` — top 20 word pairs (2grams)

The `<version>` number increments with each run, so all previous results are kept for reference.

## Troubleshooting

- If you see missing package errors, ensure you ran `pip install -r requirements.txt` inside your virtual environment.
- For permission errors, check that you have read/write access to the `files` and `output` folders.
- For Python errors, confirm you are using Python 3.9 or newer.

## Dependencies

See `requirements.txt` for a full list of required packages.

---

Feel free to contribute or open issues for suggestions!
