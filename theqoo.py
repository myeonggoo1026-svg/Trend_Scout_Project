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
    main_url = "https://theqoo.net/hot?page="

    params = {
        "pageOptions": {
            "onlyIncludeTags": ["tbody.hide_notice"],
            "removeTags": [],
            "onlyMainContent": True,
            "replaceAllPathsWithAbsolutePaths": True,
            "waitFor": 1000,
        },
    }

    for i in range(1, 4):
        crawl_result = app.scrape_url(main_url + f"{i}", params=params)
        url_links = crawl_result["linksOnPage"][29:69]

        idx = (i - 1) * 20
        for j in range(0, len(url_links), 2):
            df.loc[idx] = [None, url_links[j], None, None, None, None, None, None]
            idx += 1

    print("Main page scrape completed")


def crawl_subpages(df: pd.DataFrame):
    params = {
        "pageOptions": {
            "onlyIncludeTags": [
                "div.theqoo_document_header",
                "div.side",
                "div.rd_body.clear",
            ],
            "removeTags": [],
            "onlyMainContent": True,
            "waitFor": 1000,
            "headers": {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3",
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

        space_index = content_text_list[0].find(" ")
        title = content_text_list[0][space_index + 1 :]

        space_index = content_text_list[1].find(" ")
        view = content_text_list[1][:space_index]
        comments = content_text_list[1][space_index + 1 :]

        temp = content_text_list[2].find(" [")
        author = content_text_list[2][:temp]

        publishedAt = content_text_list[3]

        content = content_text_list[4:]

        df.loc[i, "title"] = title
        df.loc[i, "publishedAt"] = publishedAt
        df.loc[i, "author"] = author
        df.loc[i, "view"] = view
        df.loc[i, "comments"] = comments
        df.loc[i, "content"] = ''.join(content)

    print("Subpages scrape completed")


def crawl():
    df = pd.DataFrame(columns=columns)
    scrape_main(df)
    crawl_subpages(df)

    df.to_csv("theqoo.csv", index=False, encoding="utf-8-sig")
    print("Dataframe saved as theqoo.csv")


if __name__ == "__main__":
    df = pd.DataFrame(columns=columns)
    scrape_main(df)
    crawl_subpages(df)

    df.to_csv("theqoo.csv", index=False, encoding="utf-8-sig")
    print("Dataframe saved as theqoo.csv")
