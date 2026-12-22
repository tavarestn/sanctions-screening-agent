def extract(query, choices, *, scorer, limit=5, score_cutoff=None, **_):
    res = []
    for i, c in enumerate(choices):
        s = scorer(query, c)
        if score_cutoff is None or s >= score_cutoff:
            res.append((c, s, i))
    res.sort(key=lambda t: (-t[1], t[2]))
    return res[:limit] if limit else res
