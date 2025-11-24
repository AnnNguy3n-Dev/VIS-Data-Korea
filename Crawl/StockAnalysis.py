from Crawl.Base import Base
import pandas as pd
import json


URL = "https://stockanalysis.com/api/symbol/a/KRX-{}/history?range=10Y&period=Daily"


class StockAnalysisClose(Base):
    def __init__(self, crawler_type="R"):
        super().__init__(crawler_type)

    def get_df_close(self, code):
        return self.try_requests(
            method="get",
            url=URL.format(code),
            data=None,
            break_condition=lambda x: pd.DataFrame(json.loads(x.content)["data"]).rename(columns={
                "t": "Date",
                "o": "Open",
                "h": "High",
                "l": "Low",
                "c": "Close",
                "a": "Adj. Close",
                "v": "Volume",
                "ch": "Change"
            })
        )
