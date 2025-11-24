from Crawl.Base import Base
from bs4 import BeautifulSoup
import pandas as pd
from io import StringIO
import time
import re


URL = "https://finance.naver.com/item/news_notice.naver?code={}&page={}"


class NaverNews(Base):
    def __init__(self, crawler_type="R"):
        super().__init__(crawler_type)

    def get_history_news(self, code):
        df_total_news = None
        page = 0

        while True:
            page += 1
            time.sleep(0.5)

            r = self.try_requests(
                method="get",
                url=URL.format(code, page),
                data=None,
                break_condition=lambda x:x
            )

            soup = BeautifulSoup(r.content, "html.parser")
            list_table = soup.find_all("table", {"class": "type6"})
            assert len(list_table) == 1
            table = list_table[0]

            df_news = pd.read_html(StringIO(table.prettify()))[0].dropna(how="all", axis=0)
            list_url = []
            for tr in table.find_all("tr")[1:]:
                a = tr.find("td").find("a")
                if a is not None:
                    list_url.append(a["href"])

            df_news["url"] = list_url
            df_news["news_id"] = df_news["url"].apply(lambda x: re.search(r"\?no\=(.*?)\&code", x).group()[4:-5])

            if df_total_news is None:
                df_total_news = df_news.copy()
                continue

            df_news = df_news[~df_news["news_id"].isin(df_total_news["news_id"])]
            if len(df_news) == 0:
                break

            df_total_news = pd.concat([df_total_news, df_news], ignore_index=True)

        return df_total_news

    def get_news_content(self, news_id):
        url = f"https://finance.naver.com/item/news_notice_read_content.naver?no={news_id}"
        r = self.try_requests(
            method="get",
            url=url,
            data=None,
            break_condition=lambda x:x
        )

        soup = BeautifulSoup(r.content, "html.parser")
        list_table = soup.find_all("table")
        try:
            assert len(list_table) == 1
            return pd.read_html(StringIO(list_table[0].prettify()))[0]
        except:
            return BeautifulSoup(r.content, "html.parser").text.strip()
