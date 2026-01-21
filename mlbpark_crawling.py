from firecrawl import FirecrawlApp
import pandas as pd
import re


# Initialize the FirecrawlApp with your API key
app = FirecrawlApp(api_key="aaa", api_url="http://localhost:3002")

columns = ["title", "url", "publishedAt", "author", "good", "bad", "view", "comments"]

def parse_text(text):
    # [] 사이의 텍스트를 찾는 정규 표현식
    bracket_pattern = r"\[((?:[^\[\]]|\[(?:[^\[\]]|\[[^\[\]]*\])*\])*)\]"

    # 소괄호 사이 텍스트를 찾는 정규 표현식
    parenthesis_pattern = r"\(([^()]*)\)"

    # 대괄호 내용 추출
    bracket_match = re.search(bracket_pattern, text)
    bracket_content = bracket_match.group(1) if bracket_match else None

    # 소괄호 내 URL 추출
    parenthesis_match = re.search(parenthesis_pattern, text)
    parenthesis_content = parenthesis_match.group(1) if parenthesis_match else None

    return {
        'bracket_contents': bracket_content,
        'parenthesis_contents': parenthesis_content
    }


def scrape_main(df: pd.DataFrame):
    main_url = "https://mlbpark.donga.com/mp/honor.php?p="

    params = {
        "pageOptions": {
            "onlyIncludeTags": ["div.tab_contents > ul > li > div.text"],
            "removeTags": [],
            "onlyMainContent": True,
            "replaceAllPathsWithAbsolutePaths": True,
            "waitFor": 1000,
            "headers": {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3",
            },
        },
    }

    for i in range(1, 32, 30):
        crawl_result = app.scrape_url(
            main_url
            + f"{i}"
            + "&b=bullpen&h=burning&ranking=real&m=list&query=&select=&subquery=&subselect=&user=",
            params=params,
        )
        url_links = crawl_result["linksOnPage"][22:52]

        content_text = crawl_result["content"].replace("\\", "").replace("\n\n", "\n")

        content_text_list = content_text.split("\n")

        idx = i - 1
        if idx != 0:
            idx = len(df) - 1

        for j in range(0, 30):
            board = content_text_list[2 + j * 4]
            if board == "주번나" or board == "17금" or board == "19금":
                continue

            title = parse_text(content_text_list[j * 4])["bracket_contents"]
            comments = parse_text(content_text_list[1 + j * 4])["bracket_contents"]
            df.loc[idx] = [title, url_links[j], None, None, None, None, None, comments]
            idx += 1

    print("Main page scrape completed")


def crawl_subpages(df: pd.DataFrame):
    params = {
        "pageOptions": {
            "onlyIncludeTags": [
                "div.contents > div.left_cont > div.titles",
                "div.contents > div.left_cont > ul.view_head > li > div.text",
                "div.contents > div.left_cont > div.view_context",
            ],
            "removeTags": [],
            "includeHtml": True,
            "onlyMainContent": True,
            "waitFor": 1000,
            "headers": {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3",
                "Referer": "mlbparWk.donga.com"
            },
        },
    }

    for i in range(len(df)):
        sub_url = df.loc[i, "url"]

        scrape_result = app.scrape_url(sub_url, params=params)

        while scrape_result["content"] == '':
            scrape_result = app.scrape_url(sub_url, params=params)

        content_text = scrape_result["content"].replace("\\", "").replace("\n\n", "\n")

        content_text_list = content_text.split("\n")

        temp = content_text_list[1].find(")")
        author = content_text_list[1][temp+1:]

        good = parse_text(content_text_list[2])["bracket_contents"]

        temp = content_text_list[3].find(" 리플")
        view = int(content_text_list[3][4:temp].replace(",", ""))

        temp = content_text_list[4].find("|")
        publishedAt = content_text_list[4][temp + 2:]

        content = content_text_list[6:-2]

        df.loc[i, "publishedAt"] = publishedAt
        df.loc[i, "author"] = author
        df.loc[i, "good"] = good
        df.loc[i, "view"] = view
        df.loc[i, "content"] = ''.join(content)

    print("Subpages scrape completed")


def crawl():
    df = pd.DataFrame(columns=columns)
    scrape_main(df)
    crawl_subpages(df)

    df.to_csv("./mlbpark.csv", index=False, encoding="utf-8-sig")
    print("Dataframe saved as mlbpark.csv")


if __name__ == "__main__":
    df = pd.DataFrame(columns=columns)
    scrape_main(df)
    crawl_subpages(df)

    df.to_csv("./mlbpark.csv", index=False, encoding="utf-8-sig")
    print("Dataframe saved as mlbpark.csv")
