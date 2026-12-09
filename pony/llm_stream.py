"""Shows AI answers word by word instead of all at once (Dec 2026 speed work).

A full answer from Claude takes several seconds to write. Streaming sends each piece as soon as
it is written, so the first words appear in about a second and the visitor can start reading
while the rest arrives. The answer itself is the same; only the waiting changes.
"""


class Refused(Exception):
    """Claude declined to answer (stop_reason == "refusal")."""


def stream_text(client, **request):
    """Yields the answer's text in pieces. Raises Refused if Claude declines, other errors as they come."""
    with client.beta.messages.stream(**request) as s:
        for piece in s.text_stream:
            yield piece
        final = s.get_final_message()
    if final.stop_reason == "refusal":
        raise Refused()


class Collector:
    """Wraps a piece-by-piece answer so the page can show it live and keep the full text afterwards.

    If anything goes wrong part way, .text holds what arrived and .failed is True."""

    def __init__(self, pieces):
        self._pieces = pieces
        self.text = ""
        self.failed = False

    def __iter__(self):
        try:
            for p in self._pieces:
                self.text += p
                yield p
        except Exception:
            self.failed = True
