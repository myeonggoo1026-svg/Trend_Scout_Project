from firecrawl import FirecrawlApp
import pandas as pd
import re

# Initialize the FirecrawlApp with your API key
app = FirecrawlApp(api_key="aaa", api_url="http://localhost:3002")

columns = ["title", "url", "publishedAt", "author", "good", "bad", "view", "comments"]

def parse_text(text):
    # [] 사이의 텍스트를 찾는 정규 표현식
    bracket_pattern = r"\[((?:[^\[\]]|\[(?:[^\[\]]|\[[^\[\]]*\])*\])*)\]"

    # '/service'로 시작하는 URL을 포함하는 소괄호(()) 내용을 찾는 정규 표현식
    parenthesis_pattern = r"\((\/service.*?)\)"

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
    main_url = "https://www.clien.net/service/recommend"

    params = {
        "pageOptions": {
            "onlyIncludeTags": [
                "div.list_item.symph_row",
            ],
            "removeTags": [],
            "onlyMainContent": True,
        },
    }

    crawl_result = app.scrape_url(main_url, params=params)
    crawl_text = crawl_result["content"].replace("\\", "").replace("\n\n", "\n")

    # organize the crawl result into a pandas dataframe
    crawl_text_list = crawl_text.split("\n")

    idx = 0
    for i in range(0, len(crawl_text_list), 6):
        temp = parse_text(crawl_text_list[i + 1])
        space_index = temp["bracket_contents"].find(" ")
        title = temp["bracket_contents"][space_index + 1 :]
        url = "https://www.clien.net" + temp["parenthesis_contents"]

        temp = parse_text(crawl_text_list[i + 2].lstrip())
        if temp["parenthesis_contents"] == None:
            crawl_text_list.insert(i + 2, 0)
            comments = 0
        else:
            comments = temp["bracket_contents"]

        temp = parse_text(crawl_text_list[i + 3])
        if temp["bracket_contents"] != None:
            author = temp["bracket_contents"]
        else:
            author = crawl_text_list[i + 3]

        df.loc[idx] = [
            title,
            url,
            crawl_text_list[i + 5],
            author,
            crawl_text_list[i],
            "",
            crawl_text_list[i + 4],
            comments,
        ]

        idx += 1

    print("Main page scrape completed")


def crawl_subpages(df: pd.DataFrame):
    params = {
        "pageOptions": {
            "onlyIncludeTags": [
                "div.post_content",
            ],
            "removeTags": [],
            "onlyMainContent": True,
            "screenshot": True,
            "fullPageScreenshot": True,
        },
    }

    for i in range(len(df)):
        sub_url = df.loc[i, "url"]

        scrape_result = app.scrape_url(sub_url, params=params)
        content_text = scrape_result["content"].replace("\\", "").replace("\n\n", "\n")
        # content_text_list = content_text.split("\n")

        df.loc[i, "content"] = content_text

    print("Subpages scrape completed")


def crawl():
    df = pd.DataFrame(columns=columns)
    scrape_main(df)
    crawl_subpages(df)

    df.to_csv("clien.csv", index=False, encoding="utf-8-sig")
    print("Dataframe saved as clien.csv")


if __name__ == "__main__":
    df = pd.DataFrame(columns=columns)
    scrape_main(df)
    crawl_subpages(df)

    df.to_csv("clien.csv", index=False, encoding="utf-8-sig")
    print("Dataframe saved as clien.csv")
