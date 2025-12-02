from Crawl.Base import Base
import pandas as pd
import json
from datetime import datetime
import time


URL = "https://wts-info-api.tossinvest.com/api/v1/stock-infos/trade/trend/trading-trend?productCode=A{}&size=150&number=1&key={}"


class TosInvestClose(Base):
    def __init__(self, crawler_type="R"):
        super().__init__(crawler_type)

    def get_df_close(self, code, end_date="now"):
        if end_date == "now": end_date = datetime.now().strftime("%Y-%m-%d")

        tmp_lst = []
        date = end_date

        while True:
            print("Crawling", code, date)
            r = self.try_requests(
                method="get",
                url=URL.format(code, date),
                data=None,
                break_condition=lambda x:x
            )

            result = json.loads(r.content.decode())["result"]
            df = pd.DataFrame(result["body"])
            if df.shape[0] > 0:
                print("=====", df.shape)
                tmp_lst.append(df)

            key = result["pagingParam"]["key"]
            if key is None:
                break

            date = key
            time.sleep(0.3)

        if len(tmp_lst) > 0:
            total_df = pd.concat(tmp_lst, ignore_index=True, axis=0)
            return total_df

        return None

    def get_dividend(self, code):
        return self.try_requests(
            method="get",
            url=f"https://wts-info-api.tossinvest.com/api/v1/stock-infos/dividend/A{code}/years?years=2147483647",
            data=None,
            break_condition=lambda r:pd.DataFrame(json.loads(r.content)['result']["histories"])
        )
