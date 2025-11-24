from seleniumwire.webdriver import Chrome, ChromeOptions
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import requests
import time


HEADERS = {
    "user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36"
}


class Base:
    def __init__(self, crawler_type = "S"):
        """
        crawler_type:
            * S : selenium
            * R : requests
        """
        assert crawler_type in ["S", "R"]
        self.crawler_type = crawler_type

        self.driver = None
        self.session = None

        self.reset_crawler()

    def reset_crawler(self):
        self.quit_crawler()

        if self.crawler_type == "S":
            options = ChromeOptions()
            options.add_argument("--disable-blink-features=AutomationControlled")

            prefs = {
                "profile.managed_default_content_settings.images": 2,
                "profile.managed_default_content_settings.geolocation": 2
            }
            options.add_experimental_option("prefs", prefs)
            self.driver = Chrome(options=options)
        elif self.crawler_type == "R":
            self.session = requests.Session()

    def quit_crawler(self):
        try:
            if self.crawler_type == "S":
                self.driver.quit()
            elif self.crawler_type == "R":
                self.session.close()
        except: pass

    def find_item(self, key, value, timeout=30):
        return WebDriverWait(self.driver, timeout).until(EC.presence_of_element_located((key, value)))

    def scroll_to_bottom(self, wait_page_load=3):
        current_height = self.driver.execute_script("return document.body.scrollHeight;")
        while True:
            self.driver.execute_script(f"window.scrollTo(0, {current_height});")
            time.sleep(wait_page_load)
            new_height = self.driver.execute_script("return document.body.scrollHeight;")
            if new_height == current_height: break
            current_height = new_height

    def try_requests(self,
                     method, url, data,
                     break_condition,
                     headers = None):
        if headers is None:
            headers = HEADERS
        count_wait = 1
        for _ in range(60):
            try:
                if method == "get":
                    r = requests.get(url, headers=headers)
                else:
                    r = requests.post(url, data=data, headers=headers)
                assert r.status_code == 200
                return break_condition(r)
            except Exception as ex:
                print("Waiting", count_wait, ex.args)
                count_wait += 1
                time.sleep(1)
        else:
            raise TimeoutError(f"{method} {url} {data} timed out!!!")
