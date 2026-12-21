# How does the shock of a crisis spread between assets?

**Question:** after Lehman, SVB and the Covid crash, in what order were the assets hit, which ones passed volatility to the others, and did the links between assets really change?

**Answer on these data:** Lehman spread in two waves, first banks and corporate bonds, then almost all markets after about 10 trading days. The transmission of volatility rose sharply after Lehman and during Covid, and did not move after SVB. After Lehman the correlations rose, but this can come from the higher volatility alone. *Preliminary results.*

## 1. In what order?

![Price change of each group after the three events](../figures/shock_speed.png)

The number is the price change since the day before the event. The color compares it with the usual moves of the group: orange for an unusual fall, blue for an unusual rise.

- **Lehman, first wave:** US banks lose 10% on the first day and US stocks 5%. After 5 days, US stocks are back to their starting price, but corporate bonds are still down 7%.
- **Lehman, second wave:** between days 10 and 20 almost everything falls. US stocks are down 28%, copper 33% and natural gas 11% (22% for the group).
- **Covid:** no delay, stocks and commodities fall from the first day.
- **SVB:** the shock stays mainly in banks. US stocks are up 5% after 20 days.

## 2. Who sends, who receives?

![NET of each group before and after the three events](../figures/shock_net.png)

The TCI is the share of the uncertainty of a group that comes from the others. The NET is what a group sends minus what it receives. A star marks a change larger than on 95% of the ordinary dates.

| Mean of the 60 days | Before | After |
|---|---|---|
| TCI, Lehman | 37% | 56% |
| TCI, Covid | 49% | 61% |
| TCI, SVB | 43% | 44% |

After Lehman, foreign stocks (Switzerland, Japan, Brazil) and corporate bonds send more volatility. Precious metals, currencies and Treasuries receive more. No change is unusual after SVB.

These levels are for 10 groups of assets. The same model on 29 separate assets gives higher levels (49% on 12 September 2008, 75% on 31 October 2008), so the two must not be mixed.

## 3. Did the links change?

Each asset is compared with the source of the shock: US banks for Lehman, US regional banks for SVB, the S&P 500 for Covid.

| Event | Mean correlation, before and after | Unusual changes of correlation | Unusual changes of beta |
|---|---|---|---|
| Lehman | 0.12, 0.45 | 13 of 41 | 0 of 41 |
| Covid | 0.21, 0.51 | 12 of 49 | 6 of 49 |
| SVB | 0.36, 0.01 | 19 of 49 | 20 of 49 |

About 2 unusual changes are expected by chance in each cell.

**How to read it:** the beta is the move of an asset when the source moves by 1%. A correlation rises by itself when the source becomes more volatile, even if the link is the same (Forbes and Rigobon, 2002). A beta does not.

- **Lehman:** the correlations rise, but no beta changes unusually. These data do not show that the links themselves changed, although 37 of the 41 betas are higher.
- **Covid:** 6 links become stronger, such as US real estate (beta from 0.44 to 1.27).
- **SVB:** the links become weaker or change sign. The beta of the S&P 500 to regional banks falls from 0.76 to 0.17, and Treasuries rise when banks fall.

## Method

- **Data:** daily prices in USD. Parts 1 and 2 use 10 groups of assets that all exist since July 2002, so the groups are the same for the three events.
- **Part 2:** TVP-VAR(1) on the mean absolute return of each group, 10-day forecast horizon. The first 500 days are not used.
- **Part 3:** two-day returns, because the markets do not close at the same time. Calm period: 250 to 31 trading days before the event. Crisis: the 60 trading days from the event.
- **Test:** each change is compared with the same change on the ordinary dates since 2002, away from the three events.

## Limits

- "Sends" means "helps to predict", not "causes". The same news can hit all markets at once.
- The second wave of October 2008 does not come from Lehman alone: other banks failed and a recession was feared.
- **Solid:** eight settings were tried (windows, decay, logarithm, two-day data, rescaled volatility). The rise of the TCI after Lehman and Covid, no rise after SVB, and the role of foreign stocks after Lehman hold in all of them.
- **Fragile:** the role of US banks after Lehman. It changes sign when each asset is divided by its usual volatility.
- A window of 60 days is short, so the test of part 3 can miss real changes.
- Corporate bonds are measured with an ETF, whose price sometimes fell more than the bonds themselves in 2008.
- The study uses data after each event. It describes the crises and is not a trading signal.

## Files

- `shock_speed.csv`: part 1. `shock_transmission.csv` and `shock_flows.csv`: part 2, by group and by pair. `shock_contagion.csv`: part 3, by asset.
- `shock_transmission_history.csv`: daily TCI and NET since 2004.

To compute them again: `python shock_transmission.py` (about 30 seconds, after `python data_universe.py`).
