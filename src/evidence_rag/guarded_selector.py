from evidence_rag.evidence import ExtractiveGenerator

class GuardedQwen:
    mode = "qwen_guarded"

    def __init__(self, base):
        self.base = base
        self.gate = ExtractiveGenerator()

    def select(self, question, candidates):
        eligible = [
            (i, c)
            for i, c in enumerate(candidates, 1)
            if self.gate.select(question, [c])[0] == 1
        ]
        if not eligible:
            return 0, {
                "reason": "insufficient_lexical_support",
                "eligible_count": 0,
            }
        choice, diag = self.base.select(
            question, [c for _, c in eligible]
        )
        diag = dict(diag, eligible_count=len(eligible))
        if type(choice) is not int or not 0 <= choice <= len(eligible):
            return len(candidates) + 1, diag
        return (eligible[choice - 1][0] if choice else 0), diag
