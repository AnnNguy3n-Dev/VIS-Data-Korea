from Crawl.Base import Base
from datetime import datetime
from bs4 import BeautifulSoup
import pandas as pd
from io import StringIO
import re
from urllib.parse import urlencode


class DartFss(Base):
    def __init__(self, crawler_type="R"):
        super().__init__(crawler_type)

    def search_textCrpCik(self, code):
        return self.try_requests(
            method="post",
            url="https://dart.fss.or.kr/corp/searchExistAll.ax",
            data={"textCrpNm": code},
            break_condition=lambda r: r.content.decode().strip()
        )

    def search_business_report(self, code, start_date = "20060101", end_date="now"):
        textCrpCik = self.search_textCrpCik(code)
        assert textCrpCik != "null", "Invalid textCrpCik!"
        if end_date == "now": end_date = datetime.now().strftime("%Y%m%d")

        data = {
            "currentPage": "1",
            "maxResults": "100",
            "maxLinks": "10",
            "sort": "date",
            "series": "desc",
            "textCrpCik": textCrpCik,
            "lateKeyword": "",
            "keyword": "",
            "reportNamePopYn": "",
            "textkeyword": "",
            "businessCode": "all",
            "autoSearch": "N",
            "option": "corp",
            "textCrpNm": code,
            "reportName": "",
            "tocSrch": "",
            "textPresenterNm": "",
            "startDate": start_date,
            "endDate": end_date,
            "decadeType": "",
            "businessNm": "전체",
            "corporationType": "all",
            "closingAccountsMonth": "all",
            "reportName2": "",
            "tocSrch2": "",
            "publicType": [f"A00{i}" for i in range(1, 6)]
        }

        list_df = []
        while True:
            r = self.try_requests(
                method="post",
                url="https://dart.fss.or.kr/dsab007/detailSearch.ax",
                data=data,
                break_condition=lambda x:x
            )
            soup = BeautifulSoup(r.content, "html.parser")
            list_table = soup.find_all("table")
            assert len(list_table) == 1, "So many table!"
            table = list_table[0]

            df = pd.read_html(StringIO(table.prettify()))[0]
            if df.iloc[0, 0] == "조회 결과가 없습니다.":
                df["url"] = [None]
                df.drop(index=0, inplace=True)
                assert df.shape[0] == 0, "Over here???"
                list_df.append(df)
                break

            df["url"] = [tr.find_all("td")[2].find("a")["href"] for tr in table.find_all("tr")[1:]]
            list_df.append(df)
            if len(df) != 100:
                break

            data["currentPage"] = str(int(data["currentPage"]) + 1)

        return pd.concat(list_df, ignore_index=True)

    def get_totalShare_info(self, url):
        r = self.try_requests(
            method="get",
            url=url,
            data=None,
            break_condition=lambda x:x
        )

        nodes = extract_nodes(BeautifulSoup(r.content, "html.parser").prettify())
        df_Toc = pd.DataFrame(nodes)

        stock_info = df_Toc[df_Toc["text"].apply(lambda x: "".join(x.split())).str.endswith("주식의총수등")]
        assert len(stock_info) == 1, f"Len stock_info: {len(stock_info)}"

        _url = node_to_url(stock_info.iloc[0].to_dict())

        r = self.try_requests(
            method="get",
            url=_url,
            data=None,
            break_condition=lambda x:x
        )
        return BeautifulSoup(r.content, "html.parser")


def extract_nodes(func_text: str):
    # 1) Tách block node: var nodeX = {}; ... cnt++;
    block_pattern = re.compile(
        r"var\s+(node\d+)\s*=\s*\{\s*\};"   # var node2 = {};
        r"(.*?)"                            # nội dung giữa
        r"cnt\+\+;",                        # đến trước cnt++;
        re.DOTALL
    )

    nodes = []

    for var_name, body in block_pattern.findall(func_text):
        # Lấy level từ node2 -> 2
        level_match = re.search(r"\d+", var_name)
        level = int(level_match.group()) if level_match else None

        node = {
            "_var": var_name,
            "_level": level,
        }

        # 2) Tìm tất cả dòng kiểu: node2['key'] = "value";
        field_pattern = re.compile(
            rf"{re.escape(var_name)}\['([^']+)'\]\s*=\s*\"(.*?)\";",
            re.DOTALL
        )

        for key, value in field_pattern.findall(body):
            node[key] = value

        nodes.append(node)

    return nodes


def node_to_url(node):
    base = "https://dart.fss.or.kr/report/viewer.do?"
    return base + urlencode({
        "rcpNo": node["rcpNo"],
        "dcmNo": node["dcmNo"],
        "eleId": node["eleId"],
        "offset": node["offset"],
        "length": node["length"],
        "dtd": node["dtd"],
    })