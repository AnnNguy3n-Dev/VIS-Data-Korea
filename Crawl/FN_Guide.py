from Crawl.Base import Base
from bs4 import BeautifulSoup
import pandas as pd
from io import StringIO


class Fn_Guide_Volume(Base):
    def __init__(self, crawler_type="R"):
        super().__init__(crawler_type)

    def get_data_volume(self, code: str):
        r = self.try_requests(
            method="get",
            url=f"https://comp.fnguide.com/SVO2/ASP/SVD_Main.asp?gicode=A{code}",
            data=None,
            break_condition=lambda x:x
        )

        soup = BeautifulSoup(r.content, "html.parser")

        dict_data = {}
        table = soup.find("div", {"id": "svdMainGrid1"})
        dict_data["Current market conditions"] = pd.read_html(StringIO(table.prettify()))[0]
        table = soup.find("div", {"id": "svdMainGrid5"})
        dict_data["Shareholder classification status"] = pd.read_html(StringIO(table.prettify()))[0]

        return dict_data
