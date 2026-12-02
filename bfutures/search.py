"""Small BM25 search with no third-party packages, so it runs on any school PC."""
import math
from collections import Counter

from .textutil import terms, words

# Question fillers say what kind of answer is wanted, not what it is about. They appear in
# every textbook, so they must not count towards "the textbook covers this question".
STOP = set("""what is are was were the a an of in on to for and or how why who whom when where which do does did
can could will would should about tell me explain describe define give write find us you your my i we it its this that
these those with by from as at be been has have had not more than much many any some one two""".split()) | set(
    "என்ன எது எவை யார் எப்படி ஏன் எங்கே எப்போது எத்தனை எவ்வளவு விளக்குக விளக்கு கூறு கூறுக எழுது எழுதுக தருக குறிப்பிடுக என்றால் பற்றி இந்த அந்த".split())


class Index:
    def __init__(self, chunks, ngram=4, k1=1.5, b=0.75):
        self.chunks, self.ngram, self.k1, self.b = chunks, ngram, k1, b
        self.tf = [Counter(terms(c["text"], ngram)) for c in chunks]
        self.length = [sum(t.values()) for t in self.tf]
        self.average = (sum(self.length) / len(chunks)) if chunks else 1
        df = Counter(term for t in self.tf for term in t)
        n = len(chunks)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}
        self.unseen = math.log(1 + (n + 0.5) / 0.5)

    def _weight(self, group):
        """Rarity of a question word; unknown words borrow the rarity of known n-grams."""
        if group[0] in self.idf:
            return self.idf[group[0]]
        known = [self.idf[t] for t in group[1:] if t in self.idf]
        return sum(known) / len(known) if known else self.unseen

    def search(self, query, k=3, **filters):
        """Return [(score, coverage, chunk)]. coverage says how much of the question
        the chunk contains and is used to decide 'not in the textbook'."""
        # One group per question word: the word first, then its n-grams.
        groups = [g for g in (terms(w, self.ngram) for w in set(words(query)) - STOP) if g]
        q = {t for g in groups for t in g}
        weights = [self._weight(g) for g in groups]
        total = sum(weights) or 1
        hits = []
        for i, chunk in enumerate(self.chunks):
            if any(v is not None and chunk[key] != v for key, v in filters.items()):
                continue
            score = 0.0
            norm = self.k1 * (1 - self.b + self.b * self.length[i] / self.average)
            for t in q:
                f = self.tf[i].get(t)
                if f:
                    score += self.idf[t] * f * (self.k1 + 1) / (f + norm)
            if score:
                found = self.tf[i]
                # A whole-word match counts fully; a suffixed form counts by shared n-grams.
                matched = sum(weight * (1.0 if g[0] in found else
                                        sum(t in found for t in g[1:]) / max(1, len(g) - 1))
                              for g, weight in zip(groups, weights))
                hits.append((score, matched / total, chunk))
        hits.sort(key=lambda h: (-h[0], h[2]["id"]))
        return hits[:k]
