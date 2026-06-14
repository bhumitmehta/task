# Amazon Selenium Test Suite

Automated test cases for Amazon.com using **Selenium 4 + Python + pytest**.  
Both test cases run **in parallel** via `pytest-xdist`.

---

## Project Structure

```
amazon_tests/
├── conftest.py              # Shared pytest fixtures (WebDriver lifecycle)
├── pytest.ini               # pytest configuration
├── requirements.txt         # Python dependencies
├── README.md
├── utils/
│   ├── driver_factory.py    # Chrome WebDriver factory (headless-ready)
│   └── amazon_page.py       # Page Object Model for Amazon.com
├── tests/
│   ├── test_iphone.py       # TC-1: iPhone search → add to cart → print price
│   └── test_galaxy.py       # TC-2: Galaxy search → add to cart → print price
└── reports/
    └── report.html          # Auto-generated HTML report (after first run)
```

---

## Prerequisites

| Requirement | Version |
|-------------|---------|
| Python      | ≥ 3.10  |
| Google Chrome | latest stable |
| pip | any recent |

`webdriver-manager` downloads the matching `chromedriver` automatically —  
**no manual ChromeDriver setup needed**.

---

## Setup

```bash
# 1. Clone / download the project
cd amazon_tests

# 2. (Recommended) Create a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

---

## Running the Tests

### ▶ Run both tests in parallel (recommended)

```bash
pytest -n 2
```

`-n 2` tells pytest-xdist to spawn **2 worker processes**, one per test,  
so TC-1 (iPhone) and TC-2 (Galaxy) execute simultaneously.

### ▶ Run all tests sequentially

```bash
pytest
```

### ▶ Run a single test

```bash
pytest tests/test_iphone.py -v
pytest tests/test_galaxy.py -v
```

### ▶ Run with a visible browser (for local debugging)

```bash
HEADLESS=false pytest -n 2 -v
```

---

## Console Output

The price of each device is printed to the console during the test run:

```
[TC-1] Product: Apple iPhone 15 (128 GB) – Black
[TC-1] Price  : $799.00
[TC-1] Cart count after add: 1
[TC-1] ✅  PASSED — 'Apple iPhone 15 ...' added to cart at $799.00

[TC-2] Product: Samsung Galaxy S24 (128GB, Onyx Black)
[TC-2] Price  : $699.99
[TC-2] Cart count after add: 1
[TC-2] ✅  PASSED — 'Samsung Galaxy S24 ...' added to cart at $699.99
```

An HTML report is also saved at `reports/report.html`.

---

## How Parallelism Works

```
pytest -n 2
│
├── Worker-1 ──► test_iphone.py
│                  open_driver() → amazon.com → search "Apple iPhone"
│                  → click product → get_price() → add_to_cart()
│                  → assert cart_count > 0 → quit_driver()
│
└── Worker-2 ──► test_galaxy.py
                   open_driver() → amazon.com → search "Samsung Galaxy"
                   → click product → get_price() → add_to_cart()
                   → assert cart_count > 0 → quit_driver()
```

Each worker gets its **own isolated Chrome process** (via the `driver` fixture  
scoped to `function`), so there is zero shared browser state between tests.

---

## Key Design Decisions

| Decision | Rationale |
|---|---|
| **Page Object Model** | Keeps test logic clean; DOM changes only require updating `amazon_page.py` |
| **Multiple price selectors** | Amazon A/B-tests its UI; fallback chain ensures resilience |
| **`webdriver-manager`** | Auto-downloads the correct ChromeDriver version — no manual setup |
| **`pytest-xdist -n 2`** | True OS-level parallelism; each worker = separate process + browser |
| **Headless by default** | Faster, CI/CD-compatible; override with `HEADLESS=false` for debug |
| **Implicit + explicit waits** | Implicit wait handles most dynamic elements; explicit waits for critical steps |
