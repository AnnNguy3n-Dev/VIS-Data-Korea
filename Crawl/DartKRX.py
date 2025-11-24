from Crawl.Base import Base
import pandas as pd
import json
from datetime import datetime
import time



URL = "https://data.krx.co.kr/comm/bldAttendant/getJsonData.cmd"
DART_KRX_HEADERS = {
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36",
    "referer": "https://data.krx.co.kr/contents/MDC/MDI/mdiLoader/index.cmd?menuId=MDC0201020203"
}


class DartKrxClose(Base):
    def __init__(self, crawler_type="R"):
        super().__init__(crawler_type)

    def find_company_name(self, code):
        r = self.try_requests(
            method="post",
            url=URL,
            data = {
                "locale": "ko_KR",
                "mktsel": "ALL",
                "typeNo": "0",
                "searchText": code,
                "bld": "dbms/comm/finder/finder_stkisu"
            },
            break_condition=lambda x:x,
            headers=DART_KRX_HEADERS
        )

        try:
            dictInfo = json.loads(r.content.decode())["block1"][0]
            return (True, (dictInfo["codeName"], dictInfo["full_code"]))
        except:
            return (False, r)

    def get_history_price(self, code, startDate, endDate, name, fullCode, adjStkPrc, adjBaseDate):
        data = {
            "bld": "dbms/MDC/STAT/standard/MDCSTAT01701",
            "locale": "ko_KR",
            "tboxisuCd_finder_stkisu0_1": f"{code}/{name}",
            "isuCd": fullCode,
            "isuCd2": "",
            "codeNmisuCd_finder_stkisu0_1": name,
            "param1isuCd_finder_stkisu0_1": "ALL",
            "strtDd": startDate,
            "endDd": endDate,
            "adjStkPrc": "2" if adjStkPrc else "1",
            "adjBasDd": adjBaseDate,
            "share": "1",
            "money": "1",
            "csvxls_isNo": "false"
        }
        if adjStkPrc: data["adjStkPrc_check"] = "Y"

        r = self.try_requests(
            method="post",
            url=URL,
            data=data,
            break_condition=lambda r: r,
            headers=DART_KRX_HEADERS
        )

        try:
            return (True, pd.DataFrame(json.loads(r.content.decode())["output"]))
        except:
            return (False, r)

    def get_df_close_and_df_adj(self, code, endDate="now"):
        if endDate == "now": endDate = datetime.now().strftime("%Y%m%d")

        check, t = self.find_company_name(code)
        if not check: raise Exception(f"find_company_name: {code}")

        name, fullCode = t
        list_df_adj = []
        list_df_org = []

        TODAY = endDate
        year = TODAY[:4]
        while True:
            startDate = f"{year}0101"
            endDate = min(f"{year}1231", TODAY)
            check1, df_adj = self.get_history_price(code, startDate, endDate, name, fullCode, True, TODAY)
            check2, df_org = self.get_history_price(code, startDate, endDate, name, fullCode, False, TODAY)

            assert check1 and check2, f"{code} loi ko xac dinh"
            assert df_adj.shape == df_org.shape, f"{code} df_adj # df_org (shape)"
            if df_adj.shape[0] == 0: break

            list_df_adj.append(df_adj)
            list_df_org.append(df_org)

            year = str(int(year) - 1)

        df_adj = pd.concat(list_df_adj)
        df_org = pd.concat(list_df_org)
        return (df_adj, df_org)


class DartKrxMC(Base):
    def __init__(self, crawler_type="R"):
        super().__init__(crawler_type)

    def get_df_MC(self, tradingDate="20250101"):
        return self.try_requests(
            method="post",
            url=URL,
            data = {
                "bld": "dbms/MDC/STAT/standard/MDCSTAT18801",
                "locale": "ko_KR",
                "searchType": "1",
                "mktId": "ALL",
                "trdDd": tradingDate,
                "tboxisuCd_finder_stkisu6_1": "",
                "isuCd": "",
                "isuCd2": "",
                "codeNmisuCd_finder_stkisu6_1": "",
                "param1isuCd_finder_stkisu6_1": "ALL",
                "strtDd": "",
                "endDd": "",
                "share": "1",
                "money": "1",
                "csvxls_isNo": "false"
            },
            break_condition=lambda r: pd.DataFrame(json.loads(r.content.decode())["output"]),
            headers=DART_KRX_HEADERS
        )
