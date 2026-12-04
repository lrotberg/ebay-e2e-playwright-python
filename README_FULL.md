# eBay E2E Automation: Playwright + Python (full README)

> The full version. For the main points, see the short [README.md](README.md). The bug review exercise is in [ReadMeAIBugs.md](ReadMeAIBugs.md).

End-to-end tests for an eBay shopping flow:

1. Search for items under a max price, using the page's price filter and paging with Next.
2. Add them to the cart, choosing random variants (size, colour…).
3. Check that the cart total stays within the budget.

Built with Playwright, pytest, the Page Object Model and OOP, with test input read from a YAML file and an Allure 3 report.

## Contents

- [The brief's functions](#the-briefs-functions)
- [Prerequisites](#prerequisites)
- [Setup](#setup)
- [Running the tests](#running-the-tests)
- [What the tests cover](#what-the-tests-cover)
- [The report](#the-report)
- [Architecture](#architecture)
- [Test data and configuration](#test-data-and-configuration)
- [Assumptions and limitations](#assumptions-and-limitations)
- [Decision log](#decision-log)
- [The bug review exercise](#the-bug-review-exercise)

## The brief's functions

| Brief | Code |
|---|---|
| Authentication (stub) | `GuestAuthenticator.sign_in(page)` in [ebay/services/auth_service.py](ebay/services/auth_service.py) |
| `searchItemsByNameUnderPrice(query, maxPrice, limit = 5)` | `SearchService.search_items_by_name_under_price(query, max_price, limit=5)` in [ebay/services/search_service.py](ebay/services/search_service.py) |
| `addItemsToCart(urls)` | `CartService.add_items_to_cart(urls)` in [ebay/services/cart_service.py](ebay/services/cart_service.py) |
| `assertCartTotalNotExceeds(budgetPerItem, itemsCount)` | `CartService.assert_cart_total_not_exceeds(budget_per_item, items_count)` in the same file |
| The full scenario | [tests/e2e/test_shopping_flow.py](tests/e2e/test_shopping_flow.py), once per scenario in [data/shopping_scenarios.yaml](data/shopping_scenarios.yaml) |

```python
authenticator.sign_in(page)
urls = SearchService(page, settings.max_pages).search_items_by_name_under_price("shoes", 220, 5)
cart = CartService(page)
added = cart.add_items_to_cart(urls)
cart.assert_cart_total_not_exceeds(220, len(added))
```

## Prerequisites

- **Python** with `pip`. Developed and tested on Python 3.15.
- **Node.js 22.18 or newer**, for the Allure 3 report (developed on Node 26). No Java is needed.
- **A display.** eBay answers a headless browser with HTTP 403, so the browser always opens a window. See [Running without a display](#running-without-a-display).

## Setup

From the repository root:

```bash
python -m venv .venv
source .venv/Scripts/activate        # Windows, Git Bash
# .venv\Scripts\Activate.ps1         # Windows, PowerShell
# source .venv/bin/activate          # macOS / Linux

pip install -r requirements.txt
python -m playwright install chromium
npm ci                               # Allure 3 report tooling
```

Keep the virtual environment active when you use the `npm` scripts below: they call `python`.

## Running the tests

| Command | Runs | Time |
|---|---|---|
| `npm test` | **The E2E scenarios** (`-m e2e`): what the brief asks for. The default. | 4 min 40 s |
| `npm run test:all` | Everything: the E2E scenarios, the smoke test and the unit tests | about 5 min |
| `python -m pytest -m unit` | The unit tests only | about 2 s |

> **Run time.** The E2E tests drive the live eBay site in a visible browser, one test after another, so a run takes minutes. The times below are from the run behind the [sample report](#sample-report), on the development laptop. eBay's response time changes from run to run, so expect some difference.
>
> | E2E test | Time |
> |---|---|
> | Full flow, `shoes-under-220` (5 items) | 1 min 24 s |
> | Full flow, `wireless-mouse-under-30` (3 items) | 47 s |
> | Search continues to page 2 (61 items) | 34 s |
> | Item with variants added to the cart | 33 s |
> | Search, `shoes-under-220` | 27 s |
> | Search, `wireless-mouse-under-30` | 18 s |
> | Search with 0 results | 10 s |
> | **Whole run**, including opening and closing the browser | **4 min 40 s** |
>
> The unit tests take about 2 seconds, so `test:all` costs about the same as `test`.

Other ways to run:

```bash
python -m pytest -m e2e -k shoes-under-220      # one scenario
TEST_PROFILE=ci npm test                        # another profile (bash)
MAX_PAGES=2 LOG_LEVEL=INFO npm test             # override single settings
```

In PowerShell, set a variable first: `$env:TEST_PROFILE = "ci"; npm test`.

### Running without a display

On a Linux machine without a screen, run the tests under a virtual display and give it a full-HD screen. Its default (640×480) is too small for the maximized browser:

```bash
xvfb-run -a -s "-screen 0 1920x1080x24" npm test
```

The `ci` profile ([config/profiles/ci.yaml](config/profiles/ci.yaml)) has longer timeouts and fewer result pages for such a machine. This setup was not tried here: no CI pipeline was built.

## What the tests cover

There are three kinds of test, each with its own pytest marker:

| Marker | Purpose | Tests |
|---|---|---|
| `e2e` | **The scenarios the brief asks for.** A real browser against the live eBay site. | the full flow per YAML scenario; search: each scenario, a search with 0 results, paging to page 2; an item with variants added to the cart |
| `smoke` | Checks the **test harness**: the browser setup reaches eBay and the report gets a screenshot. Not a scenario. | 1 |
| `unit` | Checks **the code's own rules** without a browser: price parsing, which items the search keeps, the budget rule, the settings and the data loader. They are here to keep the code correct, not as part of the requested tests. | 136 |

The E2E tests check rules, not particular items: eBay's results change from run to run.

## The report

pytest writes Allure results on every run. To build and open the report:

```bash
npm test                # or any other run
npm run report          # builds ./allure-report
npm run report:open     # opens it in the browser
```

What each test shows in the report:

- **Steps**, named after what they do, for example `Search 'shoes' for up to 5 items at or under 220.00` and `Filter prices up to 220.00`.
- **The log** of the test: each item kept or skipped with its price and the reason, each item added with its variants, and the currency in use.
- **Search:** the collected item URLs.
- **Add to cart:** a screenshot of each item after it was added.
- **Cart check:**
  - "Cart check", a text summary: each item's full title and price, the items total, the budget, shipping, the Subtotal and the result;
  - "Cart summary", a screenshot of eBay's order summary box;
  - "Cart (full page)", the whole cart page.
- **On failure:** a screenshot and a Playwright trace. The trace opens in the Playwright trace viewer from the report. A passing test keeps no trace.

### Sample report

[docs/report/index.html](docs/report/index.html) is the report of one full E2E run (December 4, 2026, 7 tests, all passed), built as a single self-contained file. GitHub shows HTML files as source code, so **download the file and open it in a browser**. It needs no server and no install. To rebuild it from your own run: `npm test`, then `npm run report:docs`.

The overview, with the tests grouped by feature:

![Report overview](docs/images/report-overview.png)

The cart check step of the `wireless-mouse-under-30` flow: the order summary screenshot and the "Cart check" text. In this run, shipping took eBay's Subtotal (ILS 118.29) over the budget (ILS 90.00); the items total (ILS 67.61) is within it.

![Cart check in the report](docs/images/report-cart-check.png)

### Things to know about the report

- **It shows the last pytest run only.** Each run empties `allure-results` first. After `python -m pytest -m unit`, the report holds only the unit tests. Build the report right after the run you want to see.
- **Trends** (the "Charts" section and each test's "History" tab) come from `history.jsonl`. It gets one entry each time the report is **built**, not each time pytest runs.

## Architecture

```
config/                 settings: typed Settings, YAML profiles (local, ci), .env and environment overrides
data/                   test input: shopping_scenarios.yaml
ebay/
  models/               plain data: Price, ShoppingScenario, SearchResult, CartItem
  pages/                page objects: the XPath locators and the actions on one page
    base_page.py          BasePage: XPath lookup, click-and-wait-for-new-address, screenshots
    home_page.py          HomePage: open, search
    search_results_page.py  Buy It Now filter, price filter, result cards, Next
    item_page.py          random variants, Add to cart
    cart_page.py          items, items total, shipping, Subtotal, summary screenshot
    ship_to_dialog.py     closes eBay's random "Are you shipping to…?" popup
  services/             the brief's functions, built on the page objects
    search_service.py     SearchService: the search flow and paging
    item_collector.py     ItemCollector: which results to keep (price cap, ranges, currency, limit)
    cart_service.py       CartService: add to cart, cart check
    budget.py             the budget rule, as a pure function
    auth_service.py       Authenticator interface, GuestAuthenticator stub
  utils/                price_parser, money (Decimal in whole cents), data_loader
tests/
  conftest.py           browser setup from the settings; failure screenshot and trace into Allure
  e2e/                  the scenarios, and the smoke test
  unit/                 the rules, without a browser
```

How the layers depend on each other: **tests → services → pages → Playwright**. Models and utils are used by all of them.

- **Page objects** hold every locator as a private constant and offer actions and reads, never raw locators. A test or service never touches a selector.
- **Services** carry the flow: which page to open, in what order, when to stop. They are what a test calls.
- **The rules are kept apart from the browser:** price parsing, the item selection (`ItemCollector`) and the budget check (`assert_within_budget`) are plain Python, so unit tests cover their edge cases in seconds.
- **Money is `Decimal`,** never `float`, so a total like 440.00 compares exactly with 220 × 2 (decision 12).
- **Locators are XPath,** as the brief asks. They are anchored on attributes that say what an element is (`@name='_nkw'`, `@type='next'`, `@aria-haspopup='listbox'`, `data-test-id='ITEM_TOTAL'`), not on styling classes. See decisions 19–21 and 25.
- **Waiting is Playwright's own:** auto-waiting and `expect`, with timeouts from the profile. There are no fixed sleeps.

## Test data and configuration

**Scenarios:** [data/shopping_scenarios.yaml](data/shopping_scenarios.yaml). Each entry becomes one run of the full flow, named after the entry:

```yaml
scenarios:
  - name: shoes-under-220      # the test id
    query: shoes               # typed into the search box
    max_price: 220             # price cap per item, and the per-item budget
    limit: 5                   # most items to collect (optional, default 5)
```

The loader checks every entry before any browser starts: required fields, a positive price in whole cents, a whole-number limit, unique names. Numbers written as text are converted with a warning in the log.

**Settings** are layered, lowest to highest:

1. defaults in [config/settings.py](config/settings.py);
2. the profile [config/profiles/](config/profiles/)`<TEST_PROFILE>.yaml` (`local` by default, or `ci`);
3. a `.env` file (copy [.env.example](.env.example));
4. environment variables, such as `MAX_PAGES=2`.

| Setting | local | ci |
|---|---|---|
| `headless` | false | false |
| `timeout_ms` | 15000 | 20000 |
| `navigation_timeout_ms` | 30000 | 45000 |
| `max_pages` (most result pages to read) | 5 | 3 |
| `log_level` | DEBUG | INFO |

A profile only tunes a run. The code never branches on its name, so a local run behaves like a CI run.

## Assumptions and limitations

- **Guest, no sign-in.** Authentication is a stub (`GuestAuthenticator`) behind an `Authenticator` interface, as the brief allows. A guest can search and fill a cart. Each test gets a new browser context, so its cart starts empty.
- **Currency: the one eBay displays.** eBay picks the currency from the country the tests run from: ILS from Israel, USD from the US. `max_price` is read in that currency, so the same YAML means ILS 220 in Israel and USD 220 in the US. If prices on a page come in more than one currency, the search fails with a clear error rather than compare them. The currency is logged. See decision 18.
- **The cart check compares the items total, not eBay's "Subtotal".** The brief says to read "the subtotal/total as shown on the site" and to compare it with `budgetPerItem × itemsCount`. The budget is per item, and eBay's Subtotal adds shipping, which the search never capped. So the check uses the cart's "Items (n)" line, which eBay also shows. In the [sample report](#sample-report) 3 mice cost ILS 67.61 against a budget of ILS 90.00, and shipping took the Subtotal to ILS 118.29. Shipping and the Subtotal are still shown in the report's "Cart check". See decision 24.
- **A price range counts by its highest price.** An item listed as "ILS 120 to ILS 260" has variants at different prices. Variants are chosen at random, so the item is kept only if every variant fits. See decision 22.
- **Buy It Now items only.** Auctions cannot be added to the cart. The search switches to eBay's Buy It Now filter. See decision 21.
- **Exact matches only, by default.** Items eBay lists under "Results matching fewer words" are skipped. `search_items_by_name_under_price(..., exact_match=False)` keeps them. See decision 20.
- **The price filter is also checked in code.** The page's max price filter narrows the results, and every card's price is checked again after parsing.
- **Always a visible browser,** maximized. eBay blocks headless browsers. See decisions 15 and 27.
- **Live site.** Results, prices and layout change. eBay can open an "Are you shipping to…?" popup at any moment; a Playwright locator handler closes it (decision 23). A bot check that needs a person (CAPTCHA) is not handled.
- **Items eBay will not sell** (no Add to cart button, or a variant with nothing in stock) are skipped with a warning and a screenshot. The cart check then uses the number actually added.

## Decision log

[docs/DECISIONS.md](docs/DECISIONS.md) records each design question: who raised it, what was decided and why, and the options that were turned down.

## The bug review exercise

The brief's second part, a static review of AI-written test code, is in [ReadMeAIBugs.md](ReadMeAIBugs.md).
