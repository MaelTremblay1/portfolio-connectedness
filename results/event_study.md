# Event study: Lehman, compared with SVB and Covid

**Question:** when a large bank fails, does the shock spread to the other markets, or does it stay local?

**Answer on these data:** after Lehman, 28 of the 45 assets moved abnormally over 20 trading days. After SVB, the abnormal moves were mainly in banks, gold and bonds. The Covid crash, which did not start with a failure, spread even more widely than Lehman. *Preliminary results.*

![Price change around the three events](../figures/event_study_paths.png)

## How many assets moved abnormally

With no event at all, about 5% of the assets would be significant by chance (2 or 3 assets). The last column says how often an ordinary date has at least as many.

| Event | Window | Significant assets | Median abnormal return | Ordinary dates with as many |
|---|---|---|---|---|
| Lehman | 1 day | 17 of 45 | -2.3% | 0.7% |
| Lehman | 5 days | 5 of 45 | +0.9% | 13.9% |
| Lehman | 20 days | 28 of 45 | -21.2% | none |
| SVB | 1 day | 10 of 50 | -0.2% | 3.9% |
| SVB | 5 days | 8 of 50 | +0.6% | 7.6% |
| SVB | 20 days | 7 of 50 | +5.0% | 9.0% |
| Covid | 1 day | 23 of 50 | -1.7% | 0.4% |
| Covid | 5 days | 32 of 50 | -9.5% | none |
| Covid | 20 days | 40 of 50 | -25.7% | none |

**How to read it:** on the day of Lehman, 17 assets out of 45 moved abnormally. Only 0.7% of ordinary dates have that many.

## Lehman, asset by asset

![Abnormal return of each asset over 20 days after Lehman](../figures/event_study_lehman.png)

- **First day:** banks and equities fall first (US financials -9.6%, S&P 500 -4.7%). Copper barely moves (-0.8%).
- **First week:** most assets come back. The authorities acted in the same days: loan to AIG on 16 September, limits on short selling and rescue plan proposed on 19 September.
- **After 20 days:** the fall is general, copper included (-39.1%).
- **Safe havens:** the yen gains 8.2% (significant). Gold gains 12.4% in 5 days (significant), but its 20-day gain is not significant. US Treasuries end the 20 days slightly higher.
- **Duration:** the S&P 500 takes 573 trading days, more than two years, to come back to its price before Lehman. After SVB it takes 3.

US financials lose 23.6% but are not significant: they were already so volatile that a fall of this size was less unusual for them. It does not mean that they were not hit.

## Method

1. **Usual return:** mean daily return of each asset from 250 to 31 trading days before the event (at least 120 days).
2. **Abnormal return:** observed return minus usual return, summed over 1, 5 or 20 days, event day included (CAR). A CAR is a sum, not the loss of an investor: the real price changes are in the CSV file.
3. **Test:** volatility was already high before September 2008, and all the assets share the same date, so a standard t-test finds too many effects. Each CAR is divided by the recent volatility of the asset, then compared with the same ratio on all its ordinary dates. The number of significant assets is then compared with the number on ordinary dates.

The counts hardly change with a usual return of 0 or a slower volatility estimate (weight of 0.97 instead of 0.94).

## Limits

- **This is the shock of the period, not the effect of Lehman alone.** AIG was rescued on 16 September, Washington Mutual was seized on 25 September, and the House rejected the rescue plan on 29 September ([timeline](https://en.wikipedia.org/wiki/Global_financial_crisis_in_September_2008)).
- **The date matters for SVB.** US regional banks had already lost 8.1% the day before. Starting on 9 March, 15 assets are significant over 5 days instead of 8, and regional banks are significant at every window.
- Three events are case studies: they do not prove a general rule.
- With 45 to 50 tests at 5%, 2 or 3 significant assets are expected by chance, so a single asset is not a proof.
- The ordinary dates include the years after each event, so this describes the past. It is not a trading signal.
- Futures are not adjusted for contract rolls, and markets close at different times.

## Files

- [All assets, events and windows](event_study.csv), [summary](event_study_summary.csv), [days to recover](event_study_recovery_days.csv)
- Code: [`event_study.py`](../event_study.py), run with `python event_study.py`
