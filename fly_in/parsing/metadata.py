class MetadataParser:
    OPEN = "["
    CLOSE = "]"

    def split(
        self, text: str, allowed: tuple[str, ...]
    ) -> tuple[list[str], dict[str, str]]:
        start = text.find(self.OPEN)
        end = text.find(self.CLOSE)
        if start == -1 and end == -1:
            return text.split(), {}
        if text.count(self.OPEN) > 1 or text.count(self.CLOSE) > 1:
            raise ValueError("only one metadata block [...] is allowed")
        if end == -1:
            raise ValueError("metadata block is not closed: missing ']'")
        if start == -1 or end < start:
            raise ValueError("']' without a matching '['")
        trailing = text[end + 1:].strip()
        if trailing:
            raise ValueError(
                f"unexpected text '{trailing}' after the metadata block"
            )
        pairs = self._parse_pairs(text[start + 1:end], allowed)
        return text[:start].split(), pairs

    def _parse_pairs(
        self, block: str, allowed: tuple[str, ...]
    ) -> dict[str, str]:
        pairs: dict[str, str] = {}
        for token in block.split():
            key, equals, value = token.partition("=")
            if not equals or not key or not value or "=" in value:
                raise ValueError(
                    f"invalid metadata '{token}': expected key=value "
                    "without spaces"
                )
            if key not in allowed:
                raise ValueError(
                    f"unknown metadata key '{key}' "
                    f"(allowed: {', '.join(allowed)})"
                )
            if key in pairs:
                raise ValueError(f"metadata key '{key}' is given twice")
            pairs[key] = value
        return pairs
