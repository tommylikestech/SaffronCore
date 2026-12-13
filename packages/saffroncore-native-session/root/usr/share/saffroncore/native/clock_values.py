"""Local wall-clock validation, including DST gaps and repeated times.

Original SaffronCore code, GPL-3.0-or-later, 2026.
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo


def wall_candidates(zone, year, month, day, hour, minute, second=0):
    """Return distinct real instants; never silently normalize a nonexistent time."""
    if not 1970 <= year <= 2099:
        raise ValueError('Choose a year from 1970 through 2099.')
    wall=datetime(year,month,day,hour,minute,second)
    tz=ZoneInfo(zone);found={}
    for fold in (0,1):
        candidate=wall.replace(tzinfo=tz,fold=fold)
        instant=candidate.astimezone(timezone.utc)
        if instant.astimezone(tz).replace(tzinfo=None)==wall:
            found[instant]=candidate
    return [found[key] for key in sorted(found)]


def microseconds(value):
    delta=value.astimezone(timezone.utc)-datetime(1970,1,1,tzinfo=timezone.utc)
    return (delta.days*86400+delta.seconds)*1000000+delta.microseconds
