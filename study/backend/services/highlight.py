"""Syntax highlighting of the course's code, as HTML with Pygments' short CSS classes (coloured in app.css)."""

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import BashLexer, CudaLexer
from pygments.lexers.special import TextLexer

_C_NAMES = frozenset({"c", "c++", "cpp", "cu", "cuda", "h"})
_SHELL_NAMES = frozenset({"bash", "sh", "shell", "console"})

_FORMATTER = HtmlFormatter(nowrap=True)


def highlight_code(code: str, language: str) -> str:
    """Highlight code.

    Parameters
    ----------
    code : str
        Source code.
    language : str
        A fence's language or a file extension without the dot; an unknown one gives plain, escaped text.

    Returns
    -------
    str
        HTML ``<span>`` elements and escaped text, to put inside ``<pre><code>``.
    """
    name = language.lower()
    if name in _C_NAMES:
        lexer = CudaLexer(stripnl=False)
    elif name in _SHELL_NAMES:
        lexer = BashLexer(stripnl=False)
    else:
        lexer = TextLexer(stripnl=False)
    return highlight(code, lexer, _FORMATTER)
