"""Check if the root name of the project and the project’s own file name contains readable English words.

Catalogues and documents for layout and experimental inspection to validate project maintenance, external originals processed according to their respective layout rules.
"""

from functools import lru_cache
import re


ENGINEERING_WORDS = frozenset({
    "dataset", "datasets", "filename", "filenames", "metadata", "postprocessing",
    "precheck", "preprocessing", "runtime", "runtimes", "tokenization", "tokenizer",
    "tokenizers", "wildcard", "wildcards", "workflow", "workflows",
})
INITIALISMS = frozenset({"ai", "id", "io", "os"})
FIXED_FILES = frozenset({"README.md", "__init__.py", "py.typed", "conftest.py"})
PROJECT_WORD = r"[A-Z][a-z]+"


@lru_cache(maxsize=1)
def english_dictionary():
    from spellchecker import SpellChecker

    return SpellChecker(language="en").word_frequency.dictionary


def contains_english_word(name):
    """Match a whole token, optionally followed by a component's version digits."""
    words = re.split(r"[_+.-]|(?<=[a-z])(?=[A-Z])", name)
    for part in words:
        word = part.rstrip("0123456789").lower()
        if (re.fullmatch(r"[a-z]{2,}", word) and word not in INITIALISMS
                and (word in ENGINEERING_WORDS or word in english_dictionary())):
            return True
    return False


def project_name_valid(name):
    return bool(re.fullmatch(rf"(?:{PROJECT_WORD}){{2,3}}", name) and contains_english_word(name))


def path_name_violations(entry, is_directory, *, allow_digits=False):
    if not is_directory and entry.name in FIXED_FILES:
        return
    name = entry.name if is_directory else entry.stem
    if not is_directory and name.startswith("test_"):
        name = name.removeprefix("test_")
    if scientific_name(name):
        return
    if not allow_digits and re.search(r"[0-9]", name):
        yield "name_digits", "Use descriptive words without digits here. Registered dataset and model names may include version numbers."
    if not contains_english_word(name):
        yield "name_english_word", "Use at least one complete English word and separate words with underscores."


def is_configuration_file(path):
    return path.stem == "config" and path.suffix in {".json", ".yaml", ".yml", ".toml"}


_EXPERIMENT_TIME = re.compile(
    r"(?<!\d)(?:(?:19|20)\d{2}(?:[-_.]?\d{2}){0,2})(?!\d)"
    r"|(?<!\d)(?:[01]\d|2[0-3])[:_.-][0-5]\d(?:[:_.-][0-5]\d)?(?!\d)"
    r"|(?<!\d)(?:[01]\d|2[0-3])[0-5]\d[0-5]\d(?:z|utc)(?![a-z])",
    re.IGNORECASE,
)
_EXPERIMENT_OPAQUE = re.compile(
    r"(?<![a-z0-9])(?:[0-9a-f]{7,}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})(?![a-z0-9])",
    re.IGNORECASE,
)


def experiment_name_violation(path, is_directory):
    """Validate a directory name or filename stem inside the experiment tree."""
    name = path.name if is_directory else path.stem
    if (is_directory and name == "tmp") or (not is_directory and (path.name == "README.md" or is_configuration_file(path))):
        return None
    if (is_directory and path.name == ".hydra") or (
            path.parent.name == ".hydra" and path.name in {"config.yaml", "hydra.yaml", "overrides.yaml"}):
        return None
    if tool_log(path, is_directory) or scientific_name(name):
        return None
    if _EXPERIMENT_TIME.search(path.name):
        return "experiment_name", "Keep calendar dates and times in the run record"
    if _EXPERIMENT_OPAQUE.search(path.name):
        return "experiment_name", "Keep opaque execution identifiers in the run record"
    if not contains_english_word(name):
        return "name_english_word", "Use at least one complete English word in each experiment path segment"
    return None


def scientific_name(name):
    """Recognize figure panels, sample identities and numeric experimental settings."""
    return bool(re.fullmatch(
        r"(?:fig(?:ure)?[0-9]+[a-z]?(?:_[a-z][a-z0-9]*)*|"
        r"(?:seed|fold|slice|batch_size|epoch|sample|region|replicate|trial)[_-][0-9]+(?:_[a-z]+)*)",
        name, re.I))


def tool_log(path, is_directory):
    """Recognize TensorBoard's own directory and event protocol only under logs."""
    if is_directory:
        return path.name == "tensorboard" and path.parent.name == "logs"
    return ("logs" in path.parts and
            re.fullmatch(r"events\.out\.tfevents\.\d+\.[\w.-]+", path.name) is not None)
