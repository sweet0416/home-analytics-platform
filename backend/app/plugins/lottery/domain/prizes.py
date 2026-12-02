"""Regular 5+2 DLT prizes by draw issue (excluding promotional and add-on games)."""

# Columns follow the official basic-play schedules, oldest to newest.
# Rule changes start at issues 14052, 19019 and 26014.
# https://zhs.mof.gov.cn/zhengcefabu/201312/t20131219_1026921.htm
# https://m.mof.gov.cn/tzgg/201404/t20140421_1069584.htm
# https://www.js-lottery.com/tzgg/tzgg/cms/post-86765.html
# https://static.sporttery.cn/res_1_0/cmsv2/upload/docfile/202601/1511220935li.pdf
_TIERS = {
    (5, 2): (1, 1, 1, 1),
    (5, 1): (2, 2, 2, 2),
    (5, 0): (3, 3, 3, 3),
    (4, 2): (4, 3, 4, 3),
    (4, 1): (5, 4, 5, 4),
    (4, 0): (6, 5, 7, 5),
    (3, 2): (6, 4, 6, 5),
    (3, 1): (7, 5, 8, 6),
    (2, 2): (7, 5, 8, 6),
    (3, 0): (8, 6, 9, 7),
    (2, 1): (8, 6, 9, 7),
    (1, 2): (8, 6, 9, 7),
    (0, 2): (8, 6, 9, 7),
}


def prize_tier(issue_no: str, front: int, back: int) -> int | None:
    tiers = _TIERS.get((front, back))
    if tiers is None:
        return None
    if issue_no < "14052":
        return tiers[0]
    if issue_no < "19019":
        return tiers[1]
    if issue_no < "26014":
        return tiers[2]
    return tiers[3]


def match_order(tier: int | None, front: int, back: int) -> tuple[int, int, int]:
    """Ascending order for award comparisons, with unmatched tickets last."""
    return (tier if tier is not None else 99, -front, -back)
