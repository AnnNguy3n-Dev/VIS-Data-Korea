import requests
from bs4 import BeautifulSoup
import pandas as pd
from io import StringIO
import requests
import json
from datetime import datetime
import time
import pandas as pd
from tqdm import tqdm
import os
from Crawl.Base import Base


class DivvyDiary(Base):
    def __init__(self, crawler_type="R"):
        super().__init__(crawler_type)

    def find_name(self, code):
        r = self.try_requests(
            method="post",
            url="https://data.krx.co.kr/comm/bldAttendant/getJsonData.cmd",
            data = {
                "locale": "ko_KR",
                "mktsel": "ALL",
                "typeNo": "0",
                "searchText": code,
                "bld": "dbms/comm/finder/finder_stkisu"
            },
            break_condition=lambda x:x,
            headers={
                "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36",
                "referer": "https://data.krx.co.kr/contents/MDC/MDI/mdiLoader/index.cmd?menuId=MDC0201020203"
            }
        )
        try:
            dictInfo = json.loads(r.content.decode())["block1"][0]
            return (True, (dictInfo["codeName"], dictInfo["full_code"]))
        except:
            return (False, r)

    def get_dividend(self, fullCode):
        soup = self.try_requests(
            method="get",
            url=f"https://divvydiary.com/en/able-c-and-c-co-stock-{fullCode}",
            data=None,
            break_condition=lambda x:BeautifulSoup(x.content, "html.parser")
        )
        list_table = soup.find_all("table", {"class": "min-w-full font-mono"})
        assert len(list_table) >= 2, f"{len(list_table)} so luong bang ko hop le"
        return (pd.read_html(StringIO(list_table[0].prettify()), displayed_only=False)[0],
                pd.read_html(StringIO(list_table[1].prettify()), displayed_only=False)[0])