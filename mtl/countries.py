"""Country stock markets for the scanner page's Research tab: how big each market is, and what it did over 6 months and
1 year. Information only: nothing here changes the plan.

Each country is its US-traded fund, so every move is in dollars, with dividends, to the same close. Most frontier
markets have no such fund and are left out. Sizes are rounded 2026 figures (Wikipedia, "List of countries by stock
market capitalization", CC BY-SA, read Dec 30, 2026): they place a dot on the size axis and nothing else."""
from datetime import date

# fund, country, region, market size in billions of dollars
COUNTRIES = [
    ('SPY', 'United States', 'Americas', 78110), ('EWC', 'Canada', 'Americas', 4390), ('EWZ', 'Brazil', 'Americas', 1200),
    ('EWW', 'Mexico', 'Americas', 627), ('ECH', 'Chile', 'Americas', 305), ('COLO', 'Colombia', 'Americas', 144),
    ('ARGT', 'Argentina', 'Americas', 105), ('EPU', 'Peru', 'Americas', 85),
    ('EWU', 'United Kingdom', 'Europe', 4730), ('EWQ', 'France', 'Europe', 3040), ('EWL', 'Switzerland', 'Europe', 2970),
    ('EWG', 'Germany', 'Europe', 2970), ('EWN', 'Netherlands', 'Europe', 1830), ('EWD', 'Sweden', 'Europe', 1450),
    ('EWP', 'Spain', 'Europe', 1400), ('EWI', 'Italy', 'Europe', 950), ('EWK', 'Belgium', 'Europe', 870),
    ('EDEN', 'Denmark', 'Europe', 634), ('ENOR', 'Norway', 'Europe', 515), ('EFNL', 'Finland', 'Europe', 390),
    ('EIRL', 'Ireland', 'Europe', 298), ('EPOL', 'Poland', 'Europe', 292), ('TUR', 'Turkey', 'Europe', 285),
    ('EWO', 'Austria', 'Europe', 225), ('GREK', 'Greece', 'Europe', 186),
    ('MCHI', 'China', 'Asia Pacific', 19490), ('EWJ', 'Japan', 'Asia Pacific', 7900), ('INDA', 'India', 'Asia Pacific', 5560),
    ('EWT', 'Taiwan', 'Asia Pacific', 4240), ('EWY', 'South Korea', 'Asia Pacific', 3310), ('EWA', 'Australia', 'Asia Pacific', 2120),
    ('EWH', 'Hong Kong', 'Asia Pacific', 1030), ('EIDO', 'Indonesia', 'Asia Pacific', 940), ('EWS', 'Singapore', 'Asia Pacific', 820),
    ('THD', 'Thailand', 'Asia Pacific', 568), ('EWM', 'Malaysia', 'Asia Pacific', 508), ('EPHE', 'Philippines', 'Asia Pacific', 345),
    ('VNM', 'Vietnam', 'Asia Pacific', 310), ('ENZL', 'New Zealand', 'Asia Pacific', 101),
    ('KSA', 'Saudi Arabia', 'Middle East and Africa', 2470), ('UAE', 'United Arab Emirates', 'Middle East and Africa', 1080),
    ('EIS', 'Israel', 'Middle East and Africa', 565), ('EZA', 'South Africa', 'Middle East and Africa', 552),
    ('QAT', 'Qatar', 'Middle East and Africa', 288), ('KWT', 'Kuwait', 'Middle East and Africa', 155)]
FEWEST = 25   # fewer countries than this is a bad night: the last file stays


def _back(iso, months):
    d = date.fromisoformat(iso)
    y, m = divmod(d.year * 12 + d.month - 1 - months, 12)
    for day in range(d.day, 27, -1):
        try:
            return date(y, m + 1, day).isoformat()
        except ValueError:
            continue
    return date(y, m + 1, min(d.day, 28)).isoformat()


def move(closes, end, months):
    """The change from the last close on or before `months` ago to the close on `end`, or None without one that far back."""
    old = [(d, v) for d, v in closes if d <= _back(end, months)]
    if not old or (date.fromisoformat(_back(end, months)) - date.fromisoformat(old[-1][0])).days > 10:
        return None
    return round(closes[-1][1] / old[-1][1] - 1, 4)


def build(series):
    """series: {fund: [(isodate, close with dividends)]}, oldest first -> {'asOf', 'rows'}. Only funds with a close on the
    latest shared date are kept, so every country is measured to the same day."""
    series = {t: [(d, v) for d, v in s if v and v == v] for t, s in series.items() if s}
    ends = [s[-1][0] for s in series.values() if s]
    if not ends:
        return dict(asOf=None, rows=[])
    end = max(sorted(set(ends)), key=lambda d: (ends.count(d), d))   # the day most of them have
    rows = []
    for t, name, region, cap in COUNTRIES:
        s = [x for x in series.get(t) or [] if x[0] <= end]
        if not s or s[-1][0] != end:
            continue
        m6, m12 = move(s, end, 6), move(s, end, 12)
        if m6 is None and m12 is None:
            continue
        rows.append(dict(t=t, name=name, region=region, cap=cap, m6=m6, m12=m12))
    return dict(asOf=end, rows=rows)


def fetch_all(history=None):
    """Each fund's daily closes with dividends for 2 years (yfinance); one that fails is left out."""
    if history is None:
        import yfinance as yf

        def history(t):
            df = yf.Ticker(t).history(period='2y', auto_adjust=True)
            return [] if df is None or df.empty else [(i.date().isoformat(), float(c)) for i, c in zip(df.index, df['Close']) if c == c]
    out = {}
    for t, *_ in COUNTRIES:
        for again in (False, True):   # one more try each
            try:
                out[t] = history(t)
                if out[t]:
                    break
            except Exception as e:   # noqa: BLE001 - one country down must not lose the rest
                print(f'  {t}: {e}')
    return out
