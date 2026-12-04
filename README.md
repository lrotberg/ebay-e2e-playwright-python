# eBay E2E Automation: Playwright + Python

End-to-end tests for an eBay shopping flow: search for items under a max price, add them to the cart with random variants, and check the cart total against the budget. Built with Playwright, pytest, the Page Object Model and OOP, YAML test data and an Allure 3 report.

- **Full README:** [README_FULL.md](README_FULL.md), with the details behind every section below.
- **Bug review exercise:** [ReadMeAIBugs.md](ReadMeAIBugs.md).
- **Decision log:** [docs/DECISIONS.md](docs/DECISIONS.md), each design question and why it was decided that way.

## The brief's functions

| Brief | Code |
|---|---|
| Authentication (stub) | `GuestAuthenticator.sign_in(page)` in [ebay/services/auth_service.py](ebay/services/auth_service.py) |
| `searchItemsByNameUnderPrice` | `SearchService.search_items_by_name_under_price` in [ebay/services/search_service.py](ebay/services/search_service.py) |
| `addItemsToCart` | `CartService.add_items_to_cart` in [ebay/services/cart_service.py](ebay/services/cart_service.py) |
| `assertCartTotalNotExceeds` | `CartService.assert_cart_total_not_exceeds` in the same file |
| The full scenario | [tests/e2e/test_shopping_flow.py](tests/e2e/test_shopping_flow.py), once per entry in [data/shopping_scenarios.yaml](data/shopping_scenarios.yaml) |

## Run it

Needs Python (developed on 3.15), Node.js 22.18 or newer, and a display: eBay blocks headless browsers, so a browser window opens.

```bash
python -m venv .venv
source .venv/Scripts/activate        # Windows Git Bash; macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
npm ci

npm test                # the E2E scenarios, about 4 min 40 s
npm run report          # build the Allure report
npm run report:open     # open it in the browser
```

`npm run test:all` also runs the smoke test and the 136 unit tests (about 2 s more). The unit and smoke tests check the code itself; the E2E tests are the scenarios the brief asks for.

## Sample report

No need to run anything to see a report: [docs/report/index.html](docs/report/index.html) is one full E2E run (7 tests, all passed) as a single file. **Download it and open it in a browser.** Each test shows its steps, the log, a screenshot per item added, and the cart check (a summary screenshot, a text summary of the items and totals, and the full cart page). A failed test also gets a screenshot and a Playwright trace.

![Report overview](docs/images/report-overview.png)

## Architecture

**tests → services → pages → Playwright**, with models and utils shared by all.

- **Pages** (`ebay/pages/`): one page object per page, holding its XPath locators and actions. Tests never touch a selector.
- **Services** (`ebay/services/`): the brief's functions, built on the page objects.
- **Rules apart from the browser:** price parsing, which items to keep and the budget check are plain Python, covered by unit tests.
- **Money is `Decimal`**, and waiting is Playwright's own (no fixed sleeps).

**Configuration:** settings come from a YAML profile (`local` or `ci`, chosen with `TEST_PROFILE`), a `.env` file and environment variables, such as `MAX_PAGES=2`.

## Assumptions and limitations

- **Guest, no sign-in:** a stub behind an `Authenticator` interface.
- **Currency:** the one eBay displays for the country the tests run from (ILS from Israel). Mixed currencies on a page fail with a clear error.
- **The cart check compares the items total, without shipping,** because the budget is per item. eBay's Subtotal is shown in the report but not compared.
- **A price range counts by its highest price**, since variants are chosen at random.
- **Buy It Now items only**, exact matches by default.
- **Live site:** results change between runs, so the tests check rules, not particular items. eBay's random "Are you shipping to…?" popup is closed automatically; a CAPTCHA is not handled.

See [README_FULL.md](README_FULL.md#assumptions-and-limitations) for the reasons and examples.
