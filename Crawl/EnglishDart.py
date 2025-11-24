import pandas as pd
import numpy as np
import time
import requests
from datetime import datetime
from bs4 import BeautifulSoup
from io import StringIO
import os
from datetime import datetime, timedelta
from Crawl.Base import Base
from urllib.parse import urljoin
from typing import DefaultDict


ENGLISH_DART_HEADERS = {
    "user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36",
    "referer": "https://englishdart.fss.or.kr/dsbb007/main.do"
}


def get_df_reporturl_from_response(r):
    soup = BeautifulSoup(r.content, "html.parser")
    tables = soup.find_all("table")
    assert len(tables) == 1

    df = pd.read_html(StringIO(tables[0].prettify()))[0]
    df["Report_url"] = None
    list_tr = tables[0].find("tbody").find_all("tr")
    assert len(list_tr) == df.shape[0], len(list_tr)

    for i, tr in enumerate(list_tr):
        list_td = tr.find_all("td")
        try:
            assert len(list_td) == df.shape[1] - 1
        except:
            assert len(list_td) == 1
            assert "No search result!!" in list_td[0].text
            return pd.DataFrame({"Result": ["No search result!!"]})

        list_a = list_td[3].find_all("a")
        assert len(list_a) == 1

        df.loc[i, "Report_url"] = list_a[0]["href"]

    return df


def check_download_button_onclick(r):
    soup = BeautifulSoup(r.content, "html.parser")
    btnDown = soup.find("button", {"class": "btnDown"})
    assert btnDown.text.strip() == "Download"
    onclick = btnDown.get("onclick")
    assert onclick is not None
    return onclick


class English_Dart(Base):
    def __init__(self, crawler_type="R"):
        super().__init__(crawler_type)

    def search_textCrpCik(self, code):
        return self.try_requests(
            method="post",
            url="https://englishdart.fss.or.kr/corp/searchExistAll.ax",
            data={"textCrpNm": code},
            break_condition=lambda r: r.content.decode().strip(),
            headers=ENGLISH_DART_HEADERS
        )

    def search_textCrpNm(self, code):
        r = self.try_requests(
            method="post",
            url="https://englishdart.fss.or.kr/corp/searchCorp.ax?crpCodeChk=Y",
            data={
                "textCrpNm": code,
                "singleChoice": "Y"
            },
            break_condition=lambda x: x
        )

        soup = BeautifulSoup(r.content, "html.parser")
        table = soup.find_all("table")
        assert len(table) == 1
        table = table[0]

        df = pd.read_html(StringIO(table.prettify()))[0]
        df = df[df["Code"].astype(str).str.zfill(6) == code].reset_index(drop=True)
        assert str(df.loc[0, "Code"]).zfill(6) == code, df.loc[0, "Code"]
        return df.loc[0, "Company Name"]
    
    def search_periodic_disclosure(self, code, start_date = "20060101", end_date="now"):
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
            "opendartUrl": "https://engopendart.fss.or.kr",
            "option": "corp",
            "textCrpNm": code,
            "reportName": "",
            "tocSrch": "",
            "startDate": start_date,
            "endDate": end_date,
            "decadeType": "",
            "businessNm": "All",
            "corporationType": "all",
            "closingAccountsMonth": "all",
            "reportName2": "",
            "tocSrch2": "",
            "publicType": ["A001", "A002", "A003", "A005", "A004"]
        }

        list_df = []
        while True:
            r = self.try_requests(
                method="post",
                url="https://englishdart.fss.or.kr/dsbb007/detailSearch.ax",
                data=data,
                break_condition=lambda x:x,
                headers=ENGLISH_DART_HEADERS
            )
            soup = BeautifulSoup(r.content, "html.parser")
            list_table = soup.find_all("table")
            assert len(list_table) == 1, "So many table!"
            table = list_table[0]

            df = pd.read_html(StringIO(table.prettify()))[0]
            if str(df.iloc[0, 0]).strip().lower() == "no results were found.":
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

    def get_CompanyInfo(self, code):
        Crp_Cik = self.search_textCrpCik(code)
        Crp_Nm = self.search_textCrpNm(code)
        form_data = {
            "textCrpCik": Crp_Cik,
            "textCrpNm": [Crp_Nm, Crp_Nm],
            "selectKey": code
        }

        r = self.try_requests(
            method="post",
            url="https://englishdart.fss.or.kr/dsbc002/select.ax",
            data=form_data,
            break_condition=lambda x: x
        )

        soup = BeautifulSoup(r.content, "html.parser")
        table = soup.find_all("table", {"class": "corpInfo"})
        assert len(table) == 1
        table = table[0]

        df = pd.read_html(StringIO(table.prettify()))[0]
        dict_info = DefaultDict(list)
        for i in range(len(df)):
            dict_info[df.loc[i, 0]].append(df.loc[i, 1])
            dict_info[df.loc[i, 2]].append(df.loc[i, 3])

        assert dict_info["Company Code"][0] == code
        return dict_info

    def get_df_reporturl(self, code,
                         end_date="now",
                         range=2):
        """
        * end_date: "now" or "YYYYMMDD"
        * range: years
        """
        if end_date == "now":
            end_date = datetime.now().strftime("%Y%m%d")

        start_date = (datetime.strptime(end_date, "%Y%m%d") - \
                      timedelta(days=365*range)).strftime("%Y%m%d")

        textCrpCik = self.search_textCrpCik(code)
        if textCrpCik == "null": return None

        formdata = {
            "currentPage": "1",
            "maxResults": "15",
            "maxLinks": "10",
            "sort": "",
            "series": "",
            "textCrpCik": textCrpCik,
            "opendartUrl": "https://engopendart.fss.or.kr",
            "textCrpNm": code,
            "startDate": start_date,
            "endDate": end_date,
            "closingAccounts": "0401",
            "taxonomy": [
                "0311,0315",
                "0312",
                "0313",
                "0314",
                "0316,0317,0318"
            ]
        }

        r = self.try_requests(
            method="post",
            url="https://englishdart.fss.or.kr/dsbd002/search.ax",
            data=formdata,
            break_condition=lambda r: r
        )
        list_df = [get_df_reporturl_from_response(r)]
        if list_df[0].shape == (1,1): return list_df[0]

        soup = BeautifulSoup(r.content, "html.parser")
        list_pageSkip = soup.find_all("div", {"class": "pageSkip"})
        assert len(list_pageSkip) == 1
        list_ul = list_pageSkip[0].find_all("ul")
        assert len(list_ul) == 1
        list_pageSkip = list_ul[0].find_all("li")

        if len(list_pageSkip) == 1:
            return list_df[0]

        for li in list_pageSkip[1:]:
            formdata["currentPage"] = li.text
            r = self.try_requests(
                method="post",
                url="https://englishdart.fss.or.kr/dsbd002/search.ax",
                data=formdata,
                break_condition=lambda r: r
            )
            list_df.append(get_df_reporturl_from_response(r))

        rs = pd.concat(list_df, ignore_index=True)
        assert (rs["No."] - rs.index - 1 == 0).all()
        return rs

    def get_download_button_onclick(self, url):
        return self.try_requests(
            method="get",
            url=url,
            data=None,
            break_condition=check_download_button_onclick
        )

    def download_files(self, url, folder, code, cycle):
        r = self.try_requests(
            method="get",
            url=url,
            data=None,
            break_condition=lambda x: x
        )
        soup = BeautifulSoup(r.content, "html.parser")
        tables = soup.find_all("table")
        assert len(tables) == 1

        os.makedirs(f"{folder}/{code}/{cycle}", exist_ok=True)
        for tr in tables[0].find("tbody").find_all("tr"):
            list_td = tr.find_all("td")
            if len(list_td) == 2:
                filename = list_td[0].text
                link = list_td[1].find("a")["href"]
                d_url = urljoin(url, link)
                print(d_url)

                r = self.try_requests(
                    method="get",
                    url=d_url,
                    data=None,
                    break_condition=lambda x: x
                )

                with open(f"{folder}/{code}/{cycle}/{filename}", "wb") as f:
                    f.write(r.content)
            elif len(list_td) == 0:
                pass
            else:
                raise Exception(f"len(list_td) invalid: {len(list_td)}!")


##### Phân tích url
def openXbrlViewerNew(args):
    opendartUrl, rcpNo, stat, preview = args
    if stat == "Y":
        return opendartUrl + "/xbrl/viewer/main.do?rcpNo=" + rcpNo +"&lang=en"
    elif stat == "N":
        if preview == "Y":
            return "/dsbh002/main.do?rcpNo=" + rcpNo


def get_df_true_url(df: pd.DataFrame):
    df["True_url"] = None
    for i in range(len(df)):
        report_url = df.loc[i, "Report_url"]

        if report_url.startswith("/dsbh002/main.do?rcpNo="):
            df.loc[i, "True_url"] = "https://englishdart.fss.or.kr" + report_url
        elif report_url.startswith("javascript:openXbrlViewerNew(") \
        and report_url.endswith(");")\
        and len(report_url.split(",")) == 4:
            text = report_url[29:-2]
            params = text.split(",")
            for ii, p in enumerate(params):
                assert p[0] == "'" and p[-1] == "'", (report_url, p)
                params[ii] = p[1:-1]

            url = openXbrlViewerNew(params)
            if url is None:
                pass
            elif url.startswith("/"):
                df.loc[i, "True_url"] = "https://englishdart.fss.or.kr" + url
            else:
                df.loc[i, "True_url"] = url

    return df


##### Phân tích Download Onclick
def openDownload(rcpNo, dcmNo, lang):
    return "/xbrl/viewer/download.do?rcpNo=" + rcpNo + "&dcmNo=" + dcmNo + "&lang=" + lang


def download2(openPdfDownloadUrl, rcpNo, dcmId, dcmSeq):
    return openPdfDownloadUrl + "/pdf/download/main_eng.do?rcp_no=" + rcpNo + "&dcm_id=" + dcmId + "&dcm_seq=" + dcmSeq


def get_download_url(true_url, download_func):
    if download_func is None or download_func.startswith("Error"):
        return None

    download_url = eval(download_func[:-1])
    return urljoin(true_url, download_url)
