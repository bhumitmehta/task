import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pytest
from utils.driver_factory import create_driver

@pytest.fixture(scope='function')
def driver():
    d = create_driver()
    yield d
    d.quit()
