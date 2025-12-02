from Crawl.DartKRX import DartKrxClose
from bs4 import BeautifulSoup
import pandas as pd
from io import StringIO


class KoreaDividend(DartKrxClose):
    def __init__(self, crawler_type="R"):
        super().__init__(crawler_type)

    def get_dividend(self, fullCode):
        r = self.try_requests(
            method="get",
            url=f"https://koreadividend.kr/{fullCode}",
            data=None,
            break_condition=lambda x:x
        )
        soup = BeautifulSoup(r.content, "html.parser")
        list_table = soup.find_all("table")
        list_columns = []
        for table in list_table:
            df = pd.read_html(StringIO(table.prettify()), displayed_only=False)[0]
            list_columns.append(df.columns)
            if len(df.columns) == 4 and df.columns[0] == "배당기준일":
                return df
        else:
            raise Exception(f"{len(list_columns)}: {list_columns}")
