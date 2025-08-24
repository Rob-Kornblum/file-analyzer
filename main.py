import argparse
import re
from collections import Counter, deque
from pathlib import Path
from typing import Iterable, List, Set, Tuple, Dict, Optional
import os
import sys
import subprocess

import matplotlib.pyplot as plt


WORD_RE = re.compile(r"[a-zA-Z']+")
DEFAULT_STOPWORDS: Set[str] = {
    "the", "a", "an", "and", "or", "but", "if", "then", "else",
    "to", "of", "in", "on", "for", "with", "as", "by", "is", "it",
    "this", "that", "these", "those", "at", "from", "be", "are",
    "was", "were", "am", "i", "you", "he", "she", "we", "they",
    "not", "no", "do", "does", "did", "have", "has", "had"
}


def read_text(path: Path, encoding: Optional[str] = None) -> str:
    try:
        return path.read_text(encoding=encoding or "utf-8", errors="ignore")
    except Exception:
        # Fallback encodings if needed
        for enc in ["utf-8", "utf-16", "latin-1"]:
            try:
                return path.read_text(encoding=enc, errors="ignore")
            except Exception:
                continue
        raise


def load_stopwords(path: Optional[Path]) -> Set[str]:
    if path and path.exists():
        text = path.read_text(encoding="utf-8", errors="ignore")
        return {w.strip().lower() for w in text.splitlines() if w.strip() and not w.startswith("#")}
    return set(DEFAULT_STOPWORDS)


def tokenize(text: str, min_len: int = 2) -> List[str]:
    tokens = [m.group(0).lower().strip("'") for m in WORD_RE.finditer(text)]
    return [t for t in tokens if len(t) >= min_len]


def filter_stopwords(tokens: Iterable[str], stopwords: Set[str]) -> List[str]:
    return [t for t in tokens if t not in stopwords]


def ngrams(tokens: List[str], n: int) -> Iterable[Tuple[str, ...]]:
    if n <= 1:
        for t in tokens:
            yield (t,)
        return
    window = deque(maxlen=n)
    for t in tokens:
        window.append(t)
        if len(window) == n:
            yield tuple(window)


def count_ngrams(tokens: List[str], n: int) -> Counter:
    return Counter(ngrams(tokens, n))


def _open_file(path: Path) -> None:
    try:
        if sys.platform.startswith("darwin"):
            subprocess.run(["open", str(path)], check=False)
        elif os.name == "nt":
            os.startfile(str(path))  # type: ignore[attr-defined]
        else:
            subprocess.run(["xdg-open", str(path)], check=False)
    except Exception as e:
        print(f"[warn] Could not open {path}: {e}")


def plot_top_counts(counts: Counter, title: str, top_k: int, save_path: Path) -> Path:
    items = counts.most_common(top_k)
    if not items:
        print(f"[warn] No items to plot for: {title}")
        return save_path

    labels = [" ".join(t if isinstance(t, tuple) else (t,)) for t, _ in items]
    values = [v for _, v in items]

    plt.figure(figsize=(10, 6))
    bars = plt.bar(range(len(values)), values)
    plt.xticks(range(len(labels)), labels, rotation=45, ha="right")
    plt.title(title)
    plt.tight_layout()

    # Annotate bars
    for rect, v in zip(bars, values):
        plt.annotate(str(v), (rect.get_x() + rect.get_width() / 2, rect.get_height()),
                     ha="center", va="bottom", fontsize=8, xytext=(0, 2), textcoords="offset points")

    save_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(save_path)
    plt.close()
    print(f"[ok] Saved plot: {save_path}")
    return save_path


def analyze_file(
    input_path: Path,
    output_dir: Path,
    top_k: int = 20,
    ngrams_list: Optional[List[int]] = None,
    min_token_len: int = 2,
    stopwords_path: Optional[Path] = None,
) -> Tuple[Dict[str, Counter], List[Path]]:
    if ngrams_list is None:
        ngrams_list = [1, 2]
    text = read_text(input_path)
    tokens = tokenize(text, min_len=min_token_len)
    stopwords = load_stopwords(stopwords_path)
    tokens = filter_stopwords(tokens, stopwords)

    results: Dict[str, Counter] = {}
    saved_paths: List[Path] = []
    base_name = input_path.stem

    # Find next version number for this file base
    pattern_words = f"{base_name}_top20_words_output_v*.png"
    pattern_combos = f"{base_name}_top20_word_combos_output_v*.png"
    existing_words = list(output_dir.glob(pattern_words))
    existing_combos = list(output_dir.glob(pattern_combos))
    versions = []
    for f in existing_words + existing_combos:
        stem = f.stem
        parts = stem.split('_v')
        if len(parts) == 2 and parts[1].isdigit():
            versions.append(int(parts[1]))
    version = max(versions) + 1 if versions else 1

    # 1gram output
    if 1 in ngrams_list:
        counts = count_ngrams(tokens, 1)
        results['1gram'] = counts
        title = f"Top {top_k} words in {input_path.name}"
        filename = f"{base_name}_top20_words_output_v{version}.png"
        save_path = output_dir / filename
        saved_paths.append(plot_top_counts(counts, title, top_k, save_path))

    # 2gram output
    if 2 in ngrams_list:
        counts = count_ngrams(tokens, 2)
        results['2gram'] = counts
        title = f"Top {top_k} word combos in {input_path.name}"
        filename = f"{base_name}_top20_word_combos_output_v{version}.png"
        save_path = output_dir / filename
        saved_paths.append(plot_top_counts(counts, title, top_k, save_path))

    return results, saved_paths


def prompt_for_file(input_dir: Path) -> Optional[Path]:
    txt_files = sorted(input_dir.glob("*.txt"))
    if not txt_files:
        print(f"[error] No .txt files found in {input_dir.resolve()}")
        return None
    print("\nAvailable .txt files:")
    for idx, f in enumerate(txt_files, 1):
        print(f"  [{idx}] {f.name}")
    while True:
        choice = input(f"Select a file by number (1-{len(txt_files)}) or name: ").strip()
        if choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(txt_files):
                return txt_files[idx - 1]
        else:
            for f in txt_files:
                if f.name == choice:
                    return f
        print("Invalid selection. Please try again.")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Analyze text files and visualize common words/phrases.")
    p.add_argument("--input", "-i", required=False, default=None, type=Path, help="Path to the input text file")
    p.add_argument("--out", "-o", default=Path("output"), type=Path, help="Directory to save plots")
    p.add_argument("--top-k", "-k", default=20, type=int, help="Number of top items to show")
    p.add_argument("--ngrams", "-n", default="1,2", type=str, help="Comma-separated n-gram sizes, e.g., 1,2,3")
    p.add_argument("--min-len", default=2, type=int, help="Minimum token length")
    p.add_argument("--stopwords", "-s", type=Path, default=None, help="Optional stopwords file (one per line)")
    p.add_argument(
        "--input-dir", "-I", type=Path, default=Path("files"),
        help="Directory where users place input files; --input can be a filename relative to this directory"
    )
    return p.parse_args()


def main() -> None:
    args = parse_args()
    # Ensure output directory exists early
    args.out.mkdir(parents=True, exist_ok=True)

    # Track existing PNGs and PDFs before analysis
    existing_pngs = set(p.resolve() for p in args.out.glob("*.png"))
    existing_pdfs = set(p.resolve() for p in args.out.glob("*.pdf"))

    # If --input is not provided, prompt interactively
    input_path = args.input
    if input_path is None or (isinstance(input_path, Path) and str(input_path) == ""):
        print("--input not provided. Listing files in directory for selection...")
        input_path = prompt_for_file(args.input_dir)
        if not input_path:
            print("[error] No file selected. Exiting.")
            return
        args.input = input_path

    # Resolve input path: accept absolute or CWD; otherwise look under --input-dir (.files by default)
    input_path = args.input
    if not input_path.exists():
        if not input_path.is_absolute():
            candidate = args.input_dir / input_path
            if candidate.exists():
                input_path = candidate
            else:
                args.input_dir.mkdir(parents=True, exist_ok=True)
                print(f"[error] Input file not found: {args.input}")
                print(f"        Looked in: {Path.cwd() / args.input}")
                print(f"        And in:    {args.input_dir.resolve() / args.input.name}")
                print(f"        Place your file in {args.input_dir.resolve()} and run, e.g.:")
                print(f"          python3 main.py --input {args.input.name}")
                return
        else:
            print(f"[error] Input file not found: {input_path}")
            return

    ngrams_list = [int(x.strip()) for x in args.ngrams.split(",") if x.strip().isdigit() and int(x.strip()) >= 1]
    if not ngrams_list:
        raise ValueError("Please specify at least one valid n-gram size (e.g., --ngrams 1,2)")

    results, saved_paths = analyze_file(
        input_path=input_path,
        output_dir=args.out,
        top_k=args.top_k,
        ngrams_list=ngrams_list,
        min_token_len=args.min_len,
        stopwords_path=args.stopwords,
    )
    for key, counter in results.items():
        print(f"\nTop items for {key}:")
        for item, count in counter.most_common(min(10, args.top_k)):
            label = " ".join(item) if isinstance(item, tuple) else item
            print(f"  {label}: {count}")

    # Track new PNGs and PDFs and open them automatically
    new_pngs = set(p.resolve() for p in args.out.glob("*.png")) - existing_pngs
    new_pdfs = set(p.resolve() for p in args.out.glob("*.pdf")) - existing_pdfs
    for img_path in sorted(new_pngs | new_pdfs):
        print(f"[auto-open] Opening new file: {img_path}")
        _open_file(img_path)

if __name__ == "__main__":
    main()
