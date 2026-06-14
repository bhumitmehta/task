import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import logging
from utils.amazon_page import AmazonPage

log = logging.getLogger(__name__)
SEARCH_QUERY = 'Samsung Galaxy phone'

def test_galaxy_add_to_cart_and_print_price(driver):
    page = AmazonPage(driver)
    page.open()
    assert 'amazon' in driver.current_url.lower()
    page.search(SEARCH_QUERY)
    product_title = page.click_first_product()
    print(f'[TC-2] Product: {product_title}')
    price = page.get_price()
    print(f'[TC-2] Price  : {price}')
    page.add_to_cart()
    cart_count = page.get_cart_count()
    print(f'[TC-2] Cart count: {cart_count}')
    assert cart_count > 0
    print('[TC-2] PASSED')
