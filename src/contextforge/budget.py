"""Explicit budget units; count complete rendered text for exact token packs."""
class Budget:
    def __init__(self, encoding=None):
        self.encoding = encoding
        self.tokenizer = None
        if encoding:
            try:
                import tiktoken
                self.tokenizer = tiktoken.get_encoding(encoding)
            except (ImportError, ValueError, OSError) as exc:
                raise ValueError("Exact token budget requires an installed tiktoken encoding.") from exc

    @property
    def unit(self):
        return "tokens" if self.tokenizer is not None else "utf8_bytes_proxy"

    def count(self, text):
        if self.tokenizer is not None:
            return len(self.tokenizer.encode_ordinary(text))
        return len(text.encode("utf-8"))
