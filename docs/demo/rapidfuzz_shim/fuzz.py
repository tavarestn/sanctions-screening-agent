def _lcs(a: str, b: str) -> int:
    if not a or not b:
        return 0
    prev = [0] * (len(b) + 1)
    for ca in a:
        cur = [0]
        for j, cb in enumerate(b, 1):
            cur.append(prev[j - 1] + 1 if ca == cb else max(prev[j], cur[j - 1]))
        prev = cur
    return prev[-1]


def ratio(s1: str, s2: str, **_) -> float:
    total = len(s1) + len(s2)
    if total == 0:
        return 100.0
    return 100.0 * 2 * _lcs(s1, s2) / total


def token_sort_ratio(s1: str, s2: str, **_) -> float:
    return ratio(" ".join(sorted(s1.split())), " ".join(sorted(s2.split())))


def token_set_ratio(s1: str, s2: str, **_) -> float:
    a, b = set(s1.split()), set(s2.split())
    if not a or not b:
        return 0.0
    inter = a & b
    da, db = a - b, b - a
    if inter and (not da or not db):
        return 100.0
    sect = " ".join(sorted(inter))
    ab = " ".join(sorted(da))
    ba = " ".join(sorted(db))
    if not inter:
        return ratio(ab, ba)
    sab = sect + " " + ab
    sba = sect + " " + ba
    return max(ratio(sect, sab), ratio(sect, sba), ratio(sab, sba))
